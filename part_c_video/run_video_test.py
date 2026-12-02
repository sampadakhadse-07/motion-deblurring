"""Video blur test, step 1: synthetic motion blur with known ground truth.

    python part_c_video/run_video_test.py            # all cores
    python part_c_video/run_video_test.py --jobs 1   # single process

Reads the input video, makes a 960x540 grayscale ground-truth video, blurs every frame
with a known PSF and runs two tests: a typical case (L = 15 px, theta = 30 deg) and a best
case selected from my earlier image results. In every frame the blur is estimated with the
estimator of src/ and smoothed over time (Kalman filter; a running median for comparison).
Every frame is restored with the boundary-aware deconvolution with a sparse gradient prior
(deconv_boundary.py) and with reference Wiener filters. The regularisation weight is taken
from tuning/lambda_selection.csv, which tune_lambda.py makes on the tuning images if it is
missing. Writes frames/, videos/, results/ and figures/ next to this file; existing outputs
are replaced.
"""
import argparse
import glob
import os
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")          # one math thread per worker process

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                # project root: src/, data/ and the image results
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import cv2  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.ndimage import uniform_filter  # noqa: E402
from scipy.signal import fftconvolve  # noqa: E402

from src import deconv_boundary as DB  # noqa: E402
import tune_lambda  # noqa: E402
from src.boundary import periodic_smooth  # noqa: E402
from src.blur import NOISE_SIGMA, case_seed, motion_psf, otf  # noqa: E402
from src.estimation import estimate, log_spectrum, modified_cepstrum  # noqa: E402
from src.metrics import angle_error, length_error, psnr, ssim  # noqa: E402
from src.plotting import META, save_gray  # noqa: E402
from src.restoration import (GUARD_OOR, GUARD_PEAK, GUARD_RADON, K_GRID, denoise, kuv_guard,  # noqa: E402
                             noise_sigma_patches, out_of_range, wiener, wiener_best_k)
from src.temporal import kalman_track, running_median  # noqa: E402

VIDEO_IN = os.path.join(ROOT, "data", "video", "16951167_3840_2160_30fps.mp4")
FRAMES, VIDEOS, RESULTS, FIG = (os.path.join(HERE, d) for d in ("frames", "videos", "results", "figures"))
WIDTH, HEIGHT, FPS = 960, 540, 30
SAVE_EVERY = 10          # PNG frames are saved for every 10th frame
TIME_EVERY = 56          # frames timed again in one process (10 per run)
WIN = 256                # size of the estimation window
TEXTURE = 15             # neighbourhood size of the local variance used to place the window
FLAT_STD = 2.0 / 255     # a sharp pixel is "flat" if its 15x15 standard deviation is below 2 grey levels
SKY_ROWS = 200           # the sky region: top 200 rows of the frame
BATCH = 48               # frames processed per batch (bounds memory use)
SAMPLE_FRAME = 0         # frame shown in Figure 4 (within the first 4 s)
DIAG_FRAME = 0           # frame of the spectral diagnosis (Figure 6)

TYPICAL = (15, 30)
BEST_RULE = dict(L_min=10, L_max=30, excluded_angles=(0, 90))
METHODS = ["blurred", "wiener_true_plain", "wiener_true_ps", "kuv_guard_ps", "boundary_sparse_noguard",
           "boundary_sparse"]
LABEL = {"blurred": "Blurred (no restoration)",
         "wiener_true_plain": "Plain Wiener (true PSF, best K)",
         "wiener_true_ps": "Wiener (true PSF, best K), P+S",
         "kuv_guard_ps": "K(u,v) + guard, P+S (previous final)",
         "boundary_sparse_noguard": "Boundary-aware + sparse, no guard",
         "boundary_sparse": "Boundary-aware + sparse + guard"}
SHORT = {"blurred": "Blurred", "wiener_true_plain": "Plain Wiener\ntrue PSF", "wiener_true_ps": "Wiener true PSF\nP+S",
         "kuv_guard_ps": "K(u,v)+guard\nP+S", "boundary_sparse_noguard": "Boundary + sparse\nno guard",
         "boundary_sparse": "Boundary + sparse\n+ guard"}
COLOR = {"blurred": "#7f7f7f", "wiener_true_plain": "#CC79A7", "wiener_true_ps": "#009E73",
         "kuv_guard_ps": "#E69F00", "boundary_sparse_noguard": "#56B4E9", "boundary_sparse": "#0072B2"}
EST = {"framewise": ("est_theta", "est_L"), "kalman": ("kalman_theta", "kalman_L"),
       "median": ("median_theta", "median_L")}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9})


