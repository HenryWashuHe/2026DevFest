"""Train a heart sound classifier on PhysioNet CinC 2016 data.

Labels: 1 = normal, -1 = abnormal (PhysioNet CinC 2016 convention)
Outputs a TFLite model for fast inference.

Uses all available training sets (a-f), data augmentation for
minority class, and a deeper CNN with batch normalization.
"""

import csv
import os
from pathlib import Path

import librosa
import numpy as np

DATA_DIR = Path(__file__).parent.parent / "data" / "physionet"
MODEL_DIR = Path(__file__).parent
N_MELS = 64
DURATION = 5  # seconds — standardize all clips
SAMPLE_RATE = 2000  # PhysioNet training-a is 2kHz


def load_and_preprocess(wav_path: str, sr: int = SAMPLE_RATE, duration: float = DURATION) -> np.ndarray:
    """Load wav, pad/trim to fixed duration, compute mel spectrogram."""
    audio, actual_sr = librosa.load(wav_path, sr=None, duration=duration * 2)

    # Resample if needed (some sets are 4kHz, 8kHz, etc.)
    if actual_sr != sr:
        audio = librosa.resample(audio, orig_sr=actual_sr, target_sr=sr)

    # Pad if shorter than duration
    target_len = int(sr * duration)
    if len(audio) < target_len:
        audio = np.pad(audio, (0, target_len - len(audio)))
    else:
        audio = audio[:target_len]

    # Mel spectrogram
    mel = librosa.feature.melspectrogram(
        y=audio, sr=sr, n_mels=N_MELS, n_fft=512, hop_length=256,
        fmax=sr / 2 * 0.95,
    )
    mel_db = librosa.power_to_db(mel, ref=np.max)

    # Normalize to [0, 1]
    mel_db = (mel_db - mel_db.min()) / (mel_db.max() - mel_db.min() + 1e-8)

    return mel_db


def augment_audio(audio: np.ndarray, sr: int) -> list[np.ndarray]:
    """Generate augmented versions of audio for minority oversampling."""
    augmented = []

    # Time stretch (slightly faster/slower)
    for rate in [0.9, 1.1]:
        stretched = librosa.effects.time_stretch(audio, rate=rate)
        target_len = int(sr * DURATION)
        if len(stretched) < target_len:
            stretched = np.pad(stretched, (0, target_len - len(stretched)))
        else:
            stretched = stretched[:target_len]
        augmented.append(stretched)

    # Pitch shift
    for n_steps in [-1, 1]:
        shifted = librosa.effects.pitch_shift(audio, sr=sr, n_steps=n_steps)
        augmented.append(shifted)

    # Add slight noise
    noise = np.random.normal(0, 0.005, len(audio)).astype(np.float32)
    augmented.append(audio + noise)

    return augmented


