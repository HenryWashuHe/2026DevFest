"""FastAPI backend — ties together audio → DSP → spectrogram → LangGraph multi-agent pipeline."""

import asyncio
import logging
import os
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("auscultai")

from contextlib import asynccontextmanager

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator

from audio.capture import load_wav, record_audio, save_wav
from audio.dsp import process_audio
from audio.spectrogram import audio_to_spectrogram_image
from audio.features import extract_features
from gemini.events import EventBus
from gemini.graph import run_diagnosis, run_diagnosis_streaming, run_maneuver_comparison


@asynccontextmanager
async def lifespan(application):
    """Start background tasks on startup, clean up on shutdown."""
    cleanup_task = asyncio.create_task(_cleanup_expired_sessions())
    yield
    cleanup_task.cancel()


app = FastAPI(title="AuscultAI", version="0.1.0", lifespan=lifespan)

ALLOWED_ORIGINS = os.getenv(
    "CORS_ORIGINS", "http://localhost:5174,http://localhost:5173,http://localhost:4173,http://54.243.27.55:8000,http://54.243.27.55"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)

# Max upload size: 50 MB
MAX_AUDIO_SIZE = 50 * 1024 * 1024
ALLOWED_AUDIO_TYPES = {"audio/wav", "audio/x-wav", "audio/wave", "audio/mpeg", "application/octet-stream"}


SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "1800"))  # 30 min default


@dataclass
class SessionState:
    """Tracks session state for follow-up rounds."""

    patient_context: dict
    spectrogram_path: str
    conversation_history: list[dict] = field(default_factory=list)
    round_count: int = 0
    latest_analysis: dict | None = None
    created_at: float = field(default_factory=time.time)
    last_accessed: float = field(default_factory=time.time)
    # Maneuver comparison state
    baseline_features: dict = field(default_factory=dict)
    maneuver_spectrogram_path: str | None = None
    maneuver_audio_path: str | None = None
    maneuver_comparison: dict | None = None

    def touch(self):
        self.last_accessed = time.time()

    @property
    def is_expired(self) -> bool:
        return (time.time() - self.last_accessed) > SESSION_TTL_SECONDS


# In-memory session store
sessions: dict[str, SessionState] = {}

SPECTROGRAM_DIR = Path(tempfile.gettempdir()) / "auscultai_spectrograms"
SPECTROGRAM_DIR.mkdir(exist_ok=True)


async def _cleanup_expired_sessions():
    """Background task: evict expired sessions and their temp files."""
    while True:
        await asyncio.sleep(300)  # run every 5 min
        expired = [sid for sid, s in sessions.items() if s.is_expired]
        for sid in expired:
            session = sessions.pop(sid, None)
            if session:
                # Clean up spectrogram and audio temp files
                for suffix in ("_spec.png", ".wav"):
                    path = Path(session.spectrogram_path.replace("_spec.png", suffix))
                    path.unlink(missing_ok=True)
                logger.info("Evicted expired session %s", sid)
        if expired:
            logger.info("Cleaned up %d expired sessions", len(expired))




class FollowUpRequest(BaseModel):
    session_id: str
    answers: dict[str, str]

    @field_validator("session_id")
    @classmethod
    def validate_session_id(cls, v: str) -> str:
        try:
            uuid.UUID(v)
        except ValueError as err:
            raise ValueError("Invalid session ID format") from err
        return v


def _get_session(session_id: str) -> SessionState:
    """Look up session by ID, touch it, or raise 404."""
    session = sessions.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.is_expired:
        sessions.pop(session_id, None)
        raise HTTPException(status_code=404, detail="Session expired")
    session.touch()
    return session


async def _validate_and_save_audio(audio_file: UploadFile, session_id: str) -> Path:
    """Validate audio upload and save to temp directory."""
    if audio_file.content_type and audio_file.content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported audio format: {audio_file.content_type}")

    content = await audio_file.read()
    if len(content) > MAX_AUDIO_SIZE:
        raise HTTPException(status_code=400, detail="Audio file too large (max 50 MB)")
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Audio file is empty")

    audio_temp = SPECTROGRAM_DIR / f"{session_id}.wav"
    audio_temp.write_bytes(content)
    return audio_temp


