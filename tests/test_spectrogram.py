"""Tests for spectrogram generation module."""

import tempfile
from pathlib import Path

import numpy as np
import pytest

from audio.spectrogram import (
    audio_to_spectrogram_image,
    generate_mel_spectrogram,
    save_spectrogram_image,
)


@pytest.fixture
def test_audio():
    """1-second 440 Hz sine wave."""
    sr = 22050
    t = np.linspace(0, 1.0, sr, endpoint=False)
    audio = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    return audio, sr


class TestGenerateMelSpectrogram:
    def test_output_shape(self, test_audio):
        audio, sr = test_audio
        mel = generate_mel_spectrogram(audio, sr)
        assert mel.ndim == 2
        assert mel.shape[0] > 0  # n_mels
        assert mel.shape[1] > 0  # time frames

    def test_values_in_db_range(self, test_audio):
        audio, sr = test_audio
        mel = generate_mel_spectrogram(audio, sr)
        # dB values should be <= 0 (ref=np.max means max is 0 dB)
        assert mel.max() == pytest.approx(0.0, abs=0.1)
        assert mel.min() < -10  # should have some dynamic range

    def test_low_sample_rate_clamping(self):
        sr = 4000
        audio = np.random.randn(sr).astype(np.float32)
        mel = generate_mel_spectrogram(audio, sr)
        assert mel.ndim == 2
        assert mel.shape[0] > 0


class TestSaveSpectrogramImage:
    def test_creates_png_file(self, test_audio):
        audio, sr = test_audio
        mel = generate_mel_spectrogram(audio, sr)
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = str(Path(tmpdir) / "test_spec.png")
            result_path = save_spectrogram_image(mel, sr, output_path)
            assert Path(result_path).exists()
            assert Path(result_path).stat().st_size > 0

    def test_creates_parent_directories(self, test_audio):
        audio, sr = test_audio
        mel = generate_mel_spectrogram(audio, sr)
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = str(Path(tmpdir) / "nested" / "dir" / "spec.png")
            result_path = save_spectrogram_image(mel, sr, output_path)
            assert Path(result_path).exists()


class TestAudioToSpectrogramImage:
    def test_end_to_end(self, test_audio):
        audio, sr = test_audio
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = str(Path(tmpdir) / "test.png")
            mel_db, image_path = audio_to_spectrogram_image(audio, sr, output_path)
            assert mel_db.ndim == 2
            assert Path(image_path).exists()
            assert Path(image_path).stat().st_size > 1000  # should be a real image