# ---------------------------------------------------------------- best-case selection
def select_best_case():
    """Best blur pair from my earlier image results (no noise): L in 10-30 px, theta not
    0 or 90 deg, angle within 1 deg and length within 1 px on every test image in Part 2
    and, where the pair was also tested there, in Part 1; ranked by the mean PSNR gain of
    K(u,v) + guard over the blurred input. Returns (L, theta) and the ranked table."""
    p2 = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(os.path.join(
        ROOT, "part_b_restoration", "results", "summary_*.csv"))))
    p1 = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(os.path.join(
        ROOT, "part_a_blur_estimation", "results", "summary_*.csv"))))
    p2 = p2[p2.noise == "none"]

    def eligible(d):
        return d[d.true_L.between(BEST_RULE["L_min"], BEST_RULE["L_max"])
                 & ~d.true_theta.isin(BEST_RULE["excluded_angles"])]

    p1, p2 = eligible(p1), eligible(p2)
    p2 = p2.assign(ok=p2.angle_within_1deg & p2.length_within_1px, gain=p2.psnr_kuv_guard - p2.psnr_blurred)
    p1 = p1.assign(ok=p1.angle_within_1deg & p1.length_within_1px)
    t = p2.groupby(["true_L", "true_theta"]).agg(
        images=("image", "nunique"), part2_correct=("ok", "sum"),
        max_abs_theta_error=("error_theta", lambda x: x.abs().max()),
        max_abs_L_error=("error_L", lambda x: x.abs().max()),
        mean_psnr_blurred=("psnr_blurred", "mean"), mean_psnr_kuv_guard=("psnr_kuv_guard", "mean"),
        mean_gain_db=("gain", "mean"))
    t = t.join(p1.groupby(["true_L", "true_theta"]).agg(part1_images=("ok", "size"), part1_correct=("ok", "sum")))
    t["all_correct"] = (t.part2_correct == t.images) & (t.part1_correct.isna() | (t.part1_correct == t.part1_images))
    t = t.reset_index().sort_values(["all_correct", "mean_gain_db"], ascending=[False, False]).reset_index(drop=True)
    best = t.iloc[0]
    return (int(best.true_L), int(best.true_theta)), t


# ---------------------------------------------------------------- degradation
def blur_linear(f, length, angle, noise, seed):
    """Realistic degradation: linear convolution (frame reflected at its borders by the
    PSF size, so no wrap-around), Gaussian noise, clipping to [0, 1] and 8-bit rounding."""
    k = motion_psf(length, angle)
    p = k.shape[0]
    g = fftconvolve(np.pad(f, p, mode="reflect"), k, mode="same")[p:p + f.shape[0], p:p + f.shape[1]]
    sigma = NOISE_SIGMA[noise]
    if sigma > 0:
        g = g + np.random.default_rng(seed).normal(0.0, sigma / 255.0, f.shape)
    return np.round(np.clip(g, 0.0, 1.0) * 255.0) / 255.0


def blurred_frame(idx, sharp_u8, test):
    L, a, noise = test["L"], test["theta"], test["noise"]
    f = sharp_u8.astype(float) / 255.0
    return f, blur_linear(f, L, a, noise, case_seed(f"frame{idx:04d}", L, a, noise))


# ---------------------------------------------------------------- estimation window
def texture_window(g):
    """Top-left corner of the 256x256 window in the lower half of the frame with the
    highest mean local variance (variance in 15x15 neighbourhoods of the blurred frame)."""
    var = uniform_filter(g * g, TEXTURE) - uniform_filter(g, TEXTURE) ** 2
    S = np.pad(np.cumsum(np.cumsum(var, 0), 1), ((1, 0), (1, 0)))        # integral image
    tot = S[WIN:, WIN:] - S[:-WIN, WIN:] - S[WIN:, :-WIN] + S[:-WIN, :-WIN]
    r0 = g.shape[0] // 2
    r, c = np.unravel_index(np.argmax(tot[r0:, :]), tot[r0:, :].shape)  # window fully in the lower half
    return int(r + r0), int(c)


def hann_window(crop):
    """Blend the window towards its mean with a 2-D Hann weight, so that its borders do
    not produce the strong horizontal and vertical lines of a non-periodic image."""
    w = np.outer(np.hanning(crop.shape[0]), np.hanning(crop.shape[1]))
    return w * crop + (1.0 - w) * crop.mean()


# ---------------------------------------------------------------- pass 1: frame-wise estimate
def estimate_frame(idx, sharp_u8, test):
    _, g = blurred_frame(idx, sharp_u8, test)
    t0 = time.perf_counter()
    r, c = texture_window(g)
    e = estimate(hann_window(g[r:r + WIN, c:c + WIN]), bounded=True)
    return dict(frame=idx, est_L=e["length"], est_theta=e["angle"], window_row=r, window_col=c,
                radon_conf=e["radon_conf"], peak_margin=e["peak_margin"], t_estimate_s=time.perf_counter() - t0)


# ---------------------------------------------------------------- pass 2: restoration
def wiener_best_k_ps(g, H, f):
    """Wiener with the true PSF and the best constant K on the periodic part p of
    g = p + s (periodic-plus-smooth decomposition); the smooth part s is added back."""
    p, s = periodic_smooth(g)
    best = (-np.inf, None)
    for K in K_GRID:
        r = wiener(p, H, K) + s
        q = psnr(f, r)
        if q > best[0]:
            best = (q, r)
    return best[1]


