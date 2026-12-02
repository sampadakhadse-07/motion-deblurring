"""Error and image-quality measures."""
import numpy as np
from skimage.metrics import peak_signal_noise_ratio, structural_similarity


def angle_error(est, true):
    """Signed angle error in degrees, modulo 180, in [-90, 90)."""
    return float(np.mod(est - true + 90.0, 180.0) - 90.0)


def length_error(est, true):
    """Signed length error in pixels (NaN if the length was not found)."""
    return float(est - true)


def psnr(ref, img):
    """PSNR in dB; the test image is clipped to [0, 1]."""
    return float(peak_signal_noise_ratio(ref, np.clip(img, 0.0, 1.0), data_range=1.0))


def ssim(ref, img):
    """SSIM with the default 7x7 window; the test image is clipped to [0, 1]."""
    return float(structural_similarity(ref, np.clip(img, 0.0, 1.0), data_range=1.0))
