"""Figures of the final report, made only from saved results of this repository (no experiment is re-run).

    python report/make_figures.py

Re-plots: wider-test accuracy, baseline comparison, PSNR versus noise, video PSNR per frame.
Composites: image panels assembled from the saved case images and presentation figures, with the
zoom regions marked. It also prints the values quoted in the report that are computed from the
stored per-case CSV files (fallback and double-length counts, guard statistics).
"""
import glob
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "report", "figures")
A = os.path.join(ROOT, "part_a_blur_estimation")
B = os.path.join(ROOT, "part_b_restoration")
C = os.path.join(ROOT, "part_c_video")
# zoom regions (row, col, height, width) of the House figures, the same as in src/presentation_figures.py
F_ZOOM_B = (85, 148, 64, 64)
F_ZOOM_EXAMPLE = (80, 139, 72, 72)
W = os.path.join(ROOT, "web_application")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "axes.titlesize": 7.5, "legend.fontsize": 6.5, "lines.markersize": 4, "axes.grid": True, "grid.alpha": 0.3,
                     "savefig.dpi": 300, "savefig.bbox": "tight"})
NOISE = ["none", "low", "medium", "high"]
SIGMA = {"none": 0, "low": 1, "medium": 5, "high": 15}
NCOL = {"none": "#1f4e79", "low": "#2e8b57", "medium": "#d08c00", "high": "#a61c1c"}
DARK_RED = (139, 0, 0)
IMAGES = ["lena", "cameraman", "boat", "house", "peppers", "barbara"]
numbers = {}


def part_b():
    return pd.concat([pd.read_csv(os.path.join(B, "results", f"summary_{i}.csv")) for i in IMAGES], ignore_index=True)


def mark(src, dst, box, size=None, width=3):
    """Copy an image and draw a dark-red rectangle (row, col, h, w in 256-px coordinates)."""
    im = Image.open(src).convert("RGB")
    s = im.size[0] / 256.0
    r, c, h, w = box
    ImageDraw.Draw(im).rectangle([c * s, r * s, (c + w) * s - 1, (r + h) * s - 1], outline=DARK_RED, width=width)
    im.save(dst)


def copy(src, name):
    Image.open(src).save(os.path.join(OUT, name))


def copy_without_caption(src, name):
    """Copy a saved figure and cut off its own caption line at the bottom (the report numbers figures itself)."""
    im = Image.open(src).convert("RGB")
    rows = np.where((np.asarray(im.convert("L")) < 245).any(axis=1))[0]
    gaps = np.where(np.diff(rows) > 40)[0]
    if len(gaps):
        im = im.crop((0, 0, im.size[0], int(rows[gaps[-1]]) + 12))
    im.save(os.path.join(OUT, name))


# ------------------------------------------------------------------ Figure: wider test and baseline
def fig_wider(df):
    fig, ax = plt.subplots(1, 3, figsize=(6.3, 2.25))
    Ls = sorted(df.true_L.unique())
    for n in NOISE:
        d = df[df.noise == n].groupby("true_L")
        ax[0].plot(Ls, 100 * d.angle_within_1deg.mean(), "o-", color=NCOL[n], label=f"σ = {SIGMA[n]}")
        ax[1].plot(Ls, 100 * d.length_within_1px.mean(), "o-", color=NCOL[n], label=f"σ = {SIGMA[n]}")
    for a, t in zip(ax[:2], ["(a) angle within 1°", "(b) length within 1 px"]):
        a.set_xlabel("true blur length L (px)")
        a.set_ylabel("cases (%)")
        a.set_title(t)
        a.set_xticks(Ls)
        a.set_ylim(-3, 103)
    ax[0].legend(title="noise (grey levels)", title_fontsize=6.5, loc="lower right", handlelength=1.5)
    mc = pd.read_csv(os.path.join(A, "results", "report1_tables", "method_comparison_by_noise.csv"))
    names = {"cepstrum": "Modified cepstrum", "spectrum": "Log-spectrum (thr. 0.6)",
             "spectrum_nothr": "Log-spectrum (no thr.)"}
    cols = {"cepstrum": "#1f4e79", "spectrum": "#c55a11", "spectrum_nothr": "#7f7f7f"}
    x = np.arange(4)
    for k, m in enumerate(["cepstrum", "spectrum", "spectrum_nothr"]):
        v = [float(mc[(mc.method == m) & (mc.noise == n)]["angle within 1° (%)"].iloc[0]) for n in NOISE]
        ax[2].bar(x + (k - 1) * 0.27, v, 0.27, color=cols[m], label=names[m])
    ax[2].set_xticks(x, [f"{SIGMA[n]}" for n in NOISE])
    ax[2].set_xlabel("noise σ (grey levels)")
    ax[2].set_ylabel("angle within 1° (%)")
    ax[2].set_title("(c) baseline vs cepstrum")
    ax[2].set_ylim(0, 100)
    ax[2].legend(loc="upper right", handlelength=1.2)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "wider_test.pdf"))
    plt.close(fig)


