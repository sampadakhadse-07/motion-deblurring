"""Non-blind restoration filters and the final restoration with K(u,v) and a confidence guard.

All filters work in the Fourier domain and assume circular convolution.
"""
import numpy as np
from scipy.signal import convolve2d
from skimage.restoration import denoise_wavelet

from .metrics import psnr

K_GRID = np.logspace(-6, 0, 31)
INVERSE_EPS = 1e-8
LAPLACE = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], dtype=float)
GUARD_RADON = 2.0     # minimum Radon confidence (chosen on the Kodak tuning images)
GUARD_PEAK = 1.0      # minimum cepstral peak margin (chosen on the Kodak tuning images)
GUARD_OOR = 0.01      # maximum fraction of restored pixels outside [-0.05, 1.05]


def inverse_filter(g, H):
    """F = G / H; exact zeros of H are replaced by a tiny value."""
    Hs = np.where(np.abs(H) < INVERSE_EPS, INVERSE_EPS, H)
    return np.real(np.fft.ifft2(np.fft.fft2(g) / Hs))


def wiener(g, H, K):
    """F = conj(H) G / (|H|^2 + K); K is a constant or an array of the image size."""
    return np.real(np.fft.ifft2(np.conj(H) * np.fft.fft2(g) / (np.abs(H) ** 2 + K)))


def wiener_best_k(g, H, f):
    """Wiener filter with the constant K from K_GRID that maximises PSNR against f (oracle)."""
    G, H2 = np.fft.fft2(g), np.abs(H) ** 2
    num = np.conj(H) * G
    best = (-np.inf, None, None)
    for K in K_GRID:
        r = np.real(np.fft.ifft2(num / (H2 + K)))
        p = psnr(f, r)
        if p > best[0]:
            best = (p, r, K)
    return best[1], float(best[2])


def noise_sigma(g):
    """Immerkaer's noise estimate over the whole image."""
    h, w = g.shape
    s = np.abs(convolve2d(g, LAPLACE, mode="valid")).sum()
    return s * np.sqrt(0.5 * np.pi) / (6.0 * (w - 2) * (h - 2))


def noise_sigma_patches(g, patch=16):
    """Immerkaer's estimate per 16x16 patch, median over patches (robust to edges)."""
    r = np.abs(convolve2d(g, LAPLACE, mode="valid"))
    hp, wp = r.shape[0] // patch, r.shape[1] // patch
    blocks = r[:hp * patch, :wp * patch].reshape(hp, patch, wp, patch).mean(axis=(1, 3))
    return float(np.median(blocks) * np.sqrt(0.5 * np.pi) / 6.0)


def auto_k(g):
    """Constant K = noise variance / signal variance, both estimated from g."""
    s2 = noise_sigma(g) ** 2
    return max(s2 / max(g.var() - s2, 1e-12), 1e-6)


def k_uv(g, H, sigma):
    """Frequency-dependent K(u,v) = M N sigma^2 / (A |f|^-beta).

    The power law A |f|^-beta is fitted by least squares to the binned
    log of (|G|^2 - M N sigma^2) / |H|^2 at frequencies where both the blur
    and the signal are well above zero.
    """
    P = np.abs(np.fft.fft2(g)) ** 2
    N0 = g.size * max(sigma, 0.1 / 255) ** 2
    H2 = np.abs(H) ** 2
    m, n = g.shape
    rad = np.hypot(np.fft.fftfreq(m)[:, None], np.fft.fftfreq(n)[None, :])
    rad[0, 0] = min(1.0 / m, 1.0 / n)
    sel = (H2 > 0.25) & (P > 3 * N0) & (rad > 2.0 / m) & (rad < 0.45)
    if sel.sum() > 50:
        bins = np.linspace(np.log(rad[sel].min()), np.log(0.45), 25)
        lr, lp = np.log(rad[sel]), np.log((P[sel] - N0) / H2[sel])
        idx = np.digitize(lr, bins)
        xs = np.array([lr[idx == k].mean() for k in np.unique(idx)])
        ys = np.array([np.median(lp[idx == k]) for k in np.unique(idx)])
        slope, intercept = np.polyfit(xs, ys, 1)
        beta, log_a = float(np.clip(-slope, 0.5, 4.0)), float(intercept)
    else:
        beta = 2.0
        log_a = float(np.log(np.median(P) * np.median(rad) ** beta + 1e-30))
    return N0 / (np.exp(log_a) * rad ** (-beta))


def denoise(g, sigma):
    """Fallback output: wavelet denoising (BayesShrink, soft, db4) of the input."""
    return denoise_wavelet(g, sigma=max(sigma, 1e-4), method="BayesShrink", mode="soft",
                           wavelet="db4", rescale_sigma=True)


def out_of_range(img):
    return float(np.mean((img < -0.05) | (img > 1.05)))


def kuv_guard(g, H_est, radon_conf, peak_margin):
    """Wiener filter with K(u,v) if the estimate is trusted, else the denoised input.

    Returns (output, deblurred?)."""
    sigma = noise_sigma_patches(g)
    r = wiener(g, H_est, k_uv(g, H_est, sigma))
    ok = radon_conf >= GUARD_RADON and peak_margin >= GUARD_PEAK and out_of_range(r) < GUARD_OOR
    return (r if ok else denoise(g, sigma)), bool(ok)
