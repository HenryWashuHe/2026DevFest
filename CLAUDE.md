# AuscultAI — Software Reference (claude.md)

## Project Summary

AuscultAI is an AI-powered auscultation assistant for a hackathon (WashU Build with AI, Healthcare Track). It captures heart/lung sounds via a stethoscope + MEMS mic on a Raspberry Pi 5, processes audio locally, and sends a spectrogram image + patient context to Gemini Pro Vision for multimodal clinical reasoning. The core innovation is an **agentic diagnostic loop** where Gemini asks follow-up questions and refines its differential diagnosis across multiple rounds.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Audio capture | Python `sounddevice` or `PyAudio`, I2S MEMS mic (INMP441) |
| DSP / filtering | `scipy.signal` (bandpass 20–2000 Hz), noise reduction |
| Spectrogram generation | `librosa` → mel spectrogram exported as PNG image |
| Local classifier | TensorFlow Lite CNN (trained on PhysioNet CinC 2016 / Pascal datasets) |
| AI reasoning | Google Gemini Pro Vision API via `google-generativeai` Python SDK |
| Frontend | React web app (or plain HTML/JS), served locally |
| Hardware interface | `RPi.GPIO` / `smbus2` for I2S mic on Raspberry Pi 5 |
| Display | 5" HDMI touchscreen on Pi |

### Key Python packages

```
sounddevice / pyaudio
scipy
librosa
numpy
matplotlib (spectrogram rendering)
tensorflow / tflite-runtime
google-generativeai
flask or fastapi (backend API serving the frontend)
```

---

## Pipeline (End-to-End)

```
[Stethoscope + Mic] 
    → Raw audio (16-bit PCM, 44.1kHz mono, 15-second clip)
    → Bandpass filter (20–2000 Hz, scipy butterworth)
    → Noise reduction (spectral gating)
    → Mel spectrogram image (librosa, saved as PNG)
    → Local TFLite classifier → label + confidence scores
    → Gemini Pro Vision API call:
        INPUT:  spectrogram image + classifier output + patient context + conversation history
        OUTPUT: JSON with differential diagnosis, reasoning, follow-up questions, education, confidence
    → Frontend renders results
    → Clinician answers follow-up questions → loop back to Gemini with updated context
```

---

## Inputs & Outputs at Each Stage

### 1. Audio Capture

- **Input:** Analog sound from stethoscope diaphragm → MEMS mic → I2S digital stream
- **Output:** NumPy array, shape `(sample_rate * duration,)` — e.g. `(661500,)` for 15s at 44.1kHz, dtype `float32`

### 2. DSP / Filtering

- **Input:** Raw audio array
- **Output:** Filtered audio array (same shape), bandpassed 20–2000 Hz, noise-reduced
- **Parameters:** Butterworth order 4, spectral gating threshold configurable

### 3. Spectrogram Generation

- **Input:** Filtered audio array
- **Output:** Mel spectrogram PNG image (e.g. 640×480 px), also the raw mel array `(n_mels, time_frames)` for the classifier
- **Parameters:** `n_mels=128`, `hop_length=512`, `n_fft=2048`, `fmax=2000`

### 4. Local TFLite Classifier

- **Input:** Mel spectrogram array resized to model input shape (e.g. `(1, 128, 128, 1)`)
- **Output:** Dictionary of class probabilities:
  ```json
  {
    "normal": 0.15,
    "murmur": 0.78,
    "extrastole": 0.05,
    "artifact": 0.02
  }
  ```
- **Training data:** PhysioNet CinC 2016 Challenge (~3,000+ labeled heart sound recordings)

### 5. Gemini Pro Vision API Call

- **Input (multimodal prompt):**
  - Spectrogram PNG image (base64 or file upload)
  - Classifier output (JSON string)
  - Patient context object:
    ```json
    {
      "age": 22,
      "sex": "female",
      "symptoms": ["dizziness on standing", "chest tightness during exercise"],
      "medical_history": ["none"],
      "auscultation_location": "aortic area",
      "recording_duration_seconds": 15
    }
    ```
  - Conversation history (list of prior Gemini exchanges for the agentic loop)

