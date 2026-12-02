"""Selection of the regularisation weight lambda of the boundary-aware deconvolution.

    python part_c_video/tune_lambda.py

The selection uses only my six Kodak tuning images (data/tuning/, 512x512 grayscale), never
the video. Every image is blurred with the realistic degradation of the video test (linear
convolution, no noise, 8-bit rounding) for L in {10, 20, 30} px and theta in {20, 70, 135} deg,
and restored with the TRUE PSF for every lambda of the grid. The chosen lambda maximises the
mean PSNR over the 54 cases, separately for the quadratic prior (CG only) and the sparse prior.
Writes tuning/lambda_tuning.csv (every case) and tuning/lambda_selection.csv (mean per lambda).
"""
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

from src import deconv_boundary as D  # noqa: E402
from src.blur import motion_psf  # noqa: E402
from src.metrics import psnr  # noqa: E402

IMAGES = os.path.join(os.path.dirname(HERE), "data", "tuning")
OUT = os.path.join(HERE, "tuning")
LENGTHS, ANGLES = (10, 20, 30), (20, 70, 135)
GRID = {"cg": (1e-4, 3e-4, 1e-3, 3e-3, 1e-2), "sparse": (3e-4, 1e-3, 3e-3, 1e-2, 3e-2)}


def blur_linear(f, length, angle):
    """Same degradation as the video test (no noise): reflect by the PSF size, linear blur, 8 bits."""
    from scipy.signal import fftconvolve
    k = motion_psf(length, angle)
    p = k.shape[0]
    g = fftconvolve(np.pad(f, p, mode="reflect"), k, mode="same")[p:p + f.shape[0], p:p + f.shape[1]]
    return np.round(np.clip(g, 0.0, 1.0) * 255.0) / 255.0


def run_case(name, length, angle):
    f = np.asarray(Image.open(os.path.join(IMAGES, name)), dtype=float) / 255.0
    g = blur_linear(f, length, angle)
    k = motion_psf(length, angle)
    rows = [dict(image=name, L=length, theta=angle, prior="blurred", lam=np.nan, psnr=psnr(f, g))]
    for lam in GRID["cg"]:
        r, _ = D.deconv_cg(g, k, lam)
        rows.append(dict(image=name, L=length, theta=angle, prior="cg", lam=lam, psnr=psnr(f, r)))
    for lam in GRID["sparse"]:
        r, _ = D.deconv_sparse(g, k, lam)
        rows.append(dict(image=name, L=length, theta=angle, prior="sparse", lam=lam, psnr=psnr(f, r)))
    return rows


def _call(task):
    return run_case(*task)


def tune(jobs=-1):
    """Run the selection. Returns {"cg": lambda, "sparse": lambda}."""
    os.makedirs(OUT, exist_ok=True)
    t = time.perf_counter()
    names = sorted(f for f in os.listdir(IMAGES) if f.endswith(".png"))
    tasks = [(n, L, a) for n in names for L in LENGTHS for a in ANGLES]
    if jobs == 1:
        res = [_call(tk) for tk in tasks]
    else:
        with ProcessPoolExecutor(max_workers=os.cpu_count() if jobs < 1 else jobs) as ex:
            res = list(ex.map(_call, tasks))
    df = pd.DataFrame([r for rows in res for r in rows])
    df.to_csv(os.path.join(OUT, "lambda_tuning.csv"), index=False, float_format="%.6g")
    sel = df[df.prior != "blurred"].groupby(["prior", "lam"]).psnr.agg(["mean", "min", "max"]).reset_index()
    sel["chosen"] = False
    for prior, d in sel.groupby("prior"):
        sel.loc[d["mean"].idxmax(), "chosen"] = True
    sel["mean_psnr_blurred"] = df[df.prior == "blurred"].psnr.mean()
    sel.to_csv(os.path.join(OUT, "lambda_selection.csv"), index=False, float_format="%.6g")
    print(sel.to_string(index=False))
    print(f"lambda selection: {len(tasks)} cases ({time.perf_counter() - t:.0f} s)")
    return chosen()


def chosen():
    sel = pd.read_csv(os.path.join(OUT, "lambda_selection.csv"))
    return {p: float(sel[(sel.prior == p) & sel.chosen].lam.iloc[0]) for p in ("cg", "sparse")}


if __name__ == "__main__":
    tune()
