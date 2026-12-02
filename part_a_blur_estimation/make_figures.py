"""Part A figures of the presentation (Lena, L = 20 px, theta = 30 deg; the full sweep).

    python part_a_blur_estimation/make_figures.py      (a few seconds)

Writes the pictures shown on slides 2 and 5-8 of the presentation to part_a_blur_estimation/figures/ and the values
computed for them to part_a_blur_estimation/results/figure_values.json. Needs results/summary_lena.csv (run_part_a.py).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from src import presentation_figures as F  # noqa: E402

if __name__ == "__main__":
    F.setup(os.path.join(HERE, "figures"), os.path.join(HERE, "results"))
    F.part_a()
    F.part_a_sweep()
    F.dump()
    print("figures written to", F.FIG)