def guard_ps(g, H, conf, margin):
    p, s = periodic_smooth(g)
    out, ok = kuv_guard(p, H, conf, margin)
    return (out + s if ok else denoise(g, noise_sigma_patches(g))), ok


def boundary_guarded(g, length, angle, conf, margin, lam):
    """Boundary-aware deconvolution with the sparse prior and the guard of src/: the frame
    is only denoised if the Radon confidence or the cepstral peak margin of the frame's own
    measurement is below the thresholds of src/, or if more than 1 % of the restored pixels
    lie outside [-0.05, 1.05]. Returns (guarded output, unguarded output, deblurred?)."""
    if not (np.isfinite(length) and length >= 1):
        d = denoise(g, noise_sigma_patches(g))
        return d, d, False
    r, _ = DB.deconv_sparse(g, motion_psf(length, angle), lam)
    ok = conf >= GUARD_RADON and margin >= GUARD_PEAK and out_of_range(r) < GUARD_OOR
    return (r if ok else denoise(g, noise_sigma_patches(g))), r, bool(ok)


def flat_mask(f):
    sd = np.sqrt(np.maximum(uniform_filter(f * f, TEXTURE) - uniform_filter(f, TEXTURE) ** 2, 0))
    return sd < FLAT_STD


def restore_frame(idx, sharp_u8, test, e, lam, keep_all=False):
    """All restorations of one frame. e: its estimates (Kalman estimate used) and the guard inputs."""
    f, g = blurred_frame(idx, sharp_u8, test)
    L, a = test["L"], test["theta"]
    H_true = otf(L, a, g.shape)
    H_kf = otf(e["kalman_L"], e["kalman_theta"], g.shape)
    conf, margin = e["radon_conf"], e["peak_margin"]
    imgs, row = {"blurred": g}, {}
    t0 = time.perf_counter()
    imgs["wiener_true_plain"], row["best_K_plain"] = wiener_best_k(g, H_true, f)
    row["t_wiener_plain_s"] = time.perf_counter() - t0
    imgs["wiener_true_ps"] = wiener_best_k_ps(g, H_true, f)
    imgs["kuv_guard_ps"], row["guard_deblurred_kuv"] = guard_ps(g, H_kf, conf, margin)
    t0 = time.perf_counter()
    imgs["boundary_sparse"], imgs["boundary_sparse_noguard"], row["guard_deblurred"] = boundary_guarded(
        g, e["kalman_L"], e["kalman_theta"], conf, margin, lam)
    row["t_boundary_sparse_s"] = time.perf_counter() - t0
    flat = flat_mask(f)
    for m, img in imgs.items():
        c = np.clip(img, 0, 1)
        row[f"psnr_{m}"] = psnr(f, c)
        row[f"psnr_sky_{m}"] = psnr(f[:SKY_ROWS], c[:SKY_ROWS])
        row[f"ssim_{m}"] = ssim(f, c)
        row[f"ripple_{m}"] = float(255 * np.sqrt(np.mean((c - f)[flat] ** 2)))
    if keep_all:
        return row, imgs
    return row, {m: np.round(255 * np.clip(imgs[m], 0, 1)).astype(np.uint8)
                 for m in ("blurred", "wiener_true_plain", "boundary_sparse")}


def _estimate(task):
    return estimate_frame(*task)


def _restore(task):
    return restore_frame(*task)


# ---------------------------------------------------------------- video I/O
def read_sharp_frames():
    """All frames of the input video, grayscale, downscaled to 960x540 with INTER_AREA (uint8)."""
    cap = cv2.VideoCapture(VIDEO_IN)
    if not cap.isOpened():
        raise SystemExit(f"cannot open {VIDEO_IN}")
    frames = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        frames.append(cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA))
    cap.release()
    return frames


def writer(path, size):
    w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), FPS, size)
    if not w.isOpened():
        raise SystemExit(f"cannot write {path}")
    return w


def bgr(u8):
    return cv2.cvtColor(u8, cv2.COLOR_GRAY2BGR)


def text(img, s, org, scale=0.7):
    cv2.putText(img, s, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 4, cv2.LINE_AA)
    cv2.putText(img, s, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 1, cv2.LINE_AA)


