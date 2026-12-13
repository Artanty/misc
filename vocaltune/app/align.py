"""Reference-guided time alignment.

The reference (guide) and the performance are described with chroma plus MFCC
frames.  A banded dynamic time warp recovers a monotonic frame mapping, which
is then converted into a Rubber Band time map.  Unvoiced frames are mapped
through interpolation and the local slope is bounded so breaths and pauses do
not get stretched into words.
"""
from __future__ import annotations

from dataclasses import dataclass

import librosa
import numpy as np
from numba import njit
from scipy.ndimage import median_filter

from .config import Settings
from .maps import TimeMap, make_time_map

MAX_DTW_FRAMES = 12000


@njit(cache=True)
def _dtw_banded(feat_a: np.ndarray, feat_b: np.ndarray, band_rad: float, penalty: float):
    n = feat_a.shape[0]
    m = feat_b.shape[0]
    ptr = np.full((n, m), -1, np.int8)
    prev = np.full(m, np.inf, dtype=np.float64)
    cur = np.full(m, np.inf, dtype=np.float64)
    width = int(max(8.0, band_rad * max(n, m)))

    for j in range(m):
        if j > width:
            break
        cost = 1.0 - np.dot(feat_a[0], feat_b[j])
        if j == 0:
            prev[0] = cost
        else:
            prev[j] = prev[j - 1] + cost + penalty
            ptr[0, j] = 2

    for i in range(1, n):
        cur[:] = np.inf
        center = i * (m - 1) / max(1, n - 1)
        lo = max(0, int(np.floor(center - width)))
        hi = min(m - 1, int(np.ceil(center + width)))
        for j in range(lo, hi + 1):
            cost = 1.0 - np.dot(feat_a[i], feat_b[j])
            best = np.inf
            code = -1
            if j > 0 and prev[j - 1] < best:
                best = prev[j - 1]
                code = 0
            if prev[j] < best:
                best = prev[j]
                code = 1
            if j > lo and cur[j - 1] < best:
                best = cur[j - 1]
                code = 2
            if code >= 0:
                cur[j] = best + cost + (penalty if code else 0.0)
                ptr[i, j] = code
        tmp = prev
        prev = cur
        cur = tmp

    path = np.empty((n + m, 2), dtype=np.int32)
    i = n - 1
    j = m - 1
    k = 0
    while i >= 0 and j >= 0 and k < len(path):
        path[k, 0] = i
        path[k, 1] = j
        k += 1
        if i == 0 and j == 0:
            break
        code = ptr[i, j]
        if code == 0:
            i -= 1
            j -= 1
        elif code == 1:
            i -= 1
        elif code == 2:
            j -= 1
        else:
            break
    return path[:k][::-1], float(prev[m - 1])


def _zscore(features: np.ndarray) -> np.ndarray:
    mu = features.mean(axis=1, keepdims=True)
    sd = features.std(axis=1, keepdims=True) + 1e-9
    return (features - mu) / sd


def extract_features(y: np.ndarray, sr: int, settings: Settings):
    hop = settings.hop_length
    chroma = librosa.feature.chroma_cqt(
        y=y,
        sr=sr,
        hop_length=hop,
        fmin=settings.fmin,
        n_chroma=12,
        norm=2,
    )
    mfcc = librosa.feature.mfcc(
        y=y,
        sr=sr,
        n_mfcc=20,
        n_fft=settings.n_fft,
        hop_length=hop,
    )
    rms = librosa.feature.rms(
        y=y, frame_length=settings.n_fft, hop_length=hop
    )[0]
    features = np.vstack([_zscore(chroma), 0.7 * _zscore(mfcc)]).T
    norms = np.linalg.norm(features, axis=1, keepdims=True) + 1e-9
    features = np.ascontiguousarray(features / norms, dtype=np.float32)
    return features, rms.astype(np.float64)


def voiced_mask(rms: np.ndarray, db: float = -42.0) -> np.ndarray:
    peak = float(np.max(rms)) if len(rms) else 0.0
    if peak <= 1e-9:
        return np.zeros(len(rms), dtype=bool)
    threshold = peak * (10.0 ** (db / 20.0))
    mask = rms > threshold
    if len(mask) >= 5:
        mask = median_filter(mask.astype(np.uint8), size=5).astype(bool)
    return mask


