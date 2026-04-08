"""Clinical auscultation knowledge base.

Sourced from:
- AHA/ACC Guidelines for Valvular Heart Disease (2020/2021)
- Bates' Guide to Physical Examination (13th ed)
- Braunwald's Heart Disease (12th ed)
- Levine Murmur Grading Scale
- ICBHI 2017 respiratory sound guidelines

This is NOT a replacement for medical training. It provides verifiable
diagnostic criteria that Gemini can cite instead of hallucinating.
"""

MURMUR_GRADING = {
    "source": "Levine Scale (Samuel Levine, 1933)",
    "grades": [
        {"grade": "I/VI", "description": "Barely audible, heard only in quiet room with concentration"},
        {"grade": "II/VI", "description": "Soft but readily audible"},
        {"grade": "III/VI", "description": "Moderately loud, no thrill"},
        {"grade": "IV/VI", "description": "Loud with palpable thrill"},
        {"grade": "V/VI", "description": "Very loud, thrill, audible with stethoscope partly off chest"},
        {"grade": "VI/VI", "description": "Audible without stethoscope on chest"},
    ],
    "clinical_note": "Grade III+ systolic murmurs are usually pathological. Grade I-II may be innocent, especially in young patients.",
}

CONDITIONS = [
    {
        "condition": "Aortic Stenosis (AS)",
        "source": "AHA/ACC 2020 Guideline for Management of Valvular Heart Disease",
        "auscultation_findings": {
            "murmur_type": "Systolic ejection murmur (crescendo-decrescendo)",
            "best_heard": "Right upper sternal border (aortic area)",
            "radiation": "Carotid arteries, sometimes apex",
            "timing": "Mid-systolic, peaks later in severe AS",
            "pitch": "Harsh, medium-to-high frequency",
            "maneuvers": {
                "squat_to_stand": "Decreases murmur intensity",
                "valsalva": "Decreases murmur (decreased preload)",
                "post_PVC": "Increases murmur intensity",
            },
        },
        "spectrogram_pattern": {
            "expected_shape": "Diamond-shaped (crescendo-decrescendo) envelope in systole",
            "frequency_range": "200-600 Hz typically, can extend higher in severe cases",
            "duration": "Occupies most of systole; peaks later = more severe",
        },
        "severity_criteria": {
            "mild": "Peak velocity < 3.0 m/s, mean gradient < 20 mmHg",
            "moderate": "Peak velocity 3.0-4.0 m/s, mean gradient 20-40 mmHg",
            "severe": "Peak velocity > 4.0 m/s, mean gradient > 40 mmHg, AVA < 1.0 cm²",
        },
        "red_flags": [
            "Syncope with exertion",
            "Angina",
            "Heart failure symptoms",
            "Late-peaking murmur (suggests severe)",
        ],
        "prevalence": "2-3% of adults >65, most common valvular disease in developed countries",
    },
    {
        "condition": "Mitral Regurgitation (MR)",
        "source": "AHA/ACC 2020, Braunwald's Heart Disease Ch. 76",
        "auscultation_findings": {
            "murmur_type": "Holosystolic (pansystolic) blowing murmur",
            "best_heard": "Apex (mitral area)",
            "radiation": "Left axilla",
            "timing": "Throughout systole, S1 to S2",
            "pitch": "High-frequency, blowing",
            "maneuvers": {
                "squat": "Increases murmur (increased afterload)",
                "valsalva": "Decreases murmur",
                "handgrip": "Increases murmur (increased afterload)",
            },
        },
        "spectrogram_pattern": {
            "expected_shape": "Band-like (plateau) throughout systole",
            "frequency_range": "High frequency, 400-800 Hz",
            "duration": "Occupies full systole from S1 to S2",
        },
        "severity_criteria": {
            "mild": "Jet area < 20% of LA area",
            "moderate": "Jet area 20-40% of LA area",
            "severe": "Jet area > 40%, vena contracta > 7mm, regurgitant volume > 60 mL",
        },
        "red_flags": [
            "New MR with chest pain (papillary muscle rupture post-MI)",
            "Acute onset with pulmonary edema",
            "Flail leaflet",
        ],
    },
    {
        "condition": "Mitral Valve Prolapse (MVP)",
        "source": "AHA/ACC 2020, Bates' Guide Ch. 9",
        "auscultation_findings": {
            "murmur_type": "Mid-systolic click followed by late systolic murmur",
            "best_heard": "Apex",
            "radiation": "Variable",
            "timing": "Click occurs mid-systole, murmur follows",
            "pitch": "Click is high-pitched; murmur is medium-high",
            "maneuvers": {
                "standing": "Click moves earlier, murmur lengthens",
                "squatting": "Click moves later, murmur shortens",
                "valsalva": "Click moves earlier",
            },
        },
        "spectrogram_pattern": {
            "expected_shape": "Brief high-intensity spike (click) followed by crescendo murmur",
            "frequency_range": "Click: broadband; Murmur: 300-600 Hz",
            "duration": "Murmur occupies late systole only",
        },
        "prevalence": "2-3% of general population, more common in young women",
    },
    {
        "condition": "Hypertrophic Cardiomyopathy (HCM)",
        "source": "AHA/ACC 2024 HCM Guideline",
        "auscultation_findings": {
            "murmur_type": "Systolic crescendo-decrescendo murmur (LVOT obstruction)",
            "best_heard": "Left lower sternal border",
            "radiation": "Does NOT radiate to carotids (unlike AS)",
            "timing": "Mid-systolic",
            "pitch": "Harsh, medium frequency",
            "maneuvers": {
                "valsalva": "INCREASES murmur (key distinguishing feature from AS)",
                "standing": "Increases murmur",
                "squatting": "Decreases murmur",
            },
        },
        "spectrogram_pattern": {
            "expected_shape": "Crescendo-decrescendo, similar to AS but response to maneuvers differs",
            "frequency_range": "200-500 Hz",
        },
        "red_flags": [
            "Family history of sudden cardiac death",
            "Syncope with exertion in young athlete",
            "Murmur increases with Valsalva (opposite of AS)",
        ],
        "prevalence": "1 in 500, leading cause of sudden cardiac death in young athletes",
    },
    {
        "condition": "Aortic Regurgitation (AR)",
        "source": "AHA/ACC 2020, Braunwald's Ch. 76",
        "auscultation_findings": {
            "murmur_type": "Early diastolic decrescendo blowing murmur",
            "best_heard": "Left sternal border (3rd intercostal space), sitting up and leaning forward",
            "timing": "Early diastole, immediately after S2",
            "pitch": "High-frequency, blowing, often subtle",
            "maneuvers": {
                "sitting_forward": "Enhances murmur",
                "expiration": "Enhances murmur",
            },
        },
        "spectrogram_pattern": {
            "expected_shape": "Decrescendo pattern starting at S2, fading through diastole",
            "frequency_range": "High frequency, 400-800 Hz",
        },
        "red_flags": [
            "Wide pulse pressure (systolic - diastolic > 60)",
            "Austin Flint murmur (rumbling diastolic at apex)",
            "Acute AR with pulmonary edema (emergency)",
        ],
    },
    {
        "condition": "Innocent Flow Murmur",
        "source": "Bates' Guide to Physical Examination, Ch. 9",
        "auscultation_findings": {
            "murmur_type": "Soft systolic ejection murmur, grade I-II/VI",
            "best_heard": "Left sternal border or pulmonic area",
            "timing": "Early-to-mid systole, short duration",
            "pitch": "Low-to-medium, musical or vibratory (Still's murmur in children)",
            "maneuvers": {
                "supine_to_sitting": "Decreases or disappears",
                "fever_exercise": "May increase temporarily",
            },
        },
        "diagnostic_criteria": [
            "Grade I-II/VI systolic murmur",
            "No diastolic component",
            "No thrill",
            "Normal S1, S2, no extra heart sounds",
            "Asymptomatic patient",
            "Changes with position",
        ],
        "prevalence": "Up to 50% of children, common in young adults, pregnancy, anemia",
    },
]