def side_by_side(sharp, u8, row):
    """Sharp | Blurred | Plain Wiener (true PSF) | Boundary-aware + sparse (estimated PSF)."""
    band = np.zeros((70, 4 * WIDTH, 3), np.uint8)
    body = np.hstack([bgr(sharp), bgr(u8["blurred"]), bgr(u8["wiener_true_plain"]), bgr(u8["boundary_sparse"])])
    heads = ["Sharp (ground truth)", "Blurred", "Plain Wiener (true PSF)",
             "Boundary-aware + sparse (est. PSF)" + ("" if row["guard_deblurred"] else " [guard: denoised only]")]
    for k, s in enumerate(heads):
        text(band, s, (10 + k * WIDTH, 28))

    def fmt(L, th):
        return f"L = {L:.1f} px, theta = {th:.1f} deg" if np.isfinite(L) else f"L not found, theta = {th:.1f} deg"

    info = (f"frame {int(row['frame'])}   true: L = {row['true_L']} px, theta = {row['true_theta']} deg   |   "
            f"frame-wise est.: {fmt(row['est_L'], row['est_theta'])}   |   "
            f"Kalman est. (used): {fmt(row['kalman_L'], row['kalman_theta'])}")
    text(band, info, (10, 60), 0.6)
    out = np.vstack([band, body])
    for k, m in enumerate(["blurred", "wiener_true_plain", "boundary_sparse"], start=1):
        text(out, f"PSNR {row[f'psnr_{m}']:.2f} dB", (k * WIDTH + 10, out.shape[0] - 15), 0.6)
    return out


# ---------------------------------------------------------------- per-frame table and summary
def finish_table(df):
    for tag, (th, L) in EST.items():
        df[f"theta_error_{tag}"] = [angle_error(e, t) for e, t in zip(df[th], df.true_theta)]
        df[f"L_error_{tag}"] = [length_error(e, t) for e, t in zip(df[L], df.true_L)]
        df[f"correct_{tag}"] = (df[f"theta_error_{tag}"].abs() <= 1) & (df[f"L_error_{tag}"].abs() <= 1)
    cols = ["frame", "test", "true_L", "true_theta", "noise", "est_L", "est_theta", "kalman_L", "kalman_theta",
            "median_L", "median_theta"]
    cols += [f"{q}_{tag}" for tag in EST for q in ("L_error", "theta_error", "correct")]
    cols += ["kalman_accepted", "window_row", "window_col", "radon_conf", "peak_margin", "guard_deblurred",
             "guard_deblurred_kuv", "best_K_plain"]
    cols += [f"{q}_{m}" for m in METHODS for q in ("psnr", "psnr_sky", "ssim", "ripple")]
    cols += ["t_estimate_s", "t_wiener_plain_s", "t_boundary_sparse_s"]
    return df[cols]


def failure_ranges(df, test):
    """Runs of consecutive frames whose estimate misses the tolerance (|dtheta| > 1 deg or |dL| > 1 px)."""
    rows = []
    for tag, (th, L) in EST.items():
        bad = ~df[f"correct_{tag}"].to_numpy()
        k = 0
        while k < len(bad):
            if not bad[k]:
                k += 1
                continue
            j = k
            while j + 1 < len(bad) and bad[j + 1]:
                j += 1
            d = df.iloc[k:j + 1]
            rows.append(dict(test=test, estimate=tag, first_frame=int(d.frame.iloc[0]), last_frame=int(d.frame.iloc[-1]),
                             frames=len(d), median_est_theta=d[th].median(), median_est_L=d[L].median(),
                             max_abs_theta_error=d[f"theta_error_{tag}"].abs().max(),
                             max_abs_L_error=d[f"L_error_{tag}"].abs().max(),
                             median_window_col=d.window_col.median(), median_radon_conf=d.radon_conf.median()))
            k = j + 1
    return pd.DataFrame(rows)


def summarise(df, test, lam):
    d = dict(test=test["name"], case=test["case"], true_L=test["L"], true_theta=test["theta"], noise=test["noise"],
             frames=len(df), lambda_sparse=lam)
    for tag in EST:
        d[f"angle_ok_pct_{tag}"] = 100 * (df[f"theta_error_{tag}"].abs() <= 1).mean()
        d[f"length_ok_pct_{tag}"] = 100 * (df[f"L_error_{tag}"].abs() <= 1).mean()
        d[f"both_ok_pct_{tag}"] = 100 * df[f"correct_{tag}"].mean()
        d[f"mean_abs_theta_error_{tag}"] = df[f"theta_error_{tag}"].abs().mean()
        d[f"max_abs_theta_error_{tag}"] = df[f"theta_error_{tag}"].abs().max()
        d[f"mean_abs_L_error_{tag}"] = df[f"L_error_{tag}"].abs().mean()
        d[f"max_abs_L_error_{tag}"] = df[f"L_error_{tag}"].abs().max()
    d["kalman_rejected_pct"] = 100 * (~df.kalman_accepted).mean()
    d["guard_triggered_pct"] = 100 * (~df.guard_deblurred).mean()
    d["guard_triggered_kuv_pct"] = 100 * (~df.guard_deblurred_kuv).mean()
    for m in METHODS:
        for q in ("psnr", "psnr_sky", "ssim", "ripple"):
            d[f"mean_{q}_{m}"] = df[f"{q}_{m}"].mean()
    d["frames_below_blurred_boundary_sparse"] = int((df.psnr_boundary_sparse < df.psnr_blurred).sum())
    return d


