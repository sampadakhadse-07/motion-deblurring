"""Figures and computed values shown in the presentation, made with the project's own code.

Used by part_a_blur_estimation/make_figures.py, part_b_restoration/make_figures.py and
part_c_video/make_figures.py. Each picture on a slide is a separate PNG; markings on the
slides are separate shapes, so no marking is drawn into these images. Values computed here
are written to figure_values.json and the positions of the marked features to anchors.json.
"""
import json
import os
import sys
import types

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402
from skimage.transform import rotate  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))       # project root
DIR_A = os.path.join(ROOT, "part_a_blur_estimation")
DIR_B = os.path.join(ROOT, "part_b_restoration")
VIDEO = os.path.join(ROOT, "part_c_video")
sys.path.insert(0, ROOT)
sys.path.insert(0, VIDEO)

from src import blur, estimation, restoration  # noqa: E402
from src.experiments import load_image  # noqa: E402
from src.metrics import psnr, ssim  # noqa: E402
from src import deconv_boundary as DB  # noqa: E402
import run_video_test as V  # noqa: E402
import tune_lambda  # noqa: E402

FIG = None              # output folder of the pictures (set by the calling part script)
DATA = None             # output folder of figure_values.json and anchors.json
IMAGES = os.path.join(ROOT, "data", "images")
DARKRED = "#8B0000"
NAVY = "#1F3864"
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "axes.titlesize": 11,
                     "axes.labelsize": 11, "mathtext.fontset": "stix", "savefig.facecolor": "white"})

VALUES, ANCHORS = {}, {}

# cases used on the slides
PART_A = dict(image="lena", L=20, theta=30)
PART_B = dict(image="house", L=15, theta=70, noise="low")         # slides 9-12
PART_B_EXAMPLE = dict(PART_B)                                     # slide 14: example result (same case)
VIDEO_TEST = dict(case="best", L=20, theta=70, noise="none", name="best_L20_theta070_noise-none")
VIDEO_FRAME = 0                       # the one video frame shown everywhere (within the first 4 s)
# Zoom regions (row, col, height, width) on House: the window with the largest mean gradient energy of the
# sharp image (window, gutter and downpipe); the same spot on every image of a slide.
ZOOM_B = (85, 148, 64, 64)            # slide 12
ZOOM_EXAMPLE = (80, 139, 72, 72)      # slide 14


# ---------------------------------------------------------------- helpers
def out(name):
    return os.path.join(FIG, name)


def save_img(name, img, lim=(0.0, 1.0), scale=3):
    """Grey image saved as PNG, contrast window `lim`, enlarged by pixel replication (no smoothing)."""
    lo, hi = lim
    a = np.clip((np.asarray(img, float) - lo) / (hi - lo), 0, 1)
    u8 = np.round(255 * a).astype(np.uint8)
    im = Image.fromarray(u8)
    if scale != 1:
        im = im.resize((u8.shape[1] * scale, u8.shape[0] * scale), Image.NEAREST)
    im.save(out(name))
    return u8.shape


def save_u8(name, u8, scale=1):
    im = Image.fromarray(u8)
    if scale != 1:
        im = im.resize((u8.shape[1] * scale, u8.shape[0] * scale), Image.NEAREST)
    im.save(out(name))


def frac_point(row, col, shape):
    """Centre of pixel (row, col) as a fraction of the picture size."""
    return [(col + 0.5) / shape[1], (row + 0.5) / shape[0]]


def data_frac(fig, ax, x, y):
    """Data point (x, y) of a matplotlib axis as a fraction of the saved figure (no tight bbox)."""
    px, py = ax.transData.transform((x, y))
    w, h = fig.get_size_inches() * fig.dpi
    return [float(px / w), float(1 - py / h)]


def axes_box(fig, ax):
    b = ax.get_position()
    return [float(b.x0), float(1 - b.y1), float(b.width), float(b.height)]


def case_dir(part, image, L, a, noise=None):
    """Case folders: part_a_blur_estimation/cases/<image>/<case>, part_b_restoration/cases/<image>/<case>."""
    if part == 1:
        return os.path.join(DIR_A, "cases", image, f"L{L:03d}_theta{a:03d}")
    return os.path.join(DIR_B, "cases", image, f"L{L:02d}_theta{a:03d}_noise-{noise}")


def read_png(path):
    return np.asarray(Image.open(path).convert("L"), float) / 255.0


