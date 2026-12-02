# Results

Angle convention: 0° = horizontal, counter-clockwise, range [0°, 180°). Errors are estimate − true; angle errors wrap modulo 180°. 'Exact' = rounded estimate equals the true value.

## 1. Paper recreation (Lena, L = 10..80 step 5, θ = 10..170° step 10, no noise, 255 cases)

The paper reports only maximum errors; '–' means the paper does not give the number.

| quantity | Shah & Dalal (reported) | This implementation |
|---|---|---|
| max \|angle error\| (deg) | 1.00 | 1.00 |
| max \|length error\| (px) | 1.00 | 10.20 |
| mean \|angle error\| (deg) | – | 0.03 |
| mean \|length error\| (px) | – | 0.19 |
| angle exact-match (%) | – | 96.86 |
| length exact-match (%) | – | 97.65 |
| cases with \|angle err\| ≤ 1° (%) | – | 100.00 |
| cases with \|length err\| ≤ 1 px (%) | – | 99.22 |

### 1b. Paper recreation by blur length

| length | cases | mean \|angle err\| | median \|angle err\| | max \|angle err\| | angle within 1° (%) | angle exact (%) | mean \|length err\| | median \|length err\| | max \|length err\| | length within 1px (%) | length exact (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10.00 | 17.00 | 0.35 | 0.50 | 1.00 | 100.00 | 64.71 | 1.31 | 0.17 | 10.20 | 88.24 | 82.35 |
| 15.00 | 17.00 | 0.06 | 0.00 | 0.50 | 100.00 | 94.12 | 0.15 | 0.14 | 0.53 | 100.00 | 94.12 |
| 20.00 | 17.00 | 0.03 | 0.00 | 0.50 | 100.00 | 94.12 | 0.09 | 0.06 | 0.24 | 100.00 | 100.00 |
| 25.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.11 | 0.09 | 0.32 | 100.00 | 100.00 |
| 30.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.06 | 0.06 | 0.14 | 100.00 | 100.00 |
| 35.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.11 | 0.07 | 0.26 | 100.00 | 100.00 |
| 40.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.12 | 0.06 | 0.40 | 100.00 | 100.00 |
| 45.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.14 | 0.09 | 0.54 | 100.00 | 94.12 |
| 50.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.07 | 0.05 | 0.27 | 100.00 | 100.00 |
| 55.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.13 | 0.13 | 0.23 | 100.00 | 100.00 |
| 60.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.13 | 0.08 | 0.72 | 100.00 | 94.12 |
| 65.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.09 | 0.04 | 0.34 | 100.00 | 100.00 |
| 70.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.12 | 0.08 | 0.41 | 100.00 | 100.00 |
| 75.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.13 | 0.06 | 0.41 | 100.00 | 100.00 |
| 80.00 | 17.00 | 0.00 | 0.00 | 0.00 | 100.00 | 100.00 | 0.08 | 0.06 | 0.27 | 100.00 | 100.00 |

### 1c. Paper-recreation cases outside the paper's ±1 tolerance

| length | angle | est_angle | est_length | angle_err | length_err |
|---|---|---|---|---|---|
| 10.00 | 60.00 | 60.00 | 20.20 | 0.00 | 10.20 |
| 10.00 | 110.00 | 109.50 | 19.70 | -0.50 | 9.70 |

## 2. Wider test — modified cepstrum (6 images × 5 lengths × 8 angles × 4 noise levels = 960 cases)

### 2.1 Errors by blur length

| length | cases | mean \|angle err\| | median \|angle err\| | max \|angle err\| | angle within 1° (%) | angle exact (%) | mean \|length err\| | median \|length err\| | max \|length err\| | length within 1px (%) | length exact (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 5.00 | 192.00 | 21.66 | 14.50 | 90.00 | 33.33 | 25.52 | 14.45 | 10.22 | 93.85 | 10.42 | 9.38 |
| 10.00 | 192.00 | 1.55 | 0.50 | 20.00 | 72.92 | 50.00 | 4.05 | 0.51 | 52.94 | 62.50 | 49.48 |
| 15.00 | 192.00 | 0.72 | 0.25 | 12.50 | 80.21 | 59.90 | 1.39 | 0.33 | 14.41 | 78.12 | 63.02 |
| 20.00 | 192.00 | 0.56 | 0.00 | 5.50 | 84.90 | 68.23 | 1.05 | 0.25 | 21.07 | 81.77 | 67.71 |
| 30.00 | 192.00 | 0.65 | 0.00 | 18.50 | 88.02 | 75.52 | 1.16 | 0.22 | 15.36 | 78.65 | 62.50 |

### 2.2 Errors by blur angle

| angle | cases | mean \|angle err\| | median \|angle err\| | max \|angle err\| | angle within 1° (%) | angle exact (%) | mean \|length err\| | median \|length err\| | max \|length err\| | length within 1px (%) | length exact (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.00 | 120.00 | 4.52 | 0.00 | 90.00 | 90.83 | 90.83 | 2.96 | 0.29 | 28.48 | 69.17 | 58.33 |
| 20.00 | 120.00 | 8.15 | 0.50 | 70.00 | 63.33 | 50.00 | 4.93 | 0.52 | 93.85 | 62.50 | 49.17 |
| 33.00 | 120.00 | 5.90 | 0.50 | 57.00 | 63.33 | 42.50 | 4.37 | 0.61 | 38.27 | 63.33 | 45.83 |
| 45.00 | 120.00 | 5.03 | 0.50 | 45.00 | 65.83 | 45.83 | 4.40 | 0.53 | 56.91 | 59.17 | 49.17 |
| 57.00 | 120.00 | 4.96 | 0.50 | 47.00 | 60.83 | 38.33 | 5.04 | 0.49 | 86.27 | 58.33 | 50.83 |
| 70.00 | 120.00 | 4.58 | 0.50 | 62.00 | 61.67 | 27.50 | 5.36 | 0.57 | 93.80 | 60.83 | 49.17 |
| 90.00 | 120.00 | 0.94 | 0.00 | 78.50 | 96.67 | 96.67 | 4.46 | 0.59 | 46.79 | 56.67 | 48.33 |
| 135.00 | 120.00 | 6.15 | 0.50 | 56.50 | 72.50 | 55.00 | 3.85 | 0.44 | 52.94 | 68.33 | 52.50 |

### 2.3 Errors by noise level

| noise | cases | mean \|angle err\| | median \|angle err\| | max \|angle err\| | angle within 1° (%) | angle exact (%) | mean \|length err\| | median \|length err\| | max \|length err\| | length within 1px (%) | length exact (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| none | 240 | 2.08 | 0.00 | 70.00 | 90.83 | 77.50 | 3.25 | 0.11 | 93.85 | 82.08 | 78.75 |
| low | 240 | 5.19 | 0.50 | 90.00 | 81.67 | 60.00 | 2.88 | 0.20 | 56.91 | 82.08 | 75.83 |
| medium | 240 | 7.39 | 0.50 | 90.00 | 66.67 | 47.92 | 4.30 | 0.75 | 46.79 | 60.83 | 35.83 |
| high | 240 | 5.45 | 1.50 | 75.50 | 48.33 | 37.92 | 7.26 | 4.29 | 52.94 | 24.17 | 11.25 |

### 2.4 Errors by image

| image | cases | mean \|angle err\| | median \|angle err\| | max \|angle err\| | angle within 1° (%) | angle exact (%) | mean \|length err\| | median \|length err\| | max \|length err\| | length within 1px (%) | length exact (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| barbara | 160 | 4.55 | 0.00 | 80.50 | 76.25 | 62.50 | 3.51 | 0.55 | 52.94 | 65.00 | 48.75 |
| boat | 160 | 3.83 | 0.50 | 78.50 | 76.25 | 58.13 | 4.25 | 0.49 | 46.79 | 63.12 | 50.62 |
| cameraman | 160 | 3.67 | 0.50 | 75.50 | 75.00 | 54.37 | 3.52 | 0.32 | 42.44 | 70.62 | 57.50 |
| house | 160 | 5.75 | 0.50 | 90.00 | 58.13 | 45.00 | 5.19 | 0.73 | 61.09 | 56.25 | 43.75 |
| lena | 160 | 5.54 | 0.50 | 80.50 | 73.12 | 56.88 | 4.52 | 0.49 | 40.17 | 58.75 | 50.62 |
| peppers | 160 | 6.83 | 0.50 | 90.00 | 72.50 | 58.13 | 5.53 | 0.49 | 93.85 | 60.00 | 51.25 |

### 2.5 Success rate by noise level × blur length

| noise | length | angle within 1° (%) | length within 1px (%) |
|---|---|---|---|
| none | 5 | 64.6 | 20.8 |
| none | 10 | 95.8 | 89.6 |
| none | 15 | 97.9 | 100.0 |
| none | 20 | 95.8 | 100.0 |
| none | 30 | 100.0 | 100.0 |
| low | 5 | 33.3 | 20.8 |
| low | 10 | 89.6 | 89.6 |
| low | 15 | 89.6 | 100.0 |
| low | 20 | 95.8 | 100.0 |
| low | 30 | 100.0 | 100.0 |
| medium | 5 | 16.7 | 0.0 |
| medium | 10 | 58.3 | 58.3 |
| medium | 15 | 75.0 | 85.4 |
| medium | 20 | 85.4 | 79.2 |
| medium | 30 | 97.9 | 81.2 |
| high | 5 | 18.8 | 0.0 |
| high | 10 | 47.9 | 12.5 |
| high | 15 | 58.3 | 27.1 |
| high | 20 | 62.5 | 47.9 |
| high | 30 | 54.2 | 33.3 |

## 3. Modified cepstrum vs log-spectrum baseline (wider test)

### 3.1 Overall

| method_name | cases | mean \|angle err\| | median \|angle err\| | max \|angle err\| | angle within 1° (%) | angle exact (%) | mean \|length err\| | median \|length err\| | max \|length err\| | length within 1px (%) | length exact (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Log-spectrum baseline (same steps, thr 0.6) | 960 | 34.52 | 33.00 | 90.00 | 12.08 | 12.08 | 20.56 | 13.50 | 134.64 | 18.65 | 9.90 |
| Log-spectrum, no threshold (extra variant) | 960 | 6.36 | 1.50 | 89.00 | 49.58 | 36.25 | 12.17 | 0.95 | 134.64 | 51.35 | 37.08 |
| Modified cepstrum (Shah & Dalal) | 960 | 5.03 | 0.50 | 90.00 | 71.88 | 55.83 | 4.42 | 0.49 | 93.85 | 62.29 | 50.42 |

### 3.2 By noise

| method | noise | mean \|angle err\| | angle within 1° (%) | mean \|length err\| | length within 1px (%) |
|---|---|---|---|---|---|
| cepstrum | none | 2.08 | 90.83 | 3.25 | 82.08 |
| cepstrum | low | 5.19 | 81.67 | 2.88 | 82.08 |
| cepstrum | medium | 7.39 | 66.67 | 4.30 | 60.83 |
| cepstrum | high | 5.45 | 48.33 | 7.26 | 24.17 |
| spectrum | none | 34.57 | 12.50 | 17.13 | 22.50 |
| spectrum | low | 34.47 | 12.50 | 18.47 | 22.50 |
| spectrum | medium | 34.20 | 12.50 | 23.55 | 14.17 |
| spectrum | high | 34.83 | 10.83 | 23.09 | 15.42 |
| spectrum_nothr | none | 5.30 | 53.75 | 8.86 | 65.42 |
| spectrum_nothr | low | 5.63 | 52.92 | 11.28 | 60.42 |
| spectrum_nothr | medium | 6.21 | 50.00 | 13.51 | 50.42 |
| spectrum_nothr | high | 8.29 | 41.67 | 15.05 | 29.17 |

### 3.3 By length

| method | length | mean \|angle err\| | angle within 1° (%) | mean \|length err\| | length within 1px (%) |
|---|---|---|---|---|---|
| cepstrum | 5 | 21.66 | 33.33 | 14.45 | 10.42 |
| cepstrum | 10 | 1.55 | 72.92 | 4.05 | 62.50 |
| cepstrum | 15 | 0.72 | 80.21 | 1.39 | 78.12 |
| cepstrum | 20 | 0.56 | 84.90 | 1.05 | 81.77 |
| cepstrum | 30 | 0.65 | 88.02 | 1.16 | 78.65 |
| spectrum | 5 | 42.32 | 7.81 | 39.37 | 0.52 |
| spectrum | 10 | 38.51 | 9.90 | 25.41 | 17.71 |
| spectrum | 15 | 35.15 | 12.50 | 19.66 | 25.00 |
| spectrum | 20 | 33.73 | 14.06 | 12.61 | 21.88 |
| spectrum | 30 | 22.89 | 16.15 | 5.73 | 28.12 |
| spectrum_nothr | 5 | 15.12 | 24.48 | 32.56 | 1.04 |
| spectrum_nothr | 10 | 9.15 | 32.29 | 16.09 | 36.98 |
| spectrum_nothr | 15 | 4.02 | 46.88 | 6.25 | 72.40 |
| spectrum_nothr | 20 | 2.50 | 65.10 | 4.20 | 75.52 |
| spectrum_nothr | 30 | 0.99 | 79.17 | 1.76 | 70.83 |

## 4. Restoration quality (PSNR in dB / SSIM; higher is better)

Restorations: blurred = no restoration; inverse_true = naive inverse filter with true PSF; wiener_true / wiener_est = Wiener filter with true / estimated PSF and best K from a grid; *_autoK = Wiener with K estimated automatically from the image (optional Part 4).

Every average below is taken over cases with the **same noise level**, so noise-free and noisy cases are never mixed. A PSNR above 100 dB means the restored image equals the sharp image up to floating-point rounding; it is shown as 'exact (≈∞)' and is not averaged with finite values. This only happens for the naive inverse filter without noise.

### 4.1 Mean PSNR by case category and noise level

| category | noise | cases | blurred | inverse_true | wiener_true | wiener_est | wiener_true_autoK | wiener_est_autoK |
|---|---|---|---|---|---|---|---|---|
| easy | none | 6 | 20.82 | exact (≈∞) | 45.47 | 37.22 | 31.79 | 29.83 |
| short | none | 6 | 26.84 | exact (≈∞) | 52.63 | 18.98 | 39.98 | 8.54 |
| noisy | medium | 6 | 21.88 | 5.39 | 23.72 | 23.14 | 22.84 | 21.96 |
| noisy | high | 6 | 20.18 | 5.37 | 20.92 | 20.28 | 20.31 | 19.93 |
| failure | none | 4 | 25.26 | exact (≈∞) | 51.13 | 14.26 | 40.11 | 5.83 |
| failure | low | 4 | 27.81 | 7.90 | 31.81 | 19.46 | 27.89 | 9.51 |
| failure | medium | 3 | 25.89 | 7.15 | 25.73 | 17.93 | 22.85 | 12.46 |
| failure | high | 1 | 22.08 | 5.36 | 20.99 | 16.26 | 20.99 | 15.57 |

### 4.2 Mean SSIM by case category and noise level

| category | noise | cases | blurred | inverse_true | wiener_true | wiener_est | wiener_true_autoK | wiener_est_autoK |
|---|---|---|---|---|---|---|---|---|
| easy | none | 6 | 0.568 | 1.000 | 0.989 | 0.911 | 0.888 | 0.816 |
| short | none | 6 | 0.853 | 1.000 | 0.998 | 0.448 | 0.979 | 0.044 |
| noisy | medium | 6 | 0.546 | 0.004 | 0.568 | 0.546 | 0.472 | 0.436 |
| noisy | high | 6 | 0.312 | 0.003 | 0.392 | 0.394 | 0.468 | 0.441 |
| failure | none | 4 | 0.890 | 1.000 | 0.997 | 0.335 | 0.977 | 0.016 |
| failure | low | 4 | 0.866 | 0.043 | 0.875 | 0.508 | 0.689 | 0.064 |
| failure | medium | 3 | 0.748 | 0.034 | 0.703 | 0.428 | 0.527 | 0.136 |
| failure | high | 1 | 0.485 | 0.004 | 0.484 | 0.356 | 0.473 | 0.273 |

### 4.3 Naive inverse filter (true PSF) by noise level

Without noise the inverse filter undoes circular blur exactly; with any noise it fails.

| noise | cases | mean PSNR (dB) | mean SSIM |
|---|---|---|---|
| none | 16 | exact (≈∞) | 1.000 |
| low | 4 | 7.903 | 0.043 |
| medium | 9 | 5.978 | 0.014 |
| high | 7 | 5.365 | 0.003 |

### 4.4 PSNR per case

| category | image | length | angle | noise | est_angle | est_length | blurred | inverse_true | wiener_true | wiener_est | wiener_true_autoK | wiener_est_autoK |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| easy | barbara | 20 | 45 | none | 45.00 | 19.98 | 20.79 | exact (≈∞) | 43.86 | 42.21 | 29.30 | 29.30 |
| easy | boat | 20 | 45 | none | 45.00 | 20.02 | 21.01 | exact (≈∞) | 45.06 | 41.80 | 31.50 | 31.44 |
| easy | cameraman | 20 | 45 | none | 45.00 | 20.04 | 19.68 | exact (≈∞) | 43.68 | 38.67 | 30.47 | 30.32 |
| easy | house | 20 | 45 | none | 47.00 | 20.05 | 21.63 | exact (≈∞) | 50.04 | 29.54 | 36.27 | 26.07 |
| easy | lena | 20 | 45 | none | 45.00 | 20.04 | 21.84 | exact (≈∞) | 48.52 | 42.39 | 33.48 | 33.24 |
| easy | peppers | 20 | 45 | none | 45.00 | 20.19 | 19.93 | exact (≈∞) | 41.64 | 28.70 | 29.74 | 28.58 |
| short | barbara | 5 | 33 | none | 33.50 | 21.87 | 26.75 | exact (≈∞) | 50.89 | 18.14 | 36.31 | 8.17 |
| short | boat | 5 | 33 | none | 34.00 | 21.71 | 26.14 | exact (≈∞) | 50.98 | 18.97 | 38.44 | 8.15 |
| short | cameraman | 5 | 33 | none | 32.50 | 27.95 | 24.65 | exact (≈∞) | 50.54 | 16.81 | 38.09 | 6.60 |
| short | house | 5 | 33 | none | 90.00 | 4.89 | 30.17 | exact (≈∞) | 56.83 | 26.51 | 47.30 | 14.44 |
| short | lena | 5 | 33 | none | 32.50 | 22.94 | 28.33 | exact (≈∞) | 53.29 | 18.40 | 41.86 | 7.62 |
| short | peppers | 5 | 33 | none | 34.00 | 43.27 | 24.99 | exact (≈∞) | 53.24 | 15.04 | 37.88 | 6.26 |
| noisy | barbara | 15 | 57 | medium | 57.00 | 15.13 | 21.97 | 5.35 | 23.70 | 23.68 | 22.57 | 22.51 |
| noisy | barbara | 15 | 57 | high | 56.00 | 15.62 | 20.30 | 5.31 | 21.02 | 20.95 | 20.89 | 20.87 |
| noisy | boat | 15 | 57 | medium | 56.50 | 15.48 | 21.55 | 5.52 | 23.51 | 23.40 | 23.24 | 23.07 |
| noisy | boat | 15 | 57 | high | 60.00 | 20.93 | 19.97 | 5.51 | 20.79 | 19.85 | 19.50 | 19.02 |
| noisy | cameraman | 15 | 57 | medium | 57.00 | 15.50 | 20.63 | 5.12 | 22.70 | 22.63 | 21.23 | 20.98 |
| noisy | cameraman | 15 | 57 | high | 56.00 | 16.28 | 19.37 | 5.09 | 20.32 | 20.23 | 20.34 | 20.27 |
| noisy | house | 15 | 57 | medium | 55.50 | 15.47 | 22.72 | 5.50 | 24.61 | 24.49 | 23.97 | 23.75 |
| noisy | house | 15 | 57 | high | 54.50 | 23.21 | 20.72 | 5.48 | 21.33 | 19.87 | 20.04 | 19.21 |
| noisy | lena | 15 | 57 | medium | 56.00 | 21.97 | 23.34 | 5.50 | 24.97 | 21.87 | 23.95 | 19.44 |
| noisy | lena | 15 | 57 | high | 55.50 | 22.13 | 21.11 | 5.47 | 21.71 | 20.70 | 21.06 | 20.35 |
| noisy | peppers | 15 | 57 | medium | 58.50 | 15.66 | 21.05 | 5.37 | 22.83 | 22.78 | 22.09 | 22.01 |
| noisy | peppers | 15 | 57 | high | 51.50 | 16.97 | 19.64 | 5.33 | 20.37 | 20.08 | 20.05 | 19.87 |
| failure | barbara | 5 | 0 | medium | 80.50 | 27.93 | 25.33 | 7.11 | 25.36 | 18.11 | 22.44 | 12.05 |
| failure | barbara | 5 | 20 | low | 90.00 | 35.05 | 26.44 | 5.79 | 30.31 | 17.31 | 27.98 | 7.81 |
| failure | boat | 5 | 90 | medium | 11.50 | 51.79 | 26.76 | 7.21 | 26.24 | 17.30 | 23.72 | 12.35 |
| failure | house | 5 | 0 | low | 90.00 | 5.09 | 31.47 | 14.76 | 34.37 | 23.70 | 28.17 | 12.65 |
| failure | lena | 5 | 20 | low | 90.00 | 25.12 | 27.75 | 5.67 | 31.97 | 19.50 | 27.97 | 9.14 |
| failure | peppers | 5 | 0 | medium | 90.00 | 18.07 | 25.59 | 7.14 | 25.59 | 18.38 | 22.38 | 12.98 |
| failure | peppers | 5 | 20 | none | 90.00 | 98.85 | 25.60 | exact (≈∞) | 49.10 | 14.10 | 41.63 | 5.42 |
| failure | peppers | 5 | 20 | low | 90.00 | 25.64 | 25.58 | 5.39 | 30.58 | 17.33 | 27.43 | 8.44 |
| failure | peppers | 5 | 20 | high | 90.00 | 37.32 | 22.08 | 5.36 | 20.99 | 16.26 | 20.99 | 15.57 |
| failure | peppers | 5 | 45 | none | 90.00 | 61.00 | 24.89 | exact (≈∞) | 53.82 | 14.67 | 39.10 | 6.68 |
| failure | peppers | 5 | 57 | none | 90.00 | 91.27 | 24.98 | exact (≈∞) | 53.02 | 14.12 | 38.06 | 5.82 |
| failure | peppers | 5 | 70 | none | 90.00 | 98.80 | 25.57 | exact (≈∞) | 48.58 | 14.14 | 41.62 | 5.40 |
