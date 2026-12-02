"""Part A: readable Markdown tables (results/TABLES.md) from the stored CSV files (seconds).

    python part_a_blur_estimation/make_tables.py

Only reads the stored summaries and Report 1 tables; nothing is recomputed.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import result_tables  # noqa: E402

if __name__ == "__main__":
    result_tables.part_a_tables()
    print("written:", os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "TABLES.md"))
