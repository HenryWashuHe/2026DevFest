# AuscultAI — Architecture

## System Overview

```mermaid
flowchart TB
    subgraph Input["Input Layer"]
        MIC[USB Microphone / Uploaded WAV]
    end

    subgraph Edge["Edge Processing (Python)"]
        CAP[Audio Capture<br/>sounddevice, 44.1kHz]
        DSP[DSP<br/>Butterworth 20–2000 Hz<br/>Spectral Denoise]
        SPEC[Mel Spectrogram<br/>librosa → PNG]
        CNN[TFLite CNN<br/>PhysioNet CinC 2016]
    end

    subgraph Backend["FastAPI Backend"]
        API[REST + SSE Endpoints<br/>/api/record/stream<br/>/api/analyze<br/>/api/followup]
        STATE[(Session Store<br/>+ EventBus)]
    end

    subgraph Reasoning["Agentic Reasoning (LangGraph)"]
        GEMINI[Gemini Pro Vision<br/>Multi-round Loop]
    end

    subgraph UI["React Frontend (Vite)"]
        WAVE[Waveform]
        SVIEW[Spectrogram]
        FORM[Patient Form]
        PANEL[Analysis Panel]
        FU[Follow-up Questions]
    end

    MIC --> CAP --> DSP --> SPEC --> CNN
    SPEC --> API
    CNN --> API
    API <--> STATE
    API <--> GEMINI
    API --> UI
    FU -.clinician answers.-> API
```

## LangGraph Agentic Loop

```mermaid
stateDiagram-v2
    [*] --> intake
    intake --> preprocess: audio + patient ctx
    preprocess --> vision_analyze: spectrogram + classifier probs
    vision_analyze --> followup: initial differential
    followup --> clinician_input: 2–3 targeted questions
    clinician_input --> refine: answers appended to history
    refine --> router
    router --> followup: confidence < high<br/>rounds < 3
    router --> soap: confident or max rounds
    soap --> persist: SOAP + education
    persist --> [*]

    note right of vision_analyze
        Gemini receives:
        - spectrogram PNG
        - classifier JSON
        - patient context
        - conversation history
    end note
```

## Node Responsibilities

| Node | Input | Output |
|---|---|---|
| `preprocess` | raw audio, patient ctx | spectrogram PNG, classifier probs |
| `vision_analyze` | spectrogram + ctx | differential diagnosis v1 |
| `followup` | current differential | 2–3 targeted questions |
| `clinician_input` | UI answers | updated conversation history |
| `refine` | history + spectrogram | refined differential + confidence |
| `router` | confidence, round count | loop or exit |
| `soap` | final differential | SOAP note + educational explanation |
| `persist` | full state | session saved, SSE emitted |

**Shared state**: `audio, spectrogram_png, classifier_probs, patient_ctx, history[], differential, followups[], confidence, soap`