def _process_audio_file(audio_path: str) -> tuple:
    """Run the audio DSP pipeline and return (image_path, patient_duration)."""
    audio, sample_rate = load_wav(audio_path)
    duration = len(audio) / sample_rate
    logger.info("Audio loaded: %.1fs at %dHz (%d samples)", duration, sample_rate, len(audio))
    filtered_audio = process_audio(audio, sample_rate)
    spectrogram_path = audio_path.replace(".wav", "_spec.png")
    _, image_path = audio_to_spectrogram_image(
        filtered_audio, sample_rate, spectrogram_path
    )
    logger.info("Spectrogram saved: %s", image_path)
    return image_path, duration


def _parse_patient_ctx(
    age: int, sex: str, symptoms: str, medical_history: str,
    auscultation_location: str, duration: float,
) -> dict:
    return {
        "age": age,
        "sex": sex,
        "symptoms": [s.strip() for s in symptoms.split(",") if s.strip()],
        "medical_history": [s.strip() for s in medical_history.split(",") if s.strip()],
        "auscultation_location": auscultation_location,
        "recording_duration_seconds": duration,
    }


@app.post("/api/analyze")
async def analyze(
    audio_file: UploadFile = File(...),
    age: int = Form(0),
    sex: str = Form("unknown"),
    symptoms: str = Form(""),
    medical_history: str = Form(""),
    auscultation_location: str = Form("not specified"),
):
    """Upload audio file → run full multi-agent pipeline → return analysis."""
    session_id = str(uuid.uuid4())
    audio_temp = await _validate_and_save_audio(audio_file, session_id)

    try:
        image_path, duration = _process_audio_file(str(audio_temp))
        patient_ctx = _parse_patient_ctx(
            age, sex, symptoms, medical_history, auscultation_location, duration
        )

        result = await run_diagnosis(
            spectrogram_path=image_path,
            patient_context=patient_ctx,
        )

        session = SessionState(
            patient_context=patient_ctx,
            spectrogram_path=image_path,
            round_count=result.get("round_number", 1),
            latest_analysis=result.get("analysis"),
            conversation_history=[{"round": 1, "result": result}],
        )
        sessions[session_id] = session

        return {
            "success": True,
            "session_id": session_id,
            "round": session.round_count,
            "analysis": result.get("analysis", {}),
            "agent_details": {
                "classifier_result": result.get("classifier_result", {}),
                "analyst_findings": result.get("analyst_findings", {}),
                "reviewer_feedback": result.get("reviewer_feedback", {}),
            },
            "confidence": result.get("confidence", "low"),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/api/analyze/stream")
async def analyze_stream(
    audio_file: UploadFile = File(...),
    age: int = Form(0),
    sex: str = Form("unknown"),
    symptoms: str = Form(""),
    medical_history: str = Form(""),
    auscultation_location: str = Form("not specified"),
):
    """Upload audio → stream real-time agent progress via SSE."""
    session_id = str(uuid.uuid4())
    audio_temp = await _validate_and_save_audio(audio_file, session_id)

    image_path, duration = _process_audio_file(str(audio_temp))
    patient_ctx = _parse_patient_ctx(
        age, sex, symptoms, medical_history, auscultation_location, duration
    )

    # Store session immediately so /api/spectrogram/{session_id} works
    session = SessionState(
        patient_context=patient_ctx,
        spectrogram_path=image_path,
    )
    sessions[session_id] = session

    event_bus = EventBus()

    async def run_pipeline():
        try:
            await run_diagnosis_streaming(
                event_bus=event_bus,
                spectrogram_path=image_path,
                patient_context=patient_ctx,
            )
        except Exception as e:
            await event_bus.error(str(e))

    # Launch pipeline in background, stream events to client
    asyncio.create_task(run_pipeline())

    async def event_generator():
        import json
        yield f"data: {json.dumps({'agent': 'pipeline', 'status': 'init', 'message': 'Pipeline started', 'data': {'session_id': session_id}})}\n\n"

        async for sse_data in event_bus.stream():
            yield sse_data

        # Persist final result into session after stream completes
        final = event_bus.final_result
        if final:
            session.round_count = final.get("round_number", 1)
            session.latest_analysis = final.get("analysis")
            session.conversation_history = [{"round": 1, "result": final}]
            session.baseline_features = final.get("audio_features", {})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/record/stream")
async def record_stream(
    age: int = Form(0),
    sex: str = Form("unknown"),
    symptoms: str = Form(""),
    medical_history: str = Form(""),
    auscultation_location: str = Form("not specified"),
    duration: int = Form(15),
):
    """Record live audio from mic → run full pipeline → stream SSE events."""
    session_id = str(uuid.uuid4())
    event_bus = EventBus()

    async def run_pipeline():
        try:
            await event_bus.emit(
                agent="recording",
                status="started",
                message=f"Recording {duration}s from microphone — place stethoscope on chest now...",
                data={"duration": duration},
            )

            loop = asyncio.get_event_loop()
            audio, sample_rate = await loop.run_in_executor(
                None, lambda: record_audio(duration=duration)
            )

            audio_temp = SPECTROGRAM_DIR / f"{session_id}.wav"
            save_wav(str(audio_temp), audio, sample_rate)
            logger.info("Live recording saved: %s", audio_temp)

            await event_bus.emit(
                agent="recording",
                status="completed",
                message="Recording complete. Processing audio...",
            )

            image_path, dur = _process_audio_file(str(audio_temp))
            patient_ctx = _parse_patient_ctx(
                age, sex, symptoms, medical_history, auscultation_location, dur
            )

            session = SessionState(patient_context=patient_ctx, spectrogram_path=image_path)
            sessions[session_id] = session

            await run_diagnosis_streaming(
                event_bus=event_bus,
                spectrogram_path=image_path,
                patient_context=patient_ctx,
            )
        except Exception as e:
            logger.exception("Record pipeline error")
            await event_bus.error(str(e))

    asyncio.create_task(run_pipeline())

    async def event_generator():
        import json
        yield f"data: {json.dumps({'agent': 'pipeline', 'status': 'init', 'message': 'Recording started', 'data': {'session_id': session_id}})}\n\n"
        async for sse_data in event_bus.stream():
            yield sse_data

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/followup")
async def followup(request: FollowUpRequest):
    """Send follow-up answers → re-run multi-agent pipeline with new context."""
    session = _get_session(request.session_id)

    try:
        result = await run_diagnosis(
            spectrogram_path=session.spectrogram_path,
            patient_context=session.patient_context,
            conversation_history=session.conversation_history,
            followup_answers=request.answers,
        )

        session.round_count = result.get("round_number", session.round_count + 1)
        session.latest_analysis = result.get("analysis")
        session.conversation_history.append(
            {"round": session.round_count, "answers": request.answers, "result": result}
        )

        return {
            "success": True,
            "session_id": request.session_id,
            "round": session.round_count,
            "analysis": result.get("analysis", {}),
            "agent_details": {
                "classifier_result": result.get("classifier_result", {}),
                "analyst_findings": result.get("analyst_findings", {}),
                "reviewer_feedback": result.get("reviewer_feedback", {}),
            },
            "confidence": result.get("confidence", "low"),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/api/followup/stream")
async def followup_stream(request: FollowUpRequest):
    """Send follow-up answers → stream re-analysis via SSE."""
    session = _get_session(request.session_id)

    event_bus = EventBus()

    async def run_pipeline():
        try:
            await run_diagnosis_streaming(
                event_bus=event_bus,
                spectrogram_path=session.spectrogram_path,
                patient_context=session.patient_context,
                conversation_history=session.conversation_history,
                followup_answers=request.answers,
            )
        except Exception as e:
            await event_bus.error(str(e))

    asyncio.create_task(run_pipeline())

    async def event_generator():
        import json
        yield f"data: {json.dumps({'agent': 'pipeline', 'status': 'init', 'message': 'Follow-up analysis started', 'data': {'session_id': request.session_id}})}\n\n"
        async for sse_data in event_bus.stream():
            yield sse_data

        # Persist final result into session after stream completes
        final = event_bus.final_result
        if final:
            session.round_count = final.get("round_number", session.round_count + 1)
            session.latest_analysis = final.get("analysis")
            session.conversation_history.append(
                {"round": session.round_count, "answers": request.answers, "result": final}
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/maneuver")
async def maneuver_compare(
    audio_file: UploadFile = File(...),
    session_id: str = Form(...),
    maneuver_id: str = Form(...),
):
    """Upload a post-maneuver recording; compare it against the baseline via Gemini."""
    try:
        uuid.UUID(session_id)
    except ValueError as err:
        raise HTTPException(status_code=400, detail="Invalid session ID format") from err

    session = _get_session(session_id)

    # Find the suggested maneuver metadata from the latest analysis
    suggestions = (session.latest_analysis or {}).get("suggested_maneuvers", []) or []
    maneuver = next((m for m in suggestions if m.get("id") == maneuver_id), None)
    if maneuver is None:
        raise HTTPException(status_code=400, detail=f"Unknown maneuver id: {maneuver_id}")

    # Save the post-maneuver audio to a distinct path
    content = await audio_file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Audio file is empty")
    if len(content) > MAX_AUDIO_SIZE:
        raise HTTPException(status_code=400, detail="Audio file too large (max 50 MB)")

    maneuver_audio_path = SPECTROGRAM_DIR / f"{session_id}_maneuver_{maneuver_id}.wav"
    maneuver_audio_path.write_bytes(content)

    try:
        # Run the same DSP pipeline on the new audio
        audio, sample_rate = load_wav(str(maneuver_audio_path))
        filtered_audio = process_audio(audio, sample_rate)
        maneuver_spec_path = str(maneuver_audio_path).replace(".wav", "_spec.png")
        _, maneuver_spec_path = audio_to_spectrogram_image(
            filtered_audio, sample_rate, maneuver_spec_path
        )
        post_features = extract_features(filtered_audio, sample_rate)

        # Run comparison via Gemini
        current_dx = (session.latest_analysis or {}).get("differential_diagnosis", [])
        comparison = await run_maneuver_comparison(
            baseline_spectrogram_path=session.spectrogram_path,
            post_spectrogram_path=maneuver_spec_path,
            maneuver=maneuver,
            baseline_features=session.baseline_features,
            post_features=post_features,
            current_differential=current_dx,
        )

        session.maneuver_spectrogram_path = maneuver_spec_path
        session.maneuver_audio_path = str(maneuver_audio_path)
        session.maneuver_comparison = comparison
        session.touch()

        return {
            "success": True,
            "session_id": session_id,
            "maneuver": maneuver,
            "comparison": comparison,
        }
    except Exception as e:
        logger.exception("Maneuver comparison failed")
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/api/maneuver/spectrogram/{session_id}")
async def get_maneuver_spectrogram(session_id: str):
    """Serve the post-maneuver spectrogram."""
    session = _get_session(session_id)
    if not session.maneuver_spectrogram_path:
        raise HTTPException(status_code=404, detail="No maneuver recording yet")
    path = Path(session.maneuver_spectrogram_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Maneuver spectrogram not found")
    return FileResponse(str(path), media_type="image/png")


@app.get("/api/maneuver/audio/{session_id}")
async def get_maneuver_audio(session_id: str):
    """Serve the post-maneuver audio."""
    session = _get_session(session_id)
    if not session.maneuver_audio_path:
        raise HTTPException(status_code=404, detail="No maneuver recording yet")
    path = Path(session.maneuver_audio_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Maneuver audio not found")
    return FileResponse(str(path), media_type="audio/wav")


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    """Get current state of a diagnostic session."""
    session = _get_session(session_id)

    return {
        "success": True,
        "session_id": session_id,
        "round_count": session.round_count,
        "patient_context": session.patient_context,
        "latest_analysis": session.latest_analysis,
        "history_length": len(session.conversation_history),
    }


@app.get("/api/spectrogram/{session_id}")
async def get_spectrogram(session_id: str):
    """Serve the spectrogram PNG for a session."""
    session = _get_session(session_id)

    spec_path = Path(session.spectrogram_path)
    if not spec_path.exists():
        raise HTTPException(status_code=404, detail="Spectrogram not found")

    return FileResponse(str(spec_path), media_type="image/png")


@app.get("/api/audio/{session_id}")
async def get_audio(session_id: str):
    """Serve the raw WAV recording for a session (enables UI playback synced with spectrogram)."""
    session = _get_session(session_id)

    audio_path = Path(session.spectrogram_path.replace("_spec.png", ".wav"))
    if not audio_path.exists():
        raise HTTPException(status_code=404, detail="Audio not found")

    return FileResponse(str(audio_path), media_type="audio/wav")


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "AuscultAI"}


# --- Serve frontend static build ---
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"

if FRONTEND_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="static")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        """Serve the React SPA for any non-API route."""
        index = FRONTEND_DIST / "index.html"
        return HTMLResponse(index.read_text())
