"""Cardiac clinical knowledge documents for RAG embedding.

Each document is a self-contained clinical description optimized for
semantic retrieval. Sources cited inline.

Sources:
- AHA/ACC 2020 Guideline for Management of Valvular Heart Disease
- AHA/ACC 2024 HCM Guideline
- Bates' Guide to Physical Examination, 13th ed
- Braunwald's Heart Disease, 12th ed
- ESC 2021 Valvular Heart Disease Guidelines
"""

CARDIAC_CONDITIONS = [
    # ── Aortic Valve ──
    {
        "id": "as_overview",
        "type": "condition",
        "title": "Aortic Stenosis (AS)",
        "category": "cardiac",
        "source": "AHA/ACC 2020 VHD Guideline; Braunwald's Ch. 76",
        "content": (
            "Aortic Stenosis produces a systolic ejection murmur with a crescendo-decrescendo "
            "(diamond-shaped) envelope. Best heard at the right upper sternal border (aortic area) "
            "with radiation to the carotid arteries. The murmur is harsh, medium-to-high frequency. "
            "In severe AS the murmur peaks later in systole (late-peaking). Associated findings "
            "include parvus et tardus pulse, S4 gallop, and paradoxical splitting of S2. "
            "Severity: mild (peak velocity <3.0 m/s, mean gradient <20 mmHg), moderate "
            "(3.0-4.0 m/s, 20-40 mmHg), severe (>4.0 m/s, >40 mmHg, AVA <1.0 cm²). "
            "Prevalence: 2-3% of adults >65. Most common valvular disease in developed countries. "
            "Red flags: syncope with exertion, angina, heart failure symptoms."
        ),
    },
    {
        "id": "as_spectrogram",
        "type": "spectrogram_pattern",
        "title": "Aortic Stenosis Spectrogram Pattern",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "On mel spectrogram, aortic stenosis appears as a diamond-shaped (crescendo-decrescendo) "
            "energy envelope in the systolic interval between S1 and S2. The energy is concentrated "
            "in the 200-600 Hz range but can extend higher in severe cases. The peak of the diamond "
            "occurs in mid-systole for mild AS and shifts toward late systole in severe AS. "
            "S1 is usually normal. S2 may be diminished or absent (calcified valve). Look for "
            "an ejection click (brief high-frequency spike) just after S1 in bicuspid valve AS. "
            "The murmur occupies most of systole and may obscure A2 component of S2."
        ),
    },
    {
        "id": "ar_overview",
        "type": "condition",
        "title": "Aortic Regurgitation (AR)",
        "category": "cardiac",
        "source": "AHA/ACC 2020 VHD; Braunwald's Ch. 76",
        "content": (
            "Aortic Regurgitation produces an early diastolic decrescendo blowing murmur. "
            "Best heard at the left sternal border (3rd intercostal space) with the patient "
            "sitting up and leaning forward during end-expiration. The murmur is high-frequency "
            "and often subtle — easily missed without careful listening. In severe chronic AR, "
            "an Austin Flint murmur (low-pitched diastolic rumble at apex) may be present. "
            "Associated findings: wide pulse pressure (>60 mmHg), bounding pulses (Corrigan pulse), "
            "head bobbing (de Musset sign). Acute AR is a surgical emergency with pulmonary edema "
            "and soft S1. Red flags: wide pulse pressure, acute onset with dyspnea."
        ),
    },
    {
        "id": "ar_spectrogram",
        "type": "spectrogram_pattern",
        "title": "Aortic Regurgitation Spectrogram Pattern",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "On mel spectrogram, aortic regurgitation appears as a decrescendo energy pattern "
            "starting immediately after S2 and fading through diastole. The energy is high-frequency "
            "(400-800 Hz), blowing in character. In severe AR the decrescendo occupies most of "
            "diastole and may be accompanied by a low-frequency rumble at the apex (Austin Flint). "
            "The Austin Flint murmur appears as low-frequency energy (<200 Hz) in mid-to-late "
            "diastole. S1 may be soft in acute AR due to premature mitral valve closure."
        ),
    },
    # ── Mitral Valve ──
    {
        "id": "mr_overview",
        "type": "condition",
        "title": "Mitral Regurgitation (MR)",
        "category": "cardiac",
        "source": "AHA/ACC 2020 VHD; Braunwald's Ch. 76",
        "content": (
            "Mitral Regurgitation produces a holosystolic (pansystolic) blowing murmur. "
            "Best heard at the apex (mitral area) with radiation to the left axilla. "
            "The murmur is high-frequency, blowing, and occupies the entire systolic interval "
            "from S1 to S2. S1 may be soft in chronic MR. An S3 gallop suggests volume overload. "
            "Severity: mild (jet area <20% of LA), moderate (20-40%), severe (>40%, vena contracta "
            ">7mm, regurgitant volume >60 mL). Red flags: new MR with chest pain (papillary muscle "
            "rupture post-MI), acute onset with pulmonary edema, flail leaflet."
        ),
    },
    {
        "id": "mr_spectrogram",
        "type": "spectrogram_pattern",
        "title": "Mitral Regurgitation Spectrogram Pattern",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "On mel spectrogram, mitral regurgitation appears as a band-like (plateau) energy "
            "pattern occupying the full systolic interval from S1 to S2. The energy is "
            "high-frequency (400-800 Hz), relatively uniform in intensity throughout systole "
            "(unlike the diamond shape of AS). The murmur may partially obscure S1 and S2. "
            "In acute severe MR, the murmur may be shorter and decrescendo due to rapid "
            "equalization of LV and LA pressures."
        ),
    },
    {
        "id": "ms_overview",
        "type": "condition",
        "title": "Mitral Stenosis (MS)",
        "category": "cardiac",
        "source": "AHA/ACC 2020 VHD; Bates' Guide Ch. 9",
        "content": (
            "Mitral Stenosis produces a low-pitched diastolic rumble best heard at the apex "
            "with the bell of the stethoscope, patient in left lateral decubitus position. "
            "Classic findings: loud S1, opening snap (OS) after S2, followed by a low-frequency "
            "diastolic rumble with presystolic accentuation (if in sinus rhythm). The shorter "
            "the S2-OS interval, the more severe the stenosis (higher LA pressure opens valve "
            "sooner). Almost always caused by rheumatic heart disease. Severity: mild (MVA >1.5 cm²), "
            "moderate (1.0-1.5 cm²), severe (<1.0 cm²). Associated with atrial fibrillation. "
            "Prevalence: rare in developed countries, common in endemic rheumatic disease regions."
        ),
    },
    {
        "id": "ms_spectrogram",
        "type": "spectrogram_pattern",
        "title": "Mitral Stenosis Spectrogram Pattern",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "On mel spectrogram, mitral stenosis appears as low-frequency energy (<200 Hz) "
            "in the diastolic interval. Look for: (1) a brief high-frequency spike after S2 "
            "(opening snap), (2) followed by a low-frequency rumbling energy band through "
            "mid-diastole, (3) presystolic accentuation — a crescendo of low-frequency energy "
            "just before S1 (only present in sinus rhythm, absent in atrial fibrillation). "
            "S1 is characteristically loud (snapping closure of stiffened valve). The rumble "
            "is easily missed because it is low-pitched and requires the bell."
        ),
    },
    {
        "id": "mvp_overview",
        "type": "condition",
        "title": "Mitral Valve Prolapse (MVP)",
        "category": "cardiac",
        "source": "AHA/ACC 2020 VHD; Bates' Guide Ch. 9",
        "content": (
            "Mitral Valve Prolapse produces a mid-systolic click followed by a late systolic "
            "murmur. Best heard at the apex. The click is high-pitched and occurs when the "
            "mitral leaflets prolapse into the LA. The murmur that follows is a crescendo "
            "blowing murmur extending to S2. Key maneuver responses: standing/Valsalva move "
            "the click earlier and lengthen the murmur. Squatting moves the click later and "
            "shortens the murmur. Prevalence: 2-3% of general population, more common in "
            "young women. Most cases are benign, but MVP with significant MR requires monitoring."
        ),
    },
    # ── Tricuspid Valve ──
    {
        "id": "tr_overview",
        "type": "condition",
        "title": "Tricuspid Regurgitation (TR)",
        "category": "cardiac",
        "source": "AHA/ACC 2020 VHD; Bates' Guide Ch. 9",
        "content": (
            "Tricuspid Regurgitation produces a holosystolic murmur at the left lower sternal "
            "border. It is similar to MR but distinguished by Carvallo sign: the murmur "
            "INCREASES with inspiration (increased venous return to right heart). The murmur "
            "is typically softer than MR. Associated findings: prominent jugular venous "
            "pulsations (cv waves), hepatic pulsation, peripheral edema. Most commonly "
            "functional (secondary to RV dilation from pulmonary hypertension or left-sided "
            "heart disease) rather than primary valve disease. Primary causes include "
            "endocarditis (IV drug users), carcinoid heart disease, Ebstein anomaly."
        ),
    },
    {
        "id": "ts_overview",
        "type": "condition",
        "title": "Tricuspid Stenosis (TS)",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "Tricuspid Stenosis is rare and almost always due to rheumatic heart disease "
            "(usually coexists with mitral stenosis). Produces a low-pitched diastolic rumble "
            "at the left lower sternal border, similar to mitral stenosis but augmented by "
            "inspiration (Carvallo sign). Opening snap may be present. Associated with elevated "
            "JVP with prominent a-waves, hepatomegaly, ascites. Often overshadowed by "
            "concurrent mitral stenosis findings."
        ),
    },
    # ── Pulmonic Valve ──
    {
        "id": "ps_overview",
        "type": "condition",
        "title": "Pulmonic Stenosis (PS)",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9; Braunwald's Ch. 78",
        "content": (
            "Pulmonic Stenosis produces a systolic ejection murmur at the left upper sternal "
            "border (pulmonic area). Similar crescendo-decrescendo shape to AS but located "
            "differently. An ejection click is heard that DECREASES with inspiration (unique "
            "among right-sided sounds — most right-sided sounds increase with inspiration). "
            "Wide splitting of S2 with soft P2 component. Mostly congenital. Severity assessed "
            "by peak gradient: mild (<36 mmHg), moderate (36-64 mmHg), severe (>64 mmHg). "
            "Red flags: RV heave, right heart failure signs, cyanosis (severe with right-to-left shunt)."
        ),
    },
    {
        "id": "pr_overview",
        "type": "condition",
        "title": "Pulmonic Regurgitation (PR)",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "Pulmonic Regurgitation produces an early diastolic decrescendo murmur at the left "
            "upper sternal border. When caused by pulmonary hypertension, it is called a "
            "Graham Steell murmur — high-pitched, blowing, similar to AR but located at the "
            "pulmonic area and increases with inspiration. Primary PR (without pulmonary HTN) "
            "produces a lower-pitched diastolic murmur. Often well-tolerated and incidental. "
            "Distinguished from AR by location (pulmonic vs aortic area) and respiratory variation."
        ),
    },
    # ── Congenital Heart Disease ──
    {
        "id": "vsd_overview",
        "type": "condition",
        "title": "Ventricular Septal Defect (VSD)",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed; Bates' Guide Ch. 9",
        "content": (
            "Ventricular Septal Defect produces a harsh holosystolic murmur at the left lower "
            "sternal border, often with a palpable thrill. Small restrictive VSDs paradoxically "
            "produce LOUDER murmurs (high velocity jet through small defect). Large VSDs may "
            "have softer murmurs but cause heart failure. In adults, most are small restrictive "
            "VSDs that were not closed in childhood. Associated with wide fixed splitting of S2 "
            "if large enough to cause significant left-to-right shunt. Eisenmenger syndrome "
            "(shunt reversal with cyanosis) occurs with chronic large VSDs."
        ),
    },
    {
        "id": "asd_overview",
        "type": "condition",
        "title": "Atrial Septal Defect (ASD)",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "Atrial Septal Defect does NOT produce a murmur directly from the shunt (low "
            "pressure gradient). Instead, the increased flow across the pulmonic valve creates "
            "a systolic ejection murmur at the left upper sternal border. The hallmark finding "
            "is FIXED splitting of S2 — S2 splits equally in inspiration and expiration (unlike "
            "normal physiological splitting). A diastolic rumble at the left lower sternal border "
            "may indicate increased flow across the tricuspid valve. Often asymptomatic until "
            "adulthood when atrial arrhythmias, paradoxical embolism, or right heart failure develop."
        ),
    },
    {
        "id": "pda_overview",
        "type": "condition",
        "title": "Patent Ductus Arteriosus (PDA)",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed; Bates' Guide Ch. 9",
        "content": (
            "Patent Ductus Arteriosus produces a continuous machinery murmur that spans both "
            "systole and diastole without interruption. Best heard at the left upper sternal "
            "border or left infraclavicular area. The murmur peaks around S2 (when aortic "
            "pressure is highest relative to pulmonary artery). Described as a 'machinery' "
            "or 'train-in-tunnel' quality. Wide pulse pressure and bounding pulses are common. "
            "Most common in premature infants but can persist into adulthood. Large PDAs cause "
            "heart failure; small PDAs may be asymptomatic with only the murmur."
        ),
    },
    {
        "id": "pda_spectrogram",
        "type": "spectrogram_pattern",
        "title": "PDA Spectrogram Pattern",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "On mel spectrogram, PDA appears as a continuous band of energy that persists "
            "through BOTH systole AND diastole without the gap that normal heart sounds have. "
            "The energy peaks around S2 timing and extends through diastole. Frequency range "
            "is broad (100-600 Hz) with a characteristic machinery quality. This continuous "
            "pattern distinguishes PDA from all other murmurs which are confined to either "
            "systole or diastole. The only other continuous murmur to consider is a venous "
            "hum (benign, abolished by compression of the jugular vein)."
        ),
    },
    {
        "id": "coarctation_overview",
        "type": "condition",
        "title": "Aortic Coarctation",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "Coarctation of the Aorta produces a systolic murmur heard best over the left "
            "posterior chest (between scapulae) and sometimes at the left sternal border. "
            "A continuous murmur from collateral vessels may be heard over the back. "
            "Classic findings: upper extremity hypertension with diminished femoral pulses "
            "(radial-femoral delay), blood pressure differential >20 mmHg between arms and "
            "legs. Associated with bicuspid aortic valve in 50-80% of cases. Common in "
            "Turner syndrome. Red flag: severe hypertension in a young patient."
        ),
    },
    # ── Cardiomyopathies ──
    {
        "id": "hcm_overview",
        "type": "condition",
        "title": "Hypertrophic Cardiomyopathy (HCM)",
        "category": "cardiac",
        "source": "AHA/ACC 2024 HCM Guideline",
        "content": (
            "Hypertrophic Cardiomyopathy with obstruction (HOCM) produces a systolic "
            "crescendo-decrescendo murmur at the left lower sternal border. Critical "
            "distinguishing feature from AS: Valsalva and standing INCREASE the HCM murmur "
            "(opposite of AS). Squatting DECREASES it. The murmur does NOT radiate to the "
            "carotids (unlike AS). Carotid upstroke is brisk and bifid (unlike parvus et tardus "
            "of AS). S4 gallop is common. Prevalence: 1 in 500, leading cause of sudden cardiac "
            "death in young athletes. Red flags: family history of sudden death, syncope with "
            "exertion, ventricular arrhythmias on monitoring."
        ),
    },
    {
        "id": "hcm_spectrogram",
        "type": "spectrogram_pattern",
        "title": "HCM Spectrogram Pattern",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "On mel spectrogram, HCM produces a crescendo-decrescendo systolic envelope "
            "similar in shape to AS but at 200-500 Hz. The key spectrogram distinction from "
            "AS is not in the shape but in the clinical context and maneuver response. "
            "An S4 gallop may appear as a low-frequency energy burst just before S1. "
            "The murmur does not show the ejection click that may be seen in valvular AS. "
            "Dynamic LVOT obstruction means the murmur intensity varies with loading conditions."
        ),
    },
    {
        "id": "dcm_overview",
        "type": "condition",
        "title": "Dilated Cardiomyopathy (DCM)",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "Dilated Cardiomyopathy may produce murmurs of functional mitral and tricuspid "
            "regurgitation due to annular dilation. An S3 gallop is the hallmark finding — "
            "indicates elevated filling pressures and is pathological in adults >40. Diffuse, "
            "laterally displaced PMI. Both MR and TR murmurs are typically soft. The S3 gallop "
            "is the most important auscultatory finding for heart failure assessment. "
            "Causes: ischemic, idiopathic, alcoholic, viral myocarditis, peripartum, tachycardia-mediated."
        ),
    },
    # ── Pericardial Disease ──
    {
        "id": "pericarditis_overview",
        "type": "condition",
        "title": "Pericarditis — Friction Rub",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed; Bates' Guide Ch. 9",
        "content": (
            "Acute Pericarditis produces a pericardial friction rub — a scratchy, high-pitched, "
            "superficial sound that may have up to three components: atrial systole, ventricular "
            "systole, and early diastolic filling. Best heard with the diaphragm at the left "
            "sternal border with the patient sitting up and leaning forward. The rub is "
            "evanescent (may come and go). Unlike murmurs, the friction rub does not follow "
            "the usual systolic/diastolic murmur patterns. Associated with pleuritic chest pain "
            "that improves with sitting forward. ECG shows diffuse ST elevation."
        ),
    },
    {
        "id": "pericarditis_spectrogram",
        "type": "spectrogram_pattern",
        "title": "Pericardial Friction Rub Spectrogram Pattern",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "On mel spectrogram, a pericardial friction rub appears as scratchy, broadband, "
            "high-frequency energy that may occur in up to three phases per cardiac cycle. "
            "Unlike murmurs which have smooth envelopes, the friction rub has an irregular, "
            "grating quality with multiple brief high-frequency components. It may appear in "
            "systole AND diastole but does not have the smooth continuous pattern of PDA or "
            "the smooth crescendo-decrescendo of AS. The to-and-fro pattern with scratchy "
            "texture is distinctive."
        ),
    },
    # ── Extra Heart Sounds ──
    {
        "id": "s3_gallop",
        "type": "condition",
        "title": "S3 Gallop (Third Heart Sound)",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9; Braunwald's Heart Disease",
        "content": (
            "S3 is a low-frequency sound in early diastole, occurring 0.12-0.18 seconds after "
            "S2. Caused by rapid ventricular filling against a compliant or volume-overloaded "
            "ventricle. Best heard at the apex with the bell, patient in left lateral decubitus. "
            "NORMAL in children and young adults (<40) — physiological S3. PATHOLOGICAL in "
            "adults >40 — indicates elevated LV filling pressure, heart failure, volume overload. "
            "Produces a 'Kentucky' rhythm (S1-S2-S3 = 'Ken-tuc-ky'). When pathological, it is "
            "the most specific bedside finding for elevated LVEDP."
        ),
    },
    {
        "id": "s3_spectrogram",
        "type": "spectrogram_pattern",
        "title": "S3 Gallop Spectrogram Pattern",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "On mel spectrogram, S3 appears as a brief, low-frequency energy burst (<100 Hz) "
            "in early diastole, approximately 120-180 ms after S2. It is much lower in frequency "
            "than S1 and S2 and may be subtle on the spectrogram — look for it in the very "
            "lowest frequency bins. The timing is critical: S3 occurs in early diastole (rapid "
            "filling phase), while S4 occurs in late diastole (just before S1). On the "
            "spectrogram timeline, S3 follows closely after S2 with a short gap."
        ),
    },
    {
        "id": "s4_gallop",
        "type": "condition",
        "title": "S4 Gallop (Fourth Heart Sound)",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9; Braunwald's Heart Disease",
        "content": (
            "S4 is a low-frequency sound in late diastole, immediately before S1. Caused by "
            "atrial contraction against a stiff, non-compliant ventricle. Best heard at apex "
            "with bell. ALWAYS pathological (requires atrial contraction, so absent in atrial "
            "fibrillation). Produces a 'Tennessee' rhythm (S4-S1-S2 = 'Ten-nes-see'). "
            "Common in: hypertension (LVH), aortic stenosis, HCM, acute MI, ischemia. "
            "An S4 in a young athlete with a systolic murmur raises concern for HCM."
        ),
    },
    {
        "id": "s4_spectrogram",
        "type": "spectrogram_pattern",
        "title": "S4 Gallop Spectrogram Pattern",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "On mel spectrogram, S4 appears as a brief, low-frequency energy burst (<100 Hz) "
            "in late diastole, immediately before S1. Like S3, it is very low-pitched and may "
            "be subtle. The timing distinguishes it from S3: S4 is PRE-systolic (just before S1), "
            "while S3 is POST-S2 (early diastole). On the spectrogram, S4 appears as a small "
            "low-frequency bump just to the left of each S1. Its presence should prompt "
            "investigation for LV hypertrophy or non-compliance."
        ),
    },
    # ── Rhythm Abnormalities ──
    {
        "id": "afib_auscultation",
        "type": "condition",
        "title": "Atrial Fibrillation — Auscultation Findings",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9; Braunwald's Heart Disease",
        "content": (
            "Atrial Fibrillation produces an irregularly irregular heart rhythm — no discernible "
            "pattern to the R-R intervals. S1 intensity varies beat-to-beat because of varying "
            "diastolic filling times. There is no S4 (no effective atrial contraction). "
            "Heart rate may be rapid (uncontrolled) or well-controlled. Pulse deficit: apical "
            "heart rate exceeds radial pulse rate (some beats too weak to generate a palpable "
            "pulse). On auscultation, the variable intensity of S1 and completely irregular "
            "rhythm are diagnostic. Associated with mitral stenosis, hypertension, HF, thyrotoxicosis."
        ),
    },
    {
        "id": "afib_spectrogram",
        "type": "spectrogram_pattern",
        "title": "Atrial Fibrillation Spectrogram Pattern",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "On mel spectrogram, atrial fibrillation appears as irregularly spaced S1-S2 pairs. "
            "The intervals between heart sounds vary randomly with no repeating pattern. "
            "S1 intensity varies — some S1 peaks are taller (louder) than others due to "
            "varying diastolic filling time. Compare this to normal sinus rhythm where S1-S2 "
            "pairs are evenly spaced with consistent S1 intensity. The absence of presystolic "
            "accentuation in concurrent mitral stenosis also suggests AF."
        ),
    },
    # ── Endocarditis ──
    {
        "id": "endocarditis_overview",
        "type": "condition",
        "title": "Infective Endocarditis",
        "category": "cardiac",
        "source": "AHA 2015 Endocarditis Guideline; Braunwald's Ch. 80",
        "content": (
            "Infective Endocarditis should be suspected with any new or changing murmur plus "
            "fever. A new regurgitant murmur (especially aortic regurgitation) is a major "
            "Duke criterion. The murmur reflects valvular destruction — vegetation on the valve "
            "causes regurgitation. Tricuspid valve endocarditis is common in IV drug users and "
            "produces TR murmur with septic pulmonary emboli. Red flags: new murmur + fever, "
            "Osler nodes, Janeway lesions, splinter hemorrhages, embolic events (stroke, renal "
            "infarct). Blood cultures and echocardiography are essential for diagnosis."
        ),
    },
    # ── Other ──
    {
        "id": "innocent_murmur",
        "type": "condition",
        "title": "Innocent (Functional) Flow Murmur",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9",
        "content": (
            "Innocent flow murmurs are grade I-II/VI soft systolic ejection murmurs with no "
            "diastolic component, no thrill, normal S1 and S2, and no extra heart sounds. "
            "Best heard at the left sternal border or pulmonic area. Change with position "
            "(decrease supine to sitting). In children, Still's murmur is musical/vibratory. "
            "Common in: children (up to 50%), young adults, pregnancy, anemia, fever, "
            "high-output states. Diagnostic criteria for innocence: (1) systolic only, "
            "(2) grade ≤II, (3) no radiation, (4) normal S2 splitting, (5) asymptomatic."
        ),
    },
    {
        "id": "prosthetic_valve",
        "type": "condition",
        "title": "Prosthetic Valve Sounds",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "Mechanical prosthetic valves produce distinct, loud, metallic clicking sounds. "
            "Aortic mechanical valve: sharp metallic closing click replaces A2, soft opening "
            "click in systole, and a short systolic flow murmur (normal). Mitral mechanical "
            "valve: sharp metallic closing click replaces S1, opening click in diastole. "
            "Change in click intensity or new murmur suggests valve dysfunction (thrombus, "
            "pannus, paravalvular leak). Bioprosthetic valves sound more like native valves "
            "but deteriorate over 10-15 years with progressive stenosis or regurgitation."
        ),
    },
    {
        "id": "ebstein_anomaly",
        "type": "condition",
        "title": "Ebstein Anomaly",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "Ebstein Anomaly involves apical displacement of the tricuspid valve. Produces "
            "widely split S1 (due to delayed tricuspid closure), widely split S2, and a "
            "holosystolic murmur of tricuspid regurgitation at the left lower sternal border. "
            "Additional sounds include a 'sail sound' (loud delayed tricuspid component of S1) "
            "and an S3/S4. Associated with ASD and WPW syndrome. The multiple extra sounds "
            "create a complex auscultatory pattern. Severity varies widely."
        ),
    },
]
