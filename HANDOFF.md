# AuscultAI — Agent Handoff Document

**Last updated:** 2026-04-07 (evening session)
**Project:** WashU Build with AI Hackathon — Healthcare Track
**Status:** 3-view frontend rebuilt, interactive pipeline visualizer, report page with guided tour. Multiple UI iterations. **Age form bug persists despite multiple fix attempts.**

---

## What Works

### Full Pipeline (end-to-end)
Audio upload → DSP (bandpass + noise reduction) → Mel spectrogram PNG → Local CNN classifier + Gemini multi-agent analysis → SSE streaming to React → 3-page frontend (Input → Pipeline → Report).

Start backend: `cd /Users/apple/Documents/GitHub/2026DevFest && .venv/bin/uvicorn api.server:app --reload`
Start frontend: `cd frontend && npm run dev`

### Backend (`api/server.py`)
- `POST /api/analyze/stream` — SSE streaming with real-time agent progress. **Fixed:** now stores session immediately so `/api/spectrogram/{session_id}` works during streaming.
- `POST /api/analyze` — non-streaming fallback
- `POST /api/followup` — follow-up answers re-run pipeline with context
- `GET /api/spectrogram/{session_id}` — serves spectrogram PNG (cache-busted via `?t=` query param on frontend)
- `GET /api/sessions/{session_id}` — session state
- `GET /api/health` — health check
- Sessions stored in-memory (dict). Fine for demo, not production.

### LangGraph Multi-Agent Pipeline (`gemini/graph.py`)
5-node StateGraph: `prepare → analyst → reasoner → reviewer → synthesizer`

**SSE event timing fixed:** Backend now emits `started` for the first node immediately, then emits `completed` + `started` for the next node in sequence. Previously both events fired post-completion causing no live progress indication.

Conditional edge: if synthesizer confidence is "low" and round < 3, loops back to analyst.

Rate limiting: `AGENT_DELAY_SECONDS` env var (default 5s). Has `_invoke_with_retry()` with 3 retries for 429 errors.

Model: `gemini-2.5-flash`. Set `GEMINI_API_KEY` in `.env`.

### CNN Classifier (`classifier/`)
- **Accuracy: 96.2%** on test set (honest caveat: likely 80-90% real-world due to augmentation leakage between train/test splits)
- 5,940 samples (PhysioNet CinC 2016 + 5x augmentation on abnormal class)
- Architecture: 4x Conv2D + BatchNorm, GlobalAvgPool, Dense(64), sigmoid
- TFLite model at `classifier/heart_sound_classifier.tflite` (978 KB)

### RAG Knowledge Base (`knowledge/cardiology.py`)
- AHA/ACC 2020, Bates' 13th ed, Braunwald's 12th ed
- 6 cardiac conditions + lung sounds (ICBHI 2017)
- Injected into reasoner's prompt via `get_relevant_knowledge()`

### Frontend — 3-View Architecture (`frontend/src/`)
React + Vite. Builds clean. **Major rebuild during this session.**

**View 1: Input Page** (`App.jsx` view="input")
- Patient form with pill-style sex selector, location picker buttons, age input
- Drag-and-drop audio upload with file info display
- Validates age before submission

**View 2: Pipeline Page** (`App.jsx` view="analysis", `AnalysisView.jsx`)
- **Full-screen** dark canvas (`#0a0a0a`) with interactive pipeline visualizer
- 9-node graph showing full technical stack (not just 5 agents):
  - Audio Input, DSP Processing, Mel Spectrogram, CNN Classifier, 4 AI Agents, Knowledge Base
- Draggable nodes, pan, zoom (scroll wheel), dashed connection lines with data flow labels
- Click any node → **detail sidebar** with technical specs (model architecture, accuracy, data sources, libraries)
- Animated flowing particles on active connections
- Node type badges: DATA / PROCESS / MODEL / AGENT
- Floating "View Diagnostic Report" button when analysis completes

**View 3: Report Page** (`App.jsx` view="report", `ReportView.jsx`)
- Guided tour overlay (3-step onboarding on first visit)
- Hero card: confidence ring + primary finding
- Red flags banner
- Step-numbered sections:
  1. Spectrogram with annotated overlays
  2. Differential diagnosis (collapsible reasoning per condition)
  3. Evidence: CNN classifier bars + cognitive biases (rendered properly, not raw JSON) + missed conditions
  4. Educational explanation (markdown rendered via Prose component)
  5. Recommended next steps
  6. SOAP clinical note (collapsible, S/O/A/P letter badges)
  7. Follow-up questions

**Components (current):**
| Component | What it does |
|-----------|-------------|
| `App.jsx` | 3-view routing, SSE stream parsing, state management |
| `AnalysisView.jsx` | Pipeline page wrapper (full-screen dark canvas) |
| `PipelineVisualizer.jsx` | Interactive 9-node canvas with drag/pan/zoom, detail panel |
| `ReportView.jsx` | Guided report with collapsible sections, markdown rendering |
| `AnalysisPanel.jsx` | Radix tabs: Diagnosis / Evidence / SOAP / Raw (used in report) |
| `ConfidenceMeter.jsx` | Circular SVG gauge |
| `ClassifierBar.jsx` | CNN probability bars |
| `AnnotatedSpectrogram.jsx` | Spectrogram with overlay boxes, skeleton loader |
| `FollowUpQuestions.jsx` | Question cards with Yes/No/Unsure chips |
| `PatientForm.jsx` | Pill selectors, location picker, age input |
| `AudioUpload.jsx` | Drag-and-drop with file info display |

