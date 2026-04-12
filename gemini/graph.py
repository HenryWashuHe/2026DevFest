"""LangGraph multi-agent diagnostic pipeline.

Orchestrates multiple specialist agents for robust auscultation analysis:
  Auscultation Analyst → Clinical Reasoner → Differential Reviewer → Synthesizer
"""

import asyncio
import base64
import json
import logging
import os
import time
from typing import Any, TypedDict

logger = logging.getLogger("auscultai.pipeline")

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, StateGraph

# Delay between agent calls to respect rate limits (free tier: 15 RPM)
AGENT_DELAY_SECONDS = float(os.getenv("AGENT_DELAY_SECONDS", "2"))

from gemini.agents import (
    AUSCULTATION_ANALYST,
    CLINICAL_REASONER,
    DIFFERENTIAL_REVIEWER,
    FOLLOWUP_STRATEGIST,
    MANEUVER_ADVISOR,
    MANEUVER_COMPARATOR,
    SYNTHESIZER,
)

load_dotenv()


class DiagnosticState(TypedDict):
    """State that flows through the diagnostic graph."""

    # Inputs
    spectrogram_path: str
    spectrogram_b64: str
    patient_context: dict
    conversation_history: list[dict]
    followup_answers: dict[str, str]
    suggested_maneuvers: list[dict]

    # Signal processing outputs
    audio_features: dict
    segmentation: dict
    quality_score: dict

    # Agent outputs
    classifier_result: dict
    analyst_findings: dict
    reasoner_diagnosis: dict
    reviewer_feedback: dict
    final_analysis: dict

    # Control
    round_number: int
    confidence: str
    needs_reanalysis: bool
    error: str | None


def _load_image_b64(path: str) -> str:
    """Load image file as base64 string."""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def _create_model(temperature: float = 0.3) -> ChatGoogleGenerativeAI:
    """Create a Gemini model instance."""
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=temperature,
        max_output_tokens=16384,
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )


def _extract_json_block(text: str) -> str:
    """Extract JSON from model response, stripping markdown fences and preamble."""
    text = text.strip()
    # Strip markdown code fences
    if "```" in text:
        import re
        match = re.search(r"```(?:json)?\s*\n(.*?)```", text, re.DOTALL)
        if match:
            return match.group(1).strip()
    # Try to find raw JSON object
    start = text.find("{")
    if start != -1:
        # Find matching closing brace
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return text[start:i + 1]
    return text


def _parse_json_response(text: str) -> dict:
    """Parse JSON from model response, handling markdown fences and preamble text."""
    extracted = _extract_json_block(text)
    try:
        return json.loads(extracted)
    except json.JSONDecodeError as e:
        logger.warning("Failed to parse Gemini JSON: %s (first 200 chars: %s)", e, extracted[:200])
        return {"raw_response": text, "parse_error": True}


async def _invoke_and_parse(model, messages, agent_name: str = "unknown") -> dict:
    """Invoke model, parse JSON response, retry once if JSON is malformed."""
    content = await _invoke_with_retry(model, messages, agent_name=agent_name)
    result = _parse_json_response(content)

    if result.get("parse_error") and not result.get("_retried"):
        logger.info("[%s] Retrying with JSON correction prompt", agent_name)
        await asyncio.sleep(AGENT_DELAY_SECONDS)
        correction = HumanMessage(content=(
            "Your previous response was not valid JSON. "
            "Please respond with ONLY a valid JSON object, no markdown fences, no explanation text before or after."
        ))
        content = await _invoke_with_retry(model, messages + [correction], agent_name=f"{agent_name}_retry")
        result = _parse_json_response(content)
        result["_retried"] = True
        if result.get("parse_error"):
            logger.error("[%s] JSON retry also failed", agent_name)

    return result


def _image_message_content(b64_image: str, text: str) -> list[dict]:
    """Build multimodal message content with image + text."""
    return [
        {
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{b64_image}"},
        },
        {"type": "text", "text": text},
    ]


async def _invoke_with_retry(model, messages, max_retries: int = 3, agent_name: str = "unknown") -> str:
    """Invoke model with retry + backoff for rate limits."""
    for attempt in range(max_retries):
        try:
            if attempt > 0:
                wait = AGENT_DELAY_SECONDS * (attempt + 1)
                logger.warning("[%s] Rate limited, retry %d/%d after %.1fs", agent_name, attempt + 1, max_retries, wait)
                await asyncio.sleep(wait)
            t0 = time.time()
            response = await model.ainvoke(messages)
            elapsed = time.time() - t0
            logger.info("[%s] Gemini response in %.1fs (%d chars)", agent_name, elapsed, len(response.content))
            return response.content
        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                if attempt < max_retries - 1:
                    continue
            logger.error("[%s] Gemini call failed: %s", agent_name, error_str)
            raise
    raise RuntimeError("Max retries exceeded")


