"""Tests for the TFLite heart sound classifier."""

import numpy as np
import pytest

from classifier.inference import HeartSoundClassifier


@pytest.fixture(scope="module")
def classifier():
    """Load classifier once for all tests in this module."""
    return HeartSoundClassifier()


@pytest.fixture
def synthetic_audio():
    """5 seconds of synthetic audio at 22050 Hz."""
    sr = 22050
    duration = 5.0
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    audio = (0.3 * np.sin(2 * np.pi * 100 * t)).astype(np.float32)
    return audio, sr


class TestHeartSoundClassifier:
    def test_loads_model(self, classifier):
        assert classifier._backend in ("onnx", "tflite")
        assert len(classifier.classes) > 0

    def test_metadata_loaded(self, classifier):
        assert classifier.n_mels > 0
        assert classifier.sample_rate > 0
        assert classifier.duration > 0

    def test_preprocess_shape(self, classifier, synthetic_audio):
        audio, sr = synthetic_audio
        preprocessed = classifier.preprocess(audio, sr)
        assert preprocessed.ndim == 4  # (batch, mels, time, channels)
        assert preprocessed.shape[0] == 1
        assert preprocessed.dtype == np.float32

    def test_preprocess_normalized(self, classifier, synthetic_audio):
        audio, sr = synthetic_audio
        preprocessed = classifier.preprocess(audio, sr)
        assert preprocessed.min() >= 0.0
        assert preprocessed.max() <= 1.0 + 1e-6

    def test_predict_returns_expected_keys(self, classifier, synthetic_audio):
        audio, sr = synthetic_audio
        result = classifier.predict(audio, sr)
        assert "probabilities" in result
        assert "prediction" in result
        assert "confidence" in result
        assert "normal" in result["probabilities"]
        assert "abnormal" in result["probabilities"]

    def test_probabilities_sum_to_one(self, classifier, synthetic_audio):
        audio, sr = synthetic_audio
        result = classifier.predict(audio, sr)
        total = sum(result["probabilities"].values())
        assert total == pytest.approx(1.0, abs=0.01)

    def test_confidence_range(self, classifier, synthetic_audio):
        audio, sr = synthetic_audio
        result = classifier.predict(audio, sr)
        assert 0.0 <= result["confidence"] <= 1.0

    def test_prediction_is_valid_class(self, classifier, synthetic_audio):
        audio, sr = synthetic_audio
        result = classifier.predict(audio, sr)
        assert result["prediction"] in ("normal", "abnormal")

    def test_predict_segments(self, classifier):
        sr = 22050
        audio = np.random.randn(sr * 15).astype(np.float32) * 0.1
        result = classifier.predict_segments(audio, sr, segment_duration=5.0)
        assert "n_segments" in result
        assert result["n_segments"] >= 1
        assert "segment_results" in result
        assert len(result["segment_results"]) == result["n_segments"]

    def test_handles_short_audio(self, classifier):
        sr = 22050
        audio = np.random.randn(sr).astype(np.float32) * 0.1  # 1 second
        result = classifier.predict(audio, sr)
        assert "prediction" in result

    def test_handles_different_sample_rate(self, classifier):
        sr = 44100  # different from training rate
        audio = np.random.randn(sr * 3).astype(np.float32) * 0.1
        result = classifier.predict(audio, sr)
        assert "prediction" in result
