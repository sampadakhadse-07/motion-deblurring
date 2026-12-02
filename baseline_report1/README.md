# Report 1 baseline results

Results of my first implementation (Report 1), kept unchanged for the old-vs-new comparison in the main
README. They were produced by the earlier code, which is not part of this repository; the current code
reproduces the paper-recreation numbers exactly (Part A).

- `paper_recreation.csv`: the paper's sweep on Lena (255 cases, no noise).
- `wider_test.csv`: the wider estimation test, 6 images × 5 lengths × 8 angles × 4 noise levels (960 cases),
  for the modified cepstrum (`method = cepstrum`, used for the comparison) and a log-spectrum baseline.
- `restoration.csv`: restoration on a small set of cases per category (easy, short blur, noisy, failure).
- `tables/`: summary tables of the three files; `RESULTS.md`: the tables in readable form.
