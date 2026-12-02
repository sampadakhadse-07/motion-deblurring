# Part C: extension to video (synthetic motion blur with known ground truth)

Author: Sampada Sandeep Khadse

## What this test does

I test my blind deblurring pipeline on a real video sequence with a synthetic blur, so that the true blur
and the sharp frames are known exactly.

1. **Ground truth.** I read all 560 frames of `data/video/16951167_3840_2160_30fps.mp4` (3840×2160, 30 fps; source in `data/README.md`), convert
   them to grayscale and downscale them to 960×540 with area interpolation (`videos/sharp_gray.mp4`).
2. **Blur.** I blur every frame with a known straight-line PSF using the realistic degradation of my main
   project:
   - linear (not circular) convolution, with the frame reflected at its borders by the PSF size;
   - then noise (none in this step) and 8-bit rounding, with a fixed seed per frame.

   The blur is the same in every frame. L is in pixels at 960×540. I run two tests:
   - **typical case:** L = 15 px, θ = 30°;
   - **best case (selected from the image results):** L = 20 px, θ = 70°.
3. **Frame-wise estimate.** I estimate θ and L in every blurred frame with the final estimator of `src/estimation.py`.
   - The upper half of many frames is plain sky, so I do not use the centre crop.
   - In every frame I use the 256×256 window, lying fully in the lower half, with the highest mean local
     variance (variance over 15×15 neighbourhoods of the blurred frame).
   - I blend the window towards its mean with a 2-D Hann weight. Its non-periodic borders would otherwise
     dominate the cepstrum and give θ = 0°.
4. **Temporal smoothing** (`src/temporal.py`).
   - **Kalman filter (used for restoration).** It is a random-walk filter on (θ, L)
     with the settings: P0 = (25, 4), Q = 0.3·(0.5², 0.3²), R = (0.25, 4), χ² gate 5.99. I changed
     how it is driven (see "Kalman filter: cause of the divergence and fix").
   - **Running median (comparison).** It is the median of the last 9 frame-wise estimates, with the angle
     taken circularly.
5. **Restoration of the full 960×540 frame.**
   - **Boundary-aware deconvolution with a sparse gradient prior** (main method, `src/deconv_boundary.py`).
     - It uses the Kalman estimate of the PSF.
     - It is protected by the guard of `src/restoration.py`: the frame is only denoised if the Radon confidence is below
       2, the cepstral peak margin is below 1, or more than 1 % of the restored pixels are out of range.
   - **Plain Wiener filter with the true PSF and the best constant K** (reference): a circular FFT filter
     with no border handling.
   - For comparison:
     - Wiener with the true PSF on the periodic part of the periodic-plus-smooth (P+S) decomposition;
     - my previous final method, K(u,v) + guard on P+S, with the Kalman estimate.
6. **Measures.**
   - PSNR and SSIM against the sharp frame.
   - PSNR of the sky region (the top 200 rows).
   - The flat-area RMS error (ripple).
   - An estimate counts as correct if |Δθ| ≤ 1° and |ΔL| ≤ 1 px.

No parameter was tuned on the video frames.

## Boundary-aware deconvolution with a sparse prior

The circular Wiener filter assumes that the frame wraps around at its edges. On a real frame the
opposite edges do not match. Together with the amplification near the zeros of H, this produces the
horizontal ripples seen even with the true PSF (Figure 6).

The new method avoids the wrap-around:
- **Model.** The unknown image x is larger than the frame by the kernel size minus 1 in each direction.
  The data term compares only the *valid* part of k ∗ x with the blurred frame g, so nothing is assumed
  outside the frame.
- **Prior.** I minimise ‖valid(k ∗ x) − g‖² + λ·Σ_d ‖W_d^½ D_d x‖², with forward differences D.
- **Solver.** I use conjugate gradients (CG) on the normal equations.
  - The FFT convolutions are the same as `fftconvolve(x, k, "valid")` and its adjoint
    `fftconvolve(r, k[::-1, ::-1], "full")`; the unit tests check this.
  - The start is the replicate-padded frame.
- **Sparse prior** (iteratively reweighted least squares).
  - The first solve uses W = 1.
  - It is followed by 4 outer iterations with W_d = (|D_d x| + ε)^(p−2), p = 0.8, ε = 0.01, each weight
    normalised by its median.
  - Each of the 5 solves runs 50 warm-started CG iterations, 250 in total.
  - On frame 0 this gives 34.57 dB, against 34.66 dB with 150 iterations per solve, at less than half the
    time.