def time_single_process(sharp, test, est_all, lam):
    """Seconds per frame with one process and no other work running: every 56th frame is
    processed again in the main process after the parallel run."""
    rows = []
    for i in range(0, len(sharp), TIME_EVERY):
        e = estimate_frame(i, sharp[i], test)
        k = est_all.loc[i]
        _, g = blurred_frame(i, sharp[i], test)
        t0 = time.perf_counter()
        boundary_guarded(g, k.kalman_L, k.kalman_theta, k.radon_conf, k.peak_margin, lam)
        t1 = time.perf_counter()
        wiener(g, otf(test["L"], test["theta"], g.shape), 1e-2)
        rows.append((e["t_estimate_s"], t1 - t0, time.perf_counter() - t1))
    t = np.array(rows)
    return dict(timed_frames=len(t), median_s_estimate=float(np.median(t[:, 0])),
                median_s_boundary_sparse=float(np.median(t[:, 1])),
                median_s_estimate_plus_boundary_sparse=float(np.median(t[:, 0] + t[:, 1])),
                median_s_plain_wiener_one_K=float(np.median(t[:, 2])))


# ---------------------------------------------------------------- figures
def caption(fig, s, y=0.01):
    fig.text(0.5, y, s, ha="center", va="bottom", fontsize=9)


def save_fig(fig, name):
    fig.savefig(os.path.join(FIG, name), dpi=130, metadata=META)
    plt.close(fig)


def fig_estimate(dfs, tests, which, num, name):
    unit, q = ("°", "angle θ") if which == "theta" else ("px", "length L")
    fig, axes = plt.subplots(len(dfs), 1, figsize=(10, 3.4 * len(dfs) + 1.1), squeeze=False)
    lines = []
    for ax, t in zip(axes[:, 0], tests):
        df = dfs[t["name"]]
        true = t["theta"] if which == "theta" else t["L"]
        col = "theta" if which == "theta" else "L"
        ax.plot(df.frame, df[f"est_{col}"], ".", ms=3, color="#D55E00", alpha=0.7, label="frame-wise estimate")
        ax.plot(df.frame, df[f"median_{col}"], "-", lw=1.0, color="#E69F00", label="running median (last 9 frames)")
        ax.plot(df.frame, df[f"kalman_{col}"], "-", lw=1.6, color="#0072B2", label="Kalman estimate (used)")
        ax.axhline(true, color="#009E73", lw=1.3, ls="--", label=f"true value ({true} {unit})")
        ax.set_xlabel("frame number")
        ax.set_ylabel(f"estimated {q} ({unit})")
        ax.set_title(f"{t['case'].capitalize()} case: true L = {t['L']} px, θ = {t['theta']}°, no noise")
        ax.set_xlim(-5, df.frame.max() + 5)
        ax.grid(alpha=0.3)
        ax.legend(loc="best", fontsize=8)
        err = "theta_error" if which == "theta" else "L_error"
        pct = [100 * (df[f"{err}_{tag}"].abs() <= 1).mean() for tag in EST]
        lines.append(f"{t['case']}: {pct[0]:.1f} / {pct[1]:.1f} / {pct[2]:.1f} %")
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    tol = "1°" if unit == "°" else "1 px"
    caption(fig, f"Figure {num}. Estimated blur {q} per frame: frame-wise (dots), running median of the last 9 frames, "
                 f"and Kalman filter (used for restoration); dashed: true value.\nFrames within {tol} of the truth "
                 "(frame-wise / Kalman / median): " + "; ".join(lines) + ".")
    save_fig(fig, name)


def fig_psnr(dfs, tests, num):
    fig, axes = plt.subplots(len(dfs), 1, figsize=(10, 3.8 * len(dfs) + 1.0), squeeze=False)
    for ax, t in zip(axes[:, 0], tests):
        df = dfs[t["name"]]
        for m in METHODS:
            ax.plot(df.frame, df[f"psnr_{m}"], "-", color=COLOR[m], lw=1.1,
                    label=f"{LABEL[m]} ({df[f'psnr_{m}'].mean():.2f} dB)")
        ax.set_xlabel("frame number")
        ax.set_ylabel("PSNR (dB)")
        ax.set_title(f"{t['case'].capitalize()} case: true L = {t['L']} px, θ = {t['theta']}°, no noise")
        ax.grid(alpha=0.3)
        ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=7.5)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    caption(fig, f"Figure {num}. PSNR of every frame against the sharp frame (mean in brackets). The Wiener filters use "
                 "the TRUE PSF and the best constant K (references, not blind);\nK(u,v) + guard and the boundary-aware "
                 "method use the Kalman estimate.")
    save_fig(fig, "fig3_psnr_vs_frame.png")


