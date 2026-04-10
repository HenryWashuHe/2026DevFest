"""Run inference on heart sounds using the trained classifier (ONNX or TFLite)."""

import json
from pathlib import Path

import librosa
import numpy as np
from scipy.signal import butter, sosfilt

MODEL_DIR = Path(__file__).parent
DEFAULT_ONNX_PATH = MODEL_DIR / "heart_sound_classifier.onnx"
DEFAULT_TFLITE_PATH = MODEL_DIR / "heart_sound_classifier.tflite"
DEFAULT_METADATA_PATH = MODEL_DIR / "model_metadata.json"


def _load_onnx_session(model_path: str):
    """Try loading ONNX runtime session."""
    import onnxruntime as ort
    return ort.InferenceSession(model_path)


def _load_tflite_interpreter(model_path: str):
    """Try loading TFLite interpreter from multiple backends."""
    for loader in [
        lambda: __import__("ai_edge_litert.interpreter", fromlist=["Interpreter"]).Interpreter,
        lambda: __import__("tflite_runtime.interpreter", fromlist=["Interpreter"]).Interpreter,
        lambda: __import__("tensorflow").lite.Interpreter,
    ]:
        try:
            Interpreter = loader()
            interp = Interpreter(model_path=model_path)
            interp.allocate_tensors()
            return interp
        except (ImportError, Exception):
            continue
    return None


