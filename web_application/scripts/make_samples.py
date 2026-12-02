"""Create the blurred demo images in samples/ from the sharp originals stored there.

The degradation is the realistic one of my video test: linear (not circular)
convolution with the image reflected at its borders, Gaussian noise with a fixed
seed, clipping to [0, 1] and 8-bit rounding. One sample uses a defocus (disk)
blur instead of motion blur, to show a case the method is not designed for.

Usage (from the web_application folder):  python scripts/make_samples.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.signal import fftconvolve

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(ROOT))             # project root with the shared src/

from src.blur import motion_psf  # noqa: E402

SAMPLES = os.path.join(ROOT, "samples")

# name, title, sharp file, blur type, L (px), theta (deg), noise sigma (grey levels), seed
CASES = [
    ("parrots", "Parrots: motion L = 15 px, θ = 30°, noise σ = 1", "parrots_sharp.png", "motion", 15, 30, 1.0, 11),
    ("buildings", "Buildings: motion L = 20 px, θ = 70°, no noise", "buildings_sharp.png", "motion", 20, 70, 0.0, 12),
    ("barbara", "Barbara: motion L = 12 px, θ = 135°, noise σ = 1", "barbara_sharp.png", "motion", 12, 135, 1.0, 13),
    ("cameraman", "Cameraman: motion L = 10 px, θ = 110°, noise σ = 5", "cameraman_sharp.png", "motion", 10, 110, 5.0, 14),
    ("river", "River: motion L = 25 px, θ = 160°, noise σ = 1", "river_sharp.png", "motion", 25, 160, 1.0, 15),
    ("boat_defocus", "Boat: defocus blur, radius 4 px (not motion blur)", "boat_sharp.png", "defocus", None, None,
     1.0, 16),
]


def disk_psf(radius):
    r = int(np.ceil(radius))
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    k = (x ** 2 + y ** 2 <= radius ** 2).astype(float)
    return k / k.sum()


def degrade(f, psf, sigma, seed):
    p = psf.shape[0]
    g = fftconvolve(np.pad(f, p, mode="reflect"), psf, mode="same")[p:p + f.shape[0], p:p + f.shape[1]]
    if sigma > 0:
        g = g + np.random.default_rng(seed).normal(0.0, sigma / 255.0, f.shape)
    return np.round(np.clip(g, 0.0, 1.0) * 255.0).astype(np.uint8)


def main():
    meta = []
    for name, title, sharp, kind, L, theta, sigma, seed in CASES:
        f = np.asarray(Image.open(os.path.join(SAMPLES, sharp)).convert("L"), dtype=float) / 255.0
        psf = motion_psf(L, theta) if kind == "motion" else disk_psf(4.0)
        blurred = f"{name}_blurred.png"
        Image.fromarray(degrade(f, psf, sigma, seed)).save(os.path.join(SAMPLES, blurred))
        meta.append(dict(name=name, title=title, blurred=blurred, sharp=sharp, blur=kind,
                         length=L, theta=theta, noise_sigma=sigma, seed=seed))
        print("wrote", blurred)
    with open(os.path.join(SAMPLES, "samples.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