# ------------------------------------------------------------------ Figure: PSNR versus noise
def fig_psnr(df):
    methods = [("psnr_blurred", "Blurred input", "#7f7f7f", "--"),
               ("psnr_inverse_filter", "Inverse filter (true PSF)", "#b04a9b", "-"),
               ("psnr_wiener_true_psf", "Wiener, true PSF, oracle K", "#2e8b57", "-"),
               ("psnr_wiener_est_psf_autoK", "Wiener, est. PSF + auto K", "#d08c00", "-"),
               ("psnr_kuv_guard", "K(u,v) + guard (est. PSF)", "#1f4e79", "-")]
    fig, ax = plt.subplots(figsize=(3.45, 2.55))
    x = np.array([SIGMA[n] for n in NOISE], dtype=float)
    xp = np.arange(4)
    top = 55
    for col, lab, c, ls in methods:
        per = df.groupby(["noise", "image"])[col].mean().unstack()
        m = np.array([df[df.noise == n][col].mean() for n in NOISE])
        lo = np.array([per.loc[n].min() for n in NOISE])
        hi = np.array([per.loc[n].max() for n in NOISE])
        ax.plot(xp, np.minimum(m, top), ls, marker="o", color=c, label=lab)
        ax.fill_between(xp, np.minimum(lo, top), np.minimum(hi, top), color=c, alpha=0.15, lw=0)
    ax.set_xticks(xp, [f"{int(v)}" for v in x])
    ax.set_xlabel("noise σ (grey levels)")
    ax.set_ylabel("mean PSNR (dB)")
    ax.set_ylim(0, top + 2)
    ax.annotate("inverse filter at σ = 0:\n247.3 dB (at axis limit)", xy=(0, top), xytext=(0.25, 44),
                fontsize=6.5, arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.legend(loc="upper right", fontsize=6, handlelength=1.5)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "psnr_vs_noise.pdf"))
    plt.close(fig)


# ------------------------------------------------------------------ Figure: video PSNR per frame
def fig_video_psnr():
    fig, ax = plt.subplots(1, 2, figsize=(5.7, 2.1), sharey=True)
    for a, run, title in [(ax[0], "typical_L15_theta030_noise-none", "(a) typical case, L = 15 px, θ = 30°"),
                          (ax[1], "best_L20_theta070_noise-none", "(b) best case, L = 20 px, θ = 70°")]:
        d = pd.read_csv(os.path.join(C, "results", f"per_frame_{run}.csv"))
        a.plot(d.frame, d.psnr_blurred, color="#7f7f7f", lw=0.8, label="blurred")
        a.plot(d.frame, d.psnr_wiener_true_plain, color="#b04a9b", lw=0.8, label="plain Wiener (true PSF, oracle K)")
        a.plot(d.frame, d.psnr_boundary_sparse, color="#1f4e79", lw=0.8, label="boundary-aware + sparse + guard (est. PSF)")
        a.set_title(title)
        a.set_xlabel("frame number")
    ax[0].set_ylabel("PSNR (dB)")
    h, lab = ax[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(os.path.join(OUT, "video_psnr_frames.pdf"))
    plt.close(fig)


# ------------------------------------------------------------------ Figure: Kalman tracking (best case)
def fig_kalman():
    d = pd.read_csv(os.path.join(C, "results", "per_frame_best_L20_theta070_noise-none.csv"))
    acc = d.kalman_accepted.astype(bool)
    fig, ax = plt.subplots(1, 2, figsize=(6.3, 1.95))
    for a, est, kal, true, lab, lim in [(ax[0], "est_theta", "kalman_theta", 70, "θ (degrees)", (0, 100)),
                                        (ax[1], "est_L", "kalman_L", 20, "L (px)", (0, 50))]:
        a.plot(d.frame[acc], d[est][acc], ".", ms=2, color="#7f7f7f", label="frame-wise (accepted)")
        a.plot(d.frame[~acc], d[est][~acc], ".", ms=2.5, color="#8b0000", label="frame-wise (rejected)")
        a.plot(d.frame, d[kal], "-", lw=1.1, color="#1f4e79", label="Kalman")
        a.axhline(true, color="black", lw=0.7, ls="--", label="true")
        a.set_xlabel("frame number")
        a.set_ylabel(lab)
        a.set_ylim(*lim)
    ax[0].set_title("(a) blur angle")
    ax[1].set_title("(b) blur length")
    h, lab = ax[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.03), markerscale=2.5)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(os.path.join(OUT, "video_kalman.pdf"))
    plt.close(fig)


