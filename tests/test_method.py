"""Basic properties of the blur model, the estimator, the filters and the metrics."""
import os

import numpy as np
import pytest

from src import blur, estimation, restoration
from src.experiments import load_image
from src.metrics import angle_error, psnr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LENA = load_image(os.path.join(ROOT, "data", "images"), "lena")


@pytest.mark.parametrize("L,a", [(5, 0), (12.5, 33), (30, 135)])
def test_psf_sums_to_one(L, a):
    assert np.isclose(blur.motion_psf(L, a).sum(), 1.0)


def test_angle_convention():
    """0 deg is horizontal; a positive angle rises to the right (counter-clockwise on screen)."""
    h = blur.motion_psf(15, 0)
    assert np.count_nonzero(h.sum(axis=1) > 1e-6) <= 2
    d = blur.motion_psf(15, 45)
    ys, xs = np.nonzero(d > 1e-3)
    assert np.corrcoef(xs, ys)[0, 1] < -0.95          # rows grow downwards: right means up


def test_noise_is_reproducible():
    g1 = blur.degrade(LENA, 15, 57, "high", blur.case_seed("lena", 15, 57, "high"))
    g2 = blur.degrade(LENA, 15, 57, "high", blur.case_seed("lena", 15, 57, "high"))
    assert np.array_equal(g1, g2)
    assert np.isclose(np.std(g1 - blur.degrade(LENA, 15, 57, "none", 0)) * 255, 15, rtol=0.05)


@pytest.mark.parametrize("L,a", [(20, 45), (40, 120), (15, 70)])
def test_estimate_noise_free(L, a):
    g = blur.degrade(LENA, L, a, "none", 0)
    est = estimation.estimate(g)
    assert abs(angle_error(est["angle"], a)) <= 1.0
    assert abs(est["length"] - L) <= 1.0


def test_bounded_search_range():
    g = blur.degrade(LENA, 20, 45, "none", 0)
    est = estimation.estimate(g, bounded=True)
    assert estimation.MIN_LENGTH <= est["length"] <= estimation.L_MAX and est["peak_margin"] > 0


def test_angle_error_wraps():
    assert angle_error(179.0, 1.0) == -2.0 and angle_error(1.0, 179.0) == 2.0


def test_inverse_filter_exact_without_noise():
    g = blur.degrade(LENA, 10, 30, "none", 0)
    assert psnr(LENA, restoration.inverse_filter(g, blur.otf(10, 30, g.shape))) > 60


def test_wiener_improves_true_psf():
    g = blur.degrade(LENA, 15, 57, "medium", blur.case_seed("lena", 15, 57, "medium"))
    H = blur.otf(15, 57, g.shape)
    assert psnr(LENA, restoration.wiener(g, H, restoration.auto_k(g))) > psnr(LENA, g)


def test_guard_rejects_low_confidence():
    g = blur.degrade(LENA, 15, 57, "medium", 1)
    out, ok = restoration.kuv_guard(g, blur.otf(15, 57, g.shape), radon_conf=0.0, peak_margin=0.0)
    assert not ok and psnr(LENA, out) >= psnr(LENA, g) - 0.5
