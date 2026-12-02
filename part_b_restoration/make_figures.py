"""Part B figures of the presentation (House, L = 15 px, θ = 70°, low noise; the six-image summary).

    python part_b_restoration/make_figures.py      (a few seconds)

Writes the pictures shown on slides 9-14 of the presentation to part_b_restoration/figures/ and the values
computed for them to part_b_restoration/results/figure_values.json. Needs results/summary_<image>.csv and the kept House case folder (run_part_b.py).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from src import presentation_figures as F  # noqa: E402

if __name__ == "__main__":
    F.setup(os.path.join(HERE, "figures"), os.path.join(HERE, "results"))
    F.part_b()
    F.part_b_summary()
    F.dump()
    print("figures written to", F.FIG)