- **Choice of λ** (`tune_lambda.py`, results in `tuning/`). I used only my six Kodak tuning images, never
  the video:
  - blurred with the same linear degradation, no noise, 8-bit;
  - L ∈ {10, 20, 30} px and θ ∈ {20, 70, 135}°, which gives 54 cases;
  - restored with the true PSF.

| Prior | λ searched | Chosen λ | Mean PSNR at chosen λ (blurred: 20.21 dB) |
|---|---|---|---|
| Sparse (used) | 3e-4, 1e-3, 3e-3, 1e-2, 3e-2 | **1e-3** | 30.90 dB (3e-3: 29.91 dB) |
| Quadratic, CG only | 1e-4, 3e-4, 1e-3, 3e-3, 1e-2 | 1e-4 (lower end of the range) | 28.80 dB |

The quadratic prior is not used in the video runs. Its optimum lies at the lower end of the searched
range, because with a fixed 150 CG iterations part of the regularisation comes from stopping early.

**Check against the frame-0 numbers I had measured before** (best case, true PSF; earlier measurement in
brackets). I reproduced them with the project's own PSF and blur code:

| Method | PSNR (dB) |
|---|---|
| Blurred | 23.75 (24.05) |
| Plain Wiener, K = 1e-3 | 17.51 (17.2) |
| Boundary-aware CG, λ = 1e-3 | 30.72 (31.1) |
| Boundary-aware CG + sparse, λ = 3e-3 | 34.66 (34.9) |

The differences of 0.2–0.4 dB come from the PSF discretisation, which here is a line sampled at 50
points per pixel with bilinear weights, and from the border handling of the blur (reflection by the PSF
size). With its best K, the plain Wiener filter reaches 22.88 dB on this frame. In the video runs I report
this best-K value, which favours the reference.

## Kalman filter: cause of the divergence and fix

The filter equations are correct: the angle wrap of the innovation and of the state, the gate and the
update are all checked by the unit tests. The divergence came from the **restart rule** of my earlier
pipeline. After 3 consecutive rejected measurements, it restarted the filter *at the current
measurement*. The trace of the best case shows what happened:
- **Frame 72.** After three rejected measurements of 93.5°, the filter restarted at 93.5°, 25 px.
- **Frames 99–100.** The correct measurements (70.0°, 20.1 px) were then rejected, because they were far
  from that wrong state.
- **Frame 110.** The filter restarted again, at 2.0° (the roof-line burst). Inside the burst it accepted
  similar wrong measurements and drifted to L = 8.2 px.

The fix uses the knowledge that the blur is constant over the sequence:
- **No restart.** A rejected measurement leaves the state unchanged, and the gate keeps rejecting a burst
  however long it lasts.
- **Robust start.** The initial state is the circular median of the first 9 measurements instead of the
  first measurement alone.

The earlier behaviour remains available (`restart=True`) for comparison.

`tests/test_temporal.py` checks a constant blur with:
- single outliers at 3° and at 2L;
- bursts of 18 frames at 94°/28 px and of 66 frames at 3°/18 px;
- a bad first frame;
- an angle near the 0°/180° wrap.

All of these must be rejected, and the smoothed estimate must stay within 1° and 1 px. One test also shows
that the earlier rule follows a short burst. The cost of the fix: a filter that cannot restart would not
follow a real change of the blur. A video with changing blur would need a restart rule that can tell a
real change from a long run of consistent outliers.

The running median removes only outliers shorter than half its window (4 frames). The failure bursts
last 10–66 frames, so it hardly helps.

## How to run

From the repository root, in the environment of `requirements.txt`:

```
python part_c_video/quick_check.py            (about 1 min: frame 0 recomputed and compared with results/)
python part_c_video/run_video_test.py         (full run, about 3.5 h; --jobs 1 for a single process)
python part_c_video/make_figures.py           (the Part C pictures of the presentation, about 1 min)
python -m pytest -q tests/test_temporal.py tests/test_deconv_boundary.py   (about 5 s)
```

`run_video_test.py` makes `tuning/lambda_selection.csv` with `tune_lambda.py` if it is missing (about 30
minutes), then reproduces every frame, video, CSV file and figure. It reads the Part A and Part B summaries
(`part_a_blur_estimation/results/`, `part_b_restoration/results/`) to select the best case.