def audio_to_mel(audio: np.ndarray, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Convert audio array to normalized mel spectrogram."""
    mel = librosa.feature.melspectrogram(
        y=audio, sr=sr, n_mels=N_MELS, n_fft=512, hop_length=256,
        fmax=sr / 2 * 0.95,
    )
    mel_db = librosa.power_to_db(mel, ref=np.max)
    mel_db = (mel_db - mel_db.min()) / (mel_db.max() - mel_db.min() + 1e-8)
    return mel_db


def load_dataset(augment_minority: bool = True):
    """Load all labeled recordings from all training sets and return (X, y) arrays."""
    X_list = []
    y_list = []
    skipped = 0

    # Load from ALL reference files (a through f)
    ref_files = sorted(DATA_DIR.glob("REFERENCE_*.csv"))
    if not ref_files:
        raise FileNotFoundError(f"No REFERENCE_*.csv files found in {DATA_DIR}")

    print(f"Found {len(ref_files)} reference files")

    for ref_path in ref_files:
        set_name = ref_path.stem.split("_")[1]
        count = 0
        with open(ref_path) as f:
            for row in csv.reader(f):
                name, label = row[0], int(row[1])
                wav_path = DATA_DIR / f"{name}.wav"
                if not wav_path.exists():
                    skipped += 1
                    continue

                try:
                    mel = load_and_preprocess(str(wav_path))
                    X_list.append(mel)
                    # Convert: -1 (normal) → 0, 1 (abnormal) → 1
                    y_list.append(0 if label == -1 else 1)
                    count += 1

                    # Augment abnormal samples to balance classes
                    if augment_minority and label == 1:
                        audio, actual_sr = librosa.load(str(wav_path), sr=None, duration=DURATION * 2)
                        if actual_sr != SAMPLE_RATE:
                            audio = librosa.resample(audio, orig_sr=actual_sr, target_sr=SAMPLE_RATE)
                        target_len = int(SAMPLE_RATE * DURATION)
                        if len(audio) < target_len:
                            audio = np.pad(audio, (0, target_len - len(audio)))
                        else:
                            audio = audio[:target_len]

                        for aug_audio in augment_audio(audio, SAMPLE_RATE):
                            aug_mel = audio_to_mel(aug_audio)
                            X_list.append(aug_mel)
                            y_list.append(1)

                except Exception as e:
                    print(f"Error processing {name}: {e}")
                    skipped += 1

        print(f"  Set {set_name}: loaded {count} recordings")

    print(f"Total loaded: {len(X_list)} (incl. augmented), skipped: {skipped}")
    X = np.array(X_list, dtype=np.float32)
    y = np.array(y_list, dtype=np.int32)
    return X, y


def build_model(input_shape):
    """Build a CNN with batch normalization for heart sound classification."""
    import tensorflow as tf

    model = tf.keras.Sequential([
        tf.keras.layers.Input(shape=input_shape),

        # Block 1
        tf.keras.layers.Conv2D(32, (3, 3), padding="same"),
        tf.keras.layers.BatchNormalization(),
        tf.keras.layers.Activation("relu"),
        tf.keras.layers.MaxPooling2D((2, 2)),

        # Block 2
        tf.keras.layers.Conv2D(64, (3, 3), padding="same"),
        tf.keras.layers.BatchNormalization(),
        tf.keras.layers.Activation("relu"),
        tf.keras.layers.MaxPooling2D((2, 2)),

        # Block 3
        tf.keras.layers.Conv2D(128, (3, 3), padding="same"),
        tf.keras.layers.BatchNormalization(),
        tf.keras.layers.Activation("relu"),
        tf.keras.layers.MaxPooling2D((2, 2)),

        # Block 4
        tf.keras.layers.Conv2D(128, (3, 3), padding="same"),
        tf.keras.layers.BatchNormalization(),
        tf.keras.layers.Activation("relu"),
        tf.keras.layers.GlobalAveragePooling2D(),

        # Classifier head
        tf.keras.layers.Dropout(0.4),
        tf.keras.layers.Dense(64, activation="relu"),
        tf.keras.layers.Dropout(0.3),
        tf.keras.layers.Dense(1, activation="sigmoid"),
    ])

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss="binary_crossentropy",
        metrics=["accuracy"],
    )
    return model


def train_and_export():
    """Train classifier and export to TFLite."""
    import json

    import tensorflow as tf

    print("Loading dataset (all training sets with augmentation)...")
    X, y = load_dataset(augment_minority=True)

    # Add channel dimension: (batch, n_mels, time, 1)
    X = X[..., np.newaxis]
    print(f"X shape: {X.shape}, y shape: {y.shape}")
    print(f"Class balance: normal={np.sum(y == 0)}, abnormal={np.sum(y == 1)}")

    # Split
    from sklearn.model_selection import train_test_split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Class weights (still useful even after augmentation)
    n_normal = np.sum(y_train == 0)
    n_abnormal = np.sum(y_train == 1)
    weight_normal = len(y_train) / (2 * n_normal)
    weight_abnormal = len(y_train) / (2 * n_abnormal)
    class_weight = {0: weight_normal, 1: weight_abnormal}
    print(f"Class weights: {class_weight}")

    # Build and train
    model = build_model(X_train.shape[1:])
    model.summary()

    # Callbacks
    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_accuracy", patience=8, restore_best_weights=True
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=4, min_lr=1e-6
        ),
    ]

    history = model.fit(
        X_train, y_train,
        validation_data=(X_test, y_test),
        epochs=50,
        batch_size=32,
        class_weight=class_weight,
        callbacks=callbacks,
        verbose=1,
    )

    # Evaluate
    loss, acc = model.evaluate(X_test, y_test, verbose=0)
    print(f"\nTest accuracy: {acc:.3f}")
    print(f"Test loss: {loss:.3f}")

    # Detailed metrics
    y_pred = (model.predict(X_test, verbose=0) > 0.5).astype(int).flatten()
    from sklearn.metrics import classification_report, confusion_matrix
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=["normal", "abnormal"]))
    print("Confusion Matrix:")
    print(confusion_matrix(y_test, y_pred))

    # Export to TFLite
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    tflite_model = converter.convert()

    output_path = MODEL_DIR / "heart_sound_classifier.tflite"
    output_path.write_bytes(tflite_model)
    print(f"\nModel exported to: {output_path}")
    print(f"Model size: {len(tflite_model) / 1024:.1f} KB")

    # Save model metadata
    best_val_acc = max(history.history.get("val_accuracy", [acc]))
    metadata = {
        "input_shape": list(X_train.shape[1:]),
        "classes": ["normal", "abnormal"],
        "n_mels": N_MELS,
        "duration": DURATION,
        "sample_rate": SAMPLE_RATE,
        "test_accuracy": float(acc),
        "best_val_accuracy": float(best_val_acc),
        "training_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "total_recordings": int(np.sum(y == 0) + np.sum(y == 1)),
        "augmented": True,
        "architecture": "4xConv2D+BN, GlobalAvgPool, Dense(64)",
        "training_data": "PhysioNet CinC 2016 (sets a-f)",
    }
    metadata_path = MODEL_DIR / "model_metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"Metadata saved to: {metadata_path}")


if __name__ == "__main__":
    train_and_export()
