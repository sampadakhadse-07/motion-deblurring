"""Readable Markdown tables (results/TABLES.md of Parts A and B) from the stored CSV files.

Only reads the summaries and the Report 1 tables; no estimate or restoration is recomputed.
Used by part_a_blur_estimation/make_tables.py and part_b_restoration/make_tables.py.
"""
import glob
import os

import numpy as np
import pandas as pd

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # project root
A = os.path.join(D, "part_a_blur_estimation", "results")
B = os.path.join(D, "part_b_restoration", "results")
IMGS = ["lena", "cameraman", "boat", "house", "peppers", "barbara"]
NOISE = ["none", "low", "medium", "high"]
SIG = {"none": 0, "low": 1, "medium": 5, "high": 15}


def md(df, floatfmt="{:.2f}"):
    cols = list(df.columns)
    esc = lambda x: str(x).replace("\\|", "|").replace("|", "\\|")
    out = ["| " + " | ".join(esc(c) for c in cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            cells.append(floatfmt.format(v) if isinstance(v, (float, np.floating)) else esc(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def exact_angle(est, true):
    """Rounded estimate (half up, degrees, modulo 180) equals the true angle."""
    return np.mod(np.floor(est + 0.5), 180) == np.mod(true, 180)


def exact_length(est, true):
    return np.floor(est + 0.5) == true


def est_stats(d):
    ea, el = d.error_theta.abs(), d.error_L.abs()
    return pd.Series({
        "cases": len(d),
        "mean |Δθ| (°)": ea.mean(), "max |Δθ| (°)": ea.max(),
        "θ within 1° (%)": 100 * d.angle_within_1deg.mean(),
        "θ exact (%)": 100 * exact_angle(d.est_theta, d.true_theta).mean(),
        "mean |ΔL| (px)": el.mean(), "max |ΔL| (px)": el.max(),
        "L within 1 px (%)": 100 * d.length_within_1px.mean(),
        "L exact (%)": 100 * exact_length(d.est_L, d.true_L).mean()})


def grouped(d, key, label):
    t = (d.assign(_g=d[key]).groupby("_g", sort=False, observed=True).apply(est_stats, include_groups=False)
         .reset_index().rename(columns={"_g": label}))
    t["cases"] = t["cases"].astype(int)
    return t


def load_wider():
    """The 960 Part B cases (also the wider estimation test), ordered by noise, length and angle."""
    p2 = pd.concat([pd.read_csv(os.path.join(B, f"summary_{im}.csv")) for im in IMGS], ignore_index=True)
    p2["noise"] = pd.Categorical(p2.noise, NOISE, ordered=True)
    return p2.sort_values(["noise", "true_L", "true_theta"])


# ================================================================ Part A
def part_a_tables():
    p1 = {im: pd.read_csv(os.path.join(A, f"summary_{im}.csv")) for im in IMGS}
    lena = p1["lena"]
    rep = pd.read_csv(os.path.join(A, "report1_tables", "paper_vs_reported.csv"))
    s = est_stats(lena)
    paper = pd.DataFrame([
        ["max \\|angle error\\| (°)", "1.00", f"{s['max |Δθ| (°)']:.2f}"],
        ["max \\|length error\\| (px)", "1.00", f"{s['max |ΔL| (px)']:.2f}"],
        ["mean \\|angle error\\| (°)", "–", f"{s['mean |Δθ| (°)']:.2f}"],
        ["mean \\|length error\\| (px)", "–", f"{s['mean |ΔL| (px)']:.2f}"],
        ["angle within 1° (%)", "–", f"{s['θ within 1° (%)']:.1f}"],
        ["length within 1 px (%)", "–", f"{s['L within 1 px (%)']:.1f}"],
        ["angle exact match (%)", "–", f"{s['θ exact (%)']:.1f}"],
        ["length exact match (%)", "–", f"{s['L exact (%)']:.1f}"],
    ], columns=["Quantity", "Shah & Dalal (reported)", "This project"])
    fails = lena[~(lena.angle_within_1deg & lena.length_within_1px)][["case", "true_L", "true_theta", "est_L", "est_theta"]]

    p2 = load_wider()
    by_noise = grouped(p2, "noise", "noise")
    by_noise.insert(1, "σ (grey levels)", [SIG[n] for n in by_noise["noise"]])
    mc = pd.read_csv(os.path.join(A, "report1_tables", "method_comparison_overall.csv"))
    mcn = pd.read_csv(os.path.join(A, "report1_tables", "method_comparison_by_noise.csv"))

    L = ["# Part A tables (blur estimation)", "",
         "Generated from the stored CSV files in this folder; no estimate was recomputed. Errors are estimate − true",
         "(angles modulo 180°). *Within tolerance*: |Δθ| ≤ 1°, |ΔL| ≤ 1 px. *Exact match*: the estimate rounded to",
         "the nearest integer (halves rounded up) equals the true value, as defined in the proposal (this rounding",
         "reproduces the exact-match rates of Report 1).", "",
         "## 1. Paper recreation (Lena, L = 10–80 px step 5, θ = 10°–170° step 10°, no noise, 255 cases)", "",
         "Source: `summary_lena.csv`; paper values from `report1_tables/paper_vs_reported.csv` (the paper reports",
         "only maximum errors).", "", md(paper), "",
         "Cases outside the ±1 tolerance:", "", md(fails, "{:.2f}"), "",
         "## 2. Paper recreation by blur length (Lena)", "", md(grouped(lena, "true_L", "L (px)")), "",
         "## 3. Same sweep on all six test images (1,530 cases)", "",
         md(pd.concat([est_stats(p1[im]).rename(im) for im in IMGS], axis=1).T.reset_index()
            .rename(columns={"index": "image"}).astype({"cases": int})), "",
         "## 4. Wider test with noise (6 images × L ∈ {5, 10, 15, 20, 30} × θ ∈ {0, 20, 33, 45, 57, 70, 90, 135}° × 4 noise levels, 960 cases)",
         "",
         "Source: the estimation columns of `../../part_b_restoration/results/summary_<image>.csv` (the wider test and",
         "the restoration use the same 960 cases; the length search is limited to 3–64 px). Noise σ is in grey levels",
         "of 8-bit images.", "",
         "### 4.1 By noise level", "", md(by_noise), "",
         "### 4.2 By blur length (includes L = 5 px, below the paper's range)", "", md(grouped(p2, "true_L", "L (px)")), "",
         "### 4.3 By blur angle (33°, 57° and 135° are not multiples of 10°)", "", md(grouped(p2, "true_theta", "θ (°)")), "",
         "### 4.4 By image", "", md(grouped(p2, "image", "image")), "",
         "## 5. Modified cepstrum vs Radon transform on the plain log-spectrum (baseline)", "",
         "The baseline was run only in Report 1, on the same 960-case grid (`report1_tables/method_comparison_*.csv`,",
         "rows `method = spectrum` and `spectrum_nothr` of `../../baseline_report1/wider_test.csv`). Values copied from",
         "the stored tables.", "", md(mc, "{:.2f}"), "", "By noise level:", "", md(mcn, "{:.2f}"), "",
         "## 6. Failure cases", "",
         "`failure_cases.md` (copied unchanged) explains where and why the estimator breaks down: very short blur",
         "(L = 5 px), medium and high noise, fallback to 0°/90° on images with strong straight edges, and the",
         "restoration failures that follow. Its sections 1–7 refer to the Report 1 results, now in",
         "`../../baseline_report1/RESULTS.md`; the later sections are notes on experiments that are not part of this",
         "repository.", ""]
    open(os.path.join(A, "TABLES.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L))


# ================================================================ Part B
def part_b_tables():
    p2 = load_wider()
    M = [("blurred", "Blurred input"), ("inverse_filter", "Inverse filter (true PSF)"),
         ("wiener_true_psf", "Wiener, true PSF, grid-best K"), ("wiener_est_psf_autoK", "Wiener, est. PSF, auto K"),
         ("kuv_guard", "K(u,v) + guard")]


    def mean_table(metric, by="noise"):
        rows = []
        for g, d in p2.groupby(by, sort=False, observed=True):
            r = {by: g}
            if by == "noise":
                r["σ"] = SIG[g]
            r["cases"] = len(d)
            for k, name in M:
                r[name] = d[f"{metric}_{k}"].mean()
            rows.append(r)
        return pd.DataFrame(rows)


    ps, ss = mean_table("psnr"), mean_table("ssim")
    ok = p2.angle_within_1deg & p2.length_within_1px
    cost = []
    for lab, d in (("estimate within tolerance", p2[ok]), ("estimate outside tolerance", p2[~ok]), ("all", p2)):
        cost.append({"cases": lab, "n": len(d), "Wiener, true PSF (dB)": d.psnr_wiener_true_psf.mean(),
                     "Wiener, est. PSF + auto K (dB)": d.psnr_wiener_est_psf_autoK.mean(),
                     "K(u,v) + guard (dB)": d.psnr_kuv_guard.mean(), "Blurred (dB)": d.psnr_blurred.mean()})
    harm = []
    for k, name in M[1:]:
        w = p2[f"psnr_{k}"] < p2.psnr_blurred
        r = {"method": name}
        for n in NOISE:
            r[f"σ = {SIG[n]}"] = 100 * w[p2.noise == n].mean()
        r["all"] = 100 * w.mean()
        harm.append(r)
    kq = p2.groupby("noise", observed=True).agg(cases=("auto_K", "size"), median_auto_K=("auto_K", "median"),
                                                median_grid_best_K=("best_K_true_psf", "median")).reset_index()
    kq.columns = ["noise", "cases", "median automatic K", "median grid-best K (true PSF)"]
    r1 = pd.read_csv(os.path.join(B, "report1_tables", "restoration_mean_psnr.csv"))
    r1s = pd.read_csv(os.path.join(B, "report1_tables", "restoration_mean_ssim.csv"))
    guard = p2.groupby("noise", observed=True).guard_deblurred.mean().mul(100).reset_index()
    guard.columns = ["noise", "guard keeps the deblurred result (%)"]

    L = ["# Part B tables (restoration)", "",
         "Generated from the stored CSV files; no restoration was recomputed. 960 cases: 6 images × L ∈ {5, 10, 15, 20,",
         "30} px × θ ∈ {0, 20, 33, 45, 57, 70, 90, 135}° × noise σ ∈ {0, 1, 5, 15} grey levels. Source:",
         "`summary_<image>.csv`. *Grid-best K*: the constant K of a 31-value grid (10⁻⁶–1) with the highest PSNR",
         "against the sharp image (a hand-tuned upper reference).", "",
         "## 1. Mean PSNR (dB) by noise level", "", md(ps), "",
         "## 2. Mean SSIM by noise level", "", md(ss, "{:.3f}"), "",
         "## 3. Mean PSNR (dB) by image (all noise levels)", "", md(mean_table("psnr", "image")), "",
         "## 4. Cost of the estimate: true PSF vs estimated PSF", "",
         "Within tolerance means |Δθ| ≤ 1° and |ΔL| ≤ 1 px.", "", md(pd.DataFrame(cost)), "",
         "## 5. Harm rate: % of cases with a PSNR below the blurred input", "", md(pd.DataFrame(harm), "{:.1f}"), "",
         "## 6. Automatic K vs hand-tuned K", "",
         "### 6.1 Report 1 (same PSF, automatic vs grid-tuned K)", "",
         "Source: `report1_tables/restoration_mean_psnr.csv` and `restoration_mean_ssim.csv` (selected cases per",
         "category; `wiener_true` / `wiener_est` use the grid-best K, `*_autoK` the K estimated from the image).",
         "Mean PSNR (dB):", "", md(r1, "{:.2f}"), "", "Mean SSIM:", "", md(r1s, "{:.3f}"), "",
         "### 6.2 This project: K values chosen", "",
         "Medians over the 240 cases of each noise level (`auto_K` and `best_K_true_psf` columns).", "",
         md(kq, "{:.2e}"), "",
         "## 7. Guard decisions of K(u,v) + guard", "", md(guard, "{:.1f}"), ""]
    open(os.path.join(B, "TABLES.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L))
