# Part B: restoration and comparison

```
python part_b_restoration/run_part_b.py           # all 960 cases (6 images x 40 blurs x 4 noise levels), about 15 min
python part_b_restoration/run_part_b.py --quick   # 3 Boat cases recomputed and compared, about 1 min
python part_b_restoration/make_figures.py         # summary pictures in figures/
```

- `results/summary_<image>.csv`: one row per case: estimate, PSNR and SSIM of the blurred input, the inverse
  filter, the Wiener filter with the true PSF and the oracle K, the Wiener filter with the estimated PSF and
  automatic K, and K(u,v) + guard; the chosen K values and the guard inputs.
- `cases/<image>/<case>/`: all 960 case folders (see `cases/README.md`); the House cases L15_theta070
  (noise-low, and noise-none for the noise-free inverse filter) are the worked examples in `figures/`.
- `results/TABLES.md`: readable tables (PSNR and SSIM by noise and image, cost of the estimate, harm rate,
  automatic vs hand-tuned K, guard decisions); rewritten by `make_tables.py` from the stored CSV files.
- `results/figure_pages/`: the saved restoration figure pages (`fig107`–`fig126`: restored images of every
  Cameraman case by length and noise level; `fig127`: PSNR vs noise on Cameraman; `fig128`–`fig129`: results
  across all six images).
- `results/report1_tables/`, `results/report1_figures/`: Report 1 restoration tables and figures.
- `results/figure_values.json`, `results/anchors.json`: values computed for the pictures in `figures/`.
- `figures/`: the summary pictures of Part B.

`run_part_b.py` rewrites `cases/` and the summaries.