## Best case (selected from the image results)

I chose the best case from my image results without noise: Part 2 on the six test images, plus
Part 1 for pairs it also covers.
- Eligible pairs: L between 10 and 30 px, θ ≠ 0° and 90°. At 0° and 90° a fallback of the method can give
  a falsely correct answer.
- Required: angle within 1° and length within 1 px on every image.
- Ranking: the mean PSNR gain of K(u,v) + guard over the blurred input.

The full ranking is in `results/best_case_candidates.csv`.

| Rank | L (px) | θ (°) | Part 2 correct | Part 1 correct | Blurred (dB) | K(u,v) + guard (dB) | Gain (dB) |
|---|---|---|---|---|---|---|---|
| 1 | **20** | **70** | 6 / 6 | 6 / 6 | 21.24 | 33.56 | **+12.32** |
| 2 | 30 | 20 | 6 / 6 | 6 / 6 | 19.24 | 31.06 | +11.82 |
| 3 | 30 | 70 | 6 / 6 | 6 / 6 | 19.78 | 31.54 | +11.76 |
| 4 | 20 | 20 | 6 / 6 | 6 / 6 | 20.64 | 32.15 | +11.50 |
| 5 | 30 | 33 | 6 / 6 | not tested | 19.27 | 29.98 | +10.71 |

## Results

560 frames per run, no noise.

**Blur estimation** (frames within tolerance; θ ≤ 1° / L ≤ 1 px):

| Run | Frame-wise (%) | Kalman, fixed (%) | Running median (%) | Kalman max \|Δθ\| / \|ΔL\| | Guard triggered |
|---|---|---|---|---|---|
| typical, L = 15, θ = 30° | 82.3 / 81.4 | **96.6 / 100.0** | 83.0 / 83.2 | 2.58° / 0.87 px | 7.5 % |
| best, L = 20, θ = 70° | 69.1 / 88.4 | **83.6 / 100.0** | 68.9 / 88.6 | 1.50° / 0.70 px | 2.7 % |

With the earlier restart rule the Kalman filter reached only 82.0 / 82.3 % (typical) and 69.3 / 88.9 %
(best).

**Restoration, mean PSNR in dB** (full frame; sky = top 200 rows in brackets):

| Run | Blurred | Plain Wiener, true PSF | Wiener true PSF, P+S | K(u,v) + guard, P+S | Boundary + sparse, no guard | **Boundary + sparse + guard** |
|---|---|---|---|---|---|---|
| typical | 31.31 (53.40) | 27.09 (26.31) | 36.06 (40.93) | 32.36 (35.35) | 36.21 (40.58) | **35.88 (41.77)** |
| best | 30.00 (51.28) | 24.63 (23.60) | 34.39 (38.15) | 30.55 (31.69) | 36.04 (38.39) | **35.81 (38.81)** |

The flat-area ripple (RMS error in grey levels over pixels whose sharp neighbourhood varies by less than 2
grey levels) is:

| Run | Blurred | Plain Wiener | New method (with guard) |
|---|---|---|---|
| typical | 0.40 | 10.30 | 2.39 |
| best | 0.57 | 13.88 | 3.14 |

The new method is never below the blurred input: 0 of 560 frames in either run.

**Seconds per 960×540 frame** (median of 10 frames per run, one process):

| Run | Estimation | Boundary + sparse | Plain Wiener (one K) |
|---|---|---|---|
| typical | 0.13 s | 20.3 s | 0.10 s |
| best | 0.22 s | 24.5 s | 0.11 s |

### Where the estimate still fails, and why

All failure ranges are listed in `results/failure_ranges.csv`.
- **Frame-wise.** The failure bursts are as before.
  - **Frames about 70–103: θ ≈ 94°.** The estimation window is on a building with near-vertical walls.
  - **Frames about 107–172: θ ≈ 2–4°.** The window is on long, almost horizontal roof lines.
  - In both bursts the straight lines of the scene outweigh the blur's line in the cepstrum.
- **Kalman.** The fixed filter rejects both bursts completely. Its remaining misses are small and lie just
  outside the tolerance:
  - **Best case, frames 55–417, θ ≈ 71.0–71.5°.** In these 92 frames the frame-wise estimate is
    systematically 71.5° instead of 70°: 1.5° too high, while L is correct. The bias lasts long enough for
    the filter to move towards it, but stays within 1.5°.
  - **Typical case, frames 352–373, θ down to 27.4°.** In these 19 frames a run of measurements at 28° pulls
    the state up to 2.6° away.

  In all of these frames L stays within 1 px. The restoration hardly suffers: in Figure 4b the Kalman
  estimate is 71.4° and the restored frame is at 34.98 dB.

