# Part B tables (restoration)

Generated from the stored CSV files; no restoration was recomputed. 960 cases: 6 images × L ∈ {5, 10, 15, 20,
30} px × θ ∈ {0, 20, 33, 45, 57, 70, 90, 135}° × noise σ ∈ {0, 1, 5, 15} grey levels. Source:
`summary_<image>.csv`. *Grid-best K*: the constant K of a 31-value grid (10⁻⁶–1) with the highest PSNR
against the sharp image (a hand-tuned upper reference).

## 1. Mean PSNR (dB) by noise level

| noise | σ | cases | Blurred input | Inverse filter (true PSF) | Wiener, true PSF, grid-best K | Wiener, est. PSF, auto K | K(u,v) + guard |
|---|---|---|---|---|---|---|---|
| none | 0 | 240 | 22.64 | 247.29 | 49.11 | 29.89 | 30.64 |
| low | 1 | 240 | 22.62 | 6.25 | 27.77 | 22.39 | 27.26 |
| medium | 5 | 240 | 22.27 | 5.52 | 23.81 | 20.74 | 24.57 |
| high | 15 | 240 | 20.28 | 5.40 | 20.74 | 19.29 | 22.49 |

## 2. Mean SSIM by noise level

| noise | σ | cases | Blurred input | Inverse filter (true PSF) | Wiener, true PSF, grid-best K | Wiener, est. PSF, auto K | K(u,v) + guard |
|---|---|---|---|---|---|---|---|
| none | 0 | 240 | 0.661 | 1.000 | 0.993 | 0.756 | 0.872 |
| low | 1 | 240 | 0.656 | 0.021 | 0.741 | 0.480 | 0.777 |
| medium | 5 | 240 | 0.563 | 0.006 | 0.576 | 0.407 | 0.670 |
| high | 15 | 240 | 0.323 | 0.004 | 0.412 | 0.422 | 0.549 |

## 3. Mean PSNR (dB) by image (all noise levels)

| image | cases | Blurred input | Inverse filter (true PSF) | Wiener, true PSF, grid-best K | Wiener, est. PSF, auto K | K(u,v) + guard |
|---|---|---|---|---|---|---|
| lena | 160 | 22.83 | 66.50 | 31.43 | 23.71 | 27.50 |
| cameraman | 160 | 20.77 | 65.98 | 29.20 | 22.82 | 25.36 |
| boat | 160 | 21.95 | 65.95 | 30.15 | 22.91 | 26.12 |
| house | 160 | 23.43 | 65.84 | 32.18 | 23.34 | 27.80 |
| peppers | 160 | 20.99 | 66.25 | 29.34 | 22.79 | 25.19 |
| barbara | 160 | 21.75 | 66.17 | 29.84 | 22.90 | 25.46 |

## 4. Cost of the estimate: true PSF vs estimated PSF

Within tolerance means |Δθ| ≤ 1° and |ΔL| ≤ 1 px.

| cases | n | Wiener, true PSF (dB) | Wiener, est. PSF + auto K (dB) | K(u,v) + guard (dB) | Blurred (dB) |
|---|---|---|---|---|---|
| estimate within tolerance | 539 | 32.92 | 27.04 | 27.78 | 21.26 |
| estimate outside tolerance | 421 | 27.08 | 18.01 | 24.26 | 22.84 |
| all | 960 | 30.36 | 23.08 | 26.24 | 21.95 |

## 5. Harm rate: % of cases with a PSNR below the blurred input

| method | σ = 0 | σ = 1 | σ = 5 | σ = 15 | all |
|---|---|---|---|---|---|
| Inverse filter (true PSF) | 0.0 | 100.0 | 100.0 | 100.0 | 75.0 |
| Wiener, true PSF, grid-best K | 0.0 | 0.0 | 13.3 | 29.2 | 10.6 |
| Wiener, est. PSF, auto K | 19.2 | 21.7 | 38.3 | 69.2 | 37.1 |
| K(u,v) + guard | 15.8 | 8.8 | 3.8 | 8.3 | 9.2 |

## 6. Automatic K vs hand-tuned K

### 6.1 Report 1 (same PSF, automatic vs grid-tuned K)

Source: `report1_tables/restoration_mean_psnr.csv` and `restoration_mean_ssim.csv` (selected cases per
category; `wiener_true` / `wiener_est` use the grid-best K, `*_autoK` the K estimated from the image).
Mean PSNR (dB):

| category | noise | cases | blurred | inverse_true | wiener_true | wiener_est | wiener_true_autoK | wiener_est_autoK |
|---|---|---|---|---|---|---|---|---|
| easy | none | 6 | 20.82 | exact (≈∞) | 45.47 | 37.22 | 31.79 | 29.83 |
| short | none | 6 | 26.84 | exact (≈∞) | 52.63 | 18.98 | 39.98 | 8.54 |
| noisy | medium | 6 | 21.88 | 5.391033333333333 | 23.72 | 23.14 | 22.84 | 21.96 |
| noisy | high | 6 | 20.18 | 5.3655 | 20.92 | 20.28 | 20.31 | 19.93 |
| failure | none | 4 | 25.26 | exact (≈∞) | 51.13 | 14.26 | 40.11 | 5.83 |
| failure | low | 4 | 27.81 | 7.9026499999999995 | 31.81 | 19.46 | 27.89 | 9.51 |
| failure | medium | 3 | 25.89 | 7.152766666666667 | 25.73 | 17.93 | 22.85 | 12.46 |
| failure | high | 1 | 22.08 | 5.3606 | 20.99 | 16.26 | 20.99 | 15.57 |

Mean SSIM:

| category | noise | cases | blurred | inverse_true | wiener_true | wiener_est | wiener_true_autoK | wiener_est_autoK |
|---|---|---|---|---|---|---|---|---|
| easy | none | 6 | 0.568 | 1.000 | 0.989 | 0.911 | 0.888 | 0.817 |
| short | none | 6 | 0.853 | 1.000 | 0.998 | 0.448 | 0.979 | 0.044 |
| noisy | medium | 6 | 0.546 | 0.004 | 0.568 | 0.546 | 0.472 | 0.436 |
| noisy | high | 6 | 0.312 | 0.003 | 0.392 | 0.395 | 0.468 | 0.441 |
| failure | none | 4 | 0.890 | 1.000 | 0.997 | 0.335 | 0.977 | 0.016 |
| failure | low | 4 | 0.866 | 0.043 | 0.875 | 0.508 | 0.689 | 0.064 |
| failure | medium | 3 | 0.748 | 0.034 | 0.703 | 0.428 | 0.526 | 0.136 |
| failure | high | 1 | 0.485 | 0.004 | 0.484 | 0.356 | 0.473 | 0.273 |

### 6.2 This project: K values chosen

Medians over the 240 cases of each noise level (`auto_K` and `best_K_true_psf` columns).

| noise | cases | median automatic K | median grid-best K (true PSF) |
|---|---|---|---|
| none | 240 | 9.75e-05 | 1.00e-06 |
| low | 240 | 7.11e-04 | 3.98e-03 |
| medium | 240 | 1.38e-02 | 2.51e-02 |
| high | 240 | 1.23e-01 | 6.31e-02 |

## 7. Guard decisions of K(u,v) + guard

| noise | guard keeps the deblurred result (%) |
|---|---|
| none | 81.2 |
| low | 82.9 |
| medium | 72.5 |
| high | 58.8 |