LUNG_SOUNDS = [
    {
        "sound": "Crackles (Rales)",
        "source": "ICBHI 2017 Scientific Challenge, Bates' Guide Ch. 8",
        "description": "Discontinuous, brief, nonmusical sounds",
        "types": {
            "fine_crackles": {
                "timing": "Late inspiratory",
                "pitch": "High",
                "conditions": ["Pulmonary fibrosis", "Early CHF", "Pneumonia"],
                "spectrogram": "Brief high-frequency bursts in late inspiration",
            },
            "coarse_crackles": {
                "timing": "Early inspiratory or throughout",
                "pitch": "Low",
                "conditions": ["Bronchiectasis", "Severe pneumonia", "Pulmonary edema"],
                "spectrogram": "Longer, lower-frequency discontinuous sounds",
            },
        },
    },
    {
        "sound": "Wheezes",
        "source": "ICBHI 2017, Bates' Guide Ch. 8",
        "description": "Continuous, musical, high-pitched sounds",
        "timing": "Usually expiratory, can be inspiratory in severe obstruction",
        "conditions": ["Asthma", "COPD", "Bronchospasm"],
        "spectrogram": "Narrow-band continuous tone, typically 400-1000 Hz, during expiration",
    },
    {
        "sound": "Stridor",
        "source": "Bates' Guide Ch. 8",
        "description": "High-pitched, monophonic, inspiratory wheeze",
        "significance": "EMERGENCY — suggests upper airway obstruction",
        "conditions": ["Croup", "Epiglottitis", "Foreign body", "Anaphylaxis"],
    },
]


