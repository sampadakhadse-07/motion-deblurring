"""The two experiments: one function per case, writing the case folder and returning a summary row."""
import json
import os

import numpy as np
from PIL import Image

from . import blur, estimation, restoration
from .metrics import angle_error, length_error, psnr, ssim
from .plotting import save_column_avg_plot, save_gray, save_radon_plot

PART1_IMAGE = "lena"
PART1_LENGTHS = list(range(10, 81, 5))
PART1_ANGLES = list(range(10, 171, 10))
PART2_IMAGE = "cameraman"
ALL_IMAGES = ["lena", "cameraman", "boat", "house", "peppers", "barbara"]   # Report 1 test images
PART2_LENGTHS = [5, 10, 15, 20, 30]
PART2_ANGLES = [0, 20, 33, 45, 57, 70, 90, 135]
NOISES = ["none", "low", "medium", "high"]


def load_image(images_dir, name):
    """8-bit grayscale PNG as float in [0, 1]."""
    return np.asarray(Image.open(os.path.join(images_dir, f"{name}.png")).convert("L"), dtype=float) / 255.0


def part1_folder(L, a):
    return f"L{L:03d}_theta{a:03d}"


def part2_folder(L, a, noise):
    return f"L{L:02d}_theta{a:03d}_noise-{noise}"


def _estimation_files(folder, f, g, est, L, a):
    save_gray(os.path.join(folder, "original.png"), f)
    save_gray(os.path.join(folder, "blurred.png"), g)
    save_gray(os.path.join(folder, "log_spectrum.png"), estimation.normalise(est["log_spectrum"]))
    save_gray(os.path.join(folder, "modified_cepstrum.png"), estimation.normalise(est["cepstrum"]))
    save_gray(os.path.join(folder, "thresholded_cepstrum.png"), est["mask"].astype(float))
    save_radon_plot(os.path.join(folder, "radon_curve.png"), est["theta"], est["radon_curve"], a, est["angle"])
    save_column_avg_plot(os.path.join(folder, "column_avg_curve.png"), est["detrended"], est["peak"],
                         est["length"], L)


def _estimate_row(L, a, est):
    da, dl = angle_error(est["angle"], a), length_error(est["length"], L)
    return dict(true_L=L, true_theta=a, est_L=est["length"], est_theta=est["angle"], error_L=dl, error_theta=da,
                angle_within_1deg=bool(abs(da) <= 1.0), length_within_1px=bool(np.isfinite(dl) and abs(dl) <= 1.0))


def _write_json(path, row):
    clean = {k: (None if isinstance(v, float) and not np.isfinite(v) else v) for k, v in row.items()}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(clean, fh, indent=2)


def run_part1_case(images_dir, out_dir, L, a, image=PART1_IMAGE):
    """Paper recreation: no noise, Report 1 estimator (full length range)."""
    f = load_image(images_dir, image)
    g = blur.degrade(f, L, a, "none", blur.case_seed(image, L, a, "none"))
    est = estimation.estimate(g, bounded=False)
    folder = os.path.join(out_dir, part1_folder(L, a))
    os.makedirs(folder, exist_ok=True)
    _estimation_files(folder, f, g, est, L, a)
    row = dict(case=part1_folder(L, a), image=image, noise="none", **_estimate_row(L, a, est))
    _write_json(os.path.join(folder, "metrics.json"), row)
    return row


def run_part2_case(images_dir, out_dir, L, a, noise, image=PART2_IMAGE):
    """Restoration comparison with noise, final estimator (length bounded to 3-64 px)."""
    f = load_image(images_dir, image)
    seed = blur.case_seed(image, L, a, noise)
    g = blur.degrade(f, L, a, noise, seed)
    est = estimation.estimate(g, bounded=True)
    folder = os.path.join(out_dir, part2_folder(L, a, noise))
    os.makedirs(folder, exist_ok=True)
    _estimation_files(folder, f, g, est, L, a)

    H_true = blur.otf(L, a, g.shape)
    H_est = blur.otf(est["length"], est["angle"], g.shape)
    k_auto = restoration.auto_k(g)
    w_true, k_best = restoration.wiener_best_k(g, H_true, f)
    final, deblurred = restoration.kuv_guard(g, H_est, est["radon_conf"], est["peak_margin"])
    outputs = {"blurred": g, "inverse_filter": restoration.inverse_filter(g, H_true),
               "wiener_true_psf": w_true, "wiener_est_psf_autoK": restoration.wiener(g, H_est, k_auto),
               "kuv_guard": final}
    for name in ("inverse_filter", "wiener_true_psf", "wiener_est_psf_autoK", "kuv_guard"):
        save_gray(os.path.join(folder, f"{name}.png"), outputs[name])

    row = dict(case=part2_folder(L, a, noise), image=image, noise=noise,
               noise_sigma_grey=blur.NOISE_SIGMA[noise], seed=seed, **_estimate_row(L, a, est))
    for name, img in outputs.items():
        row[f"psnr_{name}"] = psnr(f, img)
        row[f"ssim_{name}"] = ssim(f, img)
    row.update(best_K_true_psf=k_best, auto_K=k_auto, radon_confidence=est["radon_conf"],
               peak_margin=est["peak_margin"], guard_deblurred=deblurred)
    _write_json(os.path.join(folder, "metrics.json"), row)
    return row
