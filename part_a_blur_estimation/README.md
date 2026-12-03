# Part A: paper recreation (blur estimation)

```
python part_a_blur_estimation/run_part_a.py           # all 1,530 cases (6 images x 255), about 6 min
python part_a_blur_estimation/run_part_a.py --quick   # 3 Lena cases recomputed and compared, seconds
python part_a_blur_estimation/make_figures.py         # summary pictures in figures/
```

- `results/summary_<image>.csv`: one row per case (true and estimated L and θ, errors, success flags).
  Lena is the main test image; the other five images are the robustness check.
- `cases/<image>/<case>/`: all 1,530 case folders (see `cases/README.md`); `cases/lena/L020_theta030/` is the
  worked example followed step by step in `figures/`.
- `results/TABLES.md`: readable tables (paper recreation, errors by length, angle, noise and image, the
  log-spectrum baseline); rewritten by `make_tables.py` from the stored CSV files.
- `results/figure_pages/`: the saved figure pages of the estimation (`fig001`–`fig065`: the Lena sweep,
  summary and every case; `fig066`–`fig106`: the wider test on Cameraman, summary and every L, θ at the four
  noise levels).
- `results/report1_tables/`, `results/report1_figures/`: Report 1 tables and figures (paper recreation, wider
  test, modified cepstrum vs log-spectrum baseline, pipeline figures).
- `results/failure_cases.md`: where and why the estimator fails.
- `results/figure_values.json`, `results/anchors.json`: values computed for the pictures in `figures/` and the positions of the
  marked features.
- `figures/`: the summary pictures of Part A (one file per picture).

`run_part_a.py` rewrites `cases/` and the summaries.
