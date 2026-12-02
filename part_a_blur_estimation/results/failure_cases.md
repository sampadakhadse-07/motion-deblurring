# Failure cases — where and why the method breaks down

All numbers come from `results/RESULTS.md`, using the modified-cepstrum method.
"Correct" means |angle error| ≤ 1° or |length error| ≤ 1 px.

## Summary

| Situation | Angle correct | Length correct | Verdict |
|---|---|---|---|
| L ≥ 15, no or low noise (all 6 images) | 96.5 % | 100 % | works well |
| Paper grid (Lena, L = 10–80, no noise) | 100 % | 99.2 % | matches the paper (2 misses at L = 10) |
| L = 10, no noise | 95.8 % | 89.6 % | mostly works |
| L = 5, no noise | 64.6 % | 20.8 % | **fails** |
| Medium noise (σ = 5/255), all lengths | 66.7 % | 60.8 % | unreliable |
| High noise (σ = 15/255), all lengths | 48.3 % | 24.2 % | **fails** |

## 1. Very short blur (L = 5, and sometimes L = 10)

**What happens.** At L = 5 the length estimate is almost always wrong (median estimate 11.6 px for a true 5 px).
The angle is right in only about two cases out of three, even without noise. In the paper grid, the only
two length failures are at L = 10 (60° and 110°). There, the method returned about 20 px, which is *twice*
the true length.

**Why.** In the modified cepstrum, the blur creates peaks at distance L, 2L, 3L, … from the centre.
The centre itself has a big, wide bright blob caused by the image content.
- For L = 5 the first peak sits *inside* that central blob, so it cannot be seen. The method then picks some later
  peak or an image-content peak instead.
- For L = 10 the first peak is just outside the blob, but it is weakened by it. The peak at 2L can then look
  "larger", so the "first larger side peak" rule picks 2L.
- For the angle, a short blur makes a short line in the cepstrum. After thresholding at 0.6, only a few pixels of
  the line are left next to the central blob, so the Radon peak is weak and easily pulled off.

This agrees with the paper's own remark that its angle errors occur at L ≤ 10.

**Tried.** A rule that moves to a weak peak at half the chosen distance fixed both L = 10 paper cases, but only
at one exact parameter value, and it broke other cases. It was judged to be over-fitted and **not** used
(see `implementation_choices.md`).

## 2. Noise (medium and high)

**What happens.** Accuracy drops steadily with noise. Angles within 1°: 91 → 82 → 67 → 48 % for
none / low / medium / high. Lengths within 1 px: 82 → 82 → 61 → 24 %. With high noise, two out of three
length errors are **over-estimates**.

**Why.** White noise has a flat spectrum. It "fills in" the dark zeros of the blurred spectrum, which are exactly
the pattern the cepstrum relies on. The periodic ripple in log|G| becomes weaker, so the cepstral peaks at
L, 2L, … become smaller than random noise peaks. The threshold at 0.6 then keeps fewer line pixels and more random
pixels. Longer blurs suffer less in angle (L = 30, high noise: 54 % correct vs 19 % for L = 5). But at high noise
even L = 30 gets only 33 % of lengths right, because the length step needs the individual peaks, not just the
overall line direction.

## 3. Fallback to 0° or 90° (image-content edges)

**What happens.** 59 of the 270 wrong angles in the wider test are exactly 0° or 90°.
For example, Peppers with L = 5 at 20°, 45°, 57° and 70° all give 90°. The House image (many straight
vertical and horizontal edges) has the lowest angle success rate (58 %).

**Why.** The images are not periodic. Their left/right and top/bottom borders do not match, which puts a
bright horizontal and vertical "cross" through the centre of the spectrum. Strong straight edges in the scene
(house walls, window frames) do the same. When the blur line is weak (short blur, noise), this cross wins in the
thresholded cepstrum and the Radon peak lands on 0° or 90°. A side effect is that blurs that really *are* at 0°
or 90° look easier than other angles (91 % and 97 % correct vs about 62 % for the other angles), because
the "fallback" answer happens to be right for them.

## 4. Restoration with a wrong estimate

**What happens.** Even a small estimation error is costly for restoration.
- Easy case: House, L = 20, θ = 45°, estimated θ = 47°. Wiener with the true PSF gives 50.0 dB, but with the
  estimated PSF only 29.5 dB.
- When the estimate fails badly (short blur, e.g. Peppers L = 5, estimated L ≈ 99), the "restored" image is
  **worse than the blurred input**: mean 19.0 dB vs 26.8 dB for the blurred image in the "short" group, and
  SSIM drops from 0.85 to 0.45.

**Why.** Deconvolution with the wrong PSF puts sharp ringing where the wrong PSF's spectrum is small. So it adds
artefacts instead of removing blur. A 2° error in a 20 px blur already moves each end of the PSF sideways by about 0.35 px, which is enough to misplace the spectral zeros at high frequencies.

## 5. Naive inverse filter

