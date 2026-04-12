# AuscultAI

Multimodal auscultation decision support — built for point-of-care clinicians and medical trainees. Capture a heart sound with a Raspberry Pi stethoscope, run it through a local DSP + CNN pipeline, and get an agentic differential diagnosis from Gemini 2.5 with visual reasoning on the spectrogram.

> DevFest WashU 2026 — Build with AI Hackathon (Healthcare track)

## What it does

1. **Capture** — 15s heart/lung audio from an I2S MEMS mic on a Raspberry Pi 5 (or upload a WAV).
2. **DSP** — Butterworth bandpass (20–2000 Hz), spectral-gating noise reduction, segmentation, feature extraction.
3. **Classify** — Local CNN (PhysioNet CinC 2016) produces normal/murmur/extrastole/artifact probabilities.
4. **Reason** — LangGraph multi-agent pipeline calls Gemini 2.5 Flash with the spectrogram image, classifier output, and patient context. Agents: audio-quality auditor, visual analyst, classifier critic, synthesizer, follow-up strategist, maneuver advisor.
5. **Interact** — Frontend streams agent progress via SSE, overlays bounding boxes on the spectrogram, syncs audio playback with findings (click a box → audio seeks).
6. **Agentic tool-use** — The maneuver advisor suggests a dynamic auscultation maneuver (Valsalva, handgrip, squat-to-stand, etc.) to discriminate between top differentials. Re-record post-maneuver; Gemini compares before/after spectrograms.

## Stack

| Layer | Tech |
|---|---|
| Audio / DSP | `sounddevice`, `scipy.signal`, `librosa` |
| Classifier | PyTorch CNN → ONNX |
| Agents | LangGraph + `langchain-google-genai` (Gemini 2.5 Flash) |
| API | FastAPI + SSE streaming |
| Frontend | React + Vite + Framer Motion |
| Hardware | Raspberry Pi 5 + INMP441 MEMS mic + stethoscope diaphragm |

## Run locally

```bash
# Backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
export GOOGLE_API_KEY=...
python3 -m uvicorn api.server:app --reload --port 8000

# Frontend
cd frontend && npm install && npm run dev  # http://localhost:5173
```

Sample WAVs live in `data/test_samples/` for quick testing.

## Layout

```
audio/       capture, DSP, spectrogram generation
classifier/  CNN training + ONNX inference
gemini/      LangGraph agents, prompts, maneuver comparison
api/         FastAPI server, SSE streaming, session state
frontend/    React app (waveform, spectrogram overlay, agent timeline)
hardware/    Pi + mic setup notes
data/        test samples (PhysioNet data gitignored)
```

## Disclaimer

Educational and screening tool. Not a diagnostic device. Always defer to specialist follow-up for concerning findings.
