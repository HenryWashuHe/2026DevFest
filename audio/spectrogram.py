"""Spectrogram generation — mel spectrogram from audio, exported as PNG."""

from pathlib import Path

import librosa
import librosa.display
import matplotlib
import matplotlib.pyplot as plt
import numpy as np

# Use non-interactive backend for server environments
matplotlib.use("Agg")


DEFAULT_N_MELS = 128
DEFAULT_HOP_LENGTH = 512
DEFAULT_N_FFT = 2048
DEFAULT_FMAX = 2000


def generate_mel_spectrogram(
    audio: np.ndarray,
    sample_rate: int,
    n_mels: int = DEFAULT_N_MELS,
    hop_length: int = DEFAULT_HOP_LENGTH,
    n_fft: int = DEFAULT_N_FFT,
    fmax: float = DEFAULT_FMAX,
) -> np.ndarray:
    """Generate mel spectrogram array from audio.

    Returns mel spectrogram in dB scale, shape (n_mels, time_frames).
    """
    # Clamp fmax and n_mels for low sample rate recordings
    effective_fmax = min(fmax, sample_rate / 2.0 * 0.95)
    effective_n_mels = min(n_mels, int(effective_fmax / 8))
    effective_n_fft = min(n_fft, len(audio))

    mel_spec = librosa.feature.melspectrogram(
        y=audio,
        sr=sample_rate,
        n_mels=effective_n_mels,
        hop_length=hop_length,
        n_fft=effective_n_fft,
        fmax=effective_fmax,
    )
    return librosa.power_to_db(mel_spec, ref=np.max)


def save_spectrogram_image(
    mel_spec_db: np.ndarray,
    sample_rate: int,
    output_path: str,
    hop_length: int = DEFAULT_HOP_LENGTH,
    fmax: float = DEFAULT_FMAX,
    figsize: tuple[int, int] = (14, 6),
) -> str:
    """Save mel spectrogram as PNG image optimized for clinical analysis.

    Uses a 35 dB dynamic range window so subtle murmurs and extra
    heart sounds are visible alongside louder S1/S2 peaks.

    Returns the absolute path to the saved image.
    """
    vmax = mel_spec_db.max()
    vmin = max(vmax - 35, mel_spec_db.min())

    fig, ax = plt.subplots(1, 1, figsize=figsize)
    img = librosa.display.specshow(
        mel_spec_db,
        sr=sample_rate,
        hop_length=hop_length,
        x_axis="time",
        y_axis="mel",
        fmax=fmax,
        ax=ax,
        cmap="inferno",
        vmin=vmin,
        vmax=vmax,
    )
    fig.colorbar(img, ax=ax, format="%+2.0f dB")
    ax.set_title("Mel Spectrogram — AuscultAI", fontsize=14, fontweight="bold")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Frequency (Hz)")
    ax.grid(True, axis="x", alpha=0.3, linestyle="--")

    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(output), dpi=200, bbox_inches="tight")
    plt.close(fig)

    return str(output)


def audio_to_spectrogram_image(
    audio: np.ndarray,
    sample_rate: int,
    output_path: str,
) -> tuple[np.ndarray, str]:
    """Full pipeline: audio array → mel spectrogram + saved PNG.

    Returns (mel_spec_db_array, image_path).
    """
    mel_spec_db = generate_mel_spectrogram(audio, sample_rate)
    image_path = save_spectrogram_image(mel_spec_db, sample_rate, output_path)
    return mel_spec_db, image_path