def crop_centre(x, h):
    c = x.shape[0] // 2
    return x[c - h:c + h, c - h:c + h]


def ray_peaks(img, centre, u, rmin, rmax):
    """Local maxima of a 3x3-smoothed image along the ray centre + r*u (u = (dx, dy)), strongest first
    among those above the 75th percentile of the profile; returns [(r, row, col)] sorted by r."""
    from scipy.ndimage import uniform_filter
    sm = uniform_filter(np.asarray(img, float), 3)
    rs = np.arange(rmin, rmax, 0.25)
    rows = np.clip(np.round(centre[0] + rs * u[1]).astype(int), 0, img.shape[0] - 1)
    cols = np.clip(np.round(centre[1] + rs * u[0]).astype(int), 0, img.shape[1] - 1)
    prof = sm[rows, cols]
    thr = np.percentile(prof, 75)
    out = []
    for i in range(1, len(rs) - 1):
        if prof[i] >= prof[i - 1] and prof[i] > prof[i + 1] and prof[i] >= thr:
            if not out or rs[i] - out[-1][0] > 3:
                out.append((float(rs[i]), int(rows[i]), int(cols[i])))
    return out


def setup(fig_dir, data_dir):
    global FIG, DATA
    FIG, DATA = fig_dir, data_dir
    os.makedirs(FIG, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    VALUES.clear()
    ANCHORS.clear()


def dump():
    with open(os.path.join(DATA, "figure_values.json"), "w", encoding="utf-8") as fh:
        json.dump(VALUES, fh, indent=2, ensure_ascii=False, default=float)
    with open(os.path.join(DATA, "anchors.json"), "w", encoding="utf-8") as fh:
        json.dump(ANCHORS, fh, indent=2)


# ---------------------------------------------------------------- Part A (Lena)
def part_a():
    L, a = PART_A["L"], PART_A["theta"]
    f = load_image(IMAGES, "lena")
    g = blur.degrade(f, L, a, "none", blur.case_seed("lena", L, a, "none"))
    e = estimation.estimate(g, bounded=False)
    ref = json.load(open(os.path.join(case_dir(1, "lena", L, a), "metrics.json")))
    VALUES["partA_case"] = dict(true_L=L, true_theta=a, est_L=e["length"], est_theta=e["angle"],
                                csv_est_L=ref["est_L"], csv_est_theta=ref["est_theta"],
                                matches_results=bool(abs(e["length"] - ref["est_L"]) < 1e-6
                                                     and e["angle"] == ref["est_theta"]))
    n = f.shape[0]
    c = n // 2
    t = np.deg2rad(a)
    d = np.array([np.cos(t), -np.sin(t)])           # (x, y) direction of the blur, rows grow downwards

    # slide 2 and 5: sharp, blurred
    save_img("s02_lena_sharp.png", f)
    save_img("s02_lena_blurred.png", g)
    save_img("s05_lena_original.png", f)
    save_img("s05_lena_blurred.png", g)

    # slide 2: PSF drawn as dark line on white, enlarged
    k = blur.motion_psf(L, a)
    kk = np.pad(k, 3)
    save_img("s02_psf.png", 1 - kk / kk.max(), scale=24)
    m = kk.shape[0] // 2
    ANCHORS["s02_psf"] = dict(p1=frac_point(m - L / 2 * d[1], m - L / 2 * d[0], kk.shape),
                              p2=frac_point(m + L / 2 * d[1], m + L / 2 * d[0], kk.shape),
                              centre=frac_point(m, m, kk.shape))

    # slide 5: log spectrum (full) and modified cepstrum (centre 128 x 128)
    S = e["log_spectrum"]
    save_img("s05_lena_log_spectrum.png", S, lim=(np.percentile(S, 2), np.percentile(S, 99.9)))
    # the zeros of H lie on lines perpendicular to the blur, at multiples of N/L from the centre
    step = n / L
    pts = {}
    for kz in (2, 3):
        p = np.array([c, c]) + kz * step * np.array([d[0], d[1]])     # (x, y)
        q = p + 40 * np.array([d[1], -d[0]])                         # along the stripe
        pts[f"zero{kz}"] = dict(p=frac_point(p[1], p[0], S.shape), q=frac_point(q[1], q[0], S.shape))
    ANCHORS["s05_spectrum"] = dict(stripe_dir_deg=float(a + 90), spacing_px=step, **pts)

    C = e["cepstrum"]
    h = 64
    Cc = crop_centre(C, h)
    lim = (np.percentile(Cc, 1), np.percentile(Cc, 99.7))
    save_img("s05_lena_cepstrum.png", Cc, lim=lim)
    peaks = []
    for s in (-1, 1):
        x0, y0 = h + s * e["length"] * d[0], h + s * e["length"] * d[1]
        r0, c0 = int(round(y0)), int(round(x0))
        win = Cc[r0 - 2:r0 + 3, c0 - 2:c0 + 3]
        dr, dc = np.unravel_index(np.argmax(win), win.shape)
        peaks.append(frac_point(r0 - 2 + dr, c0 - 2 + dc, Cc.shape))
    line_pt = frac_point(h + 3 * e["length"] * d[1], h + 3 * e["length"] * d[0], Cc.shape)
    ANCHORS["s05_cepstrum"] = dict(peaks=peaks, line_point=line_pt, centre=frac_point(h, h, Cc.shape),
                                   crop_half=h)

    # slide 6: thresholded cepstrum (same crop) and Radon curve
    mask = crop_centre(e["mask"].astype(float), h)
    save_img("s06_lena_thresholded.png", mask)
    ANCHORS["s06_mask"] = dict(centre=frac_point(h, h, mask.shape),
                               dir_end=frac_point(h + 1.6 * L * d[1], h + 1.6 * L * d[0], mask.shape),
                               dir_start=frac_point(h - 1.6 * L * d[1], h - 1.6 * L * d[0], mask.shape))
    th, curve = e["theta"], e["radon_curve"]
    i = int(np.argmax(curve))
    fig, ax = plt.subplots(figsize=(6.0, 3.6), dpi=300)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.95, bottom=0.17)
    ax.plot(th, curve, color=NAVY, lw=1.4)
    ax.set_xlim(0, 180)
    ax.set_xticks(range(0, 181, 30))
    ax.set_xlabel("Radon projection angle φ (degrees)")
    ax.set_ylabel("maximum of the projection")
    ax.grid(alpha=0.25, lw=0.5)
    fig.savefig(out("s06_lena_radon_curve.png"), dpi=300)
    ANCHORS["s06_radon"] = dict(peak=data_frac(fig, ax, th[i], curve[i]),
                                peak_base=data_frac(fig, ax, th[i], ax.get_ylim()[0]), axes=axes_box(fig, ax))
    plt.close(fig)
    VALUES["partA_radon"] = dict(phi_peak=float(th[i]), theta_est=float(th[i] - 90), theta_true=a)

    # slide 7: rotated unthresholded cepstrum with the 3-row band, and the column-average curve
    rot = rotate(C, -e["angle"], center=(c, c), order=1, mode="constant", cval=float(C.mean()),
                 preserve_range=True)
    Rc = crop_centre(rot, h)
    save_img("s07_lena_rotated_cepstrum.png", Rc, lim=(np.percentile(Rc, 1), np.percentile(Rc, 99.7)))
    ANCHORS["s07_band"] = dict(top=(h - estimation.BAND) / (2 * h), bottom=(h + estimation.BAND + 1) / (2 * h),
                               peak_right=frac_point(h, h + e["length"], Rc.shape))
    res = e["detrended"]
    fig, ax = plt.subplots(figsize=(6.0, 3.6), dpi=300)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.95, bottom=0.17)
    xs = np.arange(len(res))
    ax.plot(xs, res, color=NAVY, lw=1.2)
    ax.axhline(0, color="#999999", lw=0.6)
    ax.set_xlim(0, 120)
    ax.set_xlabel("distance from the centre along the blur direction (px)")
    ax.set_ylabel("column average, trend removed")
    ax.grid(alpha=0.25, lw=0.5)
    fig.savefig(out("s07_lena_column_curve.png"), dpi=300)
    pk = int(e["peak"])
    ANCHORS["s07_curve"] = dict(peak=data_frac(fig, ax, e["length"], res[pk]),
                                peak_base=data_frac(fig, ax, e["length"], ax.get_ylim()[0]), axes=axes_box(fig, ax))
    plt.close(fig)
    VALUES["partA_length"] = dict(L_est=e["length"], L_true=L, peak_index=pk)


