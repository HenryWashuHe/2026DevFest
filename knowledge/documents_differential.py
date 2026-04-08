"""Differential diagnosis discriminators and clinical decision rules.

These documents help the reasoner distinguish between conditions that
sound similar on auscultation.

Sources:
- AHA/ACC Guidelines
- Bates' Guide to Physical Examination, 13th ed
- Braunwald's Heart Disease, 12th ed
"""

DIFFERENTIAL_DOCUMENTS = [
    # ── Key Discriminators ──
    {
        "id": "diff_as_vs_hcm",
        "type": "differential",
        "title": "Distinguishing AS from HCM",
        "category": "cardiac",
        "source": "AHA/ACC 2020 VHD; AHA/ACC 2024 HCM",
        "content": (
            "Both aortic stenosis (AS) and hypertrophic cardiomyopathy (HCM) produce "
            "crescendo-decrescendo systolic murmurs. Key discriminators: "
            "(1) VALSALVA: AS murmur DECREASES, HCM murmur INCREASES. This is the single "
            "most important bedside test. (2) Location: AS is loudest at RUSB, HCM at LLSB. "
            "(3) Radiation: AS radiates to carotids, HCM does NOT. (4) Carotid pulse: AS has "
            "parvus et tardus (weak, delayed), HCM has brisk bifid upstroke. (5) Standing: "
            "AS decreases, HCM increases. (6) Squatting: AS increases, HCM decreases. "
            "(7) S2: AS may have absent A2, HCM has normal S2. Both may have S4 gallop."
        ),
    },
    {
        "id": "diff_mr_vs_tr",
        "type": "differential",
        "title": "Distinguishing MR from TR",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9",
        "content": (
            "Both mitral regurgitation (MR) and tricuspid regurgitation (TR) produce "
            "holosystolic murmurs. Key discriminators: (1) Location: MR is loudest at APEX, "
            "TR at LLSB. (2) Radiation: MR radiates to left axilla, TR does not. "
            "(3) INSPIRATION: TR increases with inspiration (Carvallo sign), MR does not "
            "change or may decrease. (4) Associated findings: MR has displaced PMI, S3; "
            "TR has JVP elevation, hepatic pulsation, peripheral edema. (5) Handgrip: "
            "increases MR (increased afterload), variable effect on TR."
        ),
    },
    {
        "id": "diff_ar_vs_pr",
        "type": "differential",
        "title": "Distinguishing AR from PR (Graham Steell)",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "Both aortic regurgitation (AR) and pulmonic regurgitation (PR/Graham Steell) "
            "produce early diastolic decrescendo murmurs. Key discriminators: "
            "(1) Location: AR at LEFT sternal border (3rd ICS), PR at LEFT UPPER sternal "
            "border (pulmonic area). (2) Inspiration: PR increases, AR does not. "
            "(3) Associated findings: AR has wide pulse pressure, bounding pulses; PR has "
            "signs of pulmonary hypertension (loud P2, RV heave). (4) Austin Flint murmur "
            "at apex suggests AR, not PR."
        ),
    },
    {
        "id": "diff_systolic_murmurs",
        "type": "differential",
        "title": "Systolic Murmur Differential by Shape",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9",
        "content": (
            "Systolic murmurs divide into ejection (crescendo-decrescendo) and regurgitant "
            "(holosystolic or late systolic). EJECTION type (diamond-shaped): AS, PS, HCM, "
            "innocent flow murmur, ASD (increased pulmonic flow). HOLOSYSTOLIC type (plateau): "
            "MR, TR, VSD — these murmurs start with S1 and continue to S2 without change in "
            "intensity. LATE SYSTOLIC: MVP (click followed by crescendo murmur). "
            "EARLY SYSTOLIC: acute severe MR (decrescendo as LA-LV pressures equalize quickly). "
            "Shape on spectrogram is the first-pass filter for differential diagnosis."
        ),
    },
    {
        "id": "diff_diastolic_murmurs",
        "type": "differential",
        "title": "Diastolic Murmur Differential",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9; Braunwald's Heart Disease",
        "content": (
            "Diastolic murmurs are almost always pathological. EARLY DIASTOLIC (decrescendo, "
            "high-pitched, blowing): AR, PR (Graham Steell). MID-DIASTOLIC (low-pitched rumble): "
            "MS, TS, Austin Flint murmur of severe AR, increased flow across AV valves (large "
            "VSD, severe MR creating relative MS). LATE DIASTOLIC (presystolic accentuation): "
            "MS in sinus rhythm, TS in sinus rhythm. Any new diastolic murmur requires "
            "echocardiographic evaluation."
        ),
    },
    {
        "id": "diff_continuous_murmurs",
        "type": "differential",
        "title": "Continuous Murmur Differential",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "Continuous murmurs span systole AND diastole without interruption. Differential: "
            "(1) PDA — machinery murmur at left upper sternal border, peaks at S2. "
            "(2) Venous hum — benign, heard in neck, abolished by compressing jugular vein or "
            "turning head. Common in children. (3) Coronary AV fistula — continuous at "
            "precordium. (4) Aortopulmonary window — similar to PDA. (5) Ruptured sinus of "
            "Valsalva — sudden onset continuous murmur with acute heart failure. "
            "The key is: does it abolish with maneuvers (venous hum = benign) or persist (PDA = pathological)?"
        ),
    },
    # ── Maneuver Reference ──
    {
        "id": "maneuver_valsalva",
        "type": "maneuver",
        "title": "Valsalva Maneuver — Effects on Murmurs",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9; Braunwald's Heart Disease",
        "content": (
            "Valsalva maneuver (bearing down) DECREASES preload and LV volume. "
            "INCREASES: HCM murmur (smaller LV cavity worsens LVOT obstruction), MVP click "
            "moves earlier and murmur lengthens. DECREASES: AS, MR, AR, VSD, innocent murmur "
            "(all decrease with reduced preload). This makes Valsalva the single most useful "
            "bedside maneuver for distinguishing HCM from AS — the ONLY systolic murmur that "
            "gets louder with Valsalva is HCM (and MVP click timing changes)."
        ),
    },
    {
        "id": "maneuver_squat_stand",
        "type": "maneuver",
        "title": "Squatting and Standing — Effects on Murmurs",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9",
        "content": (
            "SQUATTING increases both preload (venous return) AND afterload (compresses "
            "femoral arteries). Effects: INCREASES MR and AR (increased afterload drives more "
            "regurgitation), DECREASES HCM (larger LV volume reduces LVOT obstruction), "
            "MVP click moves LATER. STANDING reduces preload. Effects: INCREASES HCM, "
            "MVP click moves EARLIER. DECREASES AS, MR. Squat-to-stand sequence is diagnostic "
            "for HCM when murmur increases on standing."
        ),
    },
    {
        "id": "maneuver_handgrip",
        "type": "maneuver",
        "title": "Isometric Handgrip — Effects on Murmurs",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9",
        "content": (
            "Isometric handgrip increases systemic vascular resistance (afterload). "
            "INCREASES: MR (more regurgitation against higher afterload), AR (same mechanism), "
            "VSD (increased pressure gradient). DECREASES: AS (afterload opposes forward flow), "
            "HCM (larger LV volume reduces obstruction). Use handgrip to confirm MR vs AS "
            "when Valsalva is difficult for the patient."
        ),
    },
    {
        "id": "maneuver_inspiration",
        "type": "maneuver",
        "title": "Inspiration — Effects on Right-Sided Murmurs",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9",
        "content": (
            "Inspiration increases venous return to the right heart, augmenting right-sided "
            "murmurs. CARVALLO SIGN: TR murmur increases with inspiration — this distinguishes "
            "TR from MR. Right-sided murmurs affected: TR, PR, TS, PS all increase. "
            "Left-sided murmurs: generally unchanged or slightly decrease. Exception: PS "
            "ejection click DECREASES with inspiration (the only right-sided finding that "
            "decreases — click occurs earlier as RV is more distended). S2 splitting widens "
            "with inspiration (normal physiological splitting)."
        ),
    },
    # ── Age-Based Differential ──
    {
        "id": "diff_pediatric",
        "type": "differential",
        "title": "Pediatric Heart Murmur Differential",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9; Braunwald's Heart Disease",
        "content": (
            "In children and adolescents, the most common murmurs are innocent/functional. "
            "Still's murmur: musical/vibratory systolic murmur at LLSB, benign, common age 2-7. "
            "Venous hum: continuous murmur in neck, abolished by jugular compression, benign. "
            "Pathological murmurs in children: VSD (harsh holosystolic at LLSB — most common "
            "congenital defect), PDA (continuous machinery murmur in premature infants), "
            "ASD (fixed split S2 + systolic murmur at pulmonic area), PS (systolic at LUSB). "
            "S3 is NORMAL in children. S4 is always abnormal at any age."
        ),
    },
    {
        "id": "diff_young_adult",
        "type": "differential",
        "title": "Young Adult Heart Murmur Differential (Age 18-40)",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9; AHA/ACC 2024 HCM",
        "content": (
            "In young adults (18-40), consider: innocent flow murmur (most common — up to 30%), "
            "MVP (2-3% prevalence, more common in women), HCM (1 in 500 — critical not to miss "
            "in athletes), bicuspid aortic valve (1-2%, may cause AS or AR), undiagnosed "
            "congenital defects (ASD, small VSD, mild PS). Red flags requiring echo: any "
            "diastolic murmur, grade ≥III systolic, symptoms (syncope, chest pain, dyspnea), "
            "family history of sudden cardiac death, murmur that increases with Valsalva. "
            "S3 may still be physiological in adults <40."
        ),
    },
    {
        "id": "diff_elderly",
        "type": "differential",
        "title": "Elderly Heart Murmur Differential (Age >65)",
        "category": "cardiac",
        "source": "AHA/ACC 2020 VHD; Braunwald's Heart Disease",
        "content": (
            "In elderly patients (>65), the most common causes: aortic stenosis (calcific "
            "degenerative — the #1 valvular disease in this age group), aortic sclerosis "
            "(stiffened valve without obstruction — systolic murmur without hemodynamic "
            "significance), mitral regurgitation (degenerative/myxomatous), tricuspid "
            "regurgitation (functional, from RV dilation). S4 is common and may reflect "
            "age-related LV stiffness. Aortic sclerosis (murmur without significant gradient) "
            "affects ~25% of adults >65 and is associated with cardiovascular risk. "
            "Always distinguish sclerosis (benign) from stenosis (progressive, dangerous)."
        ),
    },
    # ── Grading Scales ──
    {
        "id": "levine_scale",
        "type": "grading",
        "title": "Levine Murmur Grading Scale",
        "category": "cardiac",
        "source": "Samuel Levine, 1933; Bates' Guide Ch. 9",
        "content": (
            "Levine murmur grading scale (I-VI): "
            "Grade I: barely audible, heard only in quiet room with concentration. "
            "Grade II: soft but readily audible. "
            "Grade III: moderately loud, no thrill. "
            "Grade IV: loud with palpable thrill. "
            "Grade V: very loud with thrill, audible with stethoscope partly off chest. "
            "Grade VI: audible without stethoscope on chest. "
            "Clinical significance: Grade I-II systolic murmurs may be innocent, especially "
            "in young patients. Grade III+ systolic murmurs are usually pathological. "
            "Any diastolic murmur at any grade is pathological. Thrill (grade IV+) always "
            "indicates significant pathology."
        ),
    },
    {
        "id": "s2_splitting_guide",
        "type": "grading",
        "title": "S2 Splitting Patterns — Diagnostic Guide",
        "category": "cardiac",
        "source": "Bates' Guide Ch. 9; Braunwald's Heart Disease",
        "content": (
            "S2 has two components: A2 (aortic valve closure) and P2 (pulmonic valve closure). "
            "NORMAL (physiological) splitting: S2 splits on inspiration (delayed P2 due to "
            "increased RV volume), single on expiration. WIDE splitting: RBBB, PS, ASD (but "
            "ASD is FIXED). FIXED splitting: ASD — S2 splits equally in inspiration and "
            "expiration. This is the hallmark finding. PARADOXICAL splitting: LBBB, severe "
            "AS, RV pacing — S2 splits on EXPIRATION (reversed). Loud P2 suggests pulmonary "
            "hypertension. Absent A2 suggests severe calcific AS."
        ),
    },
    # ── Hemodynamic Principles ──
    {
        "id": "preload_afterload",
        "type": "reference",
        "title": "Preload and Afterload Effects on Heart Sounds",
        "category": "cardiac",
        "source": "Braunwald's Heart Disease, 12th ed",
        "content": (
            "Understanding preload/afterload effects is key to interpreting maneuver responses. "
            "PRELOAD (venous return, LV end-diastolic volume): increased by squatting, leg "
            "raising, Trendelenburg; decreased by standing, Valsalva, hemorrhage. "
            "AFTERLOAD (systemic vascular resistance): increased by squatting, handgrip, "
            "phenylephrine; decreased by amyl nitrite. "
            "General rule: REGURGITANT murmurs (MR, AR, VSD) increase with increased afterload "
            "(more regurgitation against higher resistance). STENOTIC/FLOW murmurs (AS, PS) "
            "increase with increased preload (more volume to flow through fixed orifice). "
            "HCM is the exception — decreases with preload (larger LV cavity reduces obstruction)."
        ),
    },
]
