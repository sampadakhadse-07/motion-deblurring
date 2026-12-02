"""Temporal smoothing of the frame-wise blur estimates (theta in degrees mod 180, L in pixels).

kalman_track   random-walk Kalman filter on (theta, L) (BlurKalman below: angle-wrapped
               innovation, chi-square gate), with the settings of my earlier video pipeline
               (KalmanParams: P0, Q, R, gate). Two changes in how the
               filter is driven, for a blur that is constant over the sequence:
               - no restart: a rejected measurement only leaves the state unchanged. The
                 earlier rule restarted the filter AT THE CURRENT MEASUREMENT after 3
                 consecutive rejections, so every burst of 3 or more consistent outliers
                 replaced a correct state by an outlier, and the correct measurements after
                 the burst were then rejected in turn;
               - robust start: the initial state is the circular median of the first 9
                 valid measurements instead of the first measurement alone.
               restart=True restores the earlier behaviour, for comparison.
running_median causal running median of the last 9 frame-wise estimates, with the angle
               handled circularly (period 180 deg).
"""
import numpy as np
import pandas as pd

from dataclasses import dataclass


@dataclass(frozen=True)
class KalmanParams:
    """Settings of the filter, tuned in my earlier video pipeline on the image tuning set."""
    P0: tuple = (25.0, 4.0)             # initial variances (deg^2, px^2)
    Q0: tuple = (0.5 ** 2, 0.3 ** 2)    # random-walk variances (deg^2, px^2)
    q_scale: float = 0.3                # Q = q_scale * Q0
    R: tuple = (0.25, 4.0)              # measurement variances (deg^2, px^2)
    gate: float = 5.99                  # chi^2(2) gate, 95 %
    reset_after: int = 3                # earlier rule: restart after 3 consecutive rejections

    @property
    def Q(self):
        return tuple(self.q_scale * q for q in self.Q0)


def wrap_angle(a):
    """a mod 180 in [0, 180) (guards (-1e-17) % 180 == 180.0)."""
    a = float(a) % 180.0
    return 0.0 if a >= 180.0 else a


class BlurKalman:
    """Random-walk Kalman filter on x = (theta, L).
    predict: P += Q. Innovation y = z - x with y[0] wrapped to [-90, 90).
    Gate: y^T S^-1 y > gate or not finite -> reject (state kept, predicted P kept).
    Update: K = P S^-1, x += K y, x[0] mod 180, P = (I - K) P, symmetrised."""

    def __init__(self, x0, P0=(25.0, 4.0), Q=(0.5 ** 2, 0.3 ** 2), gate=9.21):
        self.x = np.array(x0, dtype=float)
        self.x[0] = wrap_angle(self.x[0])
        self.P = np.diag(np.asarray(P0, dtype=float))
        self.Q = np.diag(np.asarray(Q, dtype=float))
        self.gate = float(gate)
        self.last_d2 = np.nan

    def predict(self):
        self.P = self.P + self.Q
        return self.x, self.P

    def step(self, z, Rz):
        """One predict + (gated) update. Returns (x, P, accepted)."""
        self.predict()
        y = np.array(z, dtype=float) - self.x
        y[0] = (y[0] + 90.0) % 180.0 - 90.0              # wrap the angle innovation
        S = self.P + np.asarray(Rz, dtype=float)
        d2 = float(y @ np.linalg.solve(S, y))
        self.last_d2 = d2
        if not np.isfinite(d2) or d2 > self.gate:
            return self.x, self.P, False
        K = np.linalg.solve(S, self.P).T                  # P S^-1 (P, S symmetric)
        self.x = self.x + K @ y
        self.x[0] = wrap_angle(self.x[0])
        P = (np.eye(2) - K) @ self.P
        self.P = 0.5 * (P + P.T)
        return self.x, self.P, True


KF = KalmanParams()    # P0 = (25, 4), Q = 0.3 * (0.5^2, 0.3^2), R = (0.25, 4), gate 5.99, restart after 3
N_INIT = 9             # measurements used for the robust initial state
N_MEDIAN = 9           # length of the running median


def wrap(a):
    return np.mod(a, 180.0)


def angle_median(a):
    """Median of angles with period 180 deg: unwrap around the plain median, take the median, wrap."""
    a = np.asarray(a, dtype=float)
    a = a[np.isfinite(a)]
    if a.size == 0:
        return np.nan
    m0 = np.median(a)
    return float(wrap(m0 + np.median(np.mod(a - m0 + 90.0, 180.0) - 90.0)))


def kalman_track(theta, length, restart=False):
    """Kalman-smoothed (theta, L) for every frame.

    Returns a DataFrame with kalman_theta, kalman_L, kalman_accepted (measurement used) and
    kalman_reset (filter restarted; only with restart=True)."""
    theta = np.asarray(theta, dtype=float)
    length = np.asarray(length, dtype=float)
    valid = np.isfinite(theta) & np.isfinite(length)
    R = np.diag(KF.R)
    kf, n_rej, out = None, 0, []
    first = np.flatnonzero(valid)[:N_INIT]
    for t in range(len(theta)):
        z = (theta[t], length[t])
        accepted, reset = False, False
        if kf is None:
            if valid[t]:
                if restart:
                    x0 = z
                else:
                    x0 = (angle_median(theta[first]), float(np.median(length[first])))
                kf = BlurKalman(x0, P0=KF.P0, Q=KF.Q, gate=KF.gate)
                if not restart:                        # the first measurement still updates the robust start
                    accepted = bool(kf.step(z, R)[2])
                else:
                    accepted = True
        elif not valid[t]:
            kf.predict()
        else:
            accepted = bool(kf.step(z, R)[2])
            n_rej = 0 if accepted else n_rej + 1
            if restart and n_rej >= KF.reset_after:
                kf, n_rej, reset = BlurKalman(z, P0=KF.P0, Q=KF.Q, gate=KF.gate), 0, True
        x = kf.x if kf is not None else (np.nan, np.nan)
        out.append((float(x[0]), float(x[1]), accepted, reset))
    return pd.DataFrame(out, columns=["kalman_theta", "kalman_L", "kalman_accepted", "kalman_reset"])


def running_median(theta, length, n=N_MEDIAN):
    """Causal running median over the last n frame-wise estimates (fewer at the start)."""
    theta = np.asarray(theta, dtype=float)
    length = np.asarray(length, dtype=float)
    th, L = [], []
    for t in range(len(theta)):
        lo = max(0, t - n + 1)
        th.append(angle_median(theta[lo:t + 1]))
        w = length[lo:t + 1]
        L.append(float(np.median(w[np.isfinite(w)])) if np.isfinite(w).any() else np.nan)
    return pd.DataFrame({"median_theta": th, "median_L": L})