**Key dependencies:** framer-motion, @radix-ui/react-tabs, @radix-ui/react-collapsible (unused), @radix-ui/react-tooltip (unused), lucide-react

---

## What Does NOT Work / Known Issues

### CRITICAL — Must Fix

1. **Age is always sent as 0 to the backend.** Despite multiple fix attempts, the patient age is arriving at the backend as 0 even when the user types a different value. The form state (`patient.age`) appears to update correctly in React, the validation passes, and `Number(patient.age)` is appended to FormData, but the backend endpoint `age: int = 0` receives 0. **Root cause not yet identified.** Possible causes:
   - FormData serialization issue (number → string conversion edge case)
   - FastAPI form field parsing not reading the value correctly
   - The `type="number"` input may have browser-specific behavior
   - **This needs proper debugging with console.log on both frontend and backend.** Multiple blind fix attempts have failed.

2. **Spectrogram overlay coordinates are unreliable.** Gemini's bounding box coordinate accuracy on spectrograms is inconsistent. The `AnnotatedSpectrogram.jsx` renders whatever coordinates Gemini returns, but they often don't align with actual features. The overlay boxes may not appear at all if Gemini doesn't return `region` objects.

3. **No git commits exist.** Everything is untracked.

4. **No tests.** Zero unit tests, zero integration tests, zero E2E tests.

### Non-Critical

5. **SSE stream parsing is fragile.** Splits on `\n\n`, no reconnection logic, no timeout handling. Backend crash = frontend hangs.

6. **Follow-up streaming not implemented.** `handleFollowUp` uses the non-streaming `/api/followup` endpoint. Pipeline visualizer doesn't show during follow-ups.