def part_a_sweep():
    d = pd.read_csv(os.path.join(DIR_A, "results", "summary_lena.csv"))
    Ls = sorted(d.true_L.unique())
    As = sorted(d.true_theta.unique())
    ea = d.pivot(index="true_L", columns="true_theta", values="error_theta").abs().loc[Ls, As]
    el = d.pivot(index="true_L", columns="true_theta", values="error_L").abs().loc[Ls, As]
    for name, M, lab, vmax in (("s08_angle_error_heatmap.png", ea, "|θ̂ − θ| (degrees)", 1.0),
                               ("s08_length_error_heatmap.png", el, "|L̂ − L| (px)", 1.0)):
        fig, ax = plt.subplots(figsize=(5.6, 4.2), dpi=300)
        fig.subplots_adjust(left=0.13, right=0.92, top=0.96, bottom=0.14)
        im = ax.imshow(M.values, cmap="Greys", vmin=0, vmax=vmax, aspect="auto", origin="lower")
        ax.set_xticks(range(len(As)))
        ax.set_xticklabels([str(x) if i % 2 == 0 else "" for i, x in enumerate(As)], fontsize=9)
        ax.set_yticks(range(len(Ls)))
        ax.set_yticklabels([str(x) if i % 2 == 1 else "" for i, x in enumerate(Ls)], fontsize=9)
        ax.set_xlabel("true angle θ (degrees)")
        ax.set_ylabel("true length L (px)")
        cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.02, extend="max")
        cb.set_label(lab)
        fig.savefig(out(name), dpi=300)
        if "length" in name:
            bad = [(Ls.index(r.true_L), As.index(r.true_theta)) for r in d[~d.length_within_1px].itertuples()]
            ANCHORS["s08_length_fail"] = [data_frac(fig, ax, j, i) for i, j in bad]
            ANCHORS["s08_cell"] = [data_frac(fig, ax, 0, 0), data_frac(fig, ax, 1, 1)]
        plt.close(fig)
    VALUES["partA_sweep"] = dict(
        cases=int(len(d)), angle_ok_pct=float(100 * d.angle_within_1deg.mean()),
        length_ok_pct=float(100 * d.length_within_1px.mean()),
        both_ok_pct=float(100 * (d.angle_within_1deg & d.length_within_1px).mean()),
        mean_abs_angle_err=float(d.error_theta.abs().mean()), mean_abs_length_err=float(d.error_L.abs().mean()),
        max_abs_angle_err=float(d.error_theta.abs().max()),
        length_failures=d[~d.length_within_1px][["case", "true_L", "true_theta", "est_L", "est_theta"]]
        .to_dict("records"),
        angle_failures=d[~d.angle_within_1deg][["case"]].to_dict("records"))


