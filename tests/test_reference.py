"""The rewritten code must reproduce the reference implementation (earlier code base, version final-freeze).

tests/reference_cases.csv holds 44 cases computed with that implementation (tests/make_reference.py):
20 from Part 1 (lena, no noise) and 24 from Part 2 (cameraman, all noise levels). Estimated L and theta
must match exactly, every PSNR within 0.01 dB, and the guard decision must be the same.
"""
import csv
import os

import numpy as np
import pytest

from src import blur, estimation, restoration
from src.experiments import PART1_IMAGE, PART2_IMAGE, load_image
from src.metrics import psnr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES = os.path.join(ROOT, "data", "images")
with open(os.path.join(ROOT, "tests", "reference_cases.csv"), newline="") as fh:
    CASES = list(csv.DictReader(fh))


def same(a, b):
    return (np.isnan(a) and np.isnan(b)) or a == b


def test_enough_cases():
    parts = [c["part"] for c in CASES]
    assert len(CASES) >= 30 and parts.count("part1") >= 10 and parts.count("part2") >= 10


@pytest.mark.parametrize("c", [c for c in CASES if c["part"] == "part1"],
                         ids=lambda c: f"part1-L{c['L']}-theta{c['theta']}")
def test_part1_matches_reference(c):
    L, a = int(c["L"]), int(c["theta"])
    g = blur.degrade(load_image(IMAGES, PART1_IMAGE), L, a, "none", blur.case_seed(PART1_IMAGE, L, a, "none"))
    est = estimation.estimate(g, bounded=False)
    assert est["angle"] == float(c["est_theta"])
    assert same(est["length"], float(c["est_L"]))


@pytest.mark.parametrize("c", [c for c in CASES if c["part"] == "part2"],
                         ids=lambda c: f"part2-L{c['L']}-theta{c['theta']}-{c['noise']}")
def test_part2_matches_reference(c):
    L, a, nz = int(c["L"]), int(c["theta"]), c["noise"]
    f = load_image(IMAGES, PART2_IMAGE)
    g = blur.degrade(f, L, a, nz, blur.case_seed(PART2_IMAGE, L, a, nz))
    est = estimation.estimate(g, bounded=True)
    assert est["angle"] == float(c["est_theta"])
    assert same(est["length"], float(c["est_L"]))
    Ht, He = blur.otf(L, a, g.shape), blur.otf(est["length"], est["angle"], g.shape)
    final, ok = restoration.kuv_guard(g, He, est["radon_conf"], est["peak_margin"])
    got = {"psnr_blurred": psnr(f, g), "psnr_inverse_filter": psnr(f, restoration.inverse_filter(g, Ht)),
           "psnr_wiener_true_psf": psnr(f, restoration.wiener_best_k(g, Ht, f)[0]),
           "psnr_wiener_est_psf_autoK": psnr(f, restoration.wiener(g, He, restoration.auto_k(g))),
           "psnr_kuv_guard": psnr(f, final)}
    for k, v in got.items():
        assert abs(v - float(c[k])) < 0.01, k
    assert int(ok) == int(c["guard_deblurred"])
