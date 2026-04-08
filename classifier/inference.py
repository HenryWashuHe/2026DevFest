"""Run inference on heart sounds using the trained TFLite classifier."""

import json
from pathlib import Path

import librosa
import numpy as np

MODEL_DIR = Path(__file__).parent
DEFAULT_MODEL_PATH = MODEL_DIR / "heart_sound_classifier.tflite"
DEFAULT_METADATA_PATH = MODEL_DIR / "model_metadata.json"


class HeartSoundClassifier:
    """TFLite-based heart sound classifier trained on PhysioNet data."""

    def __init__(
        self,
        model_path: str | None = None,
        metadata_path: str | None = None,
    ):
        model_path = model_path or str(DEFAULT_MODEL_PATH)
        metadata_path = metadata_path or str(DEFAULT_METADATA_PATH)

        # Load metadata
        with open(metadata_path) as f:
            self.metadata = json.load(f)

        self.n_mels = self.metadata["n_mels"]
        self.duration = self.metadata["duration"]
        self.sample_rate = self.metadata["sample_rate"]
        self.classes = self.metadata["classes"]
        self.test_accuracy = self.metadata.get("test_accuracy", 0)

        # Load TFLite model
        from ai_edge_litert.interpreter import Interpreter

        self.interpreter = Interpreter(model_path=model_path)
        self.interpreter.allocate_tensors()

        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()

    def preprocess(self, audio: np.ndarray, sample_rate: int) -> np.ndarray:
        """Preprocess audio to mel spectrogram matching training format."""
        # Resample if needed
        if sample_rate != self.sample_rate:
            audio = librosa.resample(audio, orig_sr=sample_rate, target_sr=self.sample_rate)

        # Pad/trim to fixed duration
        target_len = int(self.sample_rate * self.duration)
        if len(audio) < target_len:
            audio = np.pad(audio, (0, target_len - len(audio)))
        else:
            audio = audio[:target_len]

        # Mel spectrogram
        mel = librosa.feature.melspectrogram(
            y=audio, sr=self.sample_rate, n_mels=self.n_mels,
            n_fft=512, hop_length=256,
            fmax=self.sample_rate / 2 * 0.95,
        )
        mel_db = librosa.power_to_db(mel, ref=np.max)

        # Normalize
        mel_db = (mel_db - mel_db.min()) / (mel_db.max() - mel_db.min() + 1e-8)

        # Add batch and channel dims: (1, n_mels, time, 1)
        return mel_db[np.newaxis, ..., np.newaxis].astype(np.float32)

    def predict(self, audio: np.ndarray, sample_rate: int) -> dict:
        """Classify a heart sound recording.

        Returns dict with class probabilities and metadata.
        """
        input_data = self.preprocess(audio, sample_rate)

        self.interpreter.set_tensor(self.input_details[0]["index"], input_data)
        self.interpreter.invoke()
        output = self.interpreter.get_tensor(self.output_details[0]["index"])

        # Model output is P(class=1). Training mapped 1→abnormal but PhysioNet
        # uses 1=normal, -1=abnormal, so the model actually learned P(normal).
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
            "training_data": "PhysioNet CinC 2016 Challenge",
            "note": "Trained on labeled heart sound recordings — not a general-purpose LLM",
        }

    def predict_segments(self, audio: np.ndarray, sample_rate: int, segment_duration: float = 5.0) -> dict:
        """Classify audio in segments and aggregate results.

        Useful for recordings longer than the training duration.
        """
        segment_len = int(sample_rate * segment_duration)
        n_segments = max(1, len(audio) // segment_len)

        segment_results = []
        for i in range(n_segments):
            start = i * segment_len
            segment = audio[start : start + segment_len]
            result = self.predict(segment, sample_rate)
            segment_results.append(result)

        # Aggregate: average probabilities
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
            "training_data": "PhysioNet CinC 2016 Challenge",
        }
