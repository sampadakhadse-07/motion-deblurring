# Part A tables (blur estimation)

Generated from the stored CSV files in this folder; no estimate was recomputed. Errors are estimate − true
(angles modulo 180°). *Within tolerance*: |Δθ| ≤ 1°, |ΔL| ≤ 1 px. *Exact match*: the estimate rounded to
the nearest integer (halves rounded up) equals the true value, as defined in the proposal (this rounding
reproduces the exact-match rates of Report 1).

## 1. Paper recreation (Lena, L = 10–80 px step 5, θ = 10°–170° step 10°, no noise, 255 cases)

Source: `summary_lena.csv`; paper values from `report1_tables/paper_vs_reported.csv` (the paper reports
only maximum errors).

| Quantity | Shah & Dalal (reported) | This project |
|---|---|---|
| max \|angle error\| (°) | 1.00 | 1.00 |
| max \|length error\| (px) | 1.00 | 10.20 |
| mean \|angle error\| (°) | – | 0.03 |
| mean \|length error\| (px) | – | 0.19 |
| angle within 1° (%) | – | 100.0 |
| length within 1 px (%) | – | 99.2 |
| angle exact match (%) | – | 96.9 |
| length exact match (%) | – | 97.6 |

Cases outside the ±1 tolerance:

| case | true_L | true_theta | est_L | est_theta |
|---|---|---|---|---|
| L010_theta060 | 10 | 60 | 20.20 | 60.00 |
| L010_theta110 | 10 | 110 | 19.70 | 109.50 |

## 2. Paper recreation by blur length (Lena)

| L (px) | cases | mean \|Δθ\| (°) | max \|Δθ\| (°) | θ within 1° (%) | θ exact (%) | mean \|ΔL\| (px) | max \|ΔL\| (px) | L within 1 px (%) | L exact (%) |
|---|---|---|---|---|---|---|---|---|---|
| 10.00 | 17.00 | 0.35 | 1.00 | 100.00 | 64.71 | 1.31 | 10.20 | 88.24 | 82.35 |
| 15.00 | 17.00 | 0.06 | 0.50 | 100.00 | 94.12 | 0.15 | 0.53 | 100.00 | 94.12 |
| 20.00 | 17.00 | 0.03 | 0.50 | 100.00 | 94.12 | 0.09 | 0.24 | 100.00 | 100.00 |
| 25.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.11 | 0.32 | 100.00 | 100.00 |
| 30.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.06 | 0.15 | 100.00 | 100.00 |
| 35.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.11 | 0.26 | 100.00 | 100.00 |
| 40.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.12 | 0.40 | 100.00 | 100.00 |
| 45.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.14 | 0.54 | 100.00 | 94.12 |
| 50.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.07 | 0.27 | 100.00 | 100.00 |
| 55.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.13 | 0.23 | 100.00 | 100.00 |
| 60.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.13 | 0.72 | 100.00 | 94.12 |
| 65.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.09 | 0.34 | 100.00 | 100.00 |
| 70.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.12 | 0.41 | 100.00 | 100.00 |
| 75.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.13 | 0.42 | 100.00 | 100.00 |
| 80.00 | 17.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.08 | 0.27 | 100.00 | 100.00 |

## 3. Same sweep on all six test images (1,530 cases)

| image | cases | mean \|Δθ\| (°) | max \|Δθ\| (°) | θ within 1° (%) | θ exact (%) | mean \|ΔL\| (px) | max \|ΔL\| (px) | L within 1 px (%) | L exact (%) |
|---|---|---|---|---|---|---|---|---|---|
| lena | 255 | 0.03 | 1.00 | 100.00 | 96.86 | 0.19 | 10.20 | 99.22 | 97.65 |
| cameraman | 255 | 0.05 | 1.00 | 100.00 | 97.25 | 0.19 | 19.95 | 99.22 | 97.65 |
| boat | 255 | 0.04 | 1.00 | 100.00 | 96.47 | 0.23 | 9.91 | 98.82 | 98.82 |
| house | 255 | 0.53 | 30.00 | 93.73 | 88.24 | 0.24 | 10.09 | 98.43 | 93.33 |
| peppers | 255 | 0.14 | 10.00 | 98.82 | 96.08 | 0.20 | 19.55 | 99.22 | 98.82 |
| barbara | 255 | 0.04 | 1.50 | 99.61 | 96.86 | 0.36 | 38.26 | 98.82 | 97.65 |