# --- Graph Nodes ---


def prepare_node(state: DiagnosticState) -> dict:
    """Load audio, run signal processing pipeline, CNN classifier."""
    from audio.capture import load_wav
    from audio.dsp import process_audio
    from audio.features import extract_features
    from audio.quality import score_audio_quality
    from audio.segmentation import segment_heart_sounds
    from classifier.inference import HeartSoundClassifier

    logger.info("[prepare] Loading audio and running signal processing pipeline")
    b64 = _load_image_b64(state["spectrogram_path"])

    # Load audio for signal processing
    audio_path = state["spectrogram_path"].replace("_spec.png", ".wav")
    audio, sr = load_wav(audio_path)
    filtered = process_audio(audio, sr)

    # Step 1: Heart sound segmentation
    segmentation = {}
    try:
        segmentation = segment_heart_sounds(filtered, sr)
        logger.info(
            "[prepare] Segmentation: HR=%.1f bpm, %d cycles, confidence=%s",
            segmentation.get("heart_rate_bpm", 0),
            segmentation.get("n_cycles", 0),
            segmentation.get("segmentation_confidence", "?"),
        )
    except Exception as e:
        logger.error("[prepare] Segmentation failed: %s", e)
        segmentation = {"error": str(e), "segmentation_confidence": "low"}

    # Step 2: Feature extraction
    audio_features = {}
    try:
        audio_features = extract_features(filtered, sr, segmentation)
        logger.info(
            "[prepare] Features: sys_energy_ratio=%.3f, sys/dia=%.3f, centroid=%.1fHz",
            audio_features.get("murmur_indicators", {}).get("systolic_energy_ratio", 0),
            audio_features.get("murmur_indicators", {}).get("systolic_diastolic_duration_ratio", 0),
            audio_features.get("global", {}).get("spectral_centroid_hz", 0),
        )
    except Exception as e:
        logger.error("[prepare] Feature extraction failed: %s", e)
        audio_features = {"error": str(e)}

    # Step 3: Audio quality scoring
    quality_score = {}
    try:
        quality_score = score_audio_quality(filtered, sr, segmentation)
        logger.info(
            "[prepare] Quality: grade=%s (%d/10), SNR=%.1fdB",
            quality_score.get("quality_grade", "?"),
            quality_score.get("quality_score", 0),
            quality_score.get("snr_db", 0),
        )
    except Exception as e:
        logger.error("[prepare] Quality scoring failed: %s", e)
        quality_score = {"quality_grade": "?", "usable": True}

    # Step 4: CNN classifier
    classifier_result = {}
    try:
        classifier = HeartSoundClassifier()
        t0 = time.time()
        classifier_result = classifier.predict_segments(audio, sr)
        elapsed = time.time() - t0
        logger.info(
            "[prepare] CNN prediction: %s (confidence: %.2f) in %.2fs — %d segments",
            classifier_result.get("prediction", "?"),
            classifier_result.get("confidence", 0),
            elapsed,
            classifier_result.get("n_segments", 0),
        )
    except Exception as e:
        logger.error("[prepare] CNN classifier failed: %s", e)
        classifier_result = {"error": str(e), "prediction": "unavailable"}

    return {
        "spectrogram_b64": b64,
        "segmentation": segmentation,
        "audio_features": audio_features,
        "quality_score": quality_score,
        "classifier_result": classifier_result,
        "round_number": state.get("round_number", 0) + 1,
        "error": None,
    }


