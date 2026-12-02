"""Quick check of Part C (about 1 min): frame 0 of the best case, recomputed and compared with the stored results.

    python part_c_video/quick_check.py

Blurs sample_frames/sharp_frame_0000.png with the known PSF (L = 20 px, theta = 70 deg), estimates
the blur in the most textured window, restores the frame with the boundary-aware deconvolution
(sparse prior, lambda from tuning/lambda_selection.csv, Kalman estimate from the per-frame CSV)
and compares the estimate and the PSNR with results/per_frame_best_L20_theta070_noise-none.csv.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import run_video_test as V  # noqa: E402
import tune_lambda  # noqa: E402
from src import deconv_boundary as DB  # noqa: E402
from src.blur import motion_psf  # noqa: E402
from src.metrics import psnr  # noqa: E402

TEST = dict(case="best", L=20, theta=70, noise="none", name="best_L20_theta070_noise-none")


def main():
    t0 = time.perf_counter()
    row = pd.read_csv(os.path.join(HERE, "results", f"per_frame_{TEST['name']}.csv")).set_index("frame").loc[0]
    sharp = np.asarray(Image.open(os.path.join(HERE, "sample_frames", "sharp_frame_0000.png")))
    f, g = V.blurred_frame(0, sharp, TEST)
    e = V.estimate_frame(0, sharp, TEST)
    print(f"estimate: theta = {e['est_theta']:.1f} deg (stored {row.est_theta:.1f}), "
          f"L = {e['est_L']:.2f} px (stored {row.est_L:.2f}); window ({e['window_row']}, {e['window_col']})")
    assert abs(e["est_theta"] - row.est_theta) < 1e-6 and abs(e["est_L"] - row.est_L) < 1e-3
    lam = tune_lambda.chosen()["sparse"]
    r, _ = DB.deconv_sparse(g, motion_psf(row.kalman_L, row.kalman_theta), lam)
    p_blur, p_rest = psnr(f, g), psnr(f, np.clip(r, 0, 1))
    print(f"PSNR blurred {p_blur:.2f} dB (stored {row.psnr_blurred:.2f}), restored {p_rest:.2f} dB "
          f"(stored {row.psnr_boundary_sparse_noguard:.2f}), lambda = {lam:g}")
    assert abs(p_blur - row.psnr_blurred) < 0.01 and abs(p_rest - row.psnr_boundary_sparse_noguard) < 0.01
    print(f"Part C quick check passed ({time.perf_counter() - t0:.0f} s)")


if __name__ == "__main__":
    main()