class HeartSoundClassifier:
    """Heart sound classifier supporting ONNX (preferred) and TFLite backends."""

    def __init__(
        self,
        model_path: str | None = None,
        metadata_path: str | None = None,
    ):
        metadata_path = metadata_path or str(DEFAULT_METADATA_PATH)

        with open(metadata_path) as f:
            self.metadata = json.load(f)

        self.n_mels = self.metadata["n_mels"]
        self.duration = self.metadata["duration"]
        self.sample_rate = self.metadata["sample_rate"]
        self.classes = self.metadata["classes"]
        self.test_accuracy = self.metadata.get("test_accuracy", 0)

        # Preprocessing params — must match training exactly
        self.hop_length = self.metadata.get("hop_length", 128)
        self.n_fft = self.metadata.get("n_fft", 512)
        self.fmax = self.metadata.get("fmax", self.sample_rate // 2)
        self.input_format = self.metadata.get("input_format", "NHWC")
        self.bandpass_low = self.metadata.get("bandpass_low", 25.0)
        self.bandpass_high = self.metadata.get("bandpass_high", 900.0)
        self.rms_target = self.metadata.get("rms_target", 0.1)

        # Compute expected time dimension
        target_len = int(self.sample_rate * self.duration)
        self._target_time = 1 + target_len // self.hop_length

        # Try ONNX first, then TFLite
        self._backend = None
        self._onnx_session = None
        self._tflite_interp = None

        onnx_path = model_path or str(DEFAULT_ONNX_PATH)
        tflite_path = model_path or str(DEFAULT_TFLITE_PATH)

        if not model_path or onnx_path.endswith(".onnx"):
            try:
                check_path = onnx_path if model_path else str(DEFAULT_ONNX_PATH)
                if Path(check_path).exists():
                    self._onnx_session = _load_onnx_session(check_path)
                    self._backend = "onnx"
            except Exception:
                pass

        if not self._backend:
            tflite_file = tflite_path if model_path else str(DEFAULT_TFLITE_PATH)
            self._tflite_interp = _load_tflite_interpreter(tflite_file)
            if self._tflite_interp:
                self._backend = "tflite"
                self._input_details = self._tflite_interp.get_input_details()
                self._output_details = self._tflite_interp.get_output_details()

        if not self._backend:
            raise ImportError(
                "No ML runtime available. Install onnxruntime (recommended) "
                "or ai-edge-litert / tflite-runtime / tensorflow."
            )

    def _bandpass(self, audio: np.ndarray) -> np.ndarray:
        """Apply Butterworth bandpass to isolate heart sound frequencies."""
        nyquist = self.sample_rate / 2.0
        lo = self.bandpass_low / nyquist
        hi = min(self.bandpass_high, nyquist * 0.95) / nyquist
        if lo >= hi:
            return audio
        sos = butter(4, [lo, hi], btype="band", output="sos")
        return sosfilt(sos, audio).astype(np.float32)

    def _rms_normalize(self, audio: np.ndarray) -> np.ndarray:
        """Normalize audio to consistent RMS level."""
        rms = np.sqrt(np.mean(audio ** 2))
        if rms > 1e-8:
            audio = audio * (self.rms_target / rms)
        return audio

    def preprocess(self, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        """Preprocess audio to mel spectrogram matching training format."""
        if sample_rate != self.sample_rate:
            audio = librosa.resample(audio, orig_sr=sample_rate, target_sr=self.sample_rate)

        # Bandpass filter + RMS normalize (must match training)
        audio = self._bandpass(audio)
        audio = self._rms_normalize(audio)

        target_len = int(self.sample_rate * self.duration)
        if len(audio) < target_len:
            audio = np.pad(audio, (0, target_len - len(audio)))
        else:
            audio = audio[:target_len]

        mel = librosa.feature.melspectrogram(
            y=audio, sr=self.sample_rate, n_mels=self.n_mels,
            n_fft=self.n_fft, hop_length=self.hop_length, fmax=self.fmax,
        )
        mel_db = librosa.power_to_db(mel, ref=np.max)

        # Min-max normalization to [0, 1] — must match training
        mel_norm = (mel_db - mel_db.min()) / (mel_db.max() - mel_db.min() + 1e-8)
        mel_norm = mel_norm.astype(np.float32)

        # Pad or trim time axis
        if mel_norm.shape[1] < self._target_time:
            mel_norm = np.pad(mel_norm, ((0, 0), (0, self._target_time - mel_norm.shape[1])))
        elif mel_norm.shape[1] > self._target_time:
            mel_norm = mel_norm[:, :self._target_time]

        # Shape for model input
        if self.input_format == "NCHW":
            # PyTorch: (batch, channels, height, width) = (1, 1, n_mels, time)
            return np.expand_dims(np.expand_dims(mel_norm, 0), 0)
        else:
            # TF/TFLite: (batch, height, width, channels) = (1, n_mels, time, 1)
            return np.expand_dims(np.expand_dims(mel_norm, 0), -1)

    def predict(self, audio: np.ndarray, sample_rate: int) -> dict:
        """Run inference on a single audio segment."""
        input_data = self.preprocess(audio, sample_rate)

        if self._backend == "onnx":
            input_name = self._onnx_session.get_inputs()[0].name
            result = self._onnx_session.run(None, {input_name: input_data})
            normal_prob = float(result[0][0][0])
        else:
            self._tflite_interp.set_tensor(self._input_details[0]["index"], input_data)
            self._tflite_interp.invoke()
            output = self._tflite_interp.get_tensor(self._output_details[0]["index"])
            normal_prob = float(output[0][0])

        abnormal_prob = 1.0 - normal_prob

        return {
            "probabilities": {
                "normal": round(normal_prob, 4),
                "abnormal": round(abnormal_prob, 4),
            },
            "prediction": "abnormal" if abnormal_prob > 0.5 else "normal",
            "confidence": round(max(normal_prob, abnormal_prob), 4),
            "model_accuracy": self.test_accuracy,
            "backend": self._backend,
            "training_data": "PhysioNet CinC 2016 Challenge",
        }

    def predict_segments(self, audio: np.ndarray, sample_rate: int, segment_duration: float = 5.0) -> dict:
        """Classify audio in segments and aggregate results."""
        segment_len = int(sample_rate * segment_duration)
        n_segments = max(1, len(audio) // segment_len)

        segment_results = []
        for i in range(n_segments):
            start = i * segment_len
            segment = audio[start : start + segment_len]
            result = self.predict(segment, sample_rate)
            segment_results.append(result)

        avg_normal = np.mean([r["probabilities"]["normal"] for r in segment_results])
        avg_abnormal = np.mean([r["probabilities"]["abnormal"] for r in segment_results])

        return {
            "probabilities": {
                "normal": round(float(avg_normal), 4),
                "abnormal": round(float(avg_abnormal), 4),
            },
            "prediction": "abnormal" if avg_abnormal > 0.5 else "normal",
            "confidence": round(float(max(avg_normal, avg_abnormal)), 4),
            "n_segments": n_segments,
            "segment_results": segment_results,
            "model_accuracy": self.test_accuracy,
            "backend": self._backend,
            "training_data": "PhysioNet CinC 2016 Challenge",
        }