async def analyst_node(state: DiagnosticState) -> dict:
    """Auscultation Analyst — analyze spectrogram + structured acoustic data."""
    logger.info("[analyst] Starting spectrogram analysis")
    model = _create_model(temperature=0.2)

    features = state.get("audio_features", {})
    seg = state.get("segmentation", {})
    quality = state.get("quality_score", {})

    prompt_parts = [
        "Analyze this contrast-enhanced mel spectrogram of an auscultation recording.",
        "The dynamic range is compressed to 35 dB so subtle murmurs and extra sounds are visible.",
        "",
        "=== MEASURED ACOUSTIC DATA (use these as PRIMARY evidence) ===",
        "",
        f"Heart Rate: {seg.get('heart_rate_bpm', 'N/A')} bpm",
        f"Rhythm Regularity: {seg.get('rhythm_regularity', 'N/A')} (1.0 = perfectly regular)",
        f"Cardiac Cycles Detected: {seg.get('n_cycles', 'N/A')}",
        f"Segmentation Confidence: {seg.get('segmentation_confidence', 'N/A')}",
    ]

    s1_s2 = features.get("s1_s2", {})
    if s1_s2:
        prompt_parts.extend([
            "",
            f"S1 Mean Amplitude: {s1_s2.get('s1_mean_amplitude', 'N/A')}",
            f"S2 Mean Amplitude: {s1_s2.get('s2_mean_amplitude', 'N/A')}",
            f"S1/S2 Ratio: {s1_s2.get('s1_s2_ratio', 'N/A')} (normal ~1.0-1.5)",
            f"S1 Count: {s1_s2.get('s1_count', 0)}, S2 Count: {s1_s2.get('s2_count', 0)}",
        ])

    murmur = features.get("murmur_indicators", {})
    if murmur:
        prompt_parts.extend([
            "",
            "--- Murmur Indicators ---",
            f"Systolic Energy Ratio: {murmur.get('systolic_energy_ratio', 'N/A')}",
            f"Diastolic Energy Ratio: {murmur.get('diastolic_energy_ratio', 'N/A')}",
            f"Systolic HF Ratio (400Hz+ / total): {murmur.get('systolic_hf_ratio', 'N/A')} (<0.05 = noise floor, >0.15 = likely murmur)",
            f"Diastolic HF Ratio (400Hz+ / total): {murmur.get('diastolic_hf_ratio', 'N/A')} (<0.05 = noise floor, >0.15 = likely murmur)",
            f"Systolic/Diastolic Duration Ratio: {murmur.get('systolic_diastolic_duration_ratio', 'N/A')}",
        ])

    # Clinical interpretation — the most important section
    interp = features.get("clinical_interpretation", {})
    if interp:
        prompt_parts.extend([
            "",
            "=== CLINICAL INTERPRETATION (read this FIRST) ===",
            f"Overall Assessment: {interp.get('overall_assessment', 'N/A')}",
            f"Flags: {', '.join(interp.get('flags', [])) or 'NONE'}",
            "",
        ])
        for note in interp.get("detailed_notes", []):
            prompt_parts.append(f"  - {note}")

    systole = features.get("systole", {})
    diastole = features.get("diastole", {})
    if systole or diastole:
        prompt_parts.extend([
            "",
            "--- Phase Details ---",
            f"Systole: mean duration {systole.get('mean_duration_ms', 'N/A')}ms, RMS energy {systole.get('rms_energy', 'N/A')}, centroid {systole.get('spectral_centroid_hz', 'N/A')}Hz",
            f"Diastole: mean duration {diastole.get('mean_duration_ms', 'N/A')}ms, RMS energy {diastole.get('rms_energy', 'N/A')}, centroid {diastole.get('spectral_centroid_hz', 'N/A')}Hz",
        ])
        sys_bands = systole.get("energy_bands", {})
        dia_bands = diastole.get("energy_bands", {})
        if sys_bands:
            prompt_parts.append(f"Systole energy bands: {json.dumps(sys_bands)}")
        if dia_bands:
            prompt_parts.append(f"Diastole energy bands: {json.dumps(dia_bands)}")

    glob = features.get("global", {})
    if glob:
        prompt_parts.extend([
            "",
            f"Global Spectral Centroid: {glob.get('spectral_centroid_hz', 'N/A')} Hz",
            f"Global Spectral Rolloff: {glob.get('spectral_rolloff_hz', 'N/A')} Hz",
            f"Shannon Entropy: {glob.get('shannon_entropy', 'N/A')}",
            f"Zero Crossing Rate: {glob.get('zero_crossing_rate', 'N/A')}",
        ])

    if quality:
        prompt_parts.extend([
            "",
            f"Recording Quality: Grade {quality.get('quality_grade', '?')} ({quality.get('quality_score', '?')}/10)",
            f"SNR: {quality.get('snr_db', 'N/A')} dB",
            f"Issues: {', '.join(quality.get('issues', [])) or 'none'}",
        ])

    prompt_parts.append("\nAnalyze using the measured data as primary evidence, then confirm with the spectrogram image.")

    prompt = "\n".join(prompt_parts)

    messages = [
        SystemMessage(content=AUSCULTATION_ANALYST),
        HumanMessage(content=_image_message_content(state["spectrogram_b64"], prompt)),
    ]

    try:
        findings = await _invoke_and_parse(model, messages, agent_name="analyst")
        return {"analyst_findings": findings}
    except Exception as e:
        logger.error("[analyst] Failed: %s", e)
        return {"analyst_findings": {}, "error": f"Analyst failed: {e}"}