### Ripple and border errors

- **Plain Wiener with the true PSF has the ripple.** The flat-area RMS is 10–14 grey levels, against
  0.4–0.6 for the blurred frame. PSNR is 4–5 dB below the blurred input.
- **The error spectrum shows where it comes from** (Figure 6). It concentrates on the zero lines of H and
  on the horizontal and vertical axes, which come from the wrap-around edges of the frame. The ripple is
  therefore caused by the circular boundary assumption together with the amplification near the zeros of
  H, not by the estimate.
- **The boundary-aware method removes the axis cross and most of the ripple** (RMS 2.4–3.1 grey levels).
  - It improves on the blurred input by **4.6 dB** (typical) and **5.8 dB** (best).
  - It reaches or exceeds the Wiener filter with the true PSF and the best constant K on P+S, even though
    it uses the estimated PSF and no knowledge of the sharp frame.
  - The ranking of the image experiments now also holds on video: the best case gains more than the
    typical case.
- **The guard costs 0.2–0.3 dB here.** It triggers on 7.5 % and 2.7 % of the frames, because of the
  frame's own low Radon confidence or peak margin, while the Kalman estimate on those frames is correct.
  Without the guard the mean is 36.21 and 36.04 dB.
- **Sky.** In the sky region, the blurred frame is closer to the truth (51–53 dB) than any restoration
  (at most 41.8 dB). The sky is almost flat, so the blur changes it very little, while every deconvolution
  adds a small residual texture there.

## Folder layout

```
run_video_test.py                one command that runs everything (frames, videos, CSV files, figures)
quick_check.py                   quick check on frame 0 of the best case
tune_lambda.py                   selection of lambda on the tuning images (data/tuning/)
make_figures.py                  the Part C pictures of the presentation (figures/s15_* ... s19_*)
results/per_frame_<run>.csv      per frame: true, frame-wise, Kalman and median estimates and errors, guard
                                 decisions, PSNR (full and sky), SSIM and ripple of every method, times
results/summary.csv, failure_ranges.csv, best_case_candidates.csv
tuning/                          lambda_tuning.csv (54 cases x 10 settings), lambda_selection.csv
figures/fig1 ... fig6            figures of the full run (estimates, PSNR per frame, sample frame, tables,
                                 spectral diagnosis); figures/s15_* ... s19_* are shown in the presentation
sample_frames/                   3 frames: sharp, blurred and restored frame 0 (best case), the only video
                                 frame shown in the presentation, the report and the README (within the
                                 first 4 s); used by quick_check.py and make_figures.py
videos/sharp_gray.mp4            the grayscale ground truth (960x540, 560 frames)
videos/blurred_<run>.mp4, restored_<run>.mp4   blurred and restored videos (new method)
videos/side_by_side_<run>.mp4    Sharp | Blurred | Plain Wiener (true PSF) | Boundary-aware + sparse (est. PSF),
                                 with the true, frame-wise and Kalman blur values on every frame
videos/blurred_vs_restored_L20_theta070.mp4   best case, blurred (left) and restored (right) side by side, labelled
```

The shared code is in `src/`: `deconv_boundary.py` (boundary-aware deconvolution), `temporal.py`
(Kalman filter and running median), `boundary.py` (periodic-plus-smooth decomposition), and the
estimator and the guard of Parts A and B.

Not kept in the repository (written by `run_video_test.py`): `frames/` (every 10th frame of both runs).
`<run>` is `typical_L15_theta030_noise-none` or `best_L20_theta070_noise-none`.

## Runtime

On a laptop with 12 logical cores, the full run took **3 h 26 min** (12,351 s):
- reading the video: 47 s;
- typical run: 2 h 25 min;
- best run: 49 min;
- single-process timing: 8.5 min;
- figures: 1.5 min.

The typical run took three times as long as the best run because, during most of it, other processes on
the laptop (file indexing and synchronisation of the new output files) used most of the CPU. The λ
selection ran separately beforehand and took 27 min.

Almost all of the time goes into the boundary-aware deconvolution, about 20–25 s per frame in one process.