def fig_sample(sharp_u8, test, est_row, lam, num, name):
    row, imgs = restore_frame(SAMPLE_FRAME, sharp_u8, test, est_row, lam, keep_all=True)
    f = sharp_u8.astype(float) / 255.0
    panels = [("Sharp\n(ground truth)", f, None)] + [(SHORT[m], imgs[m], m) for m in METHODS]
    r, c = int(est_row["window_row"]), int(est_row["window_col"])
    zr, zc = r + 28, c + 28                         # 200x200 detail inside the estimation window
    sky = (20, 380)                                 # 120x200 sky detail at the top of the frame
    n = len(panels)
    fig, axes = plt.subplots(3, n, figsize=(2.75 * n, 7.6), gridspec_kw=dict(height_ratios=[0.5625, 1.0, 0.6]))
    for k, (title, img, m) in enumerate(panels):
        views = (img, img[zr:zr + 200, zc:zc + 200], img[sky[0]:sky[0] + 120, sky[1]:sky[1] + 200])
        for rr, view in enumerate(views):
            ax = axes[rr, k]
            ax.imshow(np.clip(view, 0, 1), cmap="gray", vmin=0, vmax=1, interpolation="nearest")
            ax.set_xticks([])
            ax.set_yticks([])
        axes[0, k].set_title(title, fontsize=9)
        if m is not None:
            axes[2, k].set_xlabel(f"PSNR {row[f'psnr_{m}']:.2f} dB\nsky {row[f'psnr_sky_{m}']:.2f} dB\n"
                                  f"SSIM {row[f'ssim_{m}']:.3f}", fontsize=8.5)
    axes[0, 0].add_patch(plt.Rectangle((zc, zr), 200, 200, fill=False, ec="#D55E00", lw=1.2))
    axes[0, 0].add_patch(plt.Rectangle((sky[1], sky[0]), 200, 120, fill=False, ec="#56B4E9", lw=1.2))
    axes[0, 0].set_ylabel("full frame")
    axes[1, 0].set_ylabel("detail (orange box)")
    axes[2, 0].set_ylabel("sky detail (blue box)")
    fig.tight_layout(rect=(0, 0.075, 1, 1))
    est = (f"frame-wise L = {est_row['est_L']:.2f} px, θ = {est_row['est_theta']:.1f}°; Kalman L = "
           f"{est_row['kalman_L']:.2f} px, θ = {est_row['kalman_theta']:.1f}°")
    caption(fig, f"Figure {num}. Frame {SAMPLE_FRAME}, {test['case']} case (true L = {test['L']} px, θ = {test['theta']}°): "
                 f"{est}. Wiener filters: true PSF, best K. PSNR and SSIM on the full frame;\nsky = PSNR of the top "
                 f"{SKY_ROWS} rows. Boundary-aware deconvolution: sparse gradient prior, λ = {lam:g}, Kalman estimate.")
    save_fig(fig, name)


