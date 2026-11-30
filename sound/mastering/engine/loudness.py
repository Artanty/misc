"""ITU-R BS.1770-4 loudness measurement + true peak, implemented with numpy/scipy."""
import numpy as np
from scipy.signal import lfilter, resample_poly

# ITU BS.1770 K-weighting biquads (high-shelf stage + RLB high-pass stage)
SHELF_B = [1.53512485958697, -2.6916961894063827, 1.1983928108528528]
SHELF_A = [1.0, -1.6907068924640841, 0.7324870940692079]
HPF_B = [1.0, -1.6907068924640841, 0.7324870940692079]
HPF_A = [1.0, -1.3333327198829646, 0.4405930678973221]


def k_weight(x: np.ndarray, sr: int) -> np.ndarray:
    y = lfilter(SHELF_B, SHELF_A, x, axis=0)
    y = lfilter(HPF_B, HPF_A, y, axis=0)
    return y


def integrated_lufs(x: np.ndarray, sr: int) -> float:
    """Gated integrated loudness (LUFS) of a stereo (n,2) or mono (n,) signal."""
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    y = k_weight(np.asarray(x, dtype=np.float64), sr)
    block = int(round(0.4 * sr))
    hop = block // 4
    n = y.shape[0]
    if n < block:
        ms = float(np.mean(y**2))
        return -0.691 + 10 * np.log10(max(ms, 1e-12))
    # frame-wise mean square per channel, summed across channels (G_L = G_R = 1)
    nblk = 1 + (n - block) // hop
    starts = np.arange(nblk) * hop
    # use cumulative sums for speed
    cs = np.cumsum(y**2, axis=0)
    end_sums = cs[starts + block - 1]  # (nblk, ch)
    start_sums = np.zeros_like(end_sums)
    nz = starts > 0
    start_sums[nz] = cs[starts[nz] - 1]
    sums = end_sums - start_sums
    ms = sums.sum(axis=1) / block  # mean square summed over channels
    lufs_blocks = -0.691 + 10 * np.log10(np.maximum(ms, 1e-12))
    # absolute gate
    above = lufs_blocks > -70.0
    if not np.any(above):
        return -70.0
    gated = lufs_blocks[above]
    rel_thr = gated.mean() - 10.0
    final = gated[gated > rel_thr]
    if not np.any(final):
        return float(gated.mean())
    return float(final.mean())


def true_peak_db(x: np.ndarray, sr: int) -> float:
    """Approximate true peak via 4x oversampling."""
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    up = resample_poly(x, 4, 1, axis=0)
    return float(20 * np.log10(max(np.max(np.abs(up)), 1e-9)))


def normalize_lufs(x: np.ndarray, sr: int, target_lufs: float) -> np.ndarray:
    lufs = integrated_lufs(x, sr)
    gain = target_lufs - lufs
    return (x * (10 ** (gain / 20.0))).astype(np.float64)
