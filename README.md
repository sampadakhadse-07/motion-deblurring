# Blind Motion Deblurring with Modified-Cepstrum Radon Blur Estimation and Wiener Restoration

**Sampada Sandeep Khadse** · Roll No. 2026702014 · CS7.404 Digital Image Processing · IIIT Hyderabad

## Summary

In this project I estimate uniform linear motion blur, its angle θ and its length L, from a single blurred
image without any knowledge of the blur, and I use the estimate to restore the image. I first recreate the
blur-estimation experiment of the reference method (Shah & Dalal), which uses the modified cepstrum and the
Radon transform. I then build the point spread function (PSF) from the estimate and compare the inverse
filter, the Wiener filter and two restoration methods of my own at four noise levels on six test images.
Finally, I extend the method to a real video with a known synthetic blur, with temporal tracking of the
estimate and a boundary-aware restoration, and I package the method into a small web application.

## Results at a glance

All figures and numbers below are saved results of this repository (no figure is drawn specially for the README).

### Part A: paper recreation (blur estimation)

The modified cepstrum turns the blur into a bright dotted line; the Radon transform gives its angle and the
column-averaged cepstrum gives its length (here Lena, L = 20 px, θ = 30°: estimate 30.0°, 20.08 px).

![Estimation pipeline on Lena: blurred image, log spectrum, modified cepstrum, thresholded cepstrum, Radon curve and column-averaged curve](part_a_blur_estimation/results/report1_figures/pipeline_lena_L20_a30_easy.png)

Angle and length errors over the paper's whole sweep (Lena, L = 10–80 px, θ = 10°–170°, no noise): only two
length errors, both at L = 10 px.

![Heat maps of the angle and length error over the 255 Lena cases](part_a_blur_estimation/results/figure_pages/fig001_part1_summary.png)

| Lena, 255 cases | Shah & Dalal (reported) | This project |
|---|---|---|
| max \|angle error\| | 1.00° | 1.00° |
| max \|length error\| | 1.00 px | 10.20 px (2 cases at L = 10 px) |
| angle within 1° / exact match | – | 100.0 % / 96.9 % |
| length within 1 px / exact match | – | 99.2 % / 97.6 % |

Source: [`part_a_blur_estimation/results/TABLES.md`](part_a_blur_estimation/results/TABLES.md) §1.

### Part B: restoration and comparison

Mean PSNR of every method against the noise level, over 6 images × 40 blurs (the band is the range over the
images). The inverse filter collapses as soon as there is noise; K(u,v) + guard stays on top of the blind methods.

![Mean PSNR versus noise level for every restoration method, six images](part_b_restoration/results/figure_pages/fig129_all_images_psnr_vs_noise.png)

Best case, Boat with L = 20 px, θ = 70°, no noise: blurred input (left, 20.61 dB, SSIM 0.480) and K(u,v) + guard
with the estimated PSF (right, 31.87 dB, SSIM 0.909).

<p>
  <img src="part_b_restoration/figures/s14_boat_best_blurred.png" width="45%" alt="Blurred Boat image, L = 20 px, theta = 70 degrees">
  <img src="part_b_restoration/figures/s14_boat_best_kuv_guard.png" width="45%" alt="Boat image restored by K(u,v) + guard">
</p>

| Mean PSNR (dB), 240 cases per level | σ = 0 | σ = 1 | σ = 5 | σ = 15 |
|---|---|---|---|---|
| Blurred input | 22.64 | 22.62 | 22.27 | 20.28 |
| Inverse filter (true PSF) | 247.29 | 6.25 | 5.52 | 5.40 |
| Wiener, true PSF, grid-best K (reference) | 49.11 | 27.77 | 23.81 | 20.74 |
| Wiener, estimated PSF + automatic K | 29.89 | 22.39 | 20.74 | 19.29 |
| **K(u,v) + guard** (estimated PSF) | **30.64** | **27.26** | **24.57** | **22.49** |

Noise σ in grey levels. Source: [`part_b_restoration/results/TABLES.md`](part_b_restoration/results/TABLES.md) §1; harm rates, SSIM and the
automatic-vs-hand-tuned K comparison are in the same file.

### Part C: extension to video

Frame 280 of the best case (L = 20 px, θ = 70°): sharp frame, blurred frame and every restoration, with an
enlarged detail and a sky detail. The plain Wiener filter rings even with the true PSF; the boundary-aware
deconvolution with the estimated PSF does not.