async def reasoner_node(state: DiagnosticState) -> dict:
    """Clinical Reasoner — combine findings with patient context."""
    logger.info("[reasoner] Starting clinical reasoning")
    await asyncio.sleep(AGENT_DELAY_SECONDS)
    model = _create_model(temperature=0.3)

    ctx = state["patient_context"]
    findings = state.get("analyst_findings", {})
    history = state.get("conversation_history", [])

    classifier = state.get("classifier_result", {})

    features = state.get("audio_features", {})
    quality = state.get("quality_score", {})
    seg = state.get("segmentation", {})

    prompt_parts = [
        f"Spectrogram analysis findings:\n{json.dumps(findings, indent=2)}",
        f"\nLocal classifier output (CNN trained on PhysioNet CinC 2016, {classifier.get('model_accuracy', 'N/A')} test accuracy):\n{json.dumps(classifier.get('probabilities', {}), indent=2)}\nPrediction: {classifier.get('prediction', 'N/A')} (confidence: {classifier.get('confidence', 'N/A')})",
    ]

    # Inject structured acoustic measurements
    if features:
        prompt_parts.append("\n=== MEASURED ACOUSTIC FEATURES (objective, computed values) ===")
        prompt_parts.append(f"Heart Rate: {seg.get('heart_rate_bpm', 'N/A')} bpm | Rhythm Regularity: {seg.get('rhythm_regularity', 'N/A')}")
        prompt_parts.append(f"S1/S2 Ratio: {features.get('s1_s2', {}).get('s1_s2_ratio', 'N/A')}")
        murmur = features.get("murmur_indicators", {})
        prompt_parts.append(f"Systolic Energy Ratio: {murmur.get('systolic_energy_ratio', 'N/A')} | Diastolic: {murmur.get('diastolic_energy_ratio', 'N/A')}")
        prompt_parts.append(f"Systolic HF Ratio: {murmur.get('systolic_hf_ratio', 'N/A')} | Diastolic HF Ratio: {murmur.get('diastolic_hf_ratio', 'N/A')} (<0.05 = noise, >0.15 = murmur)")
        prompt_parts.append(f"Sys/Dia Duration Ratio: {murmur.get('systolic_diastolic_duration_ratio', 'N/A')}")
        systole = features.get("systole", {})
        diastole = features.get("diastole", {})
        prompt_parts.append(f"Systole: {systole.get('mean_duration_ms', 'N/A')}ms, centroid {systole.get('spectral_centroid_hz', 'N/A')}Hz, bands {json.dumps(systole.get('energy_bands', {}))}")
        prompt_parts.append(f"Diastole: {diastole.get('mean_duration_ms', 'N/A')}ms, centroid {diastole.get('spectral_centroid_hz', 'N/A')}Hz, bands {json.dumps(diastole.get('energy_bands', {}))}")
        glob = features.get("global", {})
        prompt_parts.append(f"Global: centroid {glob.get('spectral_centroid_hz', 'N/A')}Hz, rolloff {glob.get('spectral_rolloff_hz', 'N/A')}Hz, entropy {glob.get('shannon_entropy', 'N/A')}")

    if quality:
        prompt_parts.append(f"\nRecording Quality: Grade {quality.get('quality_grade', '?')} ({quality.get('quality_score', 0)}/10), SNR {quality.get('snr_db', 'N/A')}dB")
        issues = quality.get("issues", [])
        if issues:
            prompt_parts.append(f"Quality Issues: {', '.join(issues)}")

    # Clinical interpretation — pre-computed assessment of whether values are normal
    interp = features.get("clinical_interpretation", {})
    if interp:
        prompt_parts.extend([
            f"\n=== SIGNAL PROCESSING CLINICAL INTERPRETATION ===",
            f"Overall: {interp.get('overall_assessment', 'N/A')}",
            f"Flags: {', '.join(interp.get('flags', [])) or 'NONE'}",
        ])
        for note in interp.get("detailed_notes", []):
            prompt_parts.append(f"  - {note}")

    prompt_parts.extend([
        f"\nPatient context:\n- Age: {ctx.get('age', 'unknown')}\n- Sex: {ctx.get('sex', 'unknown')}\n- Symptoms: {', '.join(ctx.get('symptoms', ['none']))}\n- Medical history: {', '.join(ctx.get('medical_history', ['none']))}\n- Auscultation location: {ctx.get('auscultation_location', 'unspecified')}",
        "\nIMPORTANT: Read the CLINICAL INTERPRETATION section first — it tells you which values are normal vs abnormal. Do NOT over-interpret noise-floor-level values as pathology. When the CNN, clinical interpretation, and spectrogram all say NORMAL, the finding is almost certainly normal.",
    ])

    if state.get("followup_answers"):
        answers_text = "\n".join(
            f"Q: {q}\nA: {a}" for q, a in state["followup_answers"].items()
        )
        prompt_parts.append(f"\nFollow-up answers from clinician:\n{answers_text}")

    if history:
        prompt_parts.append(
            f"\nPrior conversation rounds: {len(history)}"
        )

    # Inject clinical guidelines knowledge base (RAG retrieval)
    from knowledge.retriever import get_relevant_knowledge
    knowledge = get_relevant_knowledge(findings, ctx)
    prompt_parts.append(f"\n--- CLINICAL REFERENCE (cite these sources in your reasoning) ---\n{knowledge}")

    prompt = "\n".join(prompt_parts)
    prompt += "\n\nProvide your differential diagnosis. CITE the specific clinical criteria from the reference above when making claims."

    messages = [
        SystemMessage(content=CLINICAL_REASONER),
        HumanMessage(content=_image_message_content(state["spectrogram_b64"], prompt)),
    ]

    try:
        diagnosis = await _invoke_and_parse(model, messages, agent_name="reasoner")
        return {"reasoner_diagnosis": diagnosis}
    except Exception as e:
        logger.error("[reasoner] Failed: %s", e)
        return {"reasoner_diagnosis": {}, "error": f"Reasoner failed: {e}"}