## 4. Wider test with noise (6 images × L ∈ {5, 10, 15, 20, 30} × θ ∈ {0, 20, 33, 45, 57, 70, 90, 135}° × 4 noise levels, 960 cases)

Source: the estimation columns of `../../part_b_restoration/results/summary_<image>.csv` (the wider test and
the restoration use the same 960 cases; the length search is limited to 3–64 px). Noise σ is in grey levels
of 8-bit images.

### 4.1 By noise level

| noise | σ (grey levels) | cases | mean \|Δθ\| (°) | max \|Δθ\| (°) | θ within 1° (%) | θ exact (%) | mean \|ΔL\| (px) | max \|ΔL\| (px) | L within 1 px (%) | L exact (%) |
|---|---|---|---|---|---|---|---|---|---|---|
| none | 0 | 240 | 2.08 | 70.00 | 90.83 | 77.50 | 1.28 | 32.55 | 82.92 | 79.17 |
| low | 1 | 240 | 5.19 | 90.00 | 81.67 | 60.00 | 1.74 | 31.01 | 83.33 | 76.67 |
| medium | 5 | 240 | 7.39 | 90.00 | 66.67 | 47.92 | 3.46 | 30.09 | 62.50 | 37.08 |
| high | 15 | 240 | 5.45 | 75.50 | 48.33 | 37.92 | 5.97 | 28.11 | 25.83 | 11.67 |

### 4.2 By blur length (includes L = 5 px, below the paper's range)

| L (px) | cases | mean \|Δθ\| (°) | max \|Δθ\| (°) | θ within 1° (%) | θ exact (%) | mean \|ΔL\| (px) | max \|ΔL\| (px) | L within 1 px (%) | L exact (%) |
|---|---|---|---|---|---|---|---|---|---|
| 5.00 | 192.00 | 21.66 | 90.00 | 33.33 | 25.52 | 9.46 | 32.55 | 12.50 | 10.94 |
| 10.00 | 192.00 | 1.55 | 20.00 | 72.92 | 50.00 | 2.73 | 22.18 | 64.58 | 50.52 |
| 15.00 | 192.00 | 0.72 | 12.50 | 80.21 | 59.90 | 1.25 | 14.41 | 80.73 | 64.06 |
| 20.00 | 192.00 | 0.56 | 5.50 | 84.90 | 68.23 | 0.87 | 19.77 | 82.29 | 67.71 |
| 30.00 | 192.00 | 0.65 | 18.50 | 88.02 | 75.52 | 1.25 | 15.33 | 78.12 | 62.50 |

### 4.3 By blur angle (33°, 57° and 135° are not multiples of 10°)

| θ (°) | cases | mean \|Δθ\| (°) | max \|Δθ\| (°) | θ within 1° (%) | θ exact (%) | mean \|ΔL\| (px) | max \|ΔL\| (px) | L within 1 px (%) | L exact (%) |
|---|---|---|---|---|---|---|---|---|---|
| 0.00 | 120.00 | 4.52 | 90.00 | 90.83 | 90.83 | 2.77 | 26.52 | 68.33 | 58.33 |
| 20.00 | 120.00 | 8.15 | 70.00 | 63.33 | 50.00 | 3.24 | 31.01 | 64.17 | 50.83 |
| 33.00 | 120.00 | 5.90 | 57.00 | 63.33 | 42.50 | 3.46 | 27.40 | 65.00 | 45.83 |
| 45.00 | 120.00 | 5.03 | 45.00 | 65.83 | 45.83 | 3.34 | 23.91 | 59.17 | 49.17 |
| 57.00 | 120.00 | 4.96 | 47.00 | 60.83 | 38.33 | 3.18 | 22.97 | 61.67 | 51.67 |
| 70.00 | 120.00 | 4.58 | 62.00 | 61.67 | 27.50 | 3.20 | 32.55 | 62.50 | 49.17 |
| 90.00 | 120.00 | 0.94 | 78.50 | 96.67 | 96.67 | 3.45 | 30.09 | 58.33 | 50.00 |
| 135.00 | 120.00 | 6.15 | 56.50 | 72.50 | 55.00 | 2.27 | 28.11 | 70.00 | 54.17 |