def get_relevant_knowledge(findings: dict, patient_context: dict) -> str:
    """Retrieve relevant clinical knowledge based on findings.

    Returns formatted text that can be injected into agent prompts.
    """
    sections = []

    # Always include murmur grading
    sections.append("## Murmur Grading Scale")
    sections.append(f"Source: {MURMUR_GRADING['source']}")
    for g in MURMUR_GRADING["grades"]:
        sections.append(f"- {g['grade']}: {g['description']}")
    sections.append(MURMUR_GRADING["clinical_note"])

    # Include all cardiac conditions (they're concise enough)
    sections.append("\n## Cardiac Conditions Reference")
    for cond in CONDITIONS:
        sections.append(f"\n### {cond['condition']}")
        sections.append(f"Source: {cond['source']}")
        aus = cond["auscultation_findings"]
        sections.append(f"- Type: {aus['murmur_type']}")
        sections.append(f"- Best heard: {aus['best_heard']}")
        sections.append(f"- Timing: {aus['timing']}")
        sections.append(f"- Pitch: {aus['pitch']}")

        spec = cond.get("spectrogram_pattern", {})
        if spec:
            sections.append(f"- Spectrogram: {spec.get('expected_shape', 'N/A')}")
            sections.append(f"- Frequency range: {spec.get('frequency_range', 'N/A')}")

        if "maneuvers" in aus:
            sections.append("- Key maneuvers:")
            for maneuver, effect in aus["maneuvers"].items():
                sections.append(f"  - {maneuver}: {effect}")

        red_flags = cond.get("red_flags", [])
        if red_flags:
            sections.append(f"- Red flags: {', '.join(red_flags)}")

    # Include lung sounds if relevant
    auscultation_loc = patient_context.get("auscultation_location", "").lower()
    if "lung" in auscultation_loc:
        sections.append("\n## Lung Sound Reference")
        for sound in LUNG_SOUNDS:
            sections.append(f"\n### {sound['sound']}")
            sections.append(f"Source: {sound['source']}")
            sections.append(f"Description: {sound['description']}")

    return "\n".join(sections)
