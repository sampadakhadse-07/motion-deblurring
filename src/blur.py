"""Linear motion-blur model: g = h * f + n with circular convolution.

Angles are in degrees, 0 = horizontal, counter-clockwise, in [0, 180).
Images are float arrays in [0, 1].
"""
import zlib

import numpy as np

# Standard deviation of the additive Gaussian noise, in 8-bit grey levels.
NOISE_SIGMA = {"none": 0.0, "low": 1.0, "medium": 5.0, "high": 15.0}


def motion_psf(length, angle):
    """Straight-line PSF of the given length (px) and angle, normalised to sum 1.

    The segment is sampled at 50 points per pixel and every sample is shared
    bilinearly between its four neighbouring pixels.
    """
    if length <= 1:
        return np.ones((1, 1))
    half = int(np.ceil(length / 2.0)) + 2
    size = 2 * half + 1
    centre = size // 2
    psf = np.zeros((size, size))
    t = np.deg2rad(angle)
    dx, dy = np.cos(t), -np.sin(t)          # image rows grow downwards
    n = int(50 * length) + 1
    s = (np.arange(n) + 0.5) / n * length - length / 2.0
    x = centre + s * dx
    y = centre + s * dy
    x0 = np.floor(x).astype(int)
    y0 = np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    for ox, oy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)),
                      (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        np.add.at(psf, (y0 + oy, x0 + ox), w)
    return psf / psf.sum()


def psf_to_otf(psf, shape):
    """Optical transfer function: PSF zero-padded to `shape`, centred on pixel (0, 0)."""
    padded = np.zeros(shape)
    ph, pw = psf.shape
    padded[:ph, :pw] = psf
    padded = np.roll(padded, (-(ph // 2), -(pw // 2)), axis=(0, 1))
    return np.fft.fft2(padded)


def otf(length, angle, shape):
    """OTF of a motion blur; an undefined or sub-pixel length gives the identity."""
    if length is None or not np.isfinite(length) or length < 1:
        return np.ones(shape, dtype=complex)
    return psf_to_otf(motion_psf(length, angle), shape)


def case_seed(image, length, angle, noise):
    """Fixed noise seed of one case (CRC-32 of its name)."""
    return zlib.crc32(f"{image}-{length}-{angle}-{noise}".encode())


def degrade(f, length, angle, noise, seed):
    """Circular motion blur followed by additive white Gaussian noise."""
    g = np.real(np.fft.ifft2(np.fft.fft2(f) * psf_to_otf(motion_psf(length, angle), f.shape)))
    sigma = NOISE_SIGMA[noise]
    if sigma == 0:
        return g.copy()
    return g + np.random.default_rng(seed).normal(0.0, sigma / 255.0, f.shape)