async def reviewer_node(state: DiagnosticState) -> dict:
    """Differential Reviewer — adversarial check for biases and missed conditions."""
    logger.info("[reviewer] Starting differential review")
    await asyncio.sleep(AGENT_DELAY_SECONDS)
    model = _create_model(temperature=0.4)

    ctx = state["patient_context"]
    diagnosis = state.get("reasoner_diagnosis", {})

    prompt = f"""Review this differential diagnosis for biases and missed conditions.

Patient: {ctx.get('age', '?')}yo {ctx.get('sex', '?')}, symptoms: {', '.join(ctx.get('symptoms', ['none']))}

Proposed differential:
{json.dumps(diagnosis, indent=2)}

Check for anchoring bias, premature closure, missed red flags, and any conditions that should be considered."""

    messages = [
        SystemMessage(content=DIFFERENTIAL_REVIEWER),
        HumanMessage(content=_image_message_content(state["spectrogram_b64"], prompt)),
    ]

    try:
        feedback = await _invoke_and_parse(model, messages, agent_name="reviewer")
        return {"reviewer_feedback": feedback}
    except Exception as e:
        logger.error("[reviewer] Failed: %s", e)
        return {"reviewer_feedback": {}, "error": f"Reviewer failed: {e}"}


async def synthesizer_node(state: DiagnosticState) -> dict:
    """Synthesizer — merge all agent outputs into final analysis."""
    logger.info("[synthesizer] Starting synthesis")
    await asyncio.sleep(AGENT_DELAY_SECONDS)
    model = _create_model(temperature=0.3)

    features = state.get("audio_features", {})
    segmentation = state.get("segmentation", {})
    quality = state.get("quality_score", {})

    prompt = f"""Synthesize the following specialist analyses into a final diagnosis:

1. AUSCULTATION ANALYST FINDINGS:
{json.dumps(state.get('analyst_findings', {}), indent=2)}

2. CLINICAL REASONER DIAGNOSIS:
{json.dumps(state.get('reasoner_diagnosis', {}), indent=2)}

3. DIFFERENTIAL REVIEWER FEEDBACK:
{json.dumps(state.get('reviewer_feedback', {}), indent=2)}

4. KEY MEASURED VALUES:
- Heart Rate: {segmentation.get('heart_rate_bpm', features.get('heart_rate_bpm', 'N/A'))} bpm
- S1/S2 Ratio: {features.get('s1_s2', {}).get('s1_s2_ratio', 'N/A')}
- Rhythm Regularity: {segmentation.get('rhythm_regularity', 'N/A')}
- Systolic Energy Ratio: {features.get('murmur_indicators', {}).get('systolic_energy_ratio', 'N/A')}
- Diastolic Energy Ratio: {features.get('murmur_indicators', {}).get('diastolic_energy_ratio', 'N/A')}
- Recording Quality: Grade {quality.get('quality_grade', '?')} ({quality.get('quality_score', 0)}/10)
- Signal-to-Noise Ratio: {quality.get('snr_db', 'N/A')} dB

Patient context:
{json.dumps(state.get('patient_context', {}), indent=2)}

Round: {state.get('round_number', 1)}

Produce the final unified analysis. CITE measured values in the SOAP note objective section. Include differential diagnosis, educational explanation, follow-up questions, and SOAP note."""

    messages = [
        SystemMessage(content=SYNTHESIZER),
        HumanMessage(content=_image_message_content(state["spectrogram_b64"], prompt)),
    ]

    try:
        final = await _invoke_and_parse(model, messages, agent_name="synthesizer")

        confidence = final.get("confidence_level", "low").lower()
        needs_reanalysis = (
            confidence == "low" and state.get("round_number", 1) < 2
        )
        logger.info("[synthesizer] Confidence: %s, reanalyze: %s", confidence, needs_reanalysis)

        return {
            "final_analysis": final,
            "confidence": confidence,
            "needs_reanalysis": needs_reanalysis,
            "round_number": state.get("round_number", 1) + (1 if needs_reanalysis else 0),
        }
    except Exception as e:
        return {
            "final_analysis": {},
            "confidence": "low",
            "needs_reanalysis": False,
            "error": f"Synthesizer failed: {e}",
        }


