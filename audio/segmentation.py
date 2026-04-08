"""Heart sound segmentation — S1/S2 detection and cardiac phase labeling.

Uses Shannon energy envelope + adaptive peak detection to identify
heart sound peaks and label systole/diastole phases.

Reference: Springer et al., "Logistic Regression-HSMM-Based Heart
Sound Segmentation" (2016) — simplified envelope approach.
"""

import numpy as np
from scipy.signal import butter, filtfilt, find_peaks, sosfilt


def _compute_envelope(
    audio: np.ndarray,
    sample_rate: int,
    smooth_ms: float = 50.0,
) -> tuple[np.ndarray, float]:
    """Compute heart-sound-optimized envelope.

    Bandpasses to 20-200 Hz (S1/S2 range), squares, and smooths
    with a moving average. This works much better than Shannon energy
    for low-SNR recordings with high dynamic range.

    Returns (envelope_at_original_sr, sample_rate).
    """
    nyquist = sample_rate / 2.0
    high = min(200.0 / nyquist, 0.95)
    low = 20.0 / nyquist

    if low >= high:
        low = high * 0.1

    sos = butter(3, [low, high], btype="band", output="sos")
    bp = sosfilt(sos, audio).astype(np.float32)

    # Square to get energy envelope
    env = bp ** 2

    # Smooth with moving average
    win = max(1, int(sample_rate * smooth_ms / 1000))
    kernel = np.ones(win) / win
    env_smooth = np.convolve(env, kernel, mode="same")

    return env_smooth, sample_rate


def _detect_peaks(
    envelope: np.ndarray,
    sample_rate: int,
) -> list[dict]:
    """Find S1/S2 candidate peaks in the envelope.

    Uses percentile-based height threshold and adaptive distance.
    """
    # Minimum distance between any two heart sounds: 120ms
    min_distance = int(0.12 * sample_rate)

    # Height threshold: 85th percentile of envelope
    # This adapts to each recording's amplitude
    threshold = np.percentile(envelope, 85)

    indices, _ = find_peaks(
        envelope,
        distance=min_distance,
        height=threshold,
    )

    # Filter out the first 50ms (often has onset artifact)
    min_idx = int(0.05 * sample_rate)
    indices = indices[indices > min_idx]

    peaks = []
    for idx in indices:
        peaks.append({
            "index": int(idx),
            "time_s": float(idx / sample_rate),
            "amplitude": float(envelope[idx]),
        })

    return peaks


def _label_s1_s2(peaks: list[dict]) -> list[dict]:
    """Classify peaks as S1 or S2 using the systole < diastole heuristic.

    At normal heart rates, systole (S1→S2) is shorter than diastole
    (S2→next S1). We group consecutive peak pairs and assign the
    shorter interval as systole.
    """
    if len(peaks) < 4:
        for p in peaks:
            p["label"] = "heart_sound"
        return peaks

    # Compute intervals between consecutive peaks
    intervals = []
    for i in range(len(peaks) - 1):
        intervals.append(peaks[i + 1]["time_s"] - peaks[i]["time_s"])

    # Try two hypotheses: peaks[0] is S1, or peaks[0] is S2
    # For each, compute mean systolic and diastolic intervals
    best_score = float("inf")
    best_start = 0

    for start_label in [0, 1]:  # 0 = first peak is S1, 1 = first peak is S2
        systolic_intervals = []
        diastolic_intervals = []

        for i, interval in enumerate(intervals):
            phase = (i + start_label) % 2
            if phase == 0:  # S1→S2 = systole
                systolic_intervals.append(interval)
            else:  # S2→S1 = diastole
                diastolic_intervals.append(interval)

        if not systolic_intervals or not diastolic_intervals:
            continue

        mean_sys = np.mean(systolic_intervals)
        mean_dia = np.mean(diastolic_intervals)

        # Systole should be shorter than diastole at normal rates
        # Score = how well this matches the expectation
        if mean_sys < mean_dia:
            # Good: systole is shorter. Score by consistency (low CV)
            sys_cv = np.std(systolic_intervals) / (mean_sys + 1e-6)
            dia_cv = np.std(diastolic_intervals) / (mean_dia + 1e-6)
            score = sys_cv + dia_cv
        else:
            # Bad: systole is longer than diastole
            score = 10.0 + abs(mean_sys - mean_dia)

        if score < best_score:
            best_score = score
            best_start = start_label

    # Apply labels
    for i, peak in enumerate(peaks):
        phase = (i + best_start) % 2
        peak["label"] = "S1" if phase == 0 else "S2"

    return peaks


