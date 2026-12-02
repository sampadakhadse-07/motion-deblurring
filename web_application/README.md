# Blind Motion Deblurring – Web Application

Author: Sampada Sandeep Khadse

A small web application that takes a blurred grayscale image, estimates the direction θ and length L of
linear motion blur without any prior knowledge, and restores the image with my method (a Wiener filter with
a frequency-dependent K(u,v) and a confidence guard). For comparison it also shows a Wiener filter with a
constant K and the pretrained neural network DeblurGAN-v2.

![Screenshot of the application](docs/screenshot.png)

## Features

- Upload a PNG or JPG image, or choose one of six demo images. Colour images are converted to grayscale,
  and images with a side longer than 1024 px are downscaled (the page says so).
- One click runs the blur estimate and all restorations. The page shows the estimated θ, L and a
  confidence level, and the four images side by side:
  **Blurred input | Wiener (estimated PSF + auto K) | K(u,v) + guard (my method) | DeblurGAN-v2 (pretrained)**.
- For the demo images the sharp original is known, so the page also shows PSNR and SSIM under each result
  and the true L and θ next to the estimate.
- Processing time per method and a PNG download button for every result.
- A "Manual adjustment" section (collapsed by default) with sliders for θ (0–180°), L (1–60 px) and the
  Wiener constant K.
- A short "About / Limitations" section.

## Installation

Python 3.12 on Windows, Linux or macOS. The application imports the method from `../src/`, so keep it inside the
repository. Either install the root `requirements.txt` (everything) or, for the application only, from inside
this folder:

```
python -m venv .venv
.venv\Scripts\activate            (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

`requirements.txt` pins exact versions and installs the CPU-only build of PyTorch. No GPU is needed.

The DeblurGAN-v2 weights (13.5 MB) are included in `models/deblurgan_v2/weights/`. If the file is missing,
`python scripts/download_weights.py` downloads it from the authors' link. Without the weights (or without
PyTorch) the application still runs and shows the DeblurGAN-v2 column as unavailable.

## Running

```
streamlit run app.py
```

The page opens at http://localhost:8501.

Tests:

```
python -m pytest -q tests
```

- `tests/test_shared_core.py` checks that the application uses the method code of the project itself
  (`../src/`), not a copy of it.
- `tests/test_app.py` tests the processing steps and loads the page on every demo image with Streamlit's
  test runner.

## Method summary

1. **Blur angle.** I compute the modified cepstrum log(1 + |FFT(log(1 + |FFT(g)|))|), normalise it and
   keep the values above 0.6. The peak of the Radon transform of this binary image, minus 90°, gives θ.
2. **Blur length.** I rotate the cepstrum so that the blur direction is horizontal and average three rows
   around the centre. After removing the slow trend, the first peak that reaches 40 % of the strongest one
   (searched between 3 and 64 px) gives L.
3. **Restoration (my method).** A Wiener filter with the estimated PSF and K(u,v) = MNσ̂² / (A|f|^−β),
   where the power law is fitted to the image spectrum and σ̂ is a patch-wise noise estimate. A guard
   checks the estimate (Radon peak confidence ≥ 2, cepstral peak margin ≥ 1, less than 1 % of pixels out of
   range). If it fails, the output is the wavelet-denoised input instead of a deblurred image.
4. **Comparison.** The constant-K Wiener filter uses the same estimated PSF and K = noise variance / signal
   variance. DeblurGAN-v2 does not estimate a kernel; it maps the blurred image directly to a sharp one.

The method is imported unchanged from the project's `../src/`. It assumes a square image with circular
(periodic) blur, which a photograph is not. `pipeline.py` therefore adds two border steps from my video
test: the estimate is computed on the largest centred square of the image, blended towards its mean with a
2-D Hann window, and before each Wiener filter the image is blended with its blurred version near the
borders (edge taper). Without the Hann window the estimator returns θ = 0° or 90° on every demo image.

**Confidence.** "High" means that the estimate passes the two confidence tests of the guard (Radon peak
confidence ≥ 2 and cepstral peak margin ≥ 1); "Low" means it does not.

## Demo images

`samples/` holds six sharp originals and their blurred versions; `samples/samples.json` lists the true
blur. `python scripts/make_samples.py` recreates the blurred images. The blur is a linear (not circular)
convolution with the image reflected at its borders, then Gaussian noise with a fixed seed, clipping and
8-bit rounding.

| Sample | Blur | Noise σ (grey levels) |
|---|---|---|
| Parrots | motion, L = 15 px, θ = 30° | 1 |
| Buildings | motion, L = 20 px, θ = 70° | 0 |
| Barbara | motion, L = 12 px, θ = 135° | 1 |
| Cameraman | motion, L = 10 px, θ = 110° | 5 |
| River | motion, L = 25 px, θ = 160° | 1 |
| Boat | defocus (disk, radius 4 px), not motion blur | 1 |

The Boat sample shows a case the method is not designed for. Parrots, Buildings and River are Kodak images
that I also used to choose the guard thresholds, so results on them may be slightly optimistic.

## Limitations

- Works best for **uniform linear motion blur**: the whole image moved along one straight line.
- Not suitable for defocus blur, camera shake with a curved path, or moving objects in a still scene.
  On such images the estimate can still look confident while being meaningless.
- Some ringing can appear in flat regions and near strong edges.
- On high-contrast images with very little noise, the restoration can overshoot the valid grey range at
  more than 1 % of the pixels, and the guard then falls back to the denoised input even though the
  estimate is correct. This happens on the Buildings sample (1.2 % of the pixels), where the constant-K
  Wiener filter gives the better result.
- Colour is not restored: the application works on grayscale images only, at most 1024 px on the longest
  side.

## Folder layout

```
app.py                  the Streamlit page
pipeline.py             input handling, border steps, calls to the method, timing, PSNR/SSIM
models/deblurgan_v2/    DeblurGAN-v2 generator code (+ LICENSE) and weights/fpn_mobilenet.h5
samples/                demo images (sharp and blurred) and samples.json
scripts/                download_weights.py, make_samples.py
tests/                  test_app.py, test_shared_core.py
docs/screenshot.png     screenshot for this README
figures/                screenshots and values shown in the presentation (scripts/capture_screenshots.py)
.streamlit/config.toml  page settings (no usage statistics)
requirements.txt        exact package versions
```

## Credits

- **DeblurGAN-v2**: O. Kupyn, T. Martyniuk, J. Wu, Z. Wang, "DeblurGAN-v2: Deblurring (Orders-of-Magnitude)
  Faster and Better", ICCV 2019. Code and pretrained weights from https://github.com/VITA-Group/DeblurGANv2
  under the BSD licence (`models/deblurgan_v2/LICENSE`). I use only the FPN-MobileNet generator
  (`fpn_mobilenet.py`, `mobilenet_v2.py`); the only change is a relative import.
- **Images**: Parrots, Buildings and River are from the Kodak Lossless True Color Image Suite (converted to
  grayscale and cropped to 512 × 512). Barbara, Boat and Cameraman are classic image-processing test images.
- The blur estimation follows the modified-cepstrum and Radon-transform approach of the reference method of
  my project; the restoration with K(u,v) and the guard is my own.