async def followup_strategist_node(state: DiagnosticState) -> dict:
    """Followup Strategist — generate targeted follow-up questions that discriminate between top diagnoses."""
    logger.info("[followup_strategist] Generating discriminating follow-up questions")
    await asyncio.sleep(AGENT_DELAY_SECONDS)
    model = _create_model(temperature=0.4)

    final = state.get("final_analysis", {})
    dx = final.get("differential_diagnosis", [])

    prompt = f"""Based on the current differential diagnosis, generate the most diagnostically valuable follow-up questions.

Current differential:
{json.dumps(dx, indent=2)}

Patient context:
{json.dumps(state.get('patient_context', {}), indent=2)}

Conversation round: {state.get('round_number', 1)}

Generate 2-3 questions that will best discriminate between the top diagnoses."""

    messages = [
        SystemMessage(content=FOLLOWUP_STRATEGIST),
        HumanMessage(content=prompt),
    ]

    try:
        result = await _invoke_and_parse(model, messages, agent_name="followup_strategist")
        # Merge strategist's questions into the final analysis
        strategist_questions = result.get("follow_up_questions", [])
        if strategist_questions:
            updated = {**final, "follow_up_questions": strategist_questions}
            return {"final_analysis": updated}
        return {}
    except Exception as e:
        logger.error("[followup_strategist] Failed: %s", e)
        return {}


async def maneuver_advisor_node(state: DiagnosticState) -> dict:
    """Maneuver Advisor — decide which dynamic auscultation maneuvers would best discriminate."""
    logger.info("[maneuver_advisor] Selecting discriminating maneuvers")
    await asyncio.sleep(AGENT_DELAY_SECONDS)
    model = _create_model(temperature=0.2)

    final = state.get("final_analysis", {})
    dx = final.get("differential_diagnosis", [])
    patient = state.get("patient_context", {})
    features = state.get("audio_features", {})

    # Only suggest maneuvers if there's diagnostic ambiguity to resolve
    if not dx:
        return {"suggested_maneuvers": []}

    prompt = f"""Current differential diagnosis:
{json.dumps(dx, indent=2)}

Patient context:
{json.dumps(patient, indent=2)}

Auscultation location already used: {patient.get('auscultation_location', 'not specified')}

Measured acoustic features (summary):
- Systolic energy ratio: {features.get('murmur_indicators', {}).get('systolic_energy_ratio', 'N/A')}
- Diastolic energy ratio: {features.get('murmur_indicators', {}).get('diastolic_energy_ratio', 'N/A')}
- Spectral centroid: {features.get('spectral', {}).get('centroid_hz', 'N/A')} Hz
- S1/S2 ratio: {features.get('s1_s2', {}).get('s1_s2_ratio', 'N/A')}

Select up to TWO maneuvers that would most improve diagnostic confidence. If the current differential is already clear and no maneuver adds value, return an empty list."""

    messages = [
        SystemMessage(content=MANEUVER_ADVISOR),
        HumanMessage(content=prompt),
    ]

    try:
        result = await _invoke_and_parse(model, messages, agent_name="maneuver_advisor")
        suggestions = result.get("suggested_maneuvers", []) or []
        # Merge suggestions into final_analysis so the frontend can read them
        updated_final = {**final, "suggested_maneuvers": suggestions}
        logger.info("[maneuver_advisor] %d maneuver(s) suggested", len(suggestions))
        return {
            "suggested_maneuvers": suggestions,
            "final_analysis": updated_final,
        }
    except Exception as e:
        logger.error("[maneuver_advisor] Failed: %s", e)
        return {"suggested_maneuvers": []}


# --- Conditional Edges ---


def should_reanalyze(state: DiagnosticState) -> str:
    """Route based on confidence — low confidence triggers re-analysis."""
    if state.get("needs_reanalysis"):
        return "reanalyze"
    return "done"


# --- Build Graph ---


