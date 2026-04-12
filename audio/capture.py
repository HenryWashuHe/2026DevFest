"""Audio capture module — load .wav files or record from microphone."""

import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wavfile


DEFAULT_SAMPLE_RATE = 44100
DEFAULT_DURATION = 15


def save_wav(file_path: str, audio: np.ndarray, sample_rate: int) -> None:
    """Save a float32 audio array to a 16-bit WAV file."""
    audio_int16 = (audio * 32767).clip(-32768, 32767).astype(np.int16)
    wavfile.write(file_path, sample_rate, audio_int16)


def load_wav(file_path: str) -> tuple[np.ndarray, int]:
    """Load a .wav file and return (audio_array, sample_rate).

    Audio is normalized to float32 in [-1.0, 1.0].
    """
    sample_rate, audio = wavfile.read(file_path)

    if audio.dtype == np.int16:
        audio = audio.astype(np.float32) / 32768.0
    elif audio.dtype == np.int32:
        audio = audio.astype(np.float32) / 2147483648.0
    elif audio.dtype != np.float32:
        audio = audio.astype(np.float32)

    # Convert stereo to mono if needed
    if audio.ndim > 1:
        audio = np.mean(audio, axis=1)

    return audio, sample_rate


def record_audio(
    duration: float = DEFAULT_DURATION,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
) -> tuple[np.ndarray, int]:
    """Record audio from default input device.

    Returns (audio_array, sample_rate) with float32 mono audio.
    """
    audio = sd.rec(
        int(duration * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
    )
    sd.wait()
    return audio.flatten(), sample_rate
