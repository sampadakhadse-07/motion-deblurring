"""Temporal smoothing with a constant true blur and injected outliers."""
import numpy as np

from src.temporal import angle_median, kalman_track, running_median

TRUE_THETA, TRUE_L, N = 70.0, 20.0, 300


def measurements(theta=TRUE_THETA, length=TRUE_L, seed=0):
    rng = np.random.default_rng(seed)
    th = np.mod(theta + rng.normal(0, 0.3, N), 180.0)
    L = length + rng.normal(0, 0.3, N)
    return th, L


def errors(th, L, theta=TRUE_THETA, length=TRUE_L):
    dth = np.abs(np.mod(np.asarray(th) - theta + 90.0, 180.0) - 90.0)
    return dth, np.abs(np.asarray(L) - length)


def test_single_outliers_are_rejected():
    th, L = measurements()
    bad = [20, 57, 90, 150, 151, 230]
    th[[20, 90, 150]] = 3.0                       # wrong angle
    L[[57, 151, 230]] = 2 * TRUE_L                # double length
    k = kalman_track(th, L)
    assert not k.kalman_accepted.iloc[bad].any()
    dth, dL = errors(k.kalman_theta, k.kalman_L)
    assert dth.max() <= 1.0 and dL.max() <= 1.0


def test_long_bursts_are_rejected():
    """A 66-frame burst at 3 deg and an 18-frame burst at 94 deg / 28 px, as in the video."""
    th, L = measurements()
    th[40:58], L[40:58] = 94.0, 28.0
    th[100:166], L[100:166] = 3.0, 18.0
    k = kalman_track(th, L)
    assert not k.kalman_accepted.iloc[40:58].any()
    assert not k.kalman_accepted.iloc[100:166].any()
    dth, dL = errors(k.kalman_theta, k.kalman_L)
    assert dth.max() <= 1.0 and dL.max() <= 1.0


def test_restart_rule_follows_a_burst():
    """The earlier restart rule takes over a 3-frame burst; this documents why it is disabled."""
    th, L = measurements()
    th[100:110], L[100:110] = 3.0, 18.0
    k = kalman_track(th, L, restart=True)
    dth, _ = errors(k.kalman_theta, k.kalman_L)
    assert dth.max() > 10.0


def test_angle_wrap_at_0_and_180():
    th, L = measurements(theta=179.6)
    k = kalman_track(th, L)
    dth, dL = errors(k.kalman_theta, k.kalman_L, theta=179.6)
    assert dth.max() <= 1.0 and dL.max() <= 1.0
    assert ((k.kalman_theta >= 0) & (k.kalman_theta < 180)).all()


def test_bad_first_frame_does_not_set_the_state():
    th, L = measurements()
    th[0], L[0] = 3.0, 40.0
    k = kalman_track(th, L)
    dth, dL = errors(k.kalman_theta, k.kalman_L)
    assert dth.max() <= 1.0 and dL.max() <= 1.0


def test_running_median_removes_short_outliers_only():
    th, L = measurements()
    th[[20, 21, 90]] = 3.0
    L[[57, 150]] = 2 * TRUE_L
    th[200:230] = 94.0                            # longer than half the window: not removable
    m = running_median(th, L)
    dth, dL = errors(m.median_theta, m.median_L)
    assert dth[:200].max() <= 1.0 and dL.max() <= 1.0
    assert dth[210:230].min() > 10.0


def test_angle_median_is_circular():
    assert abs(angle_median([179.0, 179.5, 0.5, 1.0, 0.0]) - 0.0) < 1e-9
