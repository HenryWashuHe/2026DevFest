"""Train a heart sound classifier on PhysioNet CinC 2016 data using PyTorch.

Exports directly to ONNX for inference on any Python version.

Labels (PhysioNet CinC 2016 convention):
    1 = normal
   -1 = abnormal

Model output: sigmoid → P(normal). Threshold at 0.5.
"""

import csv
import json
import random
from pathlib import Path

import librosa
import numpy as np
import torch
import torch.nn as nn
from scipy.signal import butter, sosfilt
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler

DATA_DIR = Path(__file__).parent.parent / "data" / "physionet"
MODEL_DIR = Path(__file__).parent

N_MELS = 64
DURATION = 5  # seconds
SAMPLE_RATE = 2000  # PhysioNet training-a native rate
HOP_LENGTH = 128
N_FFT = 512
FMAX = SAMPLE_RATE // 2
BANDPASS_LOW = 25.0
BANDPASS_HIGH = 900.0
BATCH_SIZE = 32
EPOCHS = 50
LEARNING_RATE = 1e-3
SEED = 42


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def bandpass_filter(audio: np.ndarray, sr: int, low: float = BANDPASS_LOW, high: float = BANDPASS_HIGH) -> np.ndarray:
    """Butterworth bandpass to isolate heart sound frequencies."""
    nyquist = sr / 2.0
    lo = low / nyquist
    hi = min(high, nyquist * 0.95) / nyquist
    if lo >= hi:
        return audio
    sos = butter(4, [lo, hi], btype="band", output="sos")
    return sosfilt(sos, audio).astype(np.float32)


def rms_normalize(audio: np.ndarray, target_rms: float = 0.1) -> np.ndarray:
    """Normalize audio to a consistent RMS level."""
    rms = np.sqrt(np.mean(audio ** 2))
    if rms > 1e-8:
        audio = audio * (target_rms / rms)
    return audio


def prepare_audio(audio: np.ndarray, sr: int) -> np.ndarray:
    """Resample, bandpass, RMS-normalize, pad/trim."""
    if sr != SAMPLE_RATE:
        audio = librosa.resample(audio, orig_sr=sr, target_sr=SAMPLE_RATE)
    audio = bandpass_filter(audio, SAMPLE_RATE)
    audio = rms_normalize(audio)
    target_len = int(SAMPLE_RATE * DURATION)
    if len(audio) < target_len:
        audio = np.pad(audio, (0, target_len - len(audio)))
    else:
        audio = audio[:target_len]
    return audio


def audio_to_mel(audio: np.ndarray) -> np.ndarray:
    """Convert preprocessed audio to normalized mel spectrogram."""
    mel = librosa.feature.melspectrogram(
        y=audio, sr=SAMPLE_RATE, n_mels=N_MELS,
        n_fft=N_FFT, hop_length=HOP_LENGTH, fmax=FMAX,
    )
    mel_db = librosa.power_to_db(mel, ref=np.max)
    mel_min, mel_max = mel_db.min(), mel_db.max()
    return ((mel_db - mel_min) / (mel_max - mel_min + 1e-8)).astype(np.float32)


def load_labels() -> dict[str, int]:
    """Load all labels. Returns {filename: 0 or 1} where 1=normal, 0=abnormal."""
    labels = {}
    for ref_file in sorted(DATA_DIR.glob("REFERENCE_*.csv")):
        with open(ref_file) as f:
            for row in csv.reader(f):
                name, raw_label = row[0], int(row[1].strip())
                # PhysioNet: 1 = normal, -1 = abnormal
                # Model output: P(normal), so normal=1, abnormal=0
                labels[name] = 1 if raw_label == 1 else 0
    return labels


