"""Pulmonary clinical knowledge documents for RAG embedding.

Sources:
- ICBHI 2017 Scientific Challenge Guidelines
- Bates' Guide to Physical Examination, 13th ed
- Murray & Nadel's Textbook of Respiratory Medicine, 7th ed
"""

PULMONARY_CONDITIONS = [
    {
        "id": "fine_crackles",
        "type": "condition",
        "title": "Fine Crackles (Fine Rales)",
        "category": "pulmonary",
        "source": "ICBHI 2017; Bates' Guide Ch. 8",
        "content": (
            "Fine crackles are discontinuous, brief, high-pitched popping sounds heard "
            "predominantly in late inspiration. They are caused by sudden opening of small "
            "airways that collapsed during expiration. Not cleared by coughing. Best heard "
            "at the lung bases. Bilateral basilar fine crackles suggest: pulmonary fibrosis "
            "(Velcro-like quality), early congestive heart failure, or pneumonia. Unilateral "
            "crackles suggest focal process (pneumonia, atelectasis). Fine crackles in "
            "pulmonary fibrosis have a distinctive Velcro-like quality and are persistent."
        ),
    },
    {
        "id": "fine_crackles_spectrogram",
        "type": "spectrogram_pattern",
        "title": "Fine Crackles Spectrogram Pattern",
        "category": "pulmonary",
        "source": "ICBHI 2017 Scientific Challenge",
        "content": (
            "On mel spectrogram, fine crackles appear as brief high-frequency bursts "
            "(broadband spikes) occurring in late inspiration. Each crackle is a very short "
            "duration event (<20 ms) appearing as a thin vertical line spanning a wide "
            "frequency range. Multiple crackles cluster in the inspiratory phase. The "
            "broadband nature distinguishes them from wheezes (which are narrow-band). "
            "Duration <10 ms and frequency >600 Hz suggests fine crackles vs coarse."
        ),
    },
    {
        "id": "coarse_crackles",
        "type": "condition",
        "title": "Coarse Crackles (Coarse Rales)",
        "category": "pulmonary",
        "source": "ICBHI 2017; Bates' Guide Ch. 8",
        "content": (
            "Coarse crackles are discontinuous, louder, lower-pitched, and longer-duration "
            "than fine crackles. Heard in early inspiration or throughout the respiratory "
            "cycle. Caused by air bubbling through secretions in large airways. May partially "
            "clear with coughing. Suggest: bronchiectasis, severe pneumonia, pulmonary edema "
            "(gravitational), chronic bronchitis with secretions. In pulmonary edema, coarse "
            "crackles extend higher up the lung fields as severity increases."
        ),
    },
    {
        "id": "wheezes",
        "type": "condition",
        "title": "Wheezes",
        "category": "pulmonary",
        "source": "ICBHI 2017; Bates' Guide Ch. 8",
        "content": (
            "Wheezes are continuous, musical, high-pitched sounds caused by airflow through "
            "narrowed airways. Predominantly expiratory but can be inspiratory in severe "
            "obstruction. Polyphonic wheezes (multiple pitches) suggest diffuse airway "
            "narrowing (asthma, COPD). Monophonic wheeze (single pitch) suggests focal "
            "obstruction (tumor, foreign body, mucus plug). Conditions: asthma, COPD, "
            "bronchospasm, allergic reaction, cardiac asthma (left heart failure). "
            "Absence of wheeze in a patient with severe asthma is ominous (silent chest = "
            "near-complete airway obstruction)."
        ),
    },
    {
        "id": "wheezes_spectrogram",
        "type": "spectrogram_pattern",
        "title": "Wheezes Spectrogram Pattern",
        "category": "pulmonary",
        "source": "ICBHI 2017 Scientific Challenge",
        "content": (
            "On mel spectrogram, wheezes appear as narrow-band continuous tones, typically "
            "in the 100-1000 Hz range, during expiration. They show as horizontal lines or "
            "bands of sustained energy at specific frequencies. Polyphonic wheezes show "
            "multiple parallel horizontal bands at different frequencies. Monophonic wheezes "
            "show a single sustained frequency band. Duration >250 ms distinguishes wheezes "
            "from crackles. The musical quality produces a clean, well-defined frequency signature."
        ),
    },
    {
        "id": "rhonchi",
        "type": "condition",
        "title": "Rhonchi",
        "category": "pulmonary",
        "source": "Bates' Guide Ch. 8; Murray & Nadel's Ch. 20",
        "content": (
            "Rhonchi are continuous, low-pitched sounds (snoring/gurgling quality) caused by "
            "secretions or obstruction in large airways. Similar to wheezes but lower in pitch "
            "(<200 Hz). May clear or change with coughing (unlike wheezes from bronchospasm). "
            "Predominantly expiratory. Suggest: bronchitis, COPD with secretions, pneumonia "
            "with large airway involvement. Distinguished from wheezes by lower pitch and "
            "from crackles by continuous (not discontinuous) nature."
        ),
    },
    {
        "id": "stridor",
        "type": "condition",
        "title": "Stridor",
        "category": "pulmonary",
        "source": "Bates' Guide Ch. 8",
        "content": (
            "Stridor is a high-pitched, monophonic inspiratory sound indicating upper airway "
            "obstruction. This is an EMERGENCY finding. Causes: croup (children), epiglottitis, "
            "foreign body aspiration, anaphylaxis, laryngeal edema, tracheal stenosis, "
            "vocal cord dysfunction, post-extubation edema. Inspiratory stridor suggests "
            "supraglottic obstruction. Biphasic stridor (both inspiratory and expiratory) "
            "suggests glottic or subglottic obstruction and is more severe. "
            "Immediate airway assessment and management is required."
        ),
    },
    {
        "id": "stridor_spectrogram",
        "type": "spectrogram_pattern",
        "title": "Stridor Spectrogram Pattern",
        "category": "pulmonary",
        "source": "ICBHI 2017; Murray & Nadel's",
        "content": (
            "On mel spectrogram, stridor appears as a prominent monophonic tone during "
            "inspiration, typically 500-1500 Hz. Unlike polyphonic wheezes, stridor produces "
            "a single dominant frequency band. It is louder and more prominent than typical "
            "wheezes, often visible as the most intense energy in the inspiratory phase. "
            "Biphasic stridor shows the tone in both inspiratory and expiratory phases."
        ),
    },
    {
        "id": "pleural_rub",
        "type": "condition",
        "title": "Pleural Friction Rub",
        "category": "pulmonary",
        "source": "Bates' Guide Ch. 8",
        "content": (
            "Pleural friction rub is a grating, creaking sound heard during both inspiration "
            "and expiration, caused by inflamed pleural surfaces rubbing against each other. "
            "Best heard at the lower lateral chest wall. Sounds like leather rubbing together. "
            "Differs from pericardial friction rub: pleural rub disappears with breath holding, "
            "pericardial rub persists. Causes: pleuritis, pneumonia, pulmonary embolism, "
            "pleural effusion (rub may disappear as effusion accumulates and separates pleural surfaces)."
        ),
    },
    {
        "id": "bronchial_breath_sounds",
        "type": "condition",
        "title": "Bronchial Breath Sounds (Abnormal Location)",
        "category": "pulmonary",
        "source": "Bates' Guide Ch. 8",
        "content": (
            "Bronchial breath sounds are normally heard over the trachea and mainstem bronchi. "
            "When heard over the peripheral lung fields, they indicate consolidation (pneumonia) — "
            "the consolidated lung transmits airway sounds directly. Associated findings: "
            "egophony (E-to-A change), increased tactile fremitus, dullness to percussion. "
            "The combination of bronchial breath sounds + egophony + dullness is highly "
            "specific for pneumonia/consolidation."
        ),
    },
    {
        "id": "diminished_breath_sounds",
        "type": "condition",
        "title": "Diminished or Absent Breath Sounds",
        "category": "pulmonary",
        "source": "Bates' Guide Ch. 8",
        "content": (
            "Diminished or absent breath sounds indicate reduced airflow or insulation between "
            "the airway and chest wall. Causes: pleural effusion (dullness to percussion), "
            "pneumothorax (hyperresonance to percussion), severe COPD/emphysema (hyperinflation), "
            "atelectasis, large pleural mass. Unilateral absence is always significant. "
            "Bilateral diminished sounds in COPD/emphysema reflect air trapping and "
            "hyperinflation. In trauma, absent breath sounds suggest pneumothorax until proven otherwise."
        ),
    },
    {
        "id": "inspiratory_squeaks",
        "type": "condition",
        "title": "Inspiratory Squeaks",
        "category": "pulmonary",
        "source": "Murray & Nadel's Textbook of Respiratory Medicine",
        "content": (
            "Inspiratory squeaks are short (<200 ms), high-pitched inspiratory sounds "
            "distinct from wheezes. They are characteristic of bronchiolitis, particularly "
            "hypersensitivity pneumonitis and constrictive bronchiolitis. They arise from "
            "sudden opening of collapsed small airways. On spectrogram, they appear as brief "
            "high-frequency upward-sweeping chirps during inspiration. Their presence with "
            "fine crackles suggests small airway disease."
        ),
    },
]
