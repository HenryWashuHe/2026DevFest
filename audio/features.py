"""Acoustic feature extraction for heart/lung sound analysis.

Extracts quantitative features from filtered audio using segmentation
data. Outputs structured JSON for Gemini to reason over instead of
asking it to visually interpret a spectrogram image.
"""

import numpy as np
from scipy.signal import butter, sosfilt


def _bandpass_energy(
    audio: np.ndarray,
    sample_rate: int,
    low: float,
    high: float,
) -> float:
    """Compute RMS energy in a specific frequency band."""
    nyquist = sample_rate / 2.0
    low_norm = max(low / nyquist, 0.001)
    high_norm = min(high / nyquist, 0.999)

    if low_norm >= high_norm:
        return 0.0

    sos = butter(3, [low_norm, high_norm], btype="band", output="sos")
    filtered = sosfilt(sos, audio)
    return float(np.sqrt(np.mean(filtered ** 2)))


def _spectral_centroid(audio: np.ndarray, sample_rate: int) -> float:
    """Compute spectral centroid (center of mass of spectrum) in Hz."""
    spectrum = np.abs(np.fft.rfft(audio))
    freqs = np.fft.rfftfreq(len(audio), 1.0 / sample_rate)

    total = np.sum(spectrum)
    if total < 1e-10:
        return 0.0
    return float(np.sum(freqs * spectrum) / total)


def _spectral_rolloff(audio: np.ndarray, sample_rate: int, percentile: float = 0.85) -> float:
    """Frequency below which `percentile` of spectral energy is contained."""
    spectrum = np.abs(np.fft.rfft(audio)) ** 2
    freqs = np.fft.rfftfreq(len(audio), 1.0 / sample_rate)

    cumulative = np.cumsum(spectrum)
    total = cumulative[-1]
    if total < 1e-10:
        return 0.0

    idx = np.searchsorted(cumulative, percentile * total)
    return float(freqs[min(idx, len(freqs) - 1)])


def _shannon_entropy(audio: np.ndarray) -> float:
    """Compute Shannon entropy of the signal amplitude distribution."""
    hist, _ = np.histogram(audio, bins=64, density=True)
    hist = hist[hist > 0]
    bin_width = (audio.max() - audio.min()) / 64
    if bin_width < 1e-10:
        return 0.0
    probs = hist * bin_width
    return float(-np.sum(probs * np.log2(probs + 1e-12)))


def _extract_phase_features(
    audio: np.ndarray,
    sample_rate: int,
    phases: list[dict],
    phase_label: str,
) -> dict:
    """Extract features for all segments of a given phase (systole or diastole)."""
    segments = [p for p in phases if p["label"] == phase_label]

    if not segments:
        return {
            "count": 0,
            "mean_duration_ms": 0.0,
            "rms_energy": 0.0,
            "energy_bands": {"0-200hz": 0.0, "200-400hz": 0.0, "400-800hz": 0.0, "800+hz": 0.0},
            "spectral_centroid_hz": 0.0,
            "spectral_rolloff_hz": 0.0,
        }

    durations = [s["duration_ms"] for s in segments]
    rms_values = []
    band_energies = {"0-200hz": [], "200-400hz": [], "400-800hz": [], "800+hz": []}
    centroids = []
    rolloffs = []

    for seg in segments:
        start = int(seg["start_s"] * sample_rate)
        end = int(seg["end_s"] * sample_rate)
        segment_audio = audio[start:end]

        if len(segment_audio) < 64:
            continue

        rms_values.append(float(np.sqrt(np.mean(segment_audio ** 2))))

        band_energies["0-200hz"].append(_bandpass_energy(segment_audio, sample_rate, 20, 200))
        band_energies["200-400hz"].append(_bandpass_energy(segment_audio, sample_rate, 200, 400))
        band_energies["400-800hz"].append(_bandpass_energy(segment_audio, sample_rate, 400, 800))

        max_freq = min(sample_rate / 2 * 0.95, 2000)
        if max_freq > 800:
            band_energies["800+hz"].append(_bandpass_energy(segment_audio, sample_rate, 800, max_freq))

        centroids.append(_spectral_centroid(segment_audio, sample_rate))
        rolloffs.append(_spectral_rolloff(segment_audio, sample_rate))

    return {
        "count": len(segments),
        "mean_duration_ms": round(float(np.mean(durations)), 1),
        "rms_energy": round(float(np.mean(rms_values)) if rms_values else 0.0, 6),
        "energy_bands": {
            k: round(float(np.mean(v)) if v else 0.0, 6) for k, v in band_energies.items()
        },
        "spectral_centroid_hz": round(float(np.mean(centroids)) if centroids else 0.0, 1),
        "spectral_rolloff_hz": round(float(np.mean(rolloffs)) if rolloffs else 0.0, 1),
    }