def fig_diagnosis(sharp_u8, test, est_row, lam, num, name):
    """Spectral view of the ringing: blurred frame, cepstrum, |H|, and the error spectra."""
    row, imgs = restore_frame(DIAG_FRAME, sharp_u8, test, est_row, lam, keep_all=True)
    f = sharp_u8.astype(float) / 255.0
    g = imgs["blurred"]
    H = otf(test["L"], test["theta"], g.shape)
    C = modified_cepstrum(g)                       # centred by src/
    cy, cx = C.shape[0] // 2, C.shape[1] // 2
    h = 3 * test["L"]
    Cc = C[cy - h:cy + h + 1, cx - h:cx + h + 1]
    c_lim = (np.percentile(Cc, 1), np.percentile(Cc, 99.5))
    e_w = np.clip(imgs["wiener_true_plain"], 0, 1) - f
    e_b = np.clip(imgs["boundary_sparse"], 0, 1) - f
    spec = [np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(e)))) for e in (e_w, e_b)]
    vmax = max(s.max() for s in spec)
    panels = [
        ("(a) Log spectrum of the blurred frame\n(dark parallel lines: zeros of the blur)",
         log_spectrum(g), "gray", None),
        (f"(b) Modified cepstrum, centre ±{h} px\n(peaks at ±L along the blur direction)",
         Cc, "gray", c_lim),
        (f"(c) |H| of the true PSF, log scale\n(L = {test['L']} px, θ = {test['theta']}°)",
         np.log10(np.abs(np.fft.fftshift(H)) + 1e-4), "gray", None),
        (f"(d) Error spectrum, plain Wiener (true PSF)\nPSNR {row['psnr_wiener_true_plain']:.2f} dB",
         spec[0], "magma", (0, vmax)),
        (f"(e) Error spectrum, boundary-aware + sparse\n(est. PSF) PSNR {row['psnr_boundary_sparse']:.2f} dB",
         spec[1], "magma", (0, vmax)),
        ("(f) Error image, plain Wiener (true PSF)\n(grey = 0, range ±0.1)", e_w, "gray", (-0.1, 0.1)),
        ("(g) Error image, boundary-aware + sparse\n(grey = 0, range ±0.1)", e_b, "gray", (-0.1, 0.1)),
        ("(h) Blurred frame", g, "gray", (0, 1)),
    ]
    fig, axes = plt.subplots(2, 4, figsize=(18, 8.4))
    for ax, (title, img, cmap, lim) in zip(axes.ravel(), panels):
        kw = {} if lim is None else dict(vmin=lim[0], vmax=lim[1])
        ax.imshow(img, cmap=cmap, interpolation="nearest", **kw)
        ax.set_title(title, fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    caption(fig, f"Figure {num}. Frame {DIAG_FRAME}, {test['case']} case: linear blur L = {test['L']} px, θ = {test['theta']}°, "
                 "8-bit. Spectra are centred (zero frequency in the middle); (d) and (e) share one colour scale.\nThe "
                 "error of the plain Wiener filter concentrates on the zero lines of H and on the horizontal and vertical "
                 "axes (the wrap-around edges of the frame).")
    save_fig(fig, name)


def fig_tables(summary, num):
    est_rows, psnr_rows = [], []
    for _, s in summary.iterrows():
        nm = f"{s.case}: L={s.true_L}, θ={s.true_theta}°"
        est_rows.append([nm] + [f"{s[f'angle_ok_pct_{t}']:.1f} / {s[f'length_ok_pct_{t}']:.1f}" for t in EST]
                        + [f"{s.max_abs_theta_error_kalman:.2f} / {s.max_abs_L_error_kalman:.2f}",
                           f"{s.guard_triggered_pct:.1f}",
                           f"{s.median_s_estimate:.2f} / {s.median_s_boundary_sparse:.1f}"])
        psnr_rows.append([nm] + [f"{s[f'mean_psnr_{m}']:.2f}\n(sky {s[f'mean_psnr_sky_{m}']:.2f})" for m in METHODS])
    est_head = ["Run", "Frame-wise (%)\nθ ≤ 1° / L ≤ 1 px", "Kalman (%)\nθ ≤ 1° / L ≤ 1 px",
                "Running median (%)\nθ ≤ 1° / L ≤ 1 px", "Kalman max error\n|Δθ| (°) / |ΔL| (px)",
                "Guard triggered\n(% of frames)", "Seconds per frame\nest. / boundary + sparse"]
    psnr_head = ["Run"] + [SHORT[m] for m in METHODS]
    fig, axes = plt.subplots(2, 1, figsize=(16, 4.8))
    for ax, rows, head in ((axes[0], est_rows, est_head), (axes[1], psnr_rows, psnr_head)):
        ax.axis("off")
        tb = ax.table(cellText=rows, colLabels=head, loc="upper center", cellLoc="center",
                      colWidths=[0.19] + [0.81 / (len(head) - 1)] * (len(head) - 1))
        tb.auto_set_font_size(False)
        tb.set_fontsize(9)
        tb.scale(1, 2.9)
        for (i, _), cell in tb.get_celld().items():
            if i == 0:
                cell.set_facecolor("#e8e8e8")
    caption(fig, f"Figure {num}. Summary of both runs (560 frames each, no noise). Top: blur estimation and time (median "
                 "per 960x540 frame, one process). Bottom: mean PSNR in dB over the full frame,\nand over the top "
                 f"{SKY_ROWS} rows (sky). Wiener filters: true PSF, best K. K(u,v) + guard and boundary-aware: Kalman "
                 "estimate.", y=0.0)
    save_fig(fig, "fig5_summary_tables.png")


# ---------------------------------------------------------------- main
def run_test(test, sharp, ex, lam):
    name = test["name"]
    for sub in ("blurred", "restored"):
        os.makedirs(os.path.join(FRAMES, sub, name))
    pmap = (lambda fn, tasks: list(ex.map(fn, tasks, chunksize=2))) if ex else (lambda fn, tasks: [fn(t) for t in tasks])
    est = pd.DataFrame(pmap(_estimate, [(i, sharp[i], test) for i in range(len(sharp))]))
    est = pd.concat([est, kalman_track(est.est_theta, est.est_L), running_median(est.est_theta, est.est_L)], axis=1)
    est = est.set_index("frame", drop=False)
    print(f"  {name}: estimates done", flush=True)
    wb = writer(os.path.join(VIDEOS, f"blurred_{name}.mp4"), (WIDTH, HEIGHT))
    wr = writer(os.path.join(VIDEOS, f"restored_{name}.mp4"), (WIDTH, HEIGHT))
    ws = writer(os.path.join(VIDEOS, f"side_by_side_{name}.mp4"), (4 * WIDTH, HEIGHT + 70))
    rows = []
    for b in range(0, len(sharp), BATCH):
        idx = range(b, min(b + BATCH, len(sharp)))
        res = pmap(_restore, [(i, sharp[i], test, est.loc[i].to_dict(), lam) for i in idx])
        for i, (r, u8) in zip(idx, res):
            row = dict(est.loc[i].to_dict(), test=name, true_L=test["L"], true_theta=test["theta"],
                       noise=test["noise"], **r)
            rows.append(row)
            wb.write(bgr(u8["blurred"]))
            wr.write(bgr(u8["boundary_sparse"]))
            ws.write(side_by_side(sharp[i], u8, row))
            if i % SAVE_EVERY == 0:
                save_gray(os.path.join(FRAMES, "blurred", name, f"frame_{i:04d}.png"), u8["blurred"] / 255.0)
                save_gray(os.path.join(FRAMES, "restored", name, f"frame_{i:04d}.png"), u8["boundary_sparse"] / 255.0)
        print(f"  {name}: {len(rows)}/{len(sharp)} frames", flush=True)
    for v in (wb, wr, ws):
        v.release()
    df = pd.DataFrame(rows).astype({"frame": int, "window_row": int, "window_col": int})
    df = finish_table(df)
    df.to_csv(os.path.join(RESULTS, f"per_frame_{name}.csv"), index=False, float_format="%.6g")
    return df, est


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=-1, help="parallel processes (-1 = all cores)")
    jobs = ap.parse_args().jobs
    t_start = time.perf_counter()

    if not os.path.exists(os.path.join(tune_lambda.OUT, "lambda_selection.csv")):
        tune_lambda.tune(jobs)
    lam = tune_lambda.chosen()["sparse"]
    print(f"Sparse prior: lambda = {lam:g} (selected on the tuning images)")

    for d in (FRAMES, VIDEOS, RESULTS, FIG):
        shutil.rmtree(d, ignore_errors=True)
    for d in (FRAMES, VIDEOS, RESULTS, FIG, os.path.join(FRAMES, "sharp")):
        os.makedirs(d)

    (bL, bA), cand = select_best_case()
    cand.to_csv(os.path.join(RESULTS, "best_case_candidates.csv"), index=False, float_format="%.6g")
    tests = [dict(case="typical", L=TYPICAL[0], theta=TYPICAL[1], noise="none"),
             dict(case="best", L=bL, theta=bA, noise="none")]
    for t in tests:
        t["name"] = f"{t['case']}_L{t['L']:02d}_theta{t['theta']:03d}_noise-{t['noise']}"

    sharp = read_sharp_frames()
    print(f"Read {len(sharp)} frames, downscaled to {WIDTH}x{HEIGHT} ({time.perf_counter() - t_start:.0f} s)")
    w = writer(os.path.join(VIDEOS, "sharp_gray.mp4"), (WIDTH, HEIGHT))
    for i, s in enumerate(sharp):
        w.write(bgr(s))
        if i % SAVE_EVERY == 0:
            save_gray(os.path.join(FRAMES, "sharp", f"frame_{i:04d}.png"), s / 255.0)
    w.release()

    dfs, ests, summary, fails = {}, {}, [], []
    ex = ProcessPoolExecutor(max_workers=os.cpu_count() if jobs < 1 else jobs) if jobs != 1 else None
    try:
        for t in tests:
            t0 = time.perf_counter()
            dfs[t["name"]], ests[t["name"]] = run_test(t, sharp, ex, lam)
            fails.append(failure_ranges(dfs[t["name"]], t["name"]))
            summary.append(summarise(dfs[t["name"]], t, lam))
            print(f"Run {t['name']}: {len(dfs[t['name']])} frames ({time.perf_counter() - t0:.0f} s)", flush=True)
    finally:
        if ex:
            ex.shutdown()
    t0 = time.perf_counter()
    for s, t in zip(summary, tests):
        s.update(time_single_process(sharp, t, ests[t["name"]], lam))
    print(f"Single-process timing ({time.perf_counter() - t0:.0f} s)")

    summary = pd.DataFrame(summary)
    summary.to_csv(os.path.join(RESULTS, "summary.csv"), index=False, float_format="%.6g")
    fails = pd.concat(fails, ignore_index=True)
    fails.to_csv(os.path.join(RESULTS, "failure_ranges.csv"), index=False, float_format="%.6g")
    t0 = time.perf_counter()
    fig_estimate(dfs, tests, "theta", 1, "fig1_theta_vs_frame.png")
    fig_estimate(dfs, tests, "L", 2, "fig2_length_vs_frame.png")
    fig_psnr(dfs, tests, 3)
    for k, t in enumerate(tests):
        e = ests[t["name"]]
        fig_sample(sharp[SAMPLE_FRAME], t, e.loc[SAMPLE_FRAME].to_dict(), lam, f"4{'ab'[k]}",
                   f"fig4{'ab'[k]}_sample_frame_{t['case']}.png")
        fig_diagnosis(sharp[DIAG_FRAME], t, e.loc[DIAG_FRAME].to_dict(), lam, f"6{'ab'[k]}",
                      f"fig6{'ab'[k]}_spectral_diagnosis_{t['case']}.png")
    fig_tables(summary, 5)
    print(f"Figures ({time.perf_counter() - t0:.0f} s); total {time.perf_counter() - t_start:.0f} s")
    pd.set_option("display.width", 250)
    print(summary.T.to_string(header=False))
    print(fails[fails.estimate == "kalman"].to_string(index=False))


if __name__ == "__main__":
    main()
