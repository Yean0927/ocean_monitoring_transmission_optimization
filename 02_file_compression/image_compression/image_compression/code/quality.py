# SPDX-License-Identifier: GPL-2.0-only
# Legacy SSIM definition, unchanged for historical comparability.
import numpy as np
from scipy.ndimage import gaussian_filter


def ssim_rgb(reference: np.ndarray, candidate: np.ndarray) -> float:
    """Compute local-window SSIM averaged over RGB channels.

    Gaussian sigma=1.5 and SciPy's default truncate=4.0 give a 13x13
    support. Use population moments and reflected edges; average all pixels
    and three channels. Preserve this definition for legacy comparability.
    """
    if reference.shape != candidate.shape:
        raise ValueError(f"shape mismatch: {reference.shape} vs {candidate.shape}")

    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    values = []
    for channel in range(3):
        x = reference[:, :, channel]
        y = candidate[:, :, channel]
        mux = gaussian_filter(x, sigma=1.5, mode="reflect")
        muy = gaussian_filter(y, sigma=1.5, mode="reflect")
        mux2 = mux * mux
        muy2 = muy * muy
        muxy = mux * muy
        sigx2 = gaussian_filter(x * x, sigma=1.5, mode="reflect") - mux2
        sigy2 = gaussian_filter(y * y, sigma=1.5, mode="reflect") - muy2
        sigxy = gaussian_filter(x * y, sigma=1.5, mode="reflect") - muxy
        numerator = (2.0 * muxy + c1) * (2.0 * sigxy + c2)
        denominator = (mux2 + muy2 + c1) * (sigx2 + sigy2 + c2)
        values.append(float(np.mean(numerator / denominator)))
    return float(np.mean(values))
