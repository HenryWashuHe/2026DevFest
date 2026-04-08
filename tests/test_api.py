"""Tests for FastAPI backend endpoints."""

import io
import tempfile
from pathlib import Path

import numpy as np
import pytest
import scipy.io.wavfile as wavfile
from httpx import ASGITransport, AsyncClient

from api.server import app


@pytest.fixture
def sample_wav():
    """Create a temporary WAV file with a sine wave."""
    sr = 22050
    duration = 3.0
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    audio = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)

    tmpfile = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    wavfile.write(tmpfile.name, sr, (audio * 32767).astype(np.int16))
    yield tmpfile.name
    Path(tmpfile.name).unlink(missing_ok=True)


@pytest.fixture
def wav_bytes(sample_wav):
    """Read WAV file as bytes."""
    return Path(sample_wav).read_bytes()


@pytest.mark.asyncio
async def test_health_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "AuscultAI"


@pytest.mark.asyncio
async def test_analyze_endpoint_requires_audio():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/analyze")
    assert response.status_code == 422  # validation error


@pytest.mark.asyncio
async def test_session_not_found():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/sessions/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_spectrogram_not_found():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/spectrogram/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_followup_invalid_session():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/followup",
            json={
                "session_id": "00000000-0000-0000-0000-000000000000",
                "answers": {"q1": "yes"},
            },
        )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_followup_invalid_session_id_format():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/followup",
            json={
                "session_id": "not-a-uuid",
                "answers": {"q1": "yes"},
            },
        )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_analyze_stream_rejects_empty_file():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/analyze/stream",
            files={"audio_file": ("test.wav", b"", "audio/wav")},
            data={"age": "25", "sex": "male"},
        )
    assert response.status_code == 400