# ---------------------------------------------------------------- Part B (House)
def part_b():
    im, L, a, noise = PART_B["image"], PART_B["L"], PART_B["theta"], PART_B["noise"]
    f = load_image(IMAGES, im)
    seed = blur.case_seed(im, L, a, noise)
    g = blur.degrade(f, L, a, noise, seed)
    row = json.load(open(os.path.join(case_dir(2, im, L, a, noise), "metrics.json")))
    row0 = json.load(open(os.path.join(case_dir(2, im, L, a, "none"), "metrics.json")))
    assert abs(psnr(f, g) - row["psnr_blurred"]) < 1e-9, "blurred image differs from the results"
    H = blur.otf(L, a, g.shape)

    # slide 9: inverse filter without and with noise, and the spectrum of the error
    inv1 = restoration.inverse_filter(g, H)
    assert abs(psnr(f, inv1) - row["psnr_inverse_filter"]) < 1e-9
    g0 = blur.degrade(f, L, a, "none", blur.case_seed(im, L, a, "none"))
    inv0 = restoration.inverse_filter(g0, H)
    save_img(f"s09_{im}_blurred_noisy.png", g)
    save_img(f"s09_{im}_inverse_no_noise.png", inv0)
    save_img(f"s09_{im}_inverse_noisy.png", inv1)
    E = np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(inv1 - f))))
    save_img(f"s09_{im}_error_spectrum.png", E, lim=(np.percentile(E, 1), np.percentile(E, 99.8)))
    n = g.shape[0]
    c = n // 2
    t = np.deg2rad(a)
    d = np.array([np.cos(t), -np.sin(t)])
    Hs = np.abs(np.fft.fftshift(H))
    # first zero of H along the blur direction (in the centred spectrum), refined on the grid
    rs = np.linspace(0.5 * n / L, 1.5 * n / L, 200)
    vals = [Hs[int(round(c + r * d[1])), int(round(c + r * d[0]))] for r in rs]
    r1 = rs[int(np.argmin(vals))]
    pk = ray_peaks(E, (c, c), d, 0.5 * r1, 3.5 * r1)
    zero_pts = [frac_point(rw, cl, E.shape) for _, rw, cl in pk[:2]]
    VALUES["partB_error_peaks_px"] = [p_[0] for p_ in pk[:3]]
    ANCHORS["s09_error"] = dict(zero1=zero_pts[0], zero2=zero_pts[1], centre=frac_point(c, c, E.shape),
                                spacing_px=float(r1), stripe_dir_deg=float(a + 90))
    VALUES["partB_inverse"] = dict(psnr_no_noise=row0["psnr_inverse_filter"], psnr_noisy=row["psnr_inverse_filter"],
                                   psnr_blurred=row["psnr_blurred"], ssim_noisy=row["ssim_inverse_filter"],
                                   min_abs_H=float(np.abs(H).min()), sigma_grey=row["noise_sigma_grey"])

    # slide 10: Wiener with the true PSF and four values of K
    kauto = restoration.auto_k(g)
    w_best, kbest = restoration.wiener_best_k(g, H, f)
    assert abs(kauto - row["auto_K"]) < 1e-12 and abs(kbest - row["best_K_true_psf"]) < 1e-12
    ks = [("small", 1e-5), ("auto", kauto), ("oracle", kbest), ("large", 1e-1)]
    VALUES["partB_wiener_K"] = []
    for lab, K in ks:
        r = restoration.wiener(g, H, K)
        save_img(f"s10_{im}_wiener_K_{lab}.png", r)
        VALUES["partB_wiener_K"].append(dict(label=lab, K=float(K), psnr=psnr(f, r), ssim=ssim(f, r)))
    assert abs(VALUES["partB_wiener_K"][2]["psnr"] - row["psnr_wiener_true_psf"]) < 1e-9

    # slide 11: K(u,v) map of this case
    est = estimation.estimate(g, bounded=True)
    assert abs(est["length"] - row["est_L"]) < 1e-9 and est["angle"] == row["est_theta"]
    He = blur.otf(est["length"], est["angle"], g.shape)
    sigma = restoration.noise_sigma_patches(g)
    Kuv = restoration.k_uv(g, He, sigma)
    r_kuv = restoration.wiener(g, He, Kuv)
    final, ok = restoration.kuv_guard(g, He, est["radon_conf"], est["peak_margin"])
    assert abs(psnr(f, final) - row["psnr_kuv_guard"]) < 1e-9 and ok == row["guard_deblurred"]
    fig, ax = plt.subplots(figsize=(4.6, 3.9), dpi=300)
    fig.subplots_adjust(left=0.04, right=0.86, top=0.97, bottom=0.03)
    im_ = ax.imshow(np.log10(np.fft.fftshift(Kuv)), cmap="Greys_r")
    ax.set_xticks([])
    ax.set_yticks([])
    cb = fig.colorbar(im_, ax=ax, fraction=0.046, pad=0.03)
    cb.set_label("log₁₀ K(u,v)")
    fig.savefig(out(f"s11_{im}_kuv_map.png"), dpi=300)
    plt.close(fig)
    # the fitted power law, recomputed exactly as in restoration.k_uv
    P = np.abs(np.fft.fft2(g)) ** 2
    N0 = g.size * max(sigma, 0.1 / 255) ** 2
    m_, n_ = g.shape
    rad = np.hypot(np.fft.fftfreq(m_)[:, None], np.fft.fftfreq(n_)[None, :])
    rad[0, 0] = min(1.0 / m_, 1.0 / n_)
    beta = float(np.log(Kuv[0, 1] / Kuv[0, 2]) / np.log(rad[0, 1] / rad[0, 2]))
    VALUES["partB_kuv"] = dict(sigma_hat_grey=float(255 * sigma), beta=beta, radon_conf=est["radon_conf"],
                               peak_margin=est["peak_margin"], out_of_range_pct=100 * restoration.out_of_range(r_kuv),
                               guard_deblurred=bool(ok), est_L=est["length"], est_theta=est["angle"],
                               K_min=float(Kuv.min()), K_max=float(Kuv.max()))

    # slide 12: the six images and the zoom crops
    folder = case_dir(2, im, L, a, noise)
    names = ["original", "blurred", "inverse_filter", "wiener_true_psf", "wiener_est_psf_autoK", "kuv_guard"]
    zr, zc, zh, zw = ZOOM_B
    for nm in names:
        x = read_png(os.path.join(folder, nm + ".png"))
        save_img(f"s12_{im}_{nm}.png", x)
        save_img(f"s12_{im}_{nm}_zoom.png", x[zr:zr + zh, zc:zc + zw], scale=8)
    ANCHORS["s12_zoom"] = dict(x=zc / 256, y=zr / 256, w=zw / 256, h=zh / 256)
    VALUES["partB_case"] = {k: row[k] for k in row}

    # slide 14: example result, blurred vs K(u,v) + guard
    b = PART_B_EXAMPLE
    folder = case_dir(2, b["image"], b["L"], b["theta"], b["noise"])
    rowb = json.load(open(os.path.join(folder, "metrics.json")))
    zr, zc, zh, zw = ZOOM_EXAMPLE
    for nm in ("blurred", "kuv_guard"):
        x = read_png(os.path.join(folder, nm + ".png"))
        save_img(f"s14_{b['image']}_example_{nm}.png", x)
        save_img(f"s14_{b['image']}_example_{nm}_zoom.png", x[zr:zr + zh, zc:zc + zw], scale=6)
    ANCHORS["s14_zoom"] = dict(x=zc / 256, y=zr / 256, w=zw / 256, h=zh / 256)
    VALUES["partB_example_case"] = rowb