![Frame 280: sharp, blurred and five restorations, with a texture detail and a sky detail](part_c_video/figures/fig4b_sample_frame_best.png)

Per-frame estimates over all 560 frames: the Kalman filter rejects the two long bursts of wrong measurements
(dark red) and keeps θ and L close to the truth.

![Frame-wise and Kalman-filtered estimates of theta and L over 560 frames](part_c_video/figures/s16_video_kalman.png)

| 560 frames per run | Typical (L = 15 px, θ = 30°) | Best (L = 20 px, θ = 70°) |
|---|---|---|
| Estimate within 1° and 1 px: frame-wise → Kalman | 80.0 % → 96.6 % | 68.9 % → 83.6 % |
| Mean PSNR, blurred | 31.31 dB | 30.00 dB |
| Mean PSNR, plain Wiener (true PSF, best K) | 27.09 dB | 24.63 dB |
| **Mean PSNR, boundary-aware + sparse + guard** (estimated PSF) | **35.88 dB** | **35.81 dB** |
| Frames made worse than the blurred input | 0 | 0 |

Source: [`part_c_video/results/summary.csv`](part_c_video/results/summary.csv); details in [`part_c_video/README.md`](part_c_video/README.md).

### Web application

Cameraman demo (L = 10 px, θ = 110°, σ = 5 grey levels): estimated θ = 112.5°, L = 10.0 px, and the four results
side by side with PSNR, SSIM and processing time.

![Web application: blur estimate and the four results for the Cameraman demo](web_application/figures/s20_webapp_results_crop.png)

| Method | PSNR (dB) | SSIM | Time |
|---|---|---|---|
| Blurred input | 22.33 | 0.586 | – |
| Wiener (estimated PSF + automatic K) | 21.51 | 0.360 | 54 ms |
| **K(u,v) + guard** | **24.66** | **0.621** | 90 ms |
| DeblurGAN-v2 (pretrained deep-learning model, external comparison) | 23.35 | 0.551 | 481 ms |

Source: [`web_application/figures/s20_webapp.json`](web_application/figures/s20_webapp.json) (values shown by the application).

## How to run

### Installation

Python 3.12 on Windows, Linux or macOS. From the repository root:

```
python -m venv .venv
.venv\Scripts\activate            (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

`requirements.txt` pins exact versions and installs the CPU-only build of PyTorch.

### Commands

All commands are run from the repository root. Runtimes are for a laptop with 12 logical cores.

| Part | Command | What it does | Time |
|---|---|---|---|
| Tests | `python -m pytest -q tests web_application/tests` | method, reference cases, video operators, Kalman filter, web app | ≈ 1 min |
| A | `python part_a_blur_estimation/run_part_a.py` | all 1,530 estimation cases (6 images), `results/summary_<image>.csv` | ≈ 6 min |
| A | `python part_a_blur_estimation/run_part_a.py --quick` | quick mode: recomputes 3 Lena cases and compares them with the stored CSV | ≈ 10 s |
| A | `python part_a_blur_estimation/make_figures.py` | the Part A pictures of the presentation | seconds |
| A | `python part_a_blur_estimation/make_tables.py` | `results/TABLES.md` from the stored CSV files | seconds |
| B | `python part_b_restoration/run_part_b.py` | all 960 restoration cases, `results/summary_<image>.csv` | ≈ 15 min |
| B | `python part_b_restoration/run_part_b.py --quick` | quick mode: recomputes 3 Boat cases and compares them with the stored CSV | ≈ 10 s |
| B | `python part_b_restoration/make_figures.py` | the Part B pictures of the presentation | seconds |
| B | `python part_b_restoration/make_tables.py` | `results/TABLES.md` from the stored CSV files | seconds |
| C | `python part_c_video/run_video_test.py` | the full video test (560 frames, two blurs): CSVs, figures, videos | ≈ 3.5 h |
| C | `python part_c_video/quick_check.py` | quick mode: frame 0 recomputed and compared with the stored results | ≈ 25 s |
| C | `python part_c_video/tune_lambda.py` | selection of λ on the Kodak tuning images | ≈ 30 min |
| C | `python part_c_video/make_figures.py` | the Part C pictures of the presentation | ≈ 1 min |
| Web | `cd web_application` then `streamlit run app.py` | the web application at http://localhost:8501 | starts in seconds |

`run_part_a.py` and `run_part_b.py` write every per-case folder (intermediate images, curves, restored
images, `metrics.json`) to `cases/<image>/<case>/`. All 2,490 saved case folders are included. The order Part A → Part B → Part C matters only for
`run_video_test.py`, which selects its best case from the Part A and Part B summaries.

## Proposal deliverables

Status of every deliverable of section 7 and every item of Table 1 of my project proposal. Table 2 (test
settings) is covered by the first three rows of the second table.

**Section 7 (deliverables)**

| Deliverable | Status | Files |
|---|---|---|
| 1a. Code: blur and noise generation | Done | [`src/blur.py`](src/blur.py) |
| 1b. Code: modified-cepstrum and Radon estimation | Done | [`src/estimation.py`](src/estimation.py) |
| 1c. Code: plain-spectrum Radon baseline | Not done in this repository | The baseline was implemented and run in Report 1 and its results are saved (row 3d below), but that implementation is not part of this repository and was not re-implemented here. |
| 1d. Code: naive inverse filter and Wiener filter | Done | [`src/restoration.py`](src/restoration.py) |
| 2. Scripts that regenerate the tables and figures, with a README | Done | [`part_a_blur_estimation/run_part_a.py`](part_a_blur_estimation/run_part_a.py), [`part_b_restoration/run_part_b.py`](part_b_restoration/run_part_b.py), [`part_a_blur_estimation/make_tables.py`](part_a_blur_estimation/make_tables.py), [`part_b_restoration/make_tables.py`](part_b_restoration/make_tables.py), `make_figures.py` of each part, this README. The figure pages in `results/figure_pages/` were saved by my earlier page-layout script, which is not included; the images and curves they show are written to every case folder by `run_part_a.py` / `run_part_b.py`. |
| 3a. Table: recreation next to the paper's numbers | Done | [`part_a_blur_estimation/results/TABLES.md`](part_a_blur_estimation/results/TABLES.md) §1–2 |
| 3b. Tables: angle and length errors vs length, angle, noise and image | Done | [`part_a_blur_estimation/results/TABLES.md`](part_a_blur_estimation/results/TABLES.md) §3–4, `summary_<image>.csv` of both parts |
| 3c. Tables: PSNR and SSIM of blurred, true-PSF and estimated-PSF results | Done | [`part_b_restoration/results/TABLES.md`](part_b_restoration/results/TABLES.md) §1–4 |
| 3d. Table: modified cepstrum vs plain log-spectrum baseline | Done (Report 1 results) | [`part_a_blur_estimation/results/TABLES.md`](part_a_blur_estimation/results/TABLES.md) §5, [`part_a_blur_estimation/results/report1_tables/`](part_a_blur_estimation/results/report1_tables/) |
| 4a. Figures: blurred image, log spectrum, modified cepstrum, Radon curve, column-averaged curve with peaks | Done | every folder of [`part_a_blur_estimation/cases/`](part_a_blur_estimation/cases/) and [`part_b_restoration/cases/`](part_b_restoration/cases/); [`part_a_blur_estimation/results/figure_pages/`](part_a_blur_estimation/results/figure_pages/); [`part_a_blur_estimation/results/report1_figures/`](part_a_blur_estimation/results/report1_figures/) |
| 4b. Figures: pairs of blurred and restored images | Done | [`part_b_restoration/cases/`](part_b_restoration/cases/), [`part_b_restoration/results/figure_pages/`](part_b_restoration/results/figure_pages/), [`part_b_restoration/results/report1_figures/`](part_b_restoration/results/report1_figures/), [`part_b_restoration/figures/`](part_b_restoration/figures/) |
| 5. Failure-case analysis | Done | [`part_a_blur_estimation/results/failure_cases.md`](part_a_blur_estimation/results/failure_cases.md), slide 8 and slides 12–13 of the presentation |
| 6a. Presentation | Done | [`presentation/`](presentation/) |
| 6b. Final report | Not done | The final written report is not part of this version of the repository. |

**Table 1 (checklist) and Table 2 (test settings)**

| Item | Status | Files |
|---|---|---|
| Paper recreation: Lena, L = 10–80 step 5, θ = 10°–170° step 10°, no noise (Table 2) | Done | [`part_a_blur_estimation/cases/lena/`](part_a_blur_estimation/cases/lena/), `summary_lena.csv`, TABLES §1–2 |
| Wider test: 6 images, L ∈ {5, 10, 15, 20, 30}, θ ∈ {0, 20, 33, 45, 57, 70, 90, 135}°, 4 noise levels (Table 2) | Done | [`part_b_restoration/cases/`](part_b_restoration/cases/) (960 cases), Part A TABLES §4 |
| Restoration of the wider-test cases with the three options of Part 3 (Table 2) | Done (all 960 cases, not only a selection) | [`part_b_restoration/cases/`](part_b_restoration/cases/), Part B TABLES §1–5 |
| Blur angle from the modified cepstrum and the Radon transform | Done | [`src/estimation.py`](src/estimation.py), Part A TABLES §1 |
| Blur length from the column-averaged curve | Done | [`src/estimation.py`](src/estimation.py), Part A TABLES §2 |
| Tested on noisy images | Done | Part A TABLES §4.1 |
| Tested on more than one image in each experiment | Done (6 images) | Part A TABLES §3 and §4.4 |
| Tested on angles that are not multiples of 10° | Done (33°, 57°, 135°) | Part A TABLES §4.3 |
| Tested on blur lengths below 10 pixels | Done (L = 5 px) | Part A TABLES §4.2 |
| Compared with the Radon transform on the plain log-spectrum | Done (Report 1 results) | Part A TABLES §5; code not in this repository (row 1c) |
| Image restored after estimation | Done | [`src/restoration.py`](src/restoration.py), [`part_b_restoration/cases/`](part_b_restoration/cases/) |
| Restoration quality measured with PSNR and SSIM | Done | `metrics.json` of every case, Part B TABLES §1–3 |
| Comparison with the Hough transform | Not done | Excluded in the proposal itself (cross in Table 1). |
| Optional Part 4: automatic Wiener K vs hand-tuned K | Done | Part B TABLES §6 (Report 1 comparison with the same PSF; K values of this project) |
| Optional: a few real blurred photographs as visual examples | Not done | Optional item; no real-photograph examples are saved in this repository. |

**Work beyond the proposal**

- K(u,v) + guard: a frequency-dependent Wiener regularisation with a confidence guard (Part B).
- Boundary-aware restoration with a sparse gradient prior, for non-periodic frames (Part C).
- The extension to video: per-frame estimation, Kalman tracking and restoration of 560 frames (Part C).
- The web application, which uses a pretrained deep-learning model (DeblurGAN-v2) only as an external
  comparison.

## Main results: old (Report 1) vs new

Old = my Report 1 implementation (`baseline_report1/`); new = this repository. Estimation success means
|θ̂ − θ| ≤ 1° and |L̂ − L| ≤ 1 px. Restoration values are mean PSNR in dB.

| Quantity | Old (Report 1) | New | Source |
|---|---|---|---|
| Part A, Lena, angle within 1° (255 cases) | 100.0 % | 100.0 % | `baseline_report1/tables/paper_vs_reported.csv`, `part_a_blur_estimation/results/summary_lena.csv` |
| Part A, Lena, length within 1 px | 99.2 % | 99.2 % | same |
| Estimation with noise, angle / length within tolerance (960 cases) | 71.9 % / 62.3 % | 71.9 % / 63.6 % | `baseline_report1/wider_test.csv`, `part_b_restoration/results/summary_*.csv` |
| Restoration, σ = 0: Wiener est. PSF + auto K (old) vs K(u,v) + guard (new) | 29.89 | 30.64 | `part_b_restoration/results/summary_*.csv` |
| Restoration, σ = 1 | 22.39 | 27.26 | same |
| Restoration, σ = 5 | 20.74 | 24.57 | same |
| Restoration, σ = 15 | 19.29 | 22.49 | same |
| Cases made worse than the blurred input (harm rate) | 37.1 % | 9.2 % | same |
| Video, best case (L = 20 px, θ = 70°): plain Wiener with the true PSF (old) vs boundary-aware + sparse (new) | 24.63 | 35.81 | `part_c_video/results/summary.csv` |
| Video, typical case (L = 15 px, θ = 30°) | 27.09 | 35.88 | same |
| Video, flat-area ripple, best case (RMS, grey levels) | 13.88 | 3.14 | same |

The blurred inputs average 22.64, 22.62, 22.27 and 20.28 dB at σ = 0, 1, 5 and 15 grey levels (images) and
30.00 / 31.31 dB (video). The estimator itself changed little between the two versions; the gain comes
from the restoration (K(u,v), the guard, the boundary-aware deconvolution) and from the temporal tracking.

## Folder map

```
README.md, requirements.txt, .gitignore
src/                     shared method code
  blur.py                  motion PSF, OTF and the degradation g = h * f + n
  estimation.py            modified cepstrum, Radon angle, cepstral length, confidence values
  restoration.py           inverse filter, Wiener filter, automatic K, K(u,v), guard, wavelet fallback
  metrics.py               PSNR, SSIM, error measures
  experiments.py           one Part A case and one Part B case (files and summary row)
  runner.py                parallel driver and quick check of Parts A and B
  plotting.py              images and curves of the case folders
  boundary.py              periodic-plus-smooth decomposition (Moisan)
  deconv_boundary.py       boundary-aware deconvolution, quadratic and sparse gradient prior
  temporal.py              Kalman filter and running median of the frame-wise estimates
  presentation_figures.py  the pictures shown in the presentation
  result_tables.py         the Markdown tables of Parts A and B (reads the stored CSV files)
