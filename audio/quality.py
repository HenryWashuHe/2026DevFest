"""Audio quality scoring — gatekeeper before analysis.

Assesses recording quality to prevent garbage-in-garbage-out and
to inform Gemini how much to trust the acoustic data.
"""

import numpy as np


def score_audio_quality(
    audio: np.ndarray,
    sample_rate: int,
    segmentation: dict | None = None,
) -> dict:
    """Assess recording quality and return a grade with details.

    Args:
        audio: raw or filtered audio signal
        sample_rate: sample rate in Hz
        segmentation: optional segmentation output for SNR estimation

    Returns:
        dict with quality_grade, snr_db, issues list, and usable flag
    """
    issues = []
    score = 10  # start perfect, deduct points

    duration = len(audio) / sample_rate

    # --- Duration check ---
    if duration < 3.0:
        issues.append(f"Recording too short ({duration:.1f}s, need >= 5s)")
        score -= 4
    elif duration < 5.0:
        issues.append(f"Recording short ({duration:.1f}s, recommend >= 10s)")
        score -= 1

    # --- Clipping detection ---
    max_abs = np.max(np.abs(audio))
    if max_abs < 1e-6:
        issues.append("Signal is silent or nearly silent")
        score -= 5
    else:
        clip_threshold = max_abs * 0.99
        clipped_samples = np.sum(np.abs(audio) >= clip_threshold)
        clip_ratio = clipped_samples / len(audio)
        if clip_ratio > 0.01:
            issues.append(f"Clipping detected ({clip_ratio*100:.1f}% of samples)")
            score -= 3
        elif clip_ratio > 0.001:
            issues.append(f"Minor clipping ({clip_ratio*100:.2f}% of samples)")
            score -= 1

    # --- SNR estimation ---
    snr_db = _estimate_snr(audio, sample_rate, segmentation)
    if snr_db < 5:
        issues.append(f"Very low SNR ({snr_db:.1f} dB)")
        score -= 3
    elif snr_db < 10:
        issues.append(f"Low SNR ({snr_db:.1f} dB)")
        score -= 1

    # --- DC offset ---
    dc_offset = abs(np.mean(audio))
    if dc_offset > 0.05 * max_abs and max_abs > 1e-6:
        issues.append(f"DC offset detected ({dc_offset:.4f})")
        score -= 1

    # --- Movement artifact detection ---
    artifact_count = _detect_artifacts(audio, sample_rate, segmentation)
    if artifact_count > 5:
        issues.append(f"Multiple movement artifacts ({artifact_count})")
        score -= 2
    elif artifact_count > 2:
        issues.append(f"Some movement artifacts ({artifact_count})")
        score -= 1

    # --- Compute grade ---
    score = max(0, min(10, score))
    if score >= 8:
        grade = "A"
    elif score >= 6:
        grade = "B"
    elif score >= 4:
        grade = "C"
    else:
        grade = "D"

    return {
        "quality_grade": grade,
        "quality_score": score,
        "snr_db": round(snr_db, 1),
        "clipping_detected": any("lipping" in i for i in issues),
        "artifact_count": artifact_count,
        "duration_s": round(duration, 1),
        "issues": issues,
        "usable": score >= 3,
    }


def _estimate_snr(
    audio: np.ndarray,
    sample_rate: int,
    segmentation: dict | None,
) -> float:
    """Estimate signal-to-noise ratio in dB.

    If segmentation is available, compare energy at S1/S2 peaks vs
    quiet inter-peak regions. Otherwise, use frame-level energy
    percentile method.
    """
    frame_len = int(sample_rate * 0.025)  # 25ms frames
    hop_len = int(sample_rate * 0.010)    # 10ms hop
    n_frames = max(1, (len(audio) - frame_len) // hop_len)

    frame_energy = np.zeros(n_frames)
    for i in range(n_frames):
        start = i * hop_len
        frame = audio[start : start + frame_len]
        frame_energy[i] = np.mean(frame ** 2)

    if np.max(frame_energy) < 1e-12:
        return 0.0

    # Noise floor = 10th percentile of frame energy
    # Signal = 90th percentile
    noise_floor = np.percentile(frame_energy, 10)
    signal_level = np.percentile(frame_energy, 90)

    if noise_floor < 1e-12:
        noise_floor = 1e-12

    snr = 10 * np.log10(signal_level / noise_floor)
    return float(snr)


def _detect_artifacts(
    audio: np.ndarray,
    sample_rate: int,
    segmentation: dict | None,
) -> int:
    """Detect sudden energy spikes inconsistent with cardiac rhythm."""
    frame_len = int(sample_rate * 0.05)  # 50ms frames
    hop_len = int(sample_rate * 0.025)
    n_frames = max(1, (len(audio) - frame_len) // hop_len)

    frame_energy = np.zeros(n_frames)
    for i in range(n_frames):
        start = i * hop_len
        frame = audio[start : start + frame_len]
        frame_energy[i] = np.sqrt(np.mean(frame ** 2))

    if len(frame_energy) < 5:
        return 0

    # Artifacts = frames with energy > 3 std above mean that are
    # NOT near known heart sound peaks
    mean_e = np.mean(frame_energy)
    std_e = np.std(frame_energy)
    threshold = mean_e + 3 * std_e

    spike_frames = np.where(frame_energy > threshold)[0]

    if segmentation and segmentation.get("peaks"):
        peak_times = {p["time_s"] for p in segmentation["peaks"]}
        artifact_count = 0
        for frame_idx in spike_frames:
            frame_time = frame_idx * 0.025  # hop in seconds
            near_peak = any(abs(frame_time - pt) < 0.1 for pt in peak_times)
            if not near_peak:
                artifact_count += 1
        return artifact_count

    # Without segmentation, any spike beyond 3 std is suspicious
    return len(spike_frames)
