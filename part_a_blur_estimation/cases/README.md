# Part A case folders (blur estimation)

1,530 case folders: 6 images × 15 blur lengths × 17 blur angles, no noise.

```
cases/<image>/L<length, 3 digits>_theta<angle, 3 digits>/
e.g.  cases/lena/L020_theta030/   →  Lena, L = 20 px, θ = 30°
```

- `<image>`: `lena`, `cameraman`, `boat`, `house`, `peppers`, `barbara` (255 folders each).
- Lengths L = 10, 15, …, 80 px; angles θ = 10°, 20°, …, 170° (0° = horizontal, counter-clockwise).
- Lena is the paper recreation; the other five images repeat the same sweep as a robustness check.

Files in every case folder:

| File | Content |
|---|---|
| `original.png` | sharp test image (256 × 256, 8-bit grayscale) |
| `blurred.png` | blurred image g = h ∗ f (circular convolution, no noise) |
| `log_spectrum.png` | centred log(1 + \|G\|), normalised to [0, 1] |
| `modified_cepstrum.png` | centred modified cepstrum log(1 + \|F{log(1 + \|G\|)}\|), normalised |
| `thresholded_cepstrum.png` | normalised cepstrum > 0.6 (input of the Radon transform) |
| `radon_curve.png` | maximum of each Radon projection, with the true and estimated angle |
| `column_avg_curve.png` | detrended column-average curve, with the peak that gives the length |
| `metrics.json` | true and estimated L and θ, errors, success flags |

One row per case is in `../results/summary_<image>.csv`. All folders are written by
`python part_a_blur_estimation/run_part_a.py`.
