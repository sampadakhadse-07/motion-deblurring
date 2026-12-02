"""Boundary-aware non-blind deconvolution for frames that are NOT periodic.

Model. The observed frame g (M x N) is the *valid* part of a linear convolution of an
unknown larger image x ((M + a - 1) x (N + b - 1) for an a x b kernel k):

    g = valid(k * x).

Nothing is assumed about x outside the frame, so the filter does not see the wrap-around
edges that a circular (FFT) Wiener filter assumes; these edges are the main source of its
ringing on real frames.

Estimate. x minimises ||valid(k * x) - g||^2 + lam * sum_d ||W_d^(1/2) D_d x||^2, with
forward differences D_x, D_y. With W = 1 this is a quadratic (Gaussian gradient) prior. The
sparse gradient prior |D x|^p, p < 1, is reached by iteratively reweighted least squares
(IRLS): W_d = (|D_d x| + eps)^(p - 2), divided by its median, recomputed from the current x in
every outer iteration. Every inner problem is solved with conjugate gradients (CG) on the
normal equations, started from the replicate-padded frame (first solve) or the previous x.

Convolutions use FFTs of a fixed padded size: valid(k * x) and its adjoint, the full
convolution with the flipped kernel, are exactly scipy.signal.fftconvolve(x, k, "valid") and
fftconvolve(r, k[::-1, ::-1], "full"); the kernel spectra are computed once per frame.
"""
import numpy as np
from scipy import fft as sfft

LAM_CG = 1e-3        # quadratic prior weight; see tune_lambda.py for the selection
LAM_SPARSE = 3e-3    # sparse prior weight; see tune_lambda.py
P = 0.8              # exponent of the sparse gradient prior
EPS = 0.01           # IRLS weight offset (grey values in [0, 1])
OUTER = 4            # IRLS outer iterations
CG_ITERS = 150       # CG iterations of the quadratic-prior solve
SPARSE_ITERS = 50    # CG iterations per solve of the sparse prior (5 solves, warm-started)
CG_TOL = 1e-6        # relative residual at which CG stops early


class ValidConv:
    """valid(k * x) and its adjoint for a fixed kernel and frame size, via real FFTs."""

    def __init__(self, k, frame_shape):
        self.k = np.asarray(k, dtype=float)
        a, b = self.k.shape
        M, N = frame_shape
        self.frame_shape = (M, N)
        self.x_shape = (M + a - 1, N + b - 1)
        self.fs = (sfft.next_fast_len(M + 2 * (a - 1), real=True), sfft.next_fast_len(N + 2 * (b - 1), real=True))
        self.K = sfft.rfft2(self.k, self.fs)
        self.Kf = sfft.rfft2(self.k[::-1, ::-1], self.fs)

    def forward(self, x):
        """valid(k * x): (M + a - 1, N + b - 1) -> (M, N)."""
        a, b = self.k.shape
        M, N = self.frame_shape
        full = sfft.irfft2(sfft.rfft2(x, self.fs) * self.K, self.fs)
        return full[a - 1:a - 1 + M, b - 1:b - 1 + N]

    def adjoint(self, r):
        """Full convolution with the flipped kernel: (M, N) -> (M + a - 1, N + b - 1)."""
        full = sfft.irfft2(sfft.rfft2(r, self.fs) * self.Kf, self.fs)
        return full[:self.x_shape[0], :self.x_shape[1]]


def dx(x):
    return x[:, 1:] - x[:, :-1]


def dy(x):
    return x[1:, :] - x[:-1, :]


def dxT(d):
    out = np.zeros((d.shape[0], d.shape[1] + 1))
    out[:, :-1] -= d
    out[:, 1:] += d
    return out


def dyT(d):
    out = np.zeros((d.shape[0] + 1, d.shape[1]))
    out[:-1, :] -= d
    out[1:, :] += d
    return out


def cg(apply_A, b, x0, iters=CG_ITERS, tol=CG_TOL):
    """Conjugate gradients for a symmetric positive definite operator. Returns (x, iterations)."""
    x = x0.copy()
    r = b - apply_A(x)
    p = r.copy()
    rr = float(np.vdot(r, r))
    stop = tol ** 2 * float(np.vdot(b, b))
    for it in range(1, iters + 1):
        Ap = apply_A(p)
        alpha = rr / float(np.vdot(p, Ap))
        x += alpha * p
        r -= alpha * Ap
        rr_new = float(np.vdot(r, r))
        if rr_new <= stop:
            return x, it
        p = r + (rr_new / rr) * p
        rr = rr_new
    return x, iters


def _solve(op, g, lam, x0, wx=None, wy=None, iters=CG_ITERS):
    wx = 1.0 if wx is None else wx
    wy = 1.0 if wy is None else wy

    def A(x):
        return op.adjoint(op.forward(x)) + lam * (dxT(wx * dx(x)) + dyT(wy * dy(x)))

    return cg(A, op.adjoint(g), x0, iters)


def crop(op, x):
    a, b = op.k.shape
    M, N = op.frame_shape
    return x[(a - 1) // 2:(a - 1) // 2 + M, (b - 1) // 2:(b - 1) // 2 + N]


def initial(op, g):
    a, b = op.k.shape
    return np.pad(g, (((a - 1) // 2, a - 1 - (a - 1) // 2), ((b - 1) // 2, b - 1 - (b - 1) // 2)), mode="edge")


def deconv_cg(g, k, lam=LAM_CG, iters=CG_ITERS):
    """Boundary-aware deconvolution with the quadratic gradient prior. Returns (frame, CG iterations)."""
    op = ValidConv(k, g.shape)
    x, n = _solve(op, g, lam, initial(op, g), iters=iters)
    return crop(op, x), n


def deconv_sparse(g, k, lam=LAM_SPARSE, p=P, eps=EPS, outer=OUTER, iters=SPARSE_ITERS):
    """Boundary-aware deconvolution with the sparse gradient prior (IRLS). Returns (frame, total CG iterations).

    The first solve uses unit weights; each of the `outer` IRLS iterations recomputes the
    weights from the current x and solves again, starting from that x."""
    op = ValidConv(k, g.shape)
    x, total = _solve(op, g, lam, initial(op, g), iters=iters)
    for _ in range(outer):
        wx = (np.abs(dx(x)) + eps) ** (p - 2.0)
        wy = (np.abs(dy(x)) + eps) ** (p - 2.0)
        wx /= np.median(wx)
        wy /= np.median(wy)
        x, n = _solve(op, g, lam, x, wx, wy, iters=iters)
        total += n
    return crop(op, x), total