class HeartSoundDataset(Dataset):
    def __init__(self, names: list[str], labels: dict[str, int], augment: bool = False):
        self.names = names
        self.labels = labels
        self.augment = augment

    def __len__(self):
        return len(self.names)

    def __getitem__(self, idx):
        name = self.names[idx]
        wav_path = DATA_DIR / f"{name}.wav"
        label = self.labels[name]

        audio, actual_sr = librosa.load(str(wav_path), sr=None, duration=DURATION * 2)
        audio = prepare_audio(audio, actual_sr)

        if self.augment:
            audio = self._augment(audio)

        mel_norm = audio_to_mel(audio)

        # Pad/trim time axis to fixed size
        target_time = self._target_time()
        if mel_norm.shape[1] < target_time:
            mel_norm = np.pad(mel_norm, ((0, 0), (0, target_time - mel_norm.shape[1])))
        elif mel_norm.shape[1] > target_time:
            mel_norm = mel_norm[:, :target_time]

        tensor = torch.from_numpy(mel_norm).float().unsqueeze(0)
        return tensor, torch.tensor(label, dtype=torch.float32)

    def _target_time(self) -> int:
        """Compute expected time frames for the mel spectrogram."""
        target_len = int(SAMPLE_RATE * DURATION)
        return 1 + target_len // HOP_LENGTH

    def _augment(self, audio: np.ndarray) -> np.ndarray:
        """Apply random augmentation — multiple transforms can stack."""
        # Gain jitter (simulate different mic sensitivities)
        if random.random() < 0.5:
            gain = random.uniform(0.5, 2.0)
            audio = audio * gain

        # Time stretch
        if random.random() < 0.3:
            rate = random.uniform(0.85, 1.15)
            audio = librosa.effects.time_stretch(audio, rate=rate)
            target_len = int(SAMPLE_RATE * DURATION)
            if len(audio) < target_len:
                audio = np.pad(audio, (0, target_len - len(audio)))
            else:
                audio = audio[:target_len]

        # Pitch shift
        if random.random() < 0.3:
            n_steps = random.uniform(-1.5, 1.5)
            audio = librosa.effects.pitch_shift(audio, sr=SAMPLE_RATE, n_steps=n_steps)

        # Additive noise (various levels)
        if random.random() < 0.4:
            noise_level = random.uniform(0.001, 0.02)
            noise = np.random.normal(0, noise_level, len(audio)).astype(np.float32)
            audio = audio + noise

        # Random time shift (circular)
        if random.random() < 0.3:
            shift = random.randint(0, len(audio) // 4)
            audio = np.roll(audio, shift)

        return audio


class HeartSoundCNN(nn.Module):
    """4-block CNN with BatchNorm + GlobalAvgPool → Dense → Sigmoid."""

    def __init__(self, n_mels: int = N_MELS):
        super().__init__()
        self.features = nn.Sequential(
            # Block 1
            nn.Conv2d(1, 32, 3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),
            # Block 2
            nn.Conv2d(32, 64, 3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2),
            # Block 3
            nn.Conv2d(64, 128, 3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.MaxPool2d(2),
            # Block 4
            nn.Conv2d(128, 128, 3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
        )
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.classifier = nn.Sequential(
            nn.Dropout(0.4),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, 1),
            nn.Sigmoid(),
        )

    def forward(self, x):
        x = self.features(x)
        x = self.pool(x)
        x = x.view(x.size(0), -1)
        x = self.classifier(x)
        return x


def train_and_export():
    set_seed(SEED)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Device: {device}")

    # Load labels
    labels = load_labels()
    all_names = [n for n in labels if (DATA_DIR / f"{n}.wav").exists()]
    random.shuffle(all_names)

    normal_names = [n for n in all_names if labels[n] == 1]
    abnormal_names = [n for n in all_names if labels[n] == 0]
    print(f"Total: {len(all_names)} (normal: {len(normal_names)}, abnormal: {len(abnormal_names)})")

    # Stratified split: 80/20
    def split_list(lst, ratio=0.8):
        cut = int(len(lst) * ratio)
        return lst[:cut], lst[cut:]

    train_normal, test_normal = split_list(normal_names)
    train_abnormal, test_abnormal = split_list(abnormal_names)
    train_names = train_normal + train_abnormal
    test_names = test_normal + test_abnormal
    random.shuffle(train_names)
    random.shuffle(test_names)

    print(f"Train: {len(train_names)}, Test: {len(test_names)}")

    # Weighted sampler to handle class imbalance
    train_labels = [labels[n] for n in train_names]
    n_normal = sum(train_labels)
    n_abnormal = len(train_labels) - n_normal
    weight_per_class = {1: len(train_labels) / (2 * n_normal), 0: len(train_labels) / (2 * n_abnormal)}
    sample_weights = [weight_per_class[l] for l in train_labels]
    sampler = WeightedRandomSampler(sample_weights, num_samples=len(train_names), replacement=True)

    print(f"Class weights: normal={weight_per_class[1]:.3f}, abnormal={weight_per_class[0]:.3f}")

    train_ds = HeartSoundDataset(train_names, labels, augment=True)
    test_ds = HeartSoundDataset(test_names, labels, augment=False)
    train_loader = DataLoader(train_ds, batch_size=BATCH_SIZE, sampler=sampler, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

    # Model
    model = HeartSoundCNN().to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=LEARNING_RATE)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=4, factor=0.5, min_lr=1e-6)
    criterion = nn.BCELoss()

    # Compute expected input time dimension
    target_len = int(SAMPLE_RATE * DURATION)
    expected_time = 1 + target_len // HOP_LENGTH
    print(f"Expected input shape: (1, {N_MELS}, {expected_time})")

    best_val_acc = 0.0
    best_state = None
    patience_counter = 0
    patience = 10

    for epoch in range(EPOCHS):
        model.train()
        train_loss, train_correct, train_total = 0.0, 0, 0

        for batch_x, batch_y in train_loader:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            optimizer.zero_grad()
            output = model(batch_x).squeeze(-1)
            loss = criterion(output, batch_y)
            loss.backward()
            optimizer.step()

            train_loss += loss.item() * batch_x.size(0)
            preds = (output > 0.5).float()
            train_correct += (preds == batch_y).sum().item()
            train_total += batch_x.size(0)

        # Eval
        model.eval()
        val_loss, val_correct, val_total = 0.0, 0, 0
        val_tp, val_tn, val_fp, val_fn = 0, 0, 0, 0

        with torch.no_grad():
            for batch_x, batch_y in test_loader:
                batch_x, batch_y = batch_x.to(device), batch_y.to(device)
                output = model(batch_x).squeeze(-1)
                loss = criterion(output, batch_y)
                val_loss += loss.item() * batch_x.size(0)
                preds = (output > 0.5).float()
                val_correct += (preds == batch_y).sum().item()
                val_total += batch_x.size(0)

                val_tp += ((preds == 1) & (batch_y == 1)).sum().item()
                val_tn += ((preds == 0) & (batch_y == 0)).sum().item()
                val_fp += ((preds == 1) & (batch_y == 0)).sum().item()
                val_fn += ((preds == 0) & (batch_y == 1)).sum().item()

        train_acc = train_correct / train_total
        val_acc = val_correct / val_total
        scheduler.step(val_loss / val_total)
        lr = optimizer.param_groups[0]["lr"]

        sensitivity = val_tp / (val_tp + val_fn) if (val_tp + val_fn) else 0
        specificity = val_tn / (val_tn + val_fp) if (val_tn + val_fp) else 0

        print(
            f"Epoch {epoch+1:2d}/{EPOCHS} — "
            f"train_loss: {train_loss/train_total:.4f}, train_acc: {train_acc:.3f} | "
            f"val_loss: {val_loss/val_total:.4f}, val_acc: {val_acc:.3f} | "
            f"sens: {sensitivity:.3f}, spec: {specificity:.3f} | lr: {lr:.1e}"
        )

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}
            patience_counter = 0
        else:
            patience_counter += 1
            if patience_counter >= patience:
                print(f"Early stopping at epoch {epoch+1}")
                break

    # Restore best model
    model.load_state_dict(best_state)
    model.eval()
    model = model.cpu()

    # Final evaluation
    print("\n=== Final Evaluation ===")
    tp, tn, fp, fn = 0, 0, 0, 0
    all_probs, all_labels = [], []
    with torch.no_grad():
        for batch_x, batch_y in test_loader:
            output = model(batch_x).squeeze(-1)
            preds = (output > 0.5).float()
            tp += ((preds == 1) & (batch_y == 1)).sum().item()
            tn += ((preds == 0) & (batch_y == 0)).sum().item()
            fp += ((preds == 1) & (batch_y == 0)).sum().item()
            fn += ((preds == 0) & (batch_y == 1)).sum().item()
            all_probs.extend(output.numpy().tolist())
            all_labels.extend(batch_y.numpy().tolist())

    total = tp + tn + fp + fn
    acc = (tp + tn) / total
    sens = tp / (tp + fn) if (tp + fn) else 0
    spec = tn / (tn + fp) if (tn + fp) else 0
    print(f"Accuracy: {acc:.4f}")
    print(f"Sensitivity (normal recall): {sens:.4f}")
    print(f"Specificity (abnormal recall): {spec:.4f}")
    print(f"TP={tp}, TN={tn}, FP={fp}, FN={fn}")

    # Export to ONNX
    dummy = torch.randn(1, 1, N_MELS, expected_time)
    onnx_path = MODEL_DIR / "heart_sound_classifier.onnx"

    torch.onnx.export(
        model, dummy, str(onnx_path),
        input_names=["input"],
        output_names=["output"],
        dynamic_axes={"input": {0: "batch"}, "output": {0: "batch"}},
        opset_version=17,
    )
    print(f"\nONNX model exported to: {onnx_path}")
    print(f"Model size: {onnx_path.stat().st_size / 1024:.1f} KB")

    # Verify ONNX model
    import onnxruntime as ort
    session = ort.InferenceSession(str(onnx_path))
    test_out = session.run(None, {"input": dummy.numpy()})
    torch_out = model(dummy).detach().numpy()
    diff = abs(test_out[0] - torch_out).max()
    print(f"ONNX vs PyTorch max diff: {diff:.8f}")

    # Save metadata
    metadata = {
        "input_shape": [1, N_MELS, expected_time],
        "input_format": "NCHW",
        "classes": ["normal", "abnormal"],
        "n_mels": N_MELS,
        "duration": DURATION,
        "sample_rate": SAMPLE_RATE,
        "hop_length": HOP_LENGTH,
        "n_fft": N_FFT,
        "fmax": FMAX,
        "bandpass_low": BANDPASS_LOW,
        "bandpass_high": BANDPASS_HIGH,
        "rms_target": 0.1,
        "test_accuracy": float(acc),
        "sensitivity": float(sens),
        "specificity": float(spec),
        "best_val_accuracy": float(best_val_acc),
        "training_samples": len(train_names),
        "test_samples": len(test_names),
        "total_recordings": len(all_names),
        "augmented": True,
        "architecture": "4xConv2D+BN+ReLU+MaxPool, GlobalAvgPool, Dense(64), Sigmoid",
        "training_data": "PhysioNet CinC 2016 (sets a-f)",
        "framework": "PyTorch",
    }
    metadata_path = MODEL_DIR / "model_metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"Metadata saved to: {metadata_path}")


if __name__ == "__main__":
    train_and_export()