**What happens.** Without noise, the inverse filter with the true PSF is *perfect*: the PSNR is above 250 dB, which just
means "identical up to computer rounding". The tables show this as "exact (≈∞)". With any noise it is useless:
5.4–7.9 dB and SSIM ≤ 0.04 (table 4.3 in `results/RESULTS.md`, and `figures/restoration_noisy_*.png`).

**Why.** With circular blur and no noise, dividing by H undoes the blur exactly (H never becomes exactly zero
for these PSFs). With noise, the noise is also divided by H. Where |H| is tiny, the noise is multiplied by a huge
number and swamps the image. The Wiener filter avoids this by adding K to the denominator. Its gain over the
blurred image is large without noise (easy group: 20.8 → 45.5 dB) but small with noise
(noisy group: 21.9 → 23.7 dB at medium noise, 20.2 → 20.9 dB at high noise).

## 6. Automatic Wiener K (optional Part 4)

The automatic K (Immerkær noise estimate) is always worse than the best K from the grid, for example
31.8 dB vs 45.5 dB in the easy group. Without noise, the measured "noise" is really fine image texture,
so K is set far too high and the image stays partly blurred. With medium or high noise the automatic K comes
within about 1 dB of the best K (22.8 vs 23.7 dB and 20.3 vs 20.9 dB), which is where it is actually needed.

## 7. Plain log-spectrum baselines

- **Same steps with threshold 0.6 (`spectrum`):** fails almost always (12 % of angles correct). The log-spectrum
  has a huge peak at the centre, so after min–max normalisation only a tiny dot is above 0.6. There is no line
  left for the Radon transform to find. This shows that the threshold 0.6 only makes sense for the
  cepstrum.
- **Without threshold (`spectrum_nothr`, extra variant):** much better (50 % angles, 51 % lengths) but still
  below the modified cepstrum (72 % / 62 %) overall. The exception is lengths at high noise, where it is
  slightly better (29 % vs 24 %). The spectral zeros used for its length estimate are far apart for short blurs,
  but L = 256/d makes short-blur lengths very sensitive to small errors in d.

## Limits of these tests

All blur here is synthetic, uniform, straight-line and circular, on 256×256 grayscale images. Real photographs have
border effects, non-uniform motion, saturation and compression, so these results are likely optimistic for real
use. The length-step parameters were tuned on the Lena paper grid (see `implementation_choices.md`).

## v2 — Step 2 review: peppers keeps a 0°/90° spectral cross after P+S

`images/peppers.png` has a black first row and a black first column (row 0 and column 0 are exactly 0; the next
row/column are about 0.5–0.6). This is in the dataset image itself, not produced by the pipeline. Periodic-plus-
smooth (P+S) removes the wrap-around jump (mean border jump 0.60 → 0.013), but the 1-px black line is *inside* the
image, so it stays in the periodic component p as a line impulse. A line impulse has a flat spectrum along the
frequency axes, so the 0°/90° cross remains:

| image | median per-bin axis ratio u → p | summed axis/neighbour ratio u → p |
|---|---|---|
| ramp (synthetic) | 1595.5 → 0.78 | 45679 → 1.22 |
| lena | 1.19 → 1.02 | 1.52 → 1.25 |
| cameraman | 1.77 → 1.36 | 2.46 → 2.00 |
| house | 3.70 → 0.93 | 4.42 → 1.63 |
| boat | 1.05 → 0.93 | 5.04 → 5.21 |
| peppers | **23.01 → 22.40** | 0.85 → **7.87** |
| barbara | 2.98 → 1.20 | 1.51 → 1.32 |

(Unblurred images; `tests/test_ps.py::test_median_axis_ratio_images`, run with `-s`. The per-bin median is the
median over k of P[0,k] / mean(P[±1,k]), same for columns, DC excluded. The summed ratio is dominated by
low-frequency anisotropic content, so it can rise — boat, peppers — even when the per-bin median falls.)

Consequence for E1 (0°/90° counts): peppers 0°/90° fallbacks with `boundary="ps"` are caused by this black border
line, not by a failure of P+S. The image was not cropped, so the dataset is unchanged (cropping would need a
decision entry).

### v2 Step 3 — noise-floor correction on the tuning set (images_tune, not test data)
- The best (alpha, floor) = (0.75, 0.1) raises the medium/high-noise score only from 0.532 (no correction) to 0.568; the top-10 grid points are within 0.013 of each other, so the tuned values are weakly determined.
- At L = 5 the correction lowers angle success (24.0% -> 14.6%) while it helps L >= 15 (L = 30: 72.9% -> 84.4%). Source: results/tuning/noisecorr_summary.csv / noisecorr.csv. E1 checks whether this holds on the test images.