def _build_phases(peaks: list[dict], total_duration: float) -> list[dict]:
    """Build systole/diastole phase list from labeled peaks."""
    phases = []

    for i in range(len(peaks) - 1):
        current = peaks[i]
        next_peak = peaks[i + 1]

        if current["label"] == "S1" and next_peak["label"] == "S2":
            phase_label = "systole"
        elif current["label"] == "S2" and next_peak["label"] == "S1":
            phase_label = "diastole"
        else:
            phase_label = "unknown"

        start = current["time_s"]
        end = next_peak["time_s"]
        phases.append({
            "label": phase_label,
            "start_s": round(start, 4),
            "end_s": round(end, 4),
            "duration_ms": round((end - start) * 1000, 1),
        })

    return phases


def segment_heart_sounds(
    audio: np.ndarray,
    sample_rate: int,
) -> dict:
    """Full heart sound segmentation pipeline.

    Args:
        audio: filtered audio signal (from dsp.process_audio)
        sample_rate: sample rate in Hz

    Returns:
        dict with peaks, phases, heart_rate_bpm, rhythm_regularity,
        segmentation_confidence, and n_cycles
    """
    total_duration = len(audio) / sample_rate

    # Step 1: Compute bandpass-squared envelope
    envelope, env_sr = _compute_envelope(audio, sample_rate)

    if len(envelope) < 100:
        return _empty_result(total_duration)

    # Step 2: Detect peaks
    peaks = _detect_peaks(envelope, env_sr)

    if len(peaks) < 4:
        return _empty_result(total_duration, peaks)

    # Step 4: Label S1/S2
    peaks = _label_s1_s2(peaks)

    # Step 5: Build phases
    phases = _build_phases(peaks, total_duration)

    # Step 6: Compute heart rate from S1-S1 intervals
    s1_times = [p["time_s"] for p in peaks if p["label"] == "S1"]
    if len(s1_times) >= 2:
        s1_intervals = np.diff(s1_times)
        heart_rate = 60.0 / np.mean(s1_intervals)
        rhythm_cv = float(np.std(s1_intervals) / (np.mean(s1_intervals) + 1e-6))
        rhythm_regularity = max(0.0, 1.0 - rhythm_cv)
        n_cycles = len(s1_intervals)
    else:
        heart_rate = 0.0
        rhythm_regularity = 0.0
        n_cycles = 0

    # Step 7: Assess segmentation confidence
    confidence = _assess_confidence(peaks, heart_rate, rhythm_regularity, n_cycles)

    # Clean peaks for JSON output
    clean_peaks = [
        {
            "time_s": round(p["time_s"], 4),
            "label": p["label"],
            "amplitude": round(float(p["amplitude"]), 6),
        }
        for p in peaks
    ]

    # Downsample envelope for JSON (100 Hz is plenty for visualization)
    ds_factor = max(1, env_sr // 100)
    env_ds = envelope[::ds_factor]
    env_time_ds = np.arange(len(env_ds)) * ds_factor / env_sr

    return {
        "peaks": clean_peaks,
        "phases": phases,
        "heart_rate_bpm": round(heart_rate, 1),
        "rhythm_regularity": round(rhythm_regularity, 3),
        "segmentation_confidence": confidence,
        "n_cycles": n_cycles,
        "total_duration_s": round(total_duration, 2),
        "envelope": env_ds.tolist(),
        "envelope_time": env_time_ds.tolist(),
    }


def _assess_confidence(
    peaks: list[dict],
    heart_rate: float,
    rhythm_regularity: float,
    n_cycles: int,
) -> str:
    """Rate segmentation confidence based on output quality."""
    score = 0

    # Heart rate in physiological range
    if 40 <= heart_rate <= 200:
        score += 2
    elif 30 <= heart_rate <= 220:
        score += 1

    # Good rhythm regularity
    if rhythm_regularity > 0.85:
        score += 2
    elif rhythm_regularity > 0.7:
        score += 1

    # Enough cycles for statistical confidence
    if n_cycles >= 5:
        score += 2
    elif n_cycles >= 3:
        score += 1

    # Consistent S1/S2 alternation
    labels = [p["label"] for p in peaks]
    alternating = all(
        labels[i] != labels[i + 1]
        for i in range(len(labels) - 1)
        if labels[i] in ("S1", "S2") and labels[i + 1] in ("S1", "S2")
    )
    if alternating:
        score += 2

    if score >= 7:
        return "high"
    if score >= 4:
        return "medium"
    return "low"


def _empty_result(total_duration: float, peaks: list | None = None) -> dict:
    """Return a minimal result when segmentation fails."""
    return {
        "peaks": [
            {"time_s": round(p["time_s"], 4), "label": "heart_sound", "amplitude": round(p["amplitude"], 4)}
            for p in (peaks or [])
        ],
        "phases": [],
        "heart_rate_bpm": 0.0,
        "rhythm_regularity": 0.0,
        "segmentation_confidence": "low",
        "n_cycles": 0,
        "total_duration_s": round(total_duration, 2),
        "envelope": [],
        "envelope_time": [],
    }