def build_diagnostic_graph() -> StateGraph:
    """Build and compile the multi-agent diagnostic LangGraph."""
    graph = StateGraph(DiagnosticState)

    # Add nodes
    graph.add_node("prepare", prepare_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("reasoner", reasoner_node)
    graph.add_node("reviewer", reviewer_node)
    graph.add_node("synthesizer", synthesizer_node)
    graph.add_node("followup_strategist", followup_strategist_node)
    graph.add_node("maneuver_advisor", maneuver_advisor_node)

    # Linear flow: prepare → analyst → reasoner → reviewer → synthesizer → followup_strategist
    graph.set_entry_point("prepare")
    graph.add_edge("prepare", "analyst")
    graph.add_edge("analyst", "reasoner")
    graph.add_edge("reasoner", "reviewer")
    graph.add_edge("reviewer", "synthesizer")

    # Conditional: if confidence is low, re-analyze; otherwise generate follow-up questions
    graph.add_conditional_edges(
        "synthesizer",
        should_reanalyze,
        {
            "reanalyze": "analyst",
            "done": "followup_strategist",
        },
    )
    graph.add_edge("followup_strategist", "maneuver_advisor")
    graph.add_edge("maneuver_advisor", END)

    return graph.compile()


# --- Public API ---

_compiled_graph = None


AGENT_DESCRIPTIONS = {
    "prepare": {
        "label": "Signal Processing",
        "description": "Heart sound segmentation, acoustic feature extraction, quality scoring, CNN classification",
        "icon": "activity",
    },
    "analyst": {
        "label": "Auscultation Analyst",
        "description": "Analyzing measured acoustic features + spectrogram visual confirmation",
        "icon": "stethoscope",
    },
    "reasoner": {
        "label": "Clinical Reasoner",
        "description": "Combining findings with patient context to build differential diagnosis",
        "icon": "brain",
    },
    "reviewer": {
        "label": "Differential Reviewer",
        "description": "Checking for diagnostic biases, missed conditions, and red flags",
        "icon": "shield",
    },
    "synthesizer": {
        "label": "Synthesizer",
        "description": "Merging all specialist analyses into final unified diagnosis",
        "icon": "merge",
    },
    "followup_strategist": {
        "label": "Follow-Up Strategist",
        "description": "Generating targeted questions to discriminate between top diagnoses",
        "icon": "message-circle",
    },
    "maneuver_advisor": {
        "label": "Maneuver Advisor",
        "description": "Selecting dynamic auscultation maneuvers to discriminate between top diagnoses",
        "icon": "zap",
    },
}


def get_graph():
    """Get or create the compiled diagnostic graph (singleton)."""
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_diagnostic_graph()
    return _compiled_graph


def _build_initial_state(
    spectrogram_path: str,
    patient_context: dict,
    conversation_history: list[dict] | None = None,
    followup_answers: dict[str, str] | None = None,
) -> DiagnosticState:
    return {
        "spectrogram_path": spectrogram_path,
        "spectrogram_b64": "",
        "patient_context": patient_context,
        "conversation_history": conversation_history or [],
        "followup_answers": followup_answers or {},
        "audio_features": {},
        "segmentation": {},
        "quality_score": {},
        "classifier_result": {},
        "analyst_findings": {},
        "reasoner_diagnosis": {},
        "reviewer_feedback": {},
        "final_analysis": {},
        "suggested_maneuvers": [],
        "round_number": 0,
        "confidence": "low",
        "needs_reanalysis": False,
        "error": None,
    }


def _extract_result(result: dict) -> dict:
    return {
        "analysis": result.get("final_analysis", {}),
        "confidence": result.get("confidence", "low"),
        "round_number": result.get("round_number", 1),
        "classifier_result": result.get("classifier_result", {}),
        "analyst_findings": result.get("analyst_findings", {}),
        "reviewer_feedback": result.get("reviewer_feedback", {}),
        "audio_features": result.get("audio_features", {}),
        "segmentation": result.get("segmentation", {}),
        "quality_score": result.get("quality_score", {}),
        "error": result.get("error"),
    }


async def run_diagnosis(
    spectrogram_path: str,
    patient_context: dict,
    conversation_history: list[dict] | None = None,
    followup_answers: dict[str, str] | None = None,
) -> dict:
    """Run the full multi-agent diagnostic pipeline (non-streaming)."""
    graph = get_graph()
    initial_state = _build_initial_state(
        spectrogram_path, patient_context, conversation_history, followup_answers
    )
    result = await graph.ainvoke(initial_state)
    return _extract_result(result)


async def run_diagnosis_streaming(
    event_bus,
    spectrogram_path: str,
    patient_context: dict,
    conversation_history: list[dict] | None = None,
    followup_answers: dict[str, str] | None = None,
) -> None:
    """Run the pipeline with real-time event streaming via EventBus."""
    from gemini.events import EventBus

    graph = get_graph()
    initial_state = _build_initial_state(
        spectrogram_path, patient_context, conversation_history, followup_answers
    )

    try:
        accumulated_state = dict(initial_state)
        node_order = ["prepare", "analyst", "reasoner", "reviewer", "synthesizer", "followup_strategist", "maneuver_advisor"]
        started_nodes = set()

        # Emit first node as started immediately
        first_info = AGENT_DESCRIPTIONS.get(node_order[0], {})
        await event_bus.emit(
            agent=node_order[0],
            status="started",
            message=first_info.get("description", f"Running {node_order[0]}"),
            data=first_info,
        )
        started_nodes.add(node_order[0])

        async for event in graph.astream(initial_state, stream_mode="updates"):
            for node_name, node_output in event.items():
                info = AGENT_DESCRIPTIONS.get(node_name, {})

                # Merge output into accumulated state
                accumulated_state.update(node_output)

                # Emit completed for this node
                await event_bus.emit(
                    agent=node_name,
                    status="completed",
                    message=f"{info.get('label', node_name)} finished",
                    data={
                        **info,
                        "preview": _get_preview(node_name, node_output),
                    },
                )

                # Emit started for the NEXT node in sequence
                try:
                    idx = node_order.index(node_name)
                    if idx + 1 < len(node_order):
                        next_node = node_order[idx + 1]
                        if next_node not in started_nodes:
                            next_info = AGENT_DESCRIPTIONS.get(next_node, {})
                            await event_bus.emit(
                                agent=next_node,
                                status="started",
                                message=next_info.get("description", f"Running {next_node}"),
                                data=next_info,
                            )
                            started_nodes.add(next_node)
                except ValueError:
                    pass

        await event_bus.finish(_extract_result(accumulated_state))

    except Exception as e:
        await event_bus.error(str(e))


def _get_preview(node_name: str, output: dict) -> dict | None:
    """Extract a small preview from node output for the frontend."""
    if node_name == "prepare":
        cr = output.get("classifier_result", {})
        seg = output.get("segmentation", {})
        quality = output.get("quality_score", {})
        return {
            "prediction": cr.get("prediction", "unknown"),
            "confidence": f"{cr.get('confidence', 0):.0%}",
            "segments": cr.get("n_segments", 0),
            "heart_rate_bpm": seg.get("heart_rate_bpm", 0),
            "n_cycles": seg.get("n_cycles", 0),
            "rhythm_regularity": seg.get("rhythm_regularity", 0),
            "segmentation_confidence": seg.get("segmentation_confidence", "N/A"),
            "quality_grade": quality.get("quality_grade", "?"),
            "snr_db": quality.get("snr_db", 0),
        }
    if node_name == "analyst":
        findings = output.get("analyst_findings", {})
        return {
            "sound_quality": findings.get("sound_quality"),
            "heart_rhythm": findings.get("heart_rhythm"),
            "finding_count": len(findings.get("spectrogram_findings", [])),
        }
    if node_name == "reasoner":
        dx = output.get("reasoner_diagnosis", {})
        conditions = dx.get("differential_diagnosis", [])
        return {
            "condition_count": len(conditions),
            "top_condition": conditions[0].get("condition") if conditions else None,
        }
    if node_name == "reviewer":
        fb = output.get("reviewer_feedback", {})
        return {
            "biases_found": len(fb.get("biases_detected", [])),
            "missed_conditions": len(fb.get("missed_conditions", [])),
            "quality": fb.get("overall_quality"),
        }
    if node_name == "maneuver_advisor":
        maneuvers = output.get("suggested_maneuvers", [])
        return {
            "maneuver_count": len(maneuvers),
            "top_maneuver": maneuvers[0].get("label") if maneuvers else None,
        }
    return None


async def run_maneuver_comparison(
    baseline_spectrogram_path: str,
    post_spectrogram_path: str,
    maneuver: dict,
    baseline_features: dict,
    post_features: dict,
    current_differential: list[dict],
) -> dict:
    """Compare baseline and post-maneuver recordings to update differential."""
    logger.info("[maneuver_comparator] Comparing baseline vs post-%s", maneuver.get("id", "?"))
    model = _create_model(temperature=0.3)

    baseline_b64 = _load_image_b64(baseline_spectrogram_path)
    post_b64 = _load_image_b64(post_spectrogram_path)

    prompt = f"""Two recordings from the same patient:

MANEUVER PERFORMED: {maneuver.get('label', maneuver.get('id', 'unknown'))}
Expected effects by condition: {json.dumps(maneuver.get('expected_effect', {}), indent=2)}
What to listen for: {maneuver.get('listen_for', 'N/A')}

BASELINE measured features:
{json.dumps(baseline_features, indent=2)[:2000]}

POST-MANEUVER measured features:
{json.dumps(post_features, indent=2)[:2000]}

CURRENT DIFFERENTIAL (before maneuver):
{json.dumps(current_differential, indent=2)}

Two spectrogram images are attached in order: [0] = BASELINE, [1] = POST-MANEUVER.
Compare them and update the differential based on the observed response."""

    content = [
        {"type": "text", "text": prompt},
        {"type": "image_url", "image_url": f"data:image/png;base64,{baseline_b64}"},
        {"type": "image_url", "image_url": f"data:image/png;base64,{post_b64}"},
    ]

    messages = [
        SystemMessage(content=MANEUVER_COMPARATOR),
        HumanMessage(content=content),
    ]

    try:
        result = await _invoke_and_parse(model, messages, agent_name="maneuver_comparator")
        return result
    except Exception as e:
        logger.error("[maneuver_comparator] Failed: %s", e)
        return {"error": str(e), "changes_observed": {}, "updated_differential": []}