def _interpret_features(
    s1_s2_ratio: float,
    sys_hf_ratio: float,
    dia_hf_ratio: float,
    sd_ratio: float,
    heart_rate: float,
    rhythm_regularity: float,
    total_rms: float,
) -> dict:
    """Add clinical interpretation with normative ranges.

    This tells Gemini WHETHER a value is abnormal, not just what
    the value is. Prevents over-interpretation of noise-level signals.
    """
    notes = []
    flags = []

    # S1/S2 ratio: normal envelope amplitude ratio varies widely (1.0-3.0)
    # because envelope amplitude depends on placement, not just loudness.
    # Ratios > 4.0 or < 0.3 are noteworthy but NOT diagnostic alone.
    if s1_s2_ratio > 4.0:
        notes.append(
            f"S1/S2 amplitude ratio ({s1_s2_ratio}) is high. "
            "NOTE: This measures envelope amplitude, which varies with "
            "stethoscope placement and chest wall thickness. A high ratio "
            "does NOT necessarily mean S1 is pathologically loud. "
            "Confirm with spectrogram visual."
        )
    elif s1_s2_ratio < 0.3 and s1_s2_ratio > 0:
        notes.append(f"S1/S2 ratio ({s1_s2_ratio}) is low — S2 dominates. Check for S2 splitting or loud P2.")
    else:
        notes.append(f"S1/S2 ratio ({s1_s2_ratio}) is within normal range.")

    # HF energy ratios: the KEY murmur indicator.
    # < 0.05 (5%) = noise floor, no murmur
    # 0.05-0.15 = possible faint murmur, needs visual confirmation
    # > 0.15 = likely murmur
    if sys_hf_ratio < 0.05:
        notes.append(
            f"Systolic HF ratio ({sys_hf_ratio}) is at noise floor level — "
            "NO significant high-frequency energy during systole. "
            "This is NORMAL and argues AGAINST a systolic murmur."
        )
    elif sys_hf_ratio < 0.15:
        notes.append(
            f"Systolic HF ratio ({sys_hf_ratio}) shows mild high-frequency content. "
            "Could be a faint murmur OR noise. Confirm with spectrogram visual."
        )
    else:
        notes.append(
            f"Systolic HF ratio ({sys_hf_ratio}) shows significant high-frequency energy — "
            "consistent with turbulent flow / systolic murmur."
        )
        flags.append("Elevated systolic HF energy")

    if dia_hf_ratio < 0.05:
        notes.append(
            f"Diastolic HF ratio ({dia_hf_ratio}) is at noise floor — "
            "NO significant diastolic high-frequency energy. NORMAL."
        )
    elif dia_hf_ratio < 0.15:
        notes.append(
            f"Diastolic HF ratio ({dia_hf_ratio}) shows mild diastolic HF content. "
            "Needs spectrogram visual confirmation."
        )
    else:
        notes.append(
            f"Diastolic HF ratio ({dia_hf_ratio}) shows significant diastolic HF energy — "
            "concerning for diastolic murmur (e.g., AR, MS)."
        )
        flags.append("Elevated diastolic HF energy")

    # Systolic/diastolic duration ratio
    # Normal at 60 bpm: ~0.5-0.7. At 100 bpm: ~0.7-0.9
    # Prolonged systole (>0.9) may suggest outflow obstruction
    if heart_rate > 0:
        # NOTE: Our "systole" is S1-peak to S2-peak, not clinical systole.
        # At 60 bpm (1000ms cycle): S1→S2 ~400-500ms, S2→S1 ~500-600ms → ratio ~0.7-0.9
        # At 80 bpm (750ms cycle): S1→S2 ~350ms, S2→S1 ~400ms → ratio ~0.85-0.95
        # Ratios > 1.0 are always abnormal (systole longer than diastole at that HR)
        if sd_ratio > 1.0:
            notes.append(
                f"Sys/dia duration ratio ({sd_ratio}) exceeds 1.0 — systole is longer "
                f"than diastole at HR {heart_rate:.0f}bpm. Abnormal unless tachycardic (>100bpm)."
            )
            if heart_rate < 100:
                flags.append("Prolonged systole")
        elif sd_ratio > 0.95 and heart_rate < 80:
            notes.append(
                f"Sys/dia duration ratio ({sd_ratio}) is high for HR {heart_rate:.0f}bpm. "
                "May suggest outflow obstruction."
            )
        else:
            notes.append(
                f"Sys/dia duration ratio ({sd_ratio}) is within expected range for HR {heart_rate:.0f}bpm."
            )

    # Heart rate
    if 50 <= heart_rate <= 100:
        notes.append(f"Heart rate ({heart_rate:.0f} bpm) is normal.")
    elif 40 <= heart_rate < 50:
        notes.append(f"Heart rate ({heart_rate:.0f} bpm) — mild bradycardia.")
    elif 100 < heart_rate <= 120:
        notes.append(f"Heart rate ({heart_rate:.0f} bpm) — mild tachycardia.")
    elif heart_rate > 120:
        notes.append(f"Heart rate ({heart_rate:.0f} bpm) — tachycardia.")
        flags.append("Tachycardia")

    # Rhythm
    if rhythm_regularity >= 0.85:
        notes.append("Rhythm is regular.")
    elif rhythm_regularity >= 0.7:
        notes.append(f"Rhythm regularity ({rhythm_regularity:.2f}) — mildly irregular.")
    else:
        notes.append(f"Rhythm regularity ({rhythm_regularity:.2f}) — irregular, consider arrhythmia.")
        flags.append("Irregular rhythm")

    overall = "NORMAL" if not flags else "ABNORMAL FINDINGS"

    return {
        "overall_assessment": overall,
        "flags": flags,
        "detailed_notes": notes,
    }


