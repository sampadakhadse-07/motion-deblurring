"""Blind estimation of the motion-blur angle and length.

1. Modified cepstrum C = log(1 + |FFT(log(1 + |FFT(g)|))|), centred.
2. Normalise C to [0, 1] and keep the pixels above 0.6.
3. Radon transform of the binary image for 0, 0.5, ..., 180 degrees; the
   maximum of each projection gives the Radon curve, and the blur angle is
   the angle of its peak minus 90 degrees.
4. Rotate C so the blur direction is horizontal, average three rows around
   the centre and fold the two halves: the column-average curve.
5. Remove the slow trend (median filter, 21 px); the first local maximum
   whose height is at least 0.4 of the strongest one gives the length,
   refined to sub-pixel precision with a parabola.

With `bounded=True` the length search is limited to 3-64 px and two
confidence values used by the restoration guard are also returned.
"""
import numpy as np
from scipy import ndimage
from scipy.signal import find_peaks
from skimage.transform import radon, rotate

THRESHOLD = 0.6
THETA = np.arange(0.0, 180.5, 0.5)
BAND = 1              # rows on each side of the centre row that are averaged
DETREND = 21          # median-filter width for the trend of the curve
MIN_LENGTH = 3        # peaks closer to the centre belong to the central lobe
PEAK_RATIO = 0.4      # a peak counts if it reaches this fraction of the strongest one
L_MAX = 64            # upper end of the bounded length search


def log_spectrum(g):
    """Centred log(1 + |FFT(g)|)."""
    return np.fft.fftshift(np.log1p(np.abs(np.fft.fft2(g))))


def modified_cepstrum(g):
    """Centred modified cepstrum log(1 + |FFT(log(1 + |FFT(g)|))|)."""
    return np.fft.fftshift(np.log1p(np.abs(np.fft.fft2(np.log1p(np.abs(np.fft.fft2(g)))))))


def normalise(x):
    lo, hi = x.min(), x.max()
    return (x - lo) / (hi - lo) if hi > lo else np.zeros_like(x)


def radon_curve(mask):
    """Maximum of each Radon projection of a binary image centred on pixel (N/2, N/2).

    Only the smallest centred square that contains every 'on' pixel is
    transformed; a centred crop only shifts the projections.
    """
    c = mask.shape[0] // 2
    ys, xs = np.nonzero(mask)
    if len(ys) == 0:
        return np.zeros_like(THETA)
    r = min(int(max(np.abs(ys - c).max(), np.abs(xs - c).max())) + 2, c)
    crop = mask[c - r:c + r, c - r:c + r].astype(float)
    return radon(crop, theta=THETA, circle=False).max(axis=0)


def radon_peak_angle(curve):
    """Blur angle from the Radon curve: peak angle minus 90, wrapped to [0, 180)."""
    return float(np.mod(THETA[int(np.argmax(curve))] - 90.0, 180.0))


def column_average(C, angle):
    """Column-average curve of C along the blur direction, for distances 0 .. N/2-1."""
    n = C.shape[0]
    c = n // 2
    rot = rotate(C, -angle, center=(c, c), order=1, mode="constant",
                 cval=float(C.mean()), preserve_range=True)
    row = rot[c - BAND:c + BAND + 1, :].mean(axis=0)
    right = row[c:]
    left = row[c::-1][:len(right)]
    m = min(len(left), len(right))
    return 0.5 * (left[:m] + right[:m])


def subpixel(y, i):
    """Vertex of the parabola through y[i-1], y[i], y[i+1]."""
    if 0 < i < len(y) - 1:
        d = y[i - 1] - 2 * y[i] + y[i + 1]
        if d != 0:
            return i + 0.5 * (y[i - 1] - y[i + 1]) / d
    return float(i)


def length_from_curve(curve, bounded):
    """Returns (length, detrended curve, peak index, peak margin)."""
    resid = curve - ndimage.median_filter(curve, size=DETREND, mode="nearest")
    resid[:MIN_LENGTH] = 0.0
    peaks, _ = find_peaks(resid)
    peaks = peaks[(peaks >= MIN_LENGTH) & (peaks <= L_MAX)] if bounded else peaks[peaks >= MIN_LENGTH]
    if len(peaks) == 0:
        return np.nan, resid, None, 0.0
    h = resid[peaks]
    i = int(peaks[h >= PEAK_RATIO * h.max()][0])
    margin = np.nan
    if bounded:
        seg = resid[MIN_LENGTH:L_MAX + 1]
        mad = 1.4826 * np.median(np.abs(seg - np.median(seg))) + 1e-12
        margin = float((resid[i] - np.median(seg)) / mad)
    return float(subpixel(resid, i)), resid, i, margin


def radon_confidence(curve):
    """Robust prominence of the Radon peak, (max - median) / (1.4826 MAD), capped at 1000."""
    med = np.median(curve)
    conf = float((curve.max() - med) / (1.4826 * np.median(np.abs(curve - med)) + 1e-12))
    return min(conf, 1e3)


def estimate(g, bounded=False):
    """Estimate the blur of image g. Returns a dict with the estimate and every intermediate result."""
    C = modified_cepstrum(g)
    Cn = normalise(C)
    mask = Cn > THRESHOLD
    curve = radon_curve(mask)
    angle = radon_peak_angle(curve)
    col = column_average(C, angle)
    length, resid, peak, margin = length_from_curve(col, bounded)
    return dict(angle=angle, length=length, log_spectrum=log_spectrum(g), cepstrum=C, mask=mask,
                theta=THETA, radon_curve=curve, column_avg=col, detrended=resid, peak=peak,
                radon_conf=radon_confidence(curve), peak_margin=margin)
