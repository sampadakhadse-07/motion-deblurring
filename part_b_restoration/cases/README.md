# Part B case folders (restoration and the wider estimation test)

960 case folders: 6 images × 5 blur lengths × 8 blur angles × 4 noise levels.

```
cases/<image>/L<length, 2 digits>_theta<angle, 3 digits>_noise-<level>/
e.g.  cases/boat/L15_theta070_noise-low/   →  Boat, L = 15 px, θ = 70°, noise σ = 1 grey level
```

- `<image>`: `lena`, `cameraman`, `boat`, `house`, `peppers`, `barbara` (160 folders each).
- Lengths L = 5, 10, 15, 20, 30 px; angles θ = 0°, 20°, 33°, 45°, 57°, 70°, 90°, 135°.
- Noise: `none` (σ = 0), `low` (σ = 1), `medium` (σ = 5), `high` (σ = 15 grey levels), Gaussian, fixed seed per
  case (stored in `metrics.json`).

Files in every case folder:

| File | Content |
|---|---|
| `original.png`, `blurred.png` | sharp image and blurred noisy image |
| `log_spectrum.png`, `modified_cepstrum.png`, `thresholded_cepstrum.png` | estimation steps, as in Part A |
| `radon_curve.png`, `column_avg_curve.png` | angle and length curves with the estimate |
| `inverse_filter.png` | naive inverse filter with the true PSF |
| `wiener_true_psf.png` | Wiener filter with the true PSF and the grid-best constant K |
| `wiener_est_psf_autoK.png` | Wiener filter with the estimated PSF and the automatic K |
| `kuv_guard.png` | K(u,v) + guard (estimated PSF) |
| `metrics.json` | estimate and errors; PSNR and SSIM of every image above; K values; guard inputs and decision |

One row per case is in `../results/summary_<image>.csv`. All folders are written by
`python part_b_restoration/run_part_b.py`.