def _decimate(features: np.ndarray, factor: int) -> np.ndarray:
    n = len(features)
    if factor <= 1:
        return features
    usable = (n // factor) * factor
    return features[:usable].reshape(usable // factor, factor, -1).mean(axis=1)


def dtw_path(
    ref_features: np.ndarray,
    tgt_features: np.ndarray,
    *,
    band_rad: float = 0.25,
    penalty: float = 0.04,
) -> tuple[np.ndarray, float]:
    longest = max(len(ref_features), len(tgt_features))
    factor = max(1, int(np.ceil(longest / MAX_DTW_FRAMES)))
    factor = min(factor, len(ref_features), len(tgt_features))
    ref_f = _decimate(ref_features, factor).astype(np.float32)
    tgt_f = _decimate(tgt_features, factor).astype(np.float32)
    path, cost = _dtw_banded(ref_f, tgt_f, float(band_rad), float(penalty))
    path = (path.astype(np.float64) + 0.5) * factor
    return path, cost


def path_to_time_map(
    path: np.ndarray,
    *,
    n_tgt_frames: int,
    n_ref_frames: int,
    sr: int,
    target_duration: float,
    reference_duration: float,
    tgt_voiced: np.ndarray,
    ref_voiced: np.ndarray,
    settings: Settings,
) -> tuple[TimeMap, dict]:
    hop = settings.hop_length
    ref_frame = np.clip(path[:, 0], 0, n_ref_frames - 1)
    tgt_frame = np.clip(path[:, 1], 0, n_tgt_frames - 1)
    order = np.argsort(tgt_frame, kind="stable")
    tgt_sorted = tgt_frame[order]
    ref_sorted = ref_frame[order]
    uniq, starts = np.unique(tgt_sorted, return_index=True)
    sums = np.add.reduceat(ref_sorted, starts)
    counts = np.diff(np.append(starts, len(ref_sorted)))
    mean_ref = sums / np.maximum(counts, 1)
    ref_of_frame = np.interp(np.arange(n_tgt_frames), uniq, mean_ref)

    src = np.arange(n_tgt_frames, dtype=np.float64) * hop / sr
    dst = ref_of_frame * hop / sr
    dst = src + settings.align_strength * (dst - src)

    offset = float(np.median(dst - src))
    limit = settings.max_shift_ms / 1000.0
    corr = np.clip(dst - src - offset, -limit, limit)
    dst = src + corr

    ref_round = np.clip(np.rint(ref_of_frame).astype(int), 0, n_ref_frames - 1)
    reliable = tgt_voiced & ref_voiced[ref_round]
    if reliable.sum() >= 2:
        first = int(np.argmax(reliable))
        last = int(len(reliable) - 1 - np.argmax(reliable[::-1]))
        idx = np.arange(n_tgt_frames)
        dst = np.where(idx < first, src, dst)
        tail_offset = dst[last] - src[last]
        dst = np.where(idx > last, src + tail_offset, dst)
        interior = (idx > first) & (idx < last) & ~reliable
        if interior.any():
            interp = np.interp(idx, idx[reliable], dst[reliable])
            dst = np.where(interior, interp, dst)

    dst = np.clip(dst, 0.0, target_duration)

    step = max(1, int(round(settings.keyframe_ms / 1000.0 * sr / hop)))
    picks = list(range(step, n_tgt_frames, step))
    if n_tgt_frames - 1 not in picks:
        picks.append(n_tgt_frames - 1)
    if reliable.sum() >= 2:
        for edge in (first, last):
            if edge > 0 and edge not in picks:
                picks.append(edge)
    picks = sorted(set(p for p in picks if p > 0 and src[p] < target_duration))

    src_keys = np.concatenate([[0.0], src[picks], [target_duration]])
    dst_keys = np.concatenate([[0.0], dst[picks], [target_duration]])
    time_map = make_time_map(
        src_keys,
        dst_keys,
        sr=sr,
        n_samples=max(1, int(round(target_duration * sr))),
        max_stretch=settings.max_stretch,
    )

    voiced_idx = np.flatnonzero(reliable)
    shifts = (dst - src)[voiced_idx] * 1000.0 if len(voiced_idx) else np.array([0.0])
    report = {
        "dtw_frames": int(len(path)),
        "analysis_frames": int(n_tgt_frames),
        "voiced_ratio": round(float(reliable.mean()) if len(reliable) else 0.0, 3),
        "global_offset_ms": round(offset * 1000.0, 2),
        "mean_abs_shift_ms": round(float(np.mean(np.abs(shifts))), 2),
        "p95_abs_shift_ms": round(float(np.percentile(np.abs(shifts), 95)), 2),
        "max_abs_shift_ms": round(float(np.max(np.abs(shifts))), 2),
        "keyframes": int(time_map.keyframes),
    }
    time_map.meta = report
    return time_map, report


def estimate_time_map(
    target: np.ndarray,
    reference: np.ndarray,
    sr: int,
    settings: Settings,
) -> tuple[TimeMap, dict]:
    if len(target) < settings.n_fft or len(reference) < settings.n_fft:
        raise ValueError("audio is too short to align")
    tgt_feat, tgt_rms = extract_features(target, sr, settings)
    ref_feat, ref_rms = extract_features(reference, sr, settings)
    tgt_voiced = voiced_mask(tgt_rms, settings.voiced_db)
    ref_voiced = voiced_mask(ref_rms, settings.voiced_db)
    path, _cost = dtw_path(
        ref_feat,
        tgt_feat,
        band_rad=settings.align_band_rad,
        penalty=settings.align_penalty,
    )
    return path_to_time_map(
        path,
        n_tgt_frames=len(tgt_feat),
        n_ref_frames=len(ref_feat),
        sr=sr,
        target_duration=len(target) / float(sr),
        reference_duration=len(reference) / float(sr),
        tgt_voiced=tgt_voiced,
        ref_voiced=ref_voiced,
        settings=settings,
    )