### v2 Step 7 — temporal filter on jump sequences (tuning set, images_tune)
- With EMA + Kalman ("both"), jump sequences get WORSE: θ RMSE 15.4° vs 8.9° frame-wise. The EMA keeps the old blur dominant in the averaged spectrum for several frames and the Kalman holds the old state through 3 gate rejections before resetting (reset observed ≈ 12 frames after the jump). A per-frame change detector would help but is not in the SPEC; not added. E3 reports jump sequences separately.
- On static/drift sequences the filter helps (static L jitter 0.37 vs 3.63 px; L RMSE 3.5 vs 5.7 px). Source: results/tuning/video_summary.csv.
- Whittle refinement per frame improved the tuning score by only ~1.6% at ~20× cost, so refine is off in the video pipeline (D-023).

### v2 Step 9 / E5 — real data
- RealBlur-J (50-pair seeded subset, D-011): the blind linear pipeline (V4 estimate on a downscaled crop → robust Wiener, auto K, P+S restore) gives mean 14.37 dB / SSIM 0.240 vs 27.26 dB / 0.828 for the blurred input — worse on 50/50 pairs. Estimated lengths are mostly 15–100 px and 16/50 angles lie within 2° of 0°/90°; auto K (2.4e-5–1.0e-3 in results/e5_realblur.csv) barely regularises, so wrong PSFs ring strongly. RealBlur blur is not uniform linear motion, so the model does not hold. Nothing was tuned on RealBlur. DeblurGAN-v2 MobileNet: 27.32 dB / 0.841 (+0.05 dB over blurred). Source: results/e5_realblur.csv, results/deblurgan_realblur.csv.
- Phone videos: the "horizontal" clip is mostly defocus with little texture (θ jumps 0/90/175°, L 30–370 px) and the "diagonal" clip is forward motion (radial blur). Neither fits the linear-pan model; restorations ring. Qualitative only (figures_v2/phone_panels.png).
- E5 diagnosis (review of Step 9): the 14.4 dB RealBlur mean is dominated by the automatic K (2.4e-5–1e-3, restored pixels reach ±6); with the same wrong PSFs an oracle K gives 24–33 dB (probe of 3 pairs only; 2 of 3 still below the blurred input). On the sharp GT images the estimator returns 27–78 px axis-aligned "blur": it has no test for the presence of blur. On RealBlur GT images re-blurred with a known 20 px linear PSF the full chain recovers θ within 0.1° and L within 0.2 px, so the failure is model mismatch, not a pipeline bug (D-030).

## v2 experiments — negative and mixed results (Step 10; numbers from results/tables_v2/, RESULTS_v2.md)
- E1 circular: P+S (V2) and noise correction (V3) LOWER angle success vs v1 (71.9% → 65.5% / 65.8% within 1°) and raise exact 0°/90° wrong angles (59 → 123 / 154). Whittle (V4) removes exact 0/90 hits (3) but 98 wrong angles stay within 0.5° of an axis; V4 angle success is 61.6% (−10.3 points vs v1) while length success rises to 76.7% (+14.4). Noise-free "both" success falls 11.7 points.
- E1 linear (realistic): v1 collapses (14.9% angles, 727 exact 0/90 hits); V2–V4 recover to ~62–66% angles — P+S is essential on non-circular data.
- H3: Whittle fixes most 2L errors but L = 5 length success reaches only 29% (circular) / 39% (linear).
- H4 not supported: V4 median efficiency η = CRLB/MSE ≤ 0.03 (far from the bound) in E2.
- H5: temporal filtering hurts jump sequences (θ RMSE 6.7° → 13.7°) — see Step 7 note above.
- H6 mixed: on Report 1's 36 cases (E4a) robust Wiener does not lower the harm rate with oracle K and costs 1.6 dB on correct estimates; on E3 video frames (E4b) it lowers harm without losing PSNR on correct estimates. Plain Wiener with V4 estimates lowers the E4a harm rate 61% → 44% but loses 3.2 dB on the easy cases.
- H5 verdict changed from "supported" to **mixed** (review step-10 r1, D-033). Rule now: both/window vs framewise/window (only the filter differs), RMSE θ and L per profile, jitter on static only, idle fps ≥ 10. Static and drift pass (static RMSE θ 4.90 → 1.36°, jitter θ 3.15 → 0.29°; drift RMSE θ 6.93 → 4.03°); jump RMSE θ fails (5.08 → 13.69°; RMSE L 5.94 → 4.83 px passes). Pooled over all 72 sequences RMSE θ is 5.63° (framewise/window) vs 6.36° (both/window), i.e. the filter is worse on angle overall; idle fps 48.96. Source: results/tables_v2/hypotheses.csv.

### K rules + guard on realistic blur (D-039)
- Spectrum K(f) under-regularises at no/low noise on realistic (linear + 8-bit) blur: with the TRUE PSF it gives 22.90 dB (noise none) vs 28.44 dB for the oracle scalar K and 23.04 dB for the blurred input; it wins only at medium/high noise. Likely cause: the Whittle σ̂ sees only quantisation noise, while border residue after P+S and quantisation are not white. A noise floor σ_min ≥ quantisation std (≈0.29 grey) would be the first fix to try (not tested).
- Even with the guard, the best blind pipeline gains only +1.7 dB over the blurred input on realistic blur (24.05 vs 22.30 dB), versus +5.4 dB on circular blur.
