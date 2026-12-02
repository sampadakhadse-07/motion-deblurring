"""Periodic-plus-smooth decomposition of a non-periodic image (Moisan 2011).

The FFT treats an image as periodic. Mismatched opposite borders act like sharp edges
on the image axes and put a bright horizontal and vertical cross into the spectrum.
periodic_smooth(u) splits u = p + s, with p periodic and s smooth; the spectrum of p
has no border cross and, unlike a window, p keeps the content near the borders.

L. Moisan, "Periodic plus smooth image decomposition", J. Math. Imaging Vis. 39 (2011).
"""
from functools import lru_cache

import numpy as np


@lru_cache(maxsize=16)
def _ps_denominator(M, N):
    """Eigenvalues of the periodic 5-point Laplacian on an M x N grid,
    2cos(2 pi q/M) + 2cos(2 pi r/N) - 4 (<= 0, zero only at q = r = 0). The (0, 0) entry
    is set to 1 to avoid 0/0; the caller zeroes s_hat[0, 0]. Cached per shape (read-only)."""
    q = np.arange(M)[:, None]
    r = np.arange(N)[None, :]
    den = 2.0 * np.cos(2.0 * np.pi * q / M) + 2.0 * np.cos(2.0 * np.pi * r / N) - 4.0
    den[0, 0] = 1.0
    den.setflags(write=False)
    return den


def border_jump_image(u):
    """Boundary image v (non-zero only on the border):
      v[0, :]  = u[-1, :] - u[0, :],   v[-1, :] = -v[0, :]
      v[:, 0] += u[:, -1] - u[:, 0],   v[:, -1] -= u[:, -1] - u[:, 0]"""
    u = np.asarray(u, dtype=float)
    v = np.zeros_like(u)
    v[0, :] = u[-1, :] - u[0, :]
    v[-1, :] = -v[0, :]
    v[:, 0] += u[:, -1] - u[:, 0]
    v[:, -1] -= u[:, -1] - u[:, 0]
    return v


def periodic_smooth(u):
    """u = p + s. s solves the periodic Poisson equation Lap_per(s) = v (v = border-jump
    image) with mean(s) = 0, i.e. s_hat = FFT(v) / den, s_hat[0, 0] = 0. Works for any
    M x N. Returns (p, s), both float64."""
    u = np.asarray(u, dtype=float)
    if u.ndim != 2:
        raise ValueError("periodic_smooth expects a 2-D image")
    if not np.isfinite(u).all():
        raise ValueError("periodic_smooth expects a finite image (no NaN/inf)")
    M, N = u.shape
    v = border_jump_image(u)
    s_hat = np.fft.fft2(v) / _ps_denominator(M, N)
    s_hat[0, 0] = 0.0
    s = np.real(np.fft.ifft2(s_hat))
    return u - s, s
