"""Tests for audio DSP pipeline — bandpass filter, spectral gating, end-to-end."""

import numpy as np
import pytest

from audio.dsp import bandpass_filter, process_audio, spectral_gate


@pytest.fixture
def sine_wave():
    """Generate a 1-second sine wave at 440 Hz, 44100 Hz sample rate."""
    sr = 44100
    t = np.linspace(0, 1.0, sr, endpoint=False)
    audio = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    return audio, sr


@pytest.fixture
def mixed_signal():
    """Signal with in-band (200 Hz) and out-of-band (5000 Hz) components."""
    sr = 44100
    t = np.linspace(0, 1.0, sr, endpoint=False)
    in_band = 0.5 * np.sin(2 * np.pi * 200 * t)
    out_of_band = 0.5 * np.sin(2 * np.pi * 5000 * t)
    audio = (in_band + out_of_band).astype(np.float32)
    return audio, sr


class TestBandpassFilter:
    def test_output_shape_matches_input(self, sine_wave):
        audio, sr = sine_wave
        filtered = bandpass_filter(audio, sr)
        assert filtered.shape == audio.shape

    def test_output_dtype_float32(self, sine_wave):
        audio, sr = sine_wave
        filtered = bandpass_filter(audio, sr)
        assert filtered.dtype == np.float32

    def test_preserves_in_band_signal(self, sine_wave):
        audio, sr = sine_wave
        filtered = bandpass_filter(audio, sr)
        # 440 Hz is within 20-2000 Hz band, should preserve most energy
        original_rms = np.sqrt(np.mean(audio**2))
        filtered_rms = np.sqrt(np.mean(filtered**2))
        assert filtered_rms > 0.3 * original_rms

    def test_attenuates_out_of_band(self, mixed_signal):
        audio, sr = mixed_signal
        filtered = bandpass_filter(audio, sr, low_freq=20.0, high_freq=2000.0)
        # Use FFT to check that 5000 Hz component is attenuated
        fft = np.abs(np.fft.rfft(filtered))
        freqs = np.fft.rfftfreq(len(filtered), 1.0 / sr)
        idx_5k = np.argmin(np.abs(freqs - 5000))
        idx_200 = np.argmin(np.abs(freqs - 200))
        assert fft[idx_5k] < fft[idx_200] * 0.1

    def test_handles_short_audio(self):
        audio = np.random.randn(1000).astype(np.float32)
        filtered = bandpass_filter(audio, 44100)
        assert filtered.shape == audio.shape


class TestSpectralGate:
    def test_output_shape_matches_input(self, sine_wave):
        audio, sr = sine_wave
        gated = spectral_gate(audio)
        assert gated.shape == audio.shape

    def test_output_dtype_float32(self, sine_wave):
        audio, sr = sine_wave
        gated = spectral_gate(audio)
        assert gated.dtype == np.float32

    def test_does_not_amplify_signal(self, sine_wave):
        audio, sr = sine_wave
        gated = spectral_gate(audio)
        # Spectral gating should not increase overall energy
        original_rms = np.sqrt(np.mean(audio**2))
        gated_rms = np.sqrt(np.mean(gated**2))
        assert gated_rms <= original_rms * 1.1  # allow 10% tolerance


class TestProcessAudio:
    def test_end_to_end_pipeline(self, sine_wave):
        audio, sr = sine_wave
        result = process_audio(audio, sr)
        assert result.shape == audio.shape
        assert result.dtype == np.float32

    def test_not_all_zeros(self, sine_wave):
        audio, sr = sine_wave
        result = process_audio(audio, sr)
        assert np.any(result != 0)
