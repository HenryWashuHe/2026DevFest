"""DSP module — bandpass filtering and noise reduction for auscultation audio."""

import numpy as np
from scipy.signal import butter, sosfilt


def bandpass_filter(
    audio: np.ndarray,
    sample_rate: int,
    low_freq: float = 20.0,
    high_freq: float = 2000.0,
    order: int = 4,
) -> np.ndarray:
    """Apply Butterworth bandpass filter.

    Isolates heart/lung sound frequencies (20-2000 Hz).
    """
    nyquist = sample_rate / 2.0
    low = low_freq / nyquist
    high = min(high_freq, nyquist * 0.95) / nyquist
    sos = butter(order, [low, high], btype="band", output="sos")
    return sosfilt(sos, audio).astype(np.float32)


def spectral_gate(
    audio: np.ndarray,
    threshold_factor: float = 1.5,
    n_fft: int = 2048,
    hop_length: int = 512,
) -> np.ndarray:
    """Simple spectral gating noise reduction.

    Estimates noise floor from quietest frames and gates
    frequency bins below threshold.
    """
    # STFT
    n_frames = 1 + (len(audio) - n_fft) // hop_length
    window = np.hanning(n_fft)
    stft = np.zeros((n_fft // 2 + 1, n_frames), dtype=np.complex128)

    for i in range(n_frames):
        start = i * hop_length
        frame = audio[start : start + n_fft] * window
        spectrum = np.fft.rfft(frame)
        stft[:, i] = spectrum

    magnitude = np.abs(stft)
    phase = np.angle(stft)

    # Estimate noise floor from the quietest 10% of frames
    frame_energy = np.sum(magnitude**2, axis=0)
    n_noise_frames = max(1, int(0.1 * n_frames))
    noise_indices = np.argsort(frame_energy)[:n_noise_frames]
    noise_profile = np.mean(magnitude[:, noise_indices], axis=1)

    # Gate: zero out bins below threshold
    threshold = noise_profile * threshold_factor
    mask = magnitude > threshold[:, np.newaxis]
    gated_magnitude = magnitude * mask

    # Reconstruct
    gated_stft = gated_magnitude * np.exp(1j * phase)
    output = np.zeros(len(audio), dtype=np.float32)
    window_sum = np.zeros(len(audio), dtype=np.float32)

    for i in range(n_frames):
        start = i * hop_length
        frame = np.fft.irfft(gated_stft[:, i])
        output[start : start + n_fft] += (frame * window).astype(np.float32)
        window_sum[start : start + n_fft] += window**2

    # Normalize by window overlap
    nonzero = window_sum > 1e-8
    output[nonzero] /= window_sum[nonzero]

    return output


def process_audio(
    audio: np.ndarray,
    sample_rate: int,
    low_freq: float = 20.0,
    high_freq: float = 2000.0,
) -> np.ndarray:
    """Full DSP pipeline: bandpass filter then noise reduction."""
    filtered = bandpass_filter(audio, sample_rate, low_freq, high_freq)
    denoised = spectral_gate(filtered)
    return denoised
