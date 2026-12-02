"""Part B, restoration and comparison at four noise levels.

    python part_b_restoration/run_part_b.py            # all cases, all cores (about 15 min on 12 cores)
    python part_b_restoration/run_part_b.py --quick    # recompute 3 Boat cases and compare (about 1 min)

160 cases per image (L in {5, 10, 15, 20, 30} px, theta in {0, 20, 33, 45, 57, 70, 90, 135} deg,
noise sigma in {0, 1, 5, 15} grey levels) on the six test images in data/images/. Every case
compares the inverse filter, the Wiener filter with the true PSF and the oracle K, the Wiener
filter with the estimated PSF and automatic K, and K(u,v) + guard. Writes
results/summary_<image>.csv and one folder per case in cases/<image>/<case>/ (restored images and
metrics.json; all saved cases are included).
"""
import argparse
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from src import experiments as X  # noqa: E402
from src import runner  # noqa: E402

RESULTS = os.path.join(HERE, "results")
CASES = [(L, a, nz) for L in X.PART2_LENGTHS for a in X.PART2_ANGLES for nz in X.NOISES]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=-1, help="parallel processes (-1 = all cores)")
    ap.add_argument("--quick", action="store_true", help="recompute 3 Boat cases and compare with the stored CSV")
    a = ap.parse_args()
    if a.quick:
        runner.quick_check(X.run_part2_case, [(15, 70, "low"), (15, 70, "none"), (20, 70, "none")], "boat",
                           RESULTS, X.part2_folder)
    else:
        runner.run(X.run_part2_case, CASES, X.ALL_IMAGES, RESULTS, os.path.join(HERE, "cases"), a.jobs)


if __name__ == "__main__":
    main()