# ------------------------------------------------------------------ image composites and copies
def images():
    fa, fb, fc = os.path.join(A, "figures"), os.path.join(B, "figures"), os.path.join(C, "figures")
    for n in ["s05_lena_blurred", "s05_lena_cepstrum", "s06_lena_thresholded",
              "s06_lena_radon_curve", "s07_lena_rotated_cepstrum", "s07_lena_column_curve"]:
        copy(os.path.join(fa, n + ".png"), n + ".png")
    zb = F_ZOOM_B          # the zoom regions of the presentation (House)
    for n in ["original", "blurred", "inverse_filter", "wiener_true_psf", "wiener_est_psf_autoK", "kuv_guard"]:
        mark(os.path.join(fb, f"s12_house_{n}.png"), os.path.join(OUT, f"s12_house_{n}.png"), zb)
        copy(os.path.join(fb, f"s12_house_{n}_zoom.png"), f"s12_house_{n}_zoom.png")
    zex = F_ZOOM_EXAMPLE
    for n in ["blurred", "kuv_guard"]:
        mark(os.path.join(fb, f"s14_house_example_{n}.png"), os.path.join(OUT, f"s14_house_example_{n}.png"), zex)
        copy(os.path.join(fb, f"s14_house_example_{n}_zoom.png"), f"s14_house_example_{n}_zoom.png")
    for n in ["s11_house_kuv_map", "s09_house_error_spectrum", "s10_house_wiener_K_small", "s10_house_wiener_K_auto",
              "s10_house_wiener_K_oracle", "s10_house_wiener_K_large"]:
        copy(os.path.join(fb, n + ".png"), n + ".png")
    for n in ["s17_video_plain_wiener", "s17_video_boundary_sparse",
              "s17_video_error_spectrum_wiener", "s17_video_error_spectrum_new"]:
        copy(os.path.join(fc, n + ".png"), n + ".png")
    for n in ["fig4b_sample_frame_best", "fig6b_spectral_diagnosis_best"]:
        copy_without_caption(os.path.join(fc, n + ".png"), n + ".png")
    copy(os.path.join(W, "figures", "s20_webapp_results_crop.png"), "s20_webapp_results_crop.png")


def failure_panels(df):
    """Two failure cases from the saved wider-test case folders (House is also the image of the restoration figures)."""
    picks = {}
    s = df[(df.true_L == 5) & (df.noise == "none") & (~df.angle_within_1deg)]
    picks["short"] = s.sort_values(["image", "true_theta"]).iloc[0]
    fb = df[(df.noise == "none") & (df.true_theta.isin([20, 33, 45, 57, 70, 135])) &
            (df.est_theta.isin([0.0, 90.0])) & (df.true_L >= 10)]
    picks["fallback"] = fb.sort_values(["image", "true_L"]).iloc[0]
    for k, r in picks.items():
        folder = os.path.join(B, "cases", r.image, r.case)
        for n in ["blurred", "thresholded_cepstrum", "radon_curve"]:
            copy(os.path.join(folder, n + ".png"), f"fail_{k}_{n}.png")
        numbers[f"failure_{k}"] = {c: (v.item() if hasattr(v, "item") else v) for c, v in r.items()}