def extract_features(
    audio: np.ndarray,
    sample_rate: int,
    segmentation: dict,
) -> dict:
    """Extract comprehensive acoustic features from audio + segmentation.

    Args:
        audio: filtered audio signal
        sample_rate: sample rate in Hz
        segmentation: output from segment_heart_sounds()

    Returns:
        structured feature dictionary for Gemini reasoning
    """
    peaks = segmentation.get("peaks", [])
    phases = segmentation.get("phases", [])

    # --- Global features ---
    total_rms = float(np.sqrt(np.mean(audio ** 2)))
    total_entropy = _shannon_entropy(audio)
    zcr = float(np.mean(np.abs(np.diff(np.sign(audio))) > 0))

    global_centroid = _spectral_centroid(audio, sample_rate)
    global_rolloff = _spectral_rolloff(audio, sample_rate)

    # --- S1/S2 features ---
    s1_amps = [p["amplitude"] for p in peaks if p["label"] == "S1"]
    s2_amps = [p["amplitude"] for p in peaks if p["label"] == "S2"]

    s1_mean = float(np.mean(s1_amps)) if s1_amps else 0.0
    s2_mean = float(np.mean(s2_amps)) if s2_amps else 0.0
    s1_s2_ratio = round(s1_mean / (s2_mean + 1e-10), 3) if s2_mean > 0 else 0.0

    # --- Per-phase features ---
    systolic = _extract_phase_features(audio, sample_rate, phases, "systole")
    diastolic = _extract_phase_features(audio, sample_rate, phases, "diastole")

    # --- Murmur indicators ---
    sys_energy = systolic["rms_energy"]
    dia_energy = diastolic["rms_energy"]
    total_phase_energy = sys_energy + dia_energy + 1e-10

    systolic_energy_ratio = round(sys_energy / total_phase_energy, 3)
    diastolic_energy_ratio = round(dia_energy / total_phase_energy, 3)

    # High-frequency energy during systole suggests turbulent flow
    sys_hf = systolic["energy_bands"].get("400-800hz", 0) + systolic["energy_bands"].get("800+hz", 0)
    dia_hf = diastolic["energy_bands"].get("400-800hz", 0) + diastolic["energy_bands"].get("800+hz", 0)

    # Compute HF energy as ratio of total phase energy (not absolute)
    sys_lf = systolic["energy_bands"].get("0-200hz", 0) + systolic["energy_bands"].get("200-400hz", 0)
    dia_lf = diastolic["energy_bands"].get("0-200hz", 0) + diastolic["energy_bands"].get("200-400hz", 0)
    sys_hf_ratio = round(sys_hf / (sys_lf + sys_hf + 1e-10), 3)
    dia_hf_ratio = round(dia_hf / (dia_lf + dia_hf + 1e-10), 3)

    # Systolic/diastolic ratio (normal ~0.5-0.6 at 72 bpm)
    sys_dur = systolic["mean_duration_ms"]
    dia_dur = diastolic["mean_duration_ms"]
    sd_ratio = round(sys_dur / (dia_dur + 1e-6), 3) if dia_dur > 0 else 0.0

    # --- MFCC summary ---
    try:
        import librosa
        mfccs = librosa.feature.mfcc(y=audio, sr=sample_rate, n_mfcc=13, n_fft=512, hop_length=256)
        mfcc_summary = {
            f"mfcc_{i}": {"mean": round(float(np.mean(mfccs[i])), 2), "std": round(float(np.std(mfccs[i])), 2)}
            for i in range(min(13, mfccs.shape[0]))
        }
    except Exception:
        mfcc_summary = {}

    return {
        "heart_rate_bpm": segmentation.get("heart_rate_bpm", 0),
        "rhythm_regularity": segmentation.get("rhythm_regularity", 0),
        "n_cycles": segmentation.get("n_cycles", 0),
        "segmentation_confidence": segmentation.get("segmentation_confidence", "low"),
        "global": {
            "rms_energy": round(total_rms, 6),
            "shannon_entropy": round(total_entropy, 3),
            "zero_crossing_rate": round(zcr, 4),
            "spectral_centroid_hz": round(global_centroid, 1),
            "spectral_rolloff_hz": round(global_rolloff, 1),
        },
        "s1_s2": {
            "s1_mean_amplitude": round(s1_mean, 4),
            "s2_mean_amplitude": round(s2_mean, 4),
            "s1_s2_ratio": s1_s2_ratio,
            "s1_count": len(s1_amps),
            "s2_count": len(s2_amps),
        },
        "systole": systolic,
        "diastole": diastolic,
        "murmur_indicators": {
            "systolic_energy_ratio": systolic_energy_ratio,
            "diastolic_energy_ratio": diastolic_energy_ratio,
            "systolic_hf_ratio": sys_hf_ratio,
            "diastolic_hf_ratio": dia_hf_ratio,
            "systolic_hf_energy_abs": round(sys_hf, 6),
            "diastolic_hf_energy_abs": round(dia_hf, 6),
            "systolic_diastolic_duration_ratio": sd_ratio,
        },
        "clinical_interpretation": _interpret_features(
            s1_s2_ratio, sys_hf_ratio, dia_hf_ratio, sd_ratio,
            segmentation.get("heart_rate_bpm", 0),
            segmentation.get("rhythm_regularity", 0),
            total_rms,
        ),
        "mfcc_summary": mfcc_summary,
    }
