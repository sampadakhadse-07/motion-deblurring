"""Part C figures of the presentation (frames 0 and 280 of the best case).

    python part_c_video/make_figures.py      (about 1 min: frame 0 is restored again)

Writes the pictures shown on slides 15-19 of the presentation to part_c_video/figures/ and the values
computed for them to part_c_video/results/figure_values.json. Needs results/, tuning/ and sample_frames/ (run_video_test.py).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from src import presentation_figures as F  # noqa: E402

if __name__ == "__main__":
    F.setup(os.path.join(HERE, "figures"), os.path.join(HERE, "results"))
    F.video()
    F.dump()
    print("figures written to", F.FIG)
