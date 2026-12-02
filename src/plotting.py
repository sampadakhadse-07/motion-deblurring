"""Images and curve plots saved in every case folder of Parts A and B.

Images are saved as they are, with 0 = black and 1 = white.
"""
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from PIL.PngImagePlugin import PngInfo  # noqa: E402

AUTHOR = "Sampada Sandeep Khadse"
META = {"Author": AUTHOR, "Software": None}
COLOR = {"true": "#009E73", "est": "#D55E00", "curve": "#0072B2"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9})


# ---------------------------------------------------------------- case files
def save_gray(path, img):
    """Save an image in [0, 1] as an 8-bit grayscale PNG (values outside [0, 1] are clipped)."""
    info = PngInfo()
    info.add_text("Author", AUTHOR)
    Image.fromarray(np.round(255 * np.clip(img, 0, 1)).astype(np.uint8), mode="L").save(path, pnginfo=info)


def _save_plot(fig, path):
    fig.savefig(path, dpi=100, metadata=META)
    plt.close(fig)


def save_radon_plot(path, theta, curve, true_angle, est_angle):
    """Radon curve against the blur angle it implies (projection angle - 90), with true and estimated angle."""
    blur_angle = np.mod(theta - 90.0, 180.0)
    order = np.argsort(blur_angle, kind="stable")
    fig, ax = plt.subplots(figsize=(3.2, 3.2))
    ax.plot(blur_angle[order], curve[order], color=COLOR["curve"], lw=1)
    ax.axvline(true_angle, color=COLOR["true"], ls="--", lw=1.4, label=f"true {true_angle:g}°")
    ax.axvline(est_angle, color=COLOR["est"], ls=":", lw=1.8, label=f"estimated {est_angle:g}°")
    ax.set_xlim(0, 180)
    ax.set_xticks([0, 45, 90, 135, 180])
    ax.set_xlabel("blur angle (°)")
    ax.set_ylabel("max. projection (a.u.)")
    ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    _save_plot(fig, path)


def save_column_avg_plot(path, detrended, peak, est_length, true_length):
    """Detrended column-average curve with the peak that gives the estimated length."""
    d = np.arange(len(detrended))
    xmax = min(len(detrended) - 1, max(90, int(true_length * 1.3)))
    fig, ax = plt.subplots(figsize=(3.2, 3.2))
    ax.plot(d[:xmax + 1], detrended[:xmax + 1], color=COLOR["curve"], lw=1)
    ax.axvline(true_length, color=COLOR["true"], ls="--", lw=1.4, label=f"true L = {true_length:g} px")
    if peak is not None:
        ax.plot([est_length], [detrended[peak]], "o", ms=6, mfc="none", mec=COLOR["est"], mew=1.8,
                label=f"peak: L = {est_length:.2f} px")
    else:
        ax.plot([], [], " ", label="no peak found")
    ax.set_xlim(0, xmax)
    ax.set_xlabel("distance from centre (px)")
    ax.set_ylabel("detrended cepstrum (a.u.)")
    ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    _save_plot(fig, path)