### 4.4 By image

| image | cases | mean \|Δθ\| (°) | max \|Δθ\| (°) | θ within 1° (%) | θ exact (%) | mean \|ΔL\| (px) | max \|ΔL\| (px) | L within 1 px (%) | L exact (%) |
|---|---|---|---|---|---|---|---|---|---|
| lena | 160 | 5.54 | 80.50 | 73.12 | 56.88 | 3.78 | 32.55 | 60.00 | 51.25 |
| cameraman | 160 | 3.67 | 75.50 | 75.00 | 54.37 | 2.26 | 27.40 | 71.88 | 58.13 |
| boat | 160 | 3.83 | 78.50 | 76.25 | 58.13 | 3.91 | 31.01 | 64.38 | 51.25 |
| house | 160 | 5.75 | 90.00 | 58.13 | 45.00 | 3.51 | 25.38 | 58.75 | 45.00 |
| peppers | 160 | 6.83 | 90.00 | 72.50 | 58.13 | 2.48 | 20.63 | 61.25 | 51.88 |
| barbara | 160 | 4.55 | 80.50 | 76.25 | 62.50 | 2.75 | 26.52 | 65.62 | 49.38 |

## 5. Modified cepstrum vs Radon transform on the plain log-spectrum (baseline)

The baseline was run only in Report 1, on the same 960-case grid (`report1_tables/method_comparison_*.csv`,
rows `method = spectrum` and `spectrum_nothr` of `../../baseline_report1/wider_test.csv`). Values copied from
the stored tables.

| method_name | cases | mean \|angle err\| | median \|angle err\| | max \|angle err\| | angle within 1° (%) | angle exact (%) | mean \|length err\| | median \|length err\| | max \|length err\| | length within 1px (%) | length exact (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Log-spectrum baseline (same steps, thr 0.6) | 960 | 34.52 | 33.00 | 90.00 | 12.08 | 12.08 | 20.56 | 13.50 | 134.64 | 18.65 | 9.90 |
| Log-spectrum, no threshold (extra variant) | 960 | 6.36 | 1.50 | 89.00 | 49.58 | 36.25 | 12.17 | 0.95 | 134.64 | 51.35 | 37.08 |
| Modified cepstrum (Shah & Dalal) | 960 | 5.03 | 0.50 | 90.00 | 71.88 | 55.83 | 4.42 | 0.49 | 93.85 | 62.29 | 50.42 |

By noise level:

| method | noise | mean \|angle err\| | angle within 1° (%) | mean \|length err\| | length within 1px (%) |
|---|---|---|---|---|---|
| cepstrum | none | 2.08 | 90.83 | 3.25 | 82.08 |
| cepstrum | low | 5.19 | 81.67 | 2.88 | 82.08 |
| cepstrum | medium | 7.39 | 66.67 | 4.30 | 60.83 |
| cepstrum | high | 5.45 | 48.33 | 7.25 | 24.17 |
| spectrum | none | 34.57 | 12.50 | 17.13 | 22.50 |
| spectrum | low | 34.47 | 12.50 | 18.47 | 22.50 |
| spectrum | medium | 34.20 | 12.50 | 23.55 | 14.17 |
| spectrum | high | 34.83 | 10.83 | 23.09 | 15.42 |
| spectrum_nothr | none | 5.30 | 53.75 | 8.86 | 65.42 |
| spectrum_nothr | low | 5.63 | 52.92 | 11.28 | 60.42 |
| spectrum_nothr | medium | 6.21 | 50.00 | 13.51 | 50.42 |
| spectrum_nothr | high | 8.29 | 41.67 | 15.05 | 29.17 |

## 6. Failure cases

`failure_cases.md` (copied unchanged) explains where and why the estimator breaks down: very short blur
(L = 5 px), medium and high noise, fallback to 0°/90° on images with strong straight edges, and the
restoration failures that follow. Its sections 1–7 refer to the Report 1 results, now in
`../../baseline_report1/RESULTS.md`; the later sections are notes on experiments that are not part of this
repository.