def part_b_summary():
    """Mean PSNR per noise level and method over the six test images, and the harm rate."""
    imgs = ["lena", "cameraman", "boat", "house", "peppers", "barbara"]
    d = pd.concat([pd.read_csv(os.path.join(DIR_B, "results", f"summary_{i}.csv")) for i in imgs])
    methods = ["blurred", "inverse_filter", "wiener_true_psf", "wiener_est_psf_autoK", "kuv_guard"]
    order = ["none", "low", "medium", "high"]
    mean = {m: [float(d[d.noise == nz][f"psnr_{m}"].mean()) for nz in order] for m in methods}
    harm = {}
    for m in methods[1:]:
        worse = d[f"psnr_{m}"] < d["psnr_blurred"]
        harm[m] = dict(all=float(100 * worse.mean()),
                       **{nz: float(100 * worse[d.noise == nz].mean()) for nz in order})
    VALUES["partB_all_images"] = dict(cases=int(len(d)), images=imgs, noise_order=order,
                                      sigma_grey=[0, 1, 5, 15], mean_psnr=mean, harm_rate_pct=harm,
                                      guard_deblurred_pct=float(100 * d.guard_deblurred.mean()))


# ---------------------------------------------------------------- Part C (video)
def video():
    t = VIDEO_TEST
    df = pd.read_csv(os.path.join(VIDEO, "results", f"per_frame_{t['name']}.csv"))
    lam = tune_lambda.chosen()["sparse"]
    frames = os.path.join(VIDEO, "sample_frames")
    sharp0 = np.asarray(Image.open(os.path.join(frames, "sharp_frame_0000.png")))
    f, g = V.blurred_frame(0, sharp0, t)
    saved = np.round(g * 255).astype(np.uint8)      # the blurred frame is deterministic (fixed seed)
    row = df.loc[df.frame == 0].iloc[0]
    assert abs(psnr(f, g) - row.psnr_blurred) < 1e-3
    VALUES["video_frame0"] = dict(blurred_matches_saved_png=bool(np.array_equal(np.round(g * 255).astype(np.uint8), saved)),
                                  lam=lam)
    r, c = V.texture_window(g)
    assert (r, c) == (int(row.window_row), int(row.window_col))
    save_u8("s15_video_sharp.png", sharp0)
    save_u8("s15_video_blurred.png", saved)
    save_u8("s15_video_restored.png", np.asarray(Image.open(os.path.join(frames, "restored_best_frame_0000.png"))))
    save_u8("s16_video_blurred_frame0.png", saved)
    ANCHORS["s16_window"] = dict(x=c / g.shape[1], y=r / g.shape[0], w=V.WIN / g.shape[1], h=V.WIN / g.shape[0])

    # Kalman plot (frame-wise, rejected, Kalman, true)
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 4.4), dpi=300, sharex=True)
    fig.subplots_adjust(left=0.09, right=0.98, top=0.9, bottom=0.11, hspace=0.12)
    acc, rej = df[df.kalman_accepted], df[~df.kalman_accepted]
    for ax, col, kcol, true, lab, lim in ((axes[0], "est_theta", "kalman_theta", t["theta"], "θ (degrees)", (-5, 100)),
                                          (axes[1], "est_L", "kalman_L", t["L"], "L (px)", (0, 50))):
        ax.plot(acc.frame, acc[col], ".", color="#8c8c8c", ms=2.5, label="frame-wise (accepted)")
        ax.plot(rej.frame, rej[col], ".", color=DARKRED, ms=3, label="frame-wise (rejected)")
        ax.plot(df.frame, df[kcol], "-", color=NAVY, lw=1.6, label="Kalman")
        ax.axhline(true, color="black", ls="--", lw=0.9, label="true")
        ax.set_ylim(*lim)
        ax.set_ylabel(lab)
        ax.grid(alpha=0.25, lw=0.5)
    axes[1].set_xlabel("frame")
    axes[1].set_xlim(0, len(df))
    axes[0].legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, fontsize=9, frameon=False)
    fig.savefig(out("s16_video_kalman.png"), dpi=300)
    plt.close(fig)

    # restoration of frame 0: plain Wiener (true PSF, best K) and the boundary-aware sparse stages
    H = blur.otf(t["L"], t["theta"], g.shape)
    wplain, kplain = restoration.wiener_best_k(g, H, f)
    k_est = blur.motion_psf(row.kalman_L, row.kalman_theta)
    op = DB.ValidConv(k_est, g.shape)
    x0 = DB.initial(op, g)
    stages = [("blurred", DB.crop(op, x0))]
    x, _ = DB._solve(op, g, lam, x0, iters=DB.SPARSE_ITERS)
    stages.append(("smooth", DB.crop(op, x)))
    weights = None
    for it in range(DB.OUTER):
        wx = (np.abs(DB.dx(x)) + DB.EPS) ** (DB.P - 2.0)
        wy = (np.abs(DB.dy(x)) + DB.EPS) ** (DB.P - 2.0)
        wx /= np.median(wx)
        wy /= np.median(wy)
        if weights is None:
            weights = DB.crop(op, np.pad(np.minimum(wx[:-1, :], wy[:, :-1]), ((0, 1), (0, 1)), mode="edge"))
        x, _ = DB._solve(op, g, lam, x, wx, wy, iters=DB.SPARSE_ITERS)
        stages.append((f"pass{it + 1}", DB.crop(op, x)))
    final = stages[-1][1]
    VALUES["video_stages"] = [dict(stage=s, psnr=psnr(f, np.clip(im, 0, 1))) for s, im in stages]
    VALUES["video_frame0"].update(psnr_plain_wiener=psnr(f, wplain), best_K_plain=kplain,
                                  csv_psnr_plain_wiener=float(row.psnr_wiener_true_plain),
                                  psnr_boundary_sparse=psnr(f, np.clip(final, 0, 1)),
                                  csv_psnr_boundary_sparse_noguard=float(row.psnr_boundary_sparse_noguard),
                                  csv_psnr_blurred=float(row.psnr_blurred),
                                  kalman_L=float(row.kalman_L), kalman_theta=float(row.kalman_theta),
                                  guard_deblurred=bool(row.guard_deblurred),
                                  ripple_plain=float(row.ripple_wiener_true_plain),
                                  ripple_new=float(row.ripple_boundary_sparse))
    save_img("s17_video_plain_wiener.png", wplain, scale=1)
    save_img("s17_video_boundary_sparse.png", final, scale=1)
    sky = (20, 300, 160, 320)            # row, col, height, width of the sky detail
    rr, cc, hh, ww = sky
    save_img("s17_video_plain_wiener_sky.png", wplain[rr:rr + hh, cc:cc + ww], scale=3)
    save_img("s17_video_boundary_sparse_sky.png", final[rr:rr + hh, cc:cc + ww], scale=3)
    ANCHORS["s17_sky"] = dict(x=cc / 960, y=rr / 540, w=ww / 960, h=hh / 540)
    e_w = np.clip(wplain, 0, 1) - f
    e_b = np.clip(final, 0, 1) - f
    spec = [np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(e)))) for e in (e_w, e_b)]
    both = np.concatenate([s.ravel() for s in spec])
    slim = (float(np.percentile(both, 1)), float(np.percentile(both, 99.8)))
    save_img("s17_video_error_spectrum_wiener.png", spec[0], lim=slim, scale=1)
    save_img("s17_video_error_spectrum_new.png", spec[1], lim=slim, scale=1)
    # zero lines of H: first minimum of |H| along the blur direction from the centre (centred spectrum)
    Hs = np.abs(np.fft.fftshift(H))
    Mh, Nw = Hs.shape
    best = None
    for phi in np.arange(0, 180, 0.5):
        u = np.array([np.cos(np.deg2rad(phi)), -np.sin(np.deg2rad(phi))])
        rs = np.arange(1, 60, 0.25)
        v = np.array([Hs[int(round(Mh / 2 + r * u[1])), int(round(Nw / 2 + r * u[0]))] for r in rs])
        i = int(np.argmax(v < 0.02)) if (v < 0.02).any() else None
        if i is not None and (best is None or rs[i] < best[0]):
            best = (rs[i], u)
    r0, u = best
    pk = ray_peaks(-Hs, (Mh / 2, Nw / 2), u, 0.6 * r0, 3.5 * r0)        # zeros of H along the normal
    zp = [frac_point(rw, cl, Hs.shape) for _, rw, cl in (pk[0], pk[2])]
    VALUES["video_error_peaks_px"] = dict(first_zero_px=float(r0), peaks=[p_[0] for p_ in pk[:4]])
    ANCHORS["s17_spectrum"] = dict(zero_a=zp[0], zero_b=zp[1], axis_h=frac_point(Mh / 2, Nw * 0.92, Hs.shape),
                                   axis_v=frac_point(Mh * 0.08, Nw / 2, Hs.shape))

    # slide 18: detail of each stage and the edge map
    zr, zc = r - 40, c
    det = (slice(zr, zr + 200), slice(zc, zc + 300))
    for s, im in stages:
        save_img(f"s18_video_stage_{s}.png", im[det], scale=2)
    save_img("s18_video_edge_map.png", weights[det] ** 0.5, lim=(np.percentile(weights[det] ** 0.5, 1),
                                                                 np.percentile(weights[det] ** 0.5, 99)), scale=2)
    VALUES["video_stage_detail"] = dict(row=int(zr), col=int(zc), h=200, w=300)

    # slide 19: the shown frame (saved frames of the run)
    fr = VIDEO_FRAME
    rw = df.loc[df.frame == fr].iloc[0]
    trip = {}
    for key, p in (("sharp", os.path.join(frames, f"sharp_frame_{fr:04d}.png")),
                   ("blurred", os.path.join(frames, f"blurred_best_frame_{fr:04d}.png")),
                   ("restored", os.path.join(frames, f"restored_best_frame_{fr:04d}.png"))):
        trip[key] = np.asarray(Image.open(p))
        save_u8(f"s19_video_{key}_f{fr:03d}.png", trip[key])
    f_fr, g_fr = V.blurred_frame(fr, trip["sharp"], t)
    assert np.array_equal(trip["blurred"], np.round(g_fr * 255).astype(np.uint8)), "saved blurred frame differs"
    assert abs(psnr(f_fr, trip["restored"] / 255.0) - rw.psnr_boundary_sparse) < 0.05
    zr, zc = int(rw.window_row) + 28, int(rw.window_col) + 28
    for key in trip:
        save_u8(f"s19_video_{key}_f{fr:03d}_zoom.png", trip[key][zr:zr + 150, zc:zc + 200], scale=3)
    ANCHORS["s19_zoom"] = dict(x=zc / 960, y=zr / 540, w=200 / 960, h=150 / 540)

    # Figure 4b of the video test for the same frame (all restorations; recomputed for this one frame)
    V.SAMPLE_FRAME, V.FIG = fr, FIG
    V.fig_sample(trip["sharp"], t, rw.to_dict(), lam, "4b", "fig4b_sample_frame_best.png")
    VALUES["video_shown_frame"] = dict(frame=fr, psnr_blurred=float(rw.psnr_blurred), psnr_restored=float(rw.psnr_boundary_sparse),
                                    ssim_blurred=float(rw.ssim_blurred), ssim_restored=float(rw.ssim_boundary_sparse),
                                    kalman_L=float(rw.kalman_L), kalman_theta=float(rw.kalman_theta),
                                    guard_deblurred=bool(rw.guard_deblurred),
                                    psnr_sky_blurred=float(rw.psnr_sky_blurred),
                                    psnr_sky_restored=float(rw.psnr_sky_boundary_sparse))
    s = pd.read_csv(os.path.join(VIDEO, "results", "summary.csv"))
    VALUES["video_summary"] = s.set_index("case").to_dict("index")
