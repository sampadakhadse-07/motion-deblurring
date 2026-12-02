"""Boundary-aware deconvolution: operators and a small restoration."""
import numpy as np
from scipy.signal import fftconvolve

from src import deconv_boundary as D
from src.blur import motion_psf
from src.metrics import psnr


def test_operators_match_fftconvolve_and_are_adjoint():
    rng = np.random.default_rng(1)
    k = motion_psf(13, 35)
    op = D.ValidConv(k, (40, 57))
    x = rng.random(op.x_shape)
    r = rng.random((40, 57))
    assert np.allclose(op.forward(x), fftconvolve(x, k, "valid"), atol=1e-12)
    assert np.allclose(op.adjoint(r), fftconvolve(r, k[::-1, ::-1], "full"), atol=1e-12)
    assert abs(np.vdot(op.forward(x), r) - np.vdot(x, op.adjoint(r))) < 1e-9


def test_gradient_adjoints():
    rng = np.random.default_rng(2)
    x, a, b = rng.random((9, 11)), rng.random((9, 10)), rng.random((8, 11))
    assert abs(np.vdot(D.dx(x), a) - np.vdot(x, D.dxT(a))) < 1e-12
    assert abs(np.vdot(D.dy(x), b) - np.vdot(x, D.dyT(b))) < 1e-12


def test_restoration_of_a_non_periodic_image():
    rng = np.random.default_rng(3)
    yy, xx = np.mgrid[0:96, 0:128]
    f_big = 0.5 + 0.3 * np.sign(np.sin(xx / 7.0) * np.cos(yy / 9.0)) + 0.1 * (xx / 128.0)
    f_big += 0.02 * rng.standard_normal(f_big.shape)
    k = motion_psf(9, 70)
    a = k.shape[0]
    g = fftconvolve(f_big, k, "valid")
    f = f_big[(a - 1) // 2:(a - 1) // 2 + g.shape[0], (a - 1) // 2:(a - 1) // 2 + g.shape[1]]
    g = np.round(np.clip(g, 0, 1) * 255) / 255
    r, _ = D.deconv_sparse(g, k)
    assert psnr(f, r) > psnr(f, g) + 5.0
