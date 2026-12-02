"""Shared driver of the Part A and Part B experiments: parallel cases, summary CSVs and a quick check."""
import os
import shutil
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGES = os.path.join(ROOT, "data", "images")


def _call(task):
    fn, args, kwargs = task
    return fn(*args, **kwargs)


def pmap(tasks, jobs):
    """Run (function, args, kwargs) tasks in parallel processes; results in task order."""
    if jobs == 1:
        return [_call(t) for t in tasks]
    with ProcessPoolExecutor(max_workers=os.cpu_count() if jobs < 1 else jobs) as ex:
        return list(ex.map(_call, tasks, chunksize=4))


def run(case_fn, case_args, images, results_dir, cases, jobs):
    """Every case on every image. Case folders go to cases/<image>/<case>/,
    one summary per image to results_dir/summary_<image>.csv."""
    shutil.rmtree(cases, ignore_errors=True)
    t = time.perf_counter()
    tasks = [(case_fn, (IMAGES, os.path.join(cases, im), *args), {"image": im}) for im in images for args in case_args]
    df = pd.DataFrame(pmap(tasks, jobs))
    for im, d in df.groupby("image", sort=False):
        d.to_csv(os.path.join(results_dir, f"summary_{im}.csv"), index=False)
    print(f"{len(df)} cases on {len(images)} images ({time.perf_counter() - t:.0f} s); summaries in {results_dir}")
    return df


def quick_check(case_fn, case_args, image, results_dir, case_name):
    """Recompute a few cases in a temporary folder and compare them with the stored summary."""
    ref = pd.read_csv(os.path.join(results_dir, f"summary_{image}.csv")).set_index("case")
    worst = 0.0
    with tempfile.TemporaryDirectory() as tmp:
        for args in case_args:
            row = case_fn(IMAGES, tmp, *args, image=image)
            r = ref.loc[case_name(*args)]
            for k, v in row.items():
                if isinstance(v, (float, np.floating)) and k in r and np.isfinite(v):
                    worst = max(worst, abs(float(v) - float(r[k])))
                elif k in r and not isinstance(v, (float, np.floating)):
                    assert str(v) == str(r[k]), (case_name(*args), k, v, r[k])
            print(f"  {case_name(*args)}: est L = {row['est_L']:.2f} px, theta = {row['est_theta']:.1f} deg")
    print(f"Quick check: {len(case_args)} cases recomputed; largest difference from the stored summary {worst:.2e}")
    assert worst < 1e-6, "results differ from the stored summary"
