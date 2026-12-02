"""Part A, paper recreation: blind estimation of the blur angle and length (no noise).

    python part_a_blur_estimation/run_part_a.py            # all cases, all cores (about 6 min on 12 cores)
    python part_a_blur_estimation/run_part_a.py --quick    # recompute 3 cases and compare (seconds)

255 cases per image (L = 10-80 px in steps of 5, theta = 10-170 deg in steps of 10) on the six
test images in data/images/. Writes results/summary_<image>.csv and one folder per case in
cases/<image>/<case>/ (intermediate images, curves and metrics.json; all saved cases are included).
The presentation shows Lena; the other images are the robustness check.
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
CASES = [(L, a) for L in X.PART1_LENGTHS for a in X.PART1_ANGLES]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=-1, help="parallel processes (-1 = all cores)")
    ap.add_argument("--quick", action="store_true", help="recompute 3 Lena cases and compare with the stored CSV")
    a = ap.parse_args()
    if a.quick:
        runner.quick_check(X.run_part1_case, [(20, 30), (60, 120), (10, 60)], "lena", RESULTS, X.part1_folder)
    else:
        runner.run(X.run_part1_case, CASES, X.ALL_IMAGES, RESULTS, os.path.join(HERE, "cases"), a.jobs)


if __name__ == "__main__":
    main()