7. **Light/dark mode inconsistency.** The pipeline page uses hardcoded dark theme (#0a0a0a). The input page uses CSS variables with `prefers-color-scheme: dark`. The report page uses CSS variables. These should be unified.

8. **Input page design still basic.** The patient form and upload area work but the overall input page layout needs more polish. The two-card grid is functional but not visually impressive.

9. **`gemini/agentic_loop.py`, `gemini/client.py`, `gemini/prompts.py`** are legacy/fallback code. Main pipeline uses `gemini/graph.py` exclusively.

10. **Audio recording from mic is untested.** All testing used pre-recorded WAV files.

11. **CORS is wide open** (`allow_origins=["*"]`).

12. **CNN data leakage concern** — augmented copies may leak between train/test splits. Real accuracy likely 80-90%.

---

## What Changed This Session (Apr 7 evening)

### Backend Fixes
- **Session storage during streaming** (`server.py`): Streaming endpoint now stores `SessionState` before pipeline runs so `/api/spectrogram/{session_id}` works immediately
- **SSE event timing** (`graph.py`): Rewrote `run_diagnosis_streaming()` to emit `started` before each node runs and `completed` after, instead of both post-completion

### Frontend — Complete Rebuild
- **3-view architecture**: Input → Pipeline → Report with framer-motion page transitions
- **PipelineVisualizer.jsx**: Rebuilt 3 times:
  1. First: n8n-style horizontal flow with cards
  2. Second: Interactive canvas with 5 draggable nodes
  3. Third (current): 9-node technical pipeline with detail sidebar
- **ReportView.jsx**: New component with guided tour, collapsible sections, markdown rendering, proper bias display (not JSON), SOAP with letter badges
- **AnalysisView.jsx**: Pipeline-only full-screen view with floating report button
- **PatientForm.jsx**: Redesigned with pill selectors, location picker buttons
- **AudioUpload.jsx**: Redesigned with file info card, drag-over state
- **App.css**: Complete overhaul — new pipeline canvas styles, report styles, form styles (~1600 lines)

### Bug Fix Attempts (some successful, some not)
- ✅ Session not stored during streaming → fixed
- ✅ SSE events fired post-completion → fixed timing
- ✅ Spectrogram gated behind `pipelineDone` → now shows immediately
- ✅ UI clutter (nav dots, scroll cues, etc.) → removed
- ❌ Age always 0 → **NOT FIXED** despite 4 attempts. Needs real debugging.

---

## File Map

```
auscultai/
├── api/
│   └── server.py              # FastAPI backend (6 endpoints)
├── audio/
│   ├── capture.py             # load_wav(), record_audio()
│   ├── dsp.py                 # bandpass_filter(), spectral_gate(), process_audio()
│   └── spectrogram.py         # audio_to_spectrogram_image()
├── classifier/
│   ├── train.py               # CNN training script
│   ├── inference.py           # HeartSoundClassifier class (TFLite)
│   ├── heart_sound_classifier.tflite  # Trained model (978 KB)
│   └── model_metadata.json    # Model metadata
├── gemini/
│   ├── agents.py              # System prompts for all 5 agents
│   ├── graph.py               # LangGraph StateGraph (main pipeline)
│   ├── events.py              # EventBus for SSE streaming
│   ├── client.py              # Legacy fallback
│   ├── agentic_loop.py        # Legacy fallback
│   └── prompts.py             # May be stale
├── knowledge/
│   └── cardiology.py          # RAG knowledge base
├── frontend/
│   ├── src/
│   │   ├── App.jsx            # 3-view routing, SSE parsing, state
│   │   ├── App.css            # All styles (~1600 lines)
│   │   └── components/
│   │       ├── AnalysisView.jsx       # Pipeline page (full-screen dark)
│   │       ├── ReportView.jsx         # Guided diagnostic report
│   │       ├── PipelineVisualizer.jsx # Interactive 9-node canvas
│   │       ├── AnalysisPanel.jsx      # Tabs: Diagnosis/Evidence/SOAP/Raw
│   │       ├── AnnotatedSpectrogram.jsx # Spectrogram with overlays
│   │       ├── ConfidenceMeter.jsx    # SVG circular gauge
│   │       ├── ClassifierBar.jsx      # CNN probability bars
│   │       ├── FollowUpQuestions.jsx  # Question cards with chips
│   │       ├── PatientForm.jsx        # Pills, location picker
│   │       └── AudioUpload.jsx        # Drag-and-drop upload
│   └── package.json
├── data/
│   └── physionet/             # Training data (gitignored)
├── CLAUDE.md                  # Project spec
├── HANDOFF.md                 # This file
├── requirements.txt           # Python deps
└── .env                       # GEMINI_API_KEY (not committed)
```

---

## Environment Setup

```bash
# Python (use existing venv)
cd /Users/apple/Documents/GitHub/2026DevFest
source .venv/bin/activate
pip install -r requirements.txt

# Frontend
cd frontend
npm install

# Environment variables
echo "GEMINI_API_KEY=your-key-here" > .env

# Run
# Terminal 1: .venv/bin/uvicorn api.server:app --reload --port 8000
# Terminal 2: cd frontend && npm run dev
```

Python 3.11, Node 18+. macOS ARM (Apple Silicon). TensorFlow 2.21.0.

---

## What Should Be Done Next

### CRITICAL (before anything else)
1. **Fix the age bug.** Add `console.log` in `handleAnalyze` to print `patient.age` before FormData append. Add `print(f"AGE RECEIVED: {age}")` in the backend endpoint. Trace where the value is lost. This has been attempted 4 times without success — it needs actual runtime debugging, not code guessing.

### High Priority (before demo)
2. **Initial git commit** — stage everything, create proper .gitignore
3. **Test with real audio** — different WAV files to verify spectrograms look different
4. **Pre-record demo backup** — cache a known-good Gemini response for demo
5. **Unify light/dark mode** — pipeline page is hardcoded dark, other pages use CSS variables. Should be consistent.
6. **Polish input page** — layout is functional but basic compared to pipeline and report pages

### Medium Priority
7. **Follow-up round streaming** — wire through SSE instead of non-streaming endpoint
8. **Add error recovery to SSE** — timeout, reconnect, error state reset
9. **Clean up legacy files** — `gemini/client.py`, `gemini/agentic_loop.py`, `gemini/prompts.py`
10. **Fix CNN train/test leakage** — split by recording ID before augmentation

### Low Priority
11. **Raspberry Pi deployment** — test on actual hardware
12. **Session persistence** — SQLite instead of in-memory dict
13. **Export functionality** — PDF/JSON export
14. **Accessibility** — keyboard nav, ARIA
15. **Tests** — at minimum, test DSP pipeline with a known WAV

---

## Key Decisions Made (and why)

- **Gemini 2.5 Flash** over Pro: rate limits on free tier (15 RPM), Flash is faster for 5 sequential agent calls
- **ai-edge-litert** over tflite-runtime: tflite-runtime doesn't ship wheels for Python 3.11 macOS ARM
- **Blinded analyst pattern**: Analyst sees ONLY spectrogram, no demographics. Prevents confirmation bias.
- **3-view architecture**: Input → Pipeline → Report. Pipeline is full-screen dark canvas for visual impact. Report is separate guided page to avoid overwhelming users.
- **9-node pipeline visualization**: Shows full technical stack (audio → DSP → spectrogram → CNN → 4 agents + RAG), not just the 5 LangGraph nodes. Each node has clickable detail panel with model specs. Good for impressing judges.
- **Collapsible report sections**: Diagnosis reasoning, SOAP note, etc. are collapsed by default to avoid text overload. Users expand what they want.
- **Interactive canvas**: Drag nodes, pan, zoom. Supabase-style dark aesthetic. More impressive for demo than a static diagram.
- **No Followup Strategist agent**: `FOLLOWUP_STRATEGIST` prompt exists in agents.py but is not wired into the graph. Synthesizer generates follow-ups directly.
