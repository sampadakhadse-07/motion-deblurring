"""Processing steps of the web application, built on the unchanged method in ../src.

The method in src/ assumes a square image and circular convolution. A
photograph is neither, so this module adds two border steps from my video test:

- estimation runs on the largest centred square of the image, blended towards
  its mean with a 2-D Hann weight, so that the image borders do not produce
  strong horizontal and vertical lines in the cepstrum;
- before every Wiener filter the image is blended with its circularly blurred
  version near the borders (edge taper), so that the filter does not ring there.
"""
import os
import sys
import time

import numpy as np
from PIL import Image

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # holds the shared src/
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from src import blur, estimation, restoration  # noqa: E402
from src.metrics import psnr, ssim  # noqa: E402

MAX_SIDE = 1024
L_MIN, L_MAX_SLIDER = 1, 60


# ---------------------------------------------------------------- input
def to_gray(pil_image):
    """Grayscale float image in [0, 1], downscaled so that its longest side is at most MAX_SIDE.

    Returns (image, original size, downscaled?)."""
    img = pil_image.convert("L")
    size = img.size
    scaled = max(size) > MAX_SIDE
    if scaled:
        s = MAX_SIDE / max(size)
        img = img.resize((max(1, round(size[0] * s)), max(1, round(size[1] * s))), Image.Resampling.LANCZOS)
    return np.asarray(img, dtype=float) / 255.0, size, scaled


def to_uint8(img):
    return np.round(np.clip(img, 0.0, 1.0) * 255.0).astype(np.uint8)


# ---------------------------------------------------------------- border handling
def centre_square(g):
    n = min(g.shape)
    r0, c0 = (g.shape[0] - n) // 2, (g.shape[1] - n) // 2
    return g[r0:r0 + n, c0:c0 + n]


def hann_window(crop):
    w = np.outer(np.hanning(crop.shape[0]), np.hanning(crop.shape[1]))
    return w * crop + (1.0 - w) * crop.mean()


def edge_taper(g, H, length):
    """Blend g with its circularly blurred version near the borders (raised-cosine ramp)."""
    width = max(int(round(length)), 3) if np.isfinite(length) else 3
    gb = np.real(np.fft.ifft2(np.fft.fft2(g) * H))

    def ramp(n):
        w = min(width, n // 2)
        t = np.ones(n)
        r = 0.5 - 0.5 * np.cos(np.pi * (np.arange(w) + 0.5) / w)
        t[:w], t[n - w:] = r, r[::-1]
        return t

    wgt = np.outer(ramp(g.shape[0]), ramp(g.shape[1]))
    return wgt * g + (1.0 - wgt) * gb


# ---------------------------------------------------------------- estimation
def estimate_blur(g):
    """Blind estimate of the blur angle (deg) and length (px) with the bounded estimator."""
    est = estimation.estimate(hann_window(centre_square(g)), bounded=True)
    conf_ok = est["radon_conf"] >= restoration.GUARD_RADON and est["peak_margin"] >= restoration.GUARD_PEAK
    return dict(angle=est["angle"], length=est["length"], radon_conf=est["radon_conf"],
                peak_margin=est["peak_margin"], confident=bool(conf_ok))


def confidence_label(e):
    if not np.isfinite(e["length"]):
        return "None (no blur length found)"
    return "High" if e["confident"] else "Low"


# ---------------------------------------------------------------- restoration methods
def wiener_auto(g, length, angle):
    """Wiener filter with the given PSF and K = noise variance / signal variance."""
    H = blur.otf(length, angle, g.shape)
    return np.clip(restoration.wiener(edge_taper(g, H, length), H, restoration.auto_k(g)), 0.0, 1.0)


def wiener_manual(g, length, angle, k):
    H = blur.otf(length, angle, g.shape)
    return np.clip(restoration.wiener(edge_taper(g, H, length), H, k), 0.0, 1.0)


def kuv_guard(g, length, angle, radon_conf, peak_margin):
    """My final method: Wiener filter with K(u,v), or the denoised input if the guard rejects the estimate."""
    H = blur.otf(length, angle, g.shape)
    out, deblurred = restoration.kuv_guard(edge_taper(g, H, length), H, radon_conf, peak_margin)
    return np.clip(out, 0.0, 1.0), deblurred


def kuv_manual(g, length, angle):
    """Wiener filter with K(u,v) and the given PSF, without the guard."""
    H = blur.otf(length, angle, g.shape)
    sigma = restoration.noise_sigma_patches(g)
    gt = edge_taper(g, H, length)
    return np.clip(restoration.wiener(gt, H, restoration.k_uv(gt, H, sigma)), 0.0, 1.0)


def timed(fn, *args, **kwargs):
    t0 = time.perf_counter()
    out = fn(*args, **kwargs)
    return out, time.perf_counter() - t0


def quality(sharp, img):
    """(PSNR in dB, SSIM) against the sharp image, or None if it is unknown or of another size."""
    if sharp is None or sharp.shape != img.shape:
        return None
    return psnr(sharp, img), ssim(sharp, img)