- **Expected output (structured JSON):**
  ```json
  {
    "differential_diagnosis": [
      {
        "condition": "Innocent flow murmur",
        "likelihood": "high",
        "reasoning": "Crescendo-decrescendo pattern, young age, no syncope..."
      },
      {
        "condition": "Bicuspid aortic valve",
        "likelihood": "low-moderate",
        "reasoning": "Age-appropriate consideration, would need echo to rule out..."
      }
    ],
    "follow_up_questions": [
      "Does the murmur intensity change when the patient squats?",
      "Is there a family history of congenital heart defects?"
    ],
    "educational_explanation": "You're hearing a mid-systolic crescendo-decrescendo murmur...",
    "confidence_level": "moderate",
    "recommended_next_steps": ["Follow-up echocardiogram if symptoms develop"],
    "clinical_note_soap": {
      "subjective": "...",
      "objective": "...",
      "assessment": "...",
      "plan": "..."
    }
  }
  ```

### 6. Frontend Display

- **Input:** Gemini JSON response + spectrogram image + real-time waveform data
- **Output:** Dashboard showing:
  - Real-time audio waveform (canvas/WebSocket)
  - Annotated spectrogram with Gemini's visual observations highlighted
  - Patient symptom intake form
  - Gemini analysis panel (differential, reasoning, education)
  - Follow-up question prompts (interactive buttons/text input)
  - Session history sidebar

---

## Agentic Loop Flow

```
Round 1: capture audio → spectrogram + classifier → Gemini initial analysis
    ↓
Round 2: Gemini asks follow-up questions → clinician answers via UI
    ↓
Round 3: answers + original spectrogram + history → Gemini refined diagnosis
    ↓
Round 4+: education explanation + SOAP note generation + session saved
```

Each round appends to `conversation_history[]` which is sent with every subsequent Gemini call so the model has full context.

---

## Gemini System Prompt (Template)

```
You are AuscultAI, a clinical auscultation assistant. You receive:
1. A mel spectrogram image of a heart or lung sound recording
2. A local classifier's output with confidence scores
3. Patient demographics and reported symptoms
4. Any prior conversation history from this session

Your job:
- Analyze the spectrogram visually for patterns (murmur shape, timing, frequency bands, artifacts)
- Cross-reference with the classifier output and patient context
- Provide a ranked differential diagnosis with reasoning
- Generate 2-3 targeted follow-up questions to narrow the differential
- Explain your findings in educational language suitable for a medical student
- Flag any red flags or urgent findings prominently
- Output valid JSON matching the provided schema

You are a screening/educational tool, NOT a diagnostic device. Always recommend specialist follow-up for concerning findings. Include appropriate disclaimers.
```

---

## Directory Structure (Expected)

```
auscultai/
├── hardware/
│   └── mic_setup.md
├── audio/
│   ├── capture.py          # Record from I2S mic
│   ├── dsp.py              # Bandpass filter, noise reduction
│   └── spectrogram.py      # Mel spectrogram generation + PNG export
├── classifier/
│   ├── train.py            # Train CNN on PhysioNet data
│   ├── model.tflite        # Exported TFLite model
│   └── inference.py        # Run inference on spectrogram
├── gemini/
│   ├── client.py           # Gemini API wrapper
│   ├── prompts.py          # System prompt + prompt templates
│   └── agentic_loop.py     # Multi-round conversation manager
├── api/
│   └── server.py           # FastAPI/Flask backend serving frontend
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   │   ├── Waveform.jsx
│   │   │   ├── Spectrogram.jsx
│   │   │   ├── PatientForm.jsx
│   │   │   ├── AnalysisPanel.jsx
│   │   │   └── FollowUpQuestions.jsx
│   │   └── ...
│   └── package.json
├── data/
│   └── physionet/           # Training data (not committed, .gitignored)
├── claude.md                # This file
├── README.md
└── requirements.txt
```

---

## MVP vs Full Build

**MVP (achievable in 2 days):**
- Capture audio (or load pre-recorded .wav) → generate spectrogram PNG → send to Gemini with hardcoded patient context → display Gemini response in a basic HTML page

**Full build:**
- Real-time waveform, local classifier, agentic multi-round loop, touchscreen UI, SOAP note export, session persistence

---

## Important Notes

- All Gemini calls require internet. Cache responses and have pre-recorded demo as backup for venue WiFi issues.
- The local classifier is a **supporting signal**, not the primary value. If it underperforms, Gemini's visual reasoning on the spectrogram carries the demo.
- Frame everything as **educational/screening** — never claim diagnostic capability.
- PhysioNet datasets: CinC 2016 Challenge (heart sounds), ICBHI 2017 (lung sounds).