tests/                   tests of the method, the reference cases, the video operators and the Kalman filter
part_a_blur_estimation/  run_part_a.py, make_figures.py, make_tables.py, figures/ (slides),
                         cases/ (1,530 case folders), results/ (summaries, TABLES.md, figure_pages/,
                         report1_tables/, report1_figures/, failure_cases.md)
part_b_restoration/      run_part_b.py, make_figures.py, make_tables.py, figures/ (slides),
                         cases/ (960 case folders), results/ (summaries, TABLES.md, figure_pages/,
                         report1_tables/, report1_figures/)
part_c_video/            run_video_test.py, quick_check.py, tune_lambda.py, make_figures.py, README.md,
                         results/, tuning/, figures/, sample_frames/ (5 frames), videos/ (all 7 videos of both runs)
web_application/         app.py, pipeline.py, models/deblurgan_v2/ (code, LICENSE, weights), samples/,
                         scripts/, tests/, figures/, README.md
baseline_report1/        Report 1 results used for the old-vs-new comparison
data/                    images/ (6 test images), tuning/ (6 Kodak images), video/ (source video), README.md
presentation/            DIP_Final_Presentation.pptx and .pdf
```

## Not included, and how to obtain it

- **`results.pdf`** of my earlier version: a single PDF of the 129 figure pages, which are included as
  separate PNG files in `results/figure_pages/` of Parts A and B.
- **Per-frame PNG folders of the video test** (every 10th frame of both runs): regenerate with
  `run_video_test.py` (writes `part_c_video/frames/`); 5 sample frames are in `part_c_video/sample_frames/`.
- **RealBlur dataset** (Rim et al., ECCV 2020; ≈ 13 GB): not used for any presented result. It can be
  downloaded from the authors' project page, http://cg.postech.ac.kr/research/realblur/.
- **Written report**: not part of this version of the repository.

## References and credits

1. M. Shah and U. Dalal, “Comparative analysis of PSF estimation based on Hough transform and Radon
   transform,” in Proc. ICFITT 2017, LNICST, Springer, 2018 (reference method of Part A).
2. A. M. Deshpande and S. Patnaik, “A novel modified cepstral based technique for blind estimation of motion
   blur,” Optik, vol. 125, no. 2, 2014.
3. L. Moisan, “Periodic plus smooth image decomposition,” J. Math. Imaging Vis., vol. 39, no. 2,
   pp. 161–179, 2011.
4. D. Krishnan and R. Fergus, “Fast image deconvolution using hyper-Laplacian priors,” in NeurIPS, 2009.
5. J. Immerkær, “Fast noise variance estimation,” Comput. Vis. Image Underst., vol. 64, no. 2, pp. 300–302, 1996.
6. S. G. Chang, B. Yu and M. Vetterli, “Adaptive wavelet thresholding for image denoising and compression,”
   IEEE Trans. Image Process., vol. 9, no. 9, pp. 1532–1546, 2000.
7. R. E. Kalman, “A new approach to linear filtering and prediction problems,” J. Basic Eng., vol. 82, no. 1,
   pp. 35–45, 1960.
8. O. Kupyn, T. Martyniuk, J. Wu and Z. Wang, “DeblurGAN-v2: Deblurring (orders-of-magnitude) faster and
   better,” in ICCV, 2019. Code and pretrained weights (BSD licence, `web_application/models/deblurgan_v2/LICENSE`)
   from https://github.com/VITA-Group/DeblurGANv2; used only as a comparison in the web application.
9. J. Rim, H. Lee, J. Won and S. Cho, “Real-world blur dataset for learning and benchmarking deblurring
   algorithms,” in ECCV, 2020.
10. R. C. Gonzalez and R. E. Woods, Digital Image Processing, 4th ed., Pearson, 2018.

Image and video sources are listed in `data/README.md`.