# ------------------------------------------------------------------ statistics quoted in the report
def stats(df):
    off = df[~df.true_theta.isin([0, 90])]
    fall = off[off.est_theta.isin([0.0, 90.0])]
    numbers["fallback_0_90"] = dict(cases_off_axis=len(off), fallback=len(fall),
                                    by_noise=fall.groupby("noise").size().reindex(NOISE, fill_value=0).to_dict(),
                                    by_image=fall.groupby("image").size().to_dict())
    on = df[df.true_theta.isin([0, 90])]
    numbers["on_axis_angle_ok_pct"] = round(100 * on.angle_within_1deg.mean(), 2)
    ratio = df.est_L / df.true_L
    dbl = df[(ratio > 1.8) & (ratio < 2.2)]
    numbers["double_length"] = dict(n=len(dbl), by_L=dbl.groupby("true_L").size().to_dict(),
                                    by_noise=dbl.groupby("noise").size().reindex(NOISE, fill_value=0).to_dict())
    pa = pd.concat([pd.read_csv(os.path.join(A, "results", f"summary_{i}.csv")) for i in IMAGES])
    r2 = pa.est_L / pa.true_L
    numbers["part_a_double_length"] = int(((r2 > 1.8) & (r2 < 2.2)).sum())
    numbers["part_a_large_length_errors"] = int((pa.error_L.abs() > 1).sum())
    g = df.guard_deblurred.astype(bool)
    numbers["guard"] = dict(kept_pct=round(100 * g.mean(), 1),
                            harm_kept_pct=round(100 * (df[g].psnr_kuv_guard < df[g].psnr_blurred).mean(), 1),
                            harm_fallback_pct=round(100 * (df[~g].psnr_kuv_guard < df[~g].psnr_blurred).mean(), 1),
                            fallback_n=int((~g).sum()),
                            kept_within_tol_pct=round(100 * (df[g].angle_within_1deg & df[g].length_within_1px).mean(), 1),
                            fallback_within_tol_pct=round(100 * (df[~g].angle_within_1deg & df[~g].length_within_1px).mean(), 1))
    harm0 = df[(df.noise == "none") & (df.psnr_kuv_guard < df.psnr_blurred)]
    numbers["kuv_harm_sigma0"] = dict(n=len(harm0), short_L5=int((harm0.true_L == 5).sum()),
                                      guard_kept=int(harm0.guard_deblurred.astype(bool).sum()))
    ex = df[(df.image == "house") & (df.case == "L15_theta070_noise-low")].iloc[0]
    numbers["example_case"] = {c: (v.item() if hasattr(v, "item") else v) for c, v in ex.items()}
    gain = df.psnr_kuv_guard - df.psnr_blurred
    numbers["example_case_gain_rank"] = int((gain > ex.psnr_kuv_guard - ex.psnr_blurred).sum()) + 1
    numbers["max_psnr_kuv_case"] = df.loc[df.psnr_kuv_guard.idxmax(), ["image", "case", "psnr_kuv_guard"]].tolist()
    numbers["both_within_tol"] = {n: round(100 * (d.angle_within_1deg & d.length_within_1px).mean(), 2)
                                  for n, d in df.groupby("noise")}
    numbers["L5"] = dict(angle_pct=round(100 * df[df.true_L == 5].angle_within_1deg.mean(), 2),
                         length_pct=round(100 * df[df.true_L == 5].length_within_1px.mean(), 2))
    numbers["gain_kuv_vs_autoK_by_noise"] = {n: round(d.psnr_kuv_guard.mean() - d.psnr_wiener_est_psf_autoK.mean(), 2)
                                             for n, d in df.groupby("noise")}
    numbers["oracle_vs_autoK_trueish"] = {n: round(d.psnr_wiener_true_psf.mean() - d.psnr_wiener_est_psf_autoK.mean(), 2)
                                          for n, d in df.groupby("noise")}


# ------------------------------------------------------------------ Figure: Lena sweep heat maps
def fig_heatmaps():
    d = pd.read_csv(os.path.join(A, "results", "summary_lena.csv"))
    d["abs_t"] = d.error_theta.abs()
    d["abs_L"] = d.error_L.abs()
    Ls = sorted(d.true_L.unique())
    ts = sorted(d.true_theta.unique())
    with plt.rc_context({"font.size": 6.5, "axes.grid": False}):
        fig, ax = plt.subplots(1, 2, figsize=(3.75, 2.15))
        for a, col, lab in [(ax[0], "abs_t", "|Δθ| (degrees)"), (ax[1], "abs_L", "|ΔL| (px)")]:
            g = d.pivot(index="true_L", columns="true_theta", values=col).reindex(index=Ls, columns=ts)
            im = a.imshow(np.minimum(g.values, 1.0), cmap="Greys", vmin=0, vmax=1, origin="lower",
                          aspect="auto", extent=(ts[0] - 5, ts[-1] + 5, Ls[0] - 2.5, Ls[-1] + 2.5))
            a.set_xticks([10, 50, 90, 130, 170])
            a.set_yticks([10, 30, 50, 70])
            a.set_xlabel("true θ (degrees)")
            a.set_title(lab, fontsize=6.5)
            cb = fig.colorbar(im, ax=a, fraction=0.07, pad=0.03, ticks=[0, 0.5, 1])
            cb.ax.set_yticklabels(["0", "0.5", "≥1"])
        ax[0].set_ylabel("true L (px)")
        # the two length failures (|ΔL| > 1 px)
        for _, r in d[d.abs_L > 1].iterrows():
            ax[1].add_patch(plt.Rectangle((r.true_theta - 5, r.true_L - 2.5), 10, 5, fill=False, ec="#8b0000", lw=1.0))
        fig.tight_layout(pad=0.3, w_pad=0.6)
        fig.savefig(os.path.join(OUT, "lena_heatmaps.pdf"))
        plt.close(fig)


if __name__ == "__main__":
    df = part_b()
    fig_heatmaps()
    fig_wider(df)
    fig_psnr(df)
    fig_video_psnr()
    fig_kalman()
    images()
    failure_panels(df)
    stats(df)
    print(json.dumps(numbers, indent=1, default=str))
