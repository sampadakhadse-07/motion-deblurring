# Notes for me (delete before pushing)

## Output

- `main.tex`, `refs.bib`, `figures/` (46 files), `main.pdf` (19 pages), `report_overleaf.zip` (`main.tex`,
  `refs.bib`, `figures/`; compiled again from a clean folder to confirm it works).
- `make_figures.py`: re-plots and image composites, made only from saved result files (no experiment run).
- The PDF was compiled locally with Tectonic (XeTeX). The sources are pure ASCII and use `fontenc` + `lmodern`, so
  Overleaf's default pdfLaTeX compiles them too (bibliography style `IEEEtran`, part of TeX Live).
- PDF metadata: title = report title, author = Sampada Sandeep Khadse.

## Decisions made

1. **Proposal file.** The request named the proposal as `<PROPOSAL PATH>` (no actual path). I used
   `Blind_Motion_Deblurring_Modified_Cepstrum_Radon_PSF_Estimation_with_Wiener_Restoration.pdf` in the original
   project folder (title matches, "Course Project Proposal (Updated Version)", 4 pages). I only read it.
2. **Font and look.** Same as the proposal: Latin Modern Sans for the text, Latin Modern math, 11 pt, A4,
   single column, 2.5 cm margins, booktabs tables, centred title block with a rule below it.
3. **Length.** The main text (title to the end of Section 8) runs to page 14: about 13 pages instead of the
   requested 11. The ten main figures and eight main tables you asked for take the space; I already moved the
   long tables to the appendix and placed narrow floats side by side. Shrinking further made figures unreadable
   in print. To shorten it: move Table 6 (automatic vs oracle K) and Figure 10 (failures) to the appendix.
4. **Baseline comparison (Table 4, Fig. 3c)** uses the Report 1 run, as the repository README does: the
   plain-spectrum baseline exists only there. For a like-for-like comparison, the cepstrum row is from the same
   run (71.9% / 62.3%), which differs slightly from the current code's 71.9% / 63.6% in Table 3.
5. **Automatic vs oracle K (Table 6a)** comes from the Report 1 selection with the same PSF (the only stored
   same-PSF comparison); Table 6b gives the K medians of this project.
6. **Part B image** = House, L = 15 px, θ = 70°, σ = 1 (case folder `house/L15_theta070_noise-low`), as in the
   presentation and README. It is labelled "example result", not "best case": its gain (+7.00 dB) ranks 188th
   of the 960 cases. The highest single-case K(u,v) PSNR is Lena, L = 20, θ = 90° (41.70 dB). Video pictures
   all show frame 0 (within the first 4 s).
7. **Failure figure** cases were picked by a fixed rule from the saved case folders: the first L = 5, no-noise
   case with a wrong angle (Barbara, θ = 70°) and the first off-axis no-noise case with an exact 0°/90°
   estimate at L ≥ 10 (House, L = 10, θ = 70°).
8. **Re-plotted from saved CSVs** (at their printed size, so the text stays readable): Lena heat maps (Fig. 2),
   wider test + baseline (Fig. 3), PSNR vs noise (Fig. 5), Kalman tracking (Fig. 7), PSNR per frame (Fig. 8e).
   All other images are the saved presentation or case images. Zoom boxes (dark red) are drawn on copies.
   The two appendix video figures had their own "Figure 4b/6b" caption lines, which are cropped off.
9. **Deshpande & Patnaik citation.** Optik, vol. 125, no. 2, 2014. I could not confirm the page numbers (the
   only listing I found says 606–661, which looks wrong), so the reference has no pages. Please add them from
   the publisher's page.
10. **Shah & Dalal, Zhou et al.** use the initials of your proposal; I did not add first names that I could not
    verify.
11. **Kodak reference** has no URL, because the repository does not record where the images were downloaded.
12. **Rounding** is half-up, as in `TABLES.md` (e.g. 76.25% is written 76.3%).
13. **Web application.** One short paragraph in Section 3.5 and one screenshot in 5.5. The pretrained model is
    called "pretrained deep-learning model DeblurGAN-v2", "external comparison only".
14. **Real photographs** are "Optional, not included" (as you asked), and the Hough comparison is "Out of scope".
15. **README**: the Final report row is now "Done" with a link to `report/main.pdf`, a "Report / Videos" line is
    under the author line, and `report/` is in the folder map.

## Number checks

`verify.py` (kept outside the repository) recomputed **309 values** from the result files and checked that each
formatted value appears in `main.tex`. **301 matched exactly.** The other 8 have the correct value with
different formatting in the text (`20.08~px`, `9.75\times10^{-5}` etc., `1.08$ grey levels`, and 76.25% written
as 76.3%). Values checked, by source:

| Source | Checks |
|---|---|
| `part_b_restoration/results/summary_<image>.csv` (wider test by noise / L / θ / image, PSNR, SSIM, harm rate, cost of the estimate, K medians, guard, fallback and double-length counts) | 164 |
| `part_c_video/results/summary.csv` (video accuracy, PSNR, SSIM, ripple, times) | 42 |
| `part_b_restoration/results/report1_tables/restoration_mean_psnr.csv` (Table 6a) | 16 |
| `part_a_blur_estimation/results/summary_<image>.csv` (recreation, six-image sweep) | 24 |
| `web_application/figures/s20_webapp.json` | 12 |
| `part_c_video/tuning/lambda_selection.csv` | 10 |
| `cases/<image>/<case>/metrics.json` (Figs. 4, 6, 10) | 18 |
| `figure_values.json` of Parts A, B, C (Fig. 1, appendix K examples, frame 0 / 280) | 15 |
| `report1_tables/method_comparison_overall.csv`, `paper_vs_reported.csv`, `best_case_candidates.csv` | 8 |

Derived values checked separately: 7.26 dB (automatic-K gain at σ = 0), 0.88 / 0.61 dB (automatic vs oracle K
with noise), 8.79 / 11.18 dB (boundary-aware vs plain Wiener), 0.23–0.33 dB (guard cost), 11.63 / 12.47 dB
(sky), ripple ratio 5.5–6.0. Per-frame claims checked in the CSVs: plain Wiener is below the blurred input in
every frame of both runs, and the boundary-aware method is below it in none. The dips in Fig. 8e are the guard
fallbacks (42 and 15 frames). Two mistakes found and fixed: 18.7% → 18.6% (baseline length) and 7.25 → 7.26 dB.

## Visual checks of the PDF

Every page was rendered and checked: no text or table runs past the margin (no overfull boxes in the log), no
"??" (0 in the PDF text), all citations resolved, figures keep their aspect ratio. The last page (19) holds one
appendix figure. The only log warning left is a harmless "ambiguous sub-caption" note for the combined
Fig. 5/6 float.

## Forbidden-word search

Report folder (all files, PDF text and metadata), `main.tex`, `refs.bib`, `make_figures.py` and `README.md`:
**no hits**.
