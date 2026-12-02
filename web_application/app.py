"""Blind motion deblurring: web application.

Run from this folder with:  streamlit run app.py
"""
import hashlib
import io
import json
import os

import numpy as np
import streamlit as st
from PIL import Image

import pipeline as P
from src import restoration
from models import deblurgan_v2

ROOT = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(ROOT, "samples")
AUTHOR = "Sampada Sandeep Khadse"

METHODS = [
    ("blurred", "Blurred input"),
    ("wiener", "Wiener (estimated PSF + auto K)"),
    ("kuv", "K(u,v) + guard (my method)"),
    ("gan", "DeblurGAN-v2 (pretrained)"),
]

st.set_page_config(page_title="Motion Deblurring", layout="wide")


# ---------------------------------------------------------------- cached resources
@st.cache_data
def load_samples():
    with open(os.path.join(SAMPLES, "samples.json"), encoding="utf-8") as fh:
        return json.load(fh)


@st.cache_resource(show_spinner="Loading DeblurGAN-v2 …")
def gan_model():
    return deblurgan_v2.load_model()


def png_bytes(img):
    buf = io.BytesIO()
    Image.fromarray(P.to_uint8(img)).save(buf, format="PNG")
    return buf.getvalue()


def fmt_time(seconds):
    return f"{seconds * 1000:.0f} ms" if seconds < 1 else f"{seconds:.2f} s"


# ---------------------------------------------------------------- input
def read_input():
    """Returns (key, gray image, sharp image or None, sample metadata or None, notes)."""
    source = st.radio("Input", ["Sample images", "Upload an image"], horizontal=True, label_visibility="collapsed")
    notes = []
    if source == "Upload an image":
        up = st.file_uploader("Blurred image (PNG or JPG)", type=["png", "jpg", "jpeg"])
        if up is None:
            return None
        data = up.getvalue()
        try:
            pil = Image.open(io.BytesIO(data))
            pil.load()
        except Exception:
            st.error("The file could not be read as an image.")
            return None
        if pil.mode not in ("L", "I;16", "I"):
            notes.append("The colour image was converted to grayscale.")
        g, size, scaled = P.to_gray(pil)
        if scaled:
            notes.append(f"The image was downscaled from {size[0]} × {size[1]} px to "
                         f"{g.shape[1]} × {g.shape[0]} px (longest side {P.MAX_SIDE} px).")
        return hashlib.sha1(data).hexdigest(), g, None, None, notes

    samples = load_samples()
    titles = [s["title"] for s in samples]
    title = st.selectbox("Sample image", titles)
    meta = samples[titles.index(title)]
    g, _, _ = P.to_gray(Image.open(os.path.join(SAMPLES, meta["blurred"])))
    f, _, _ = P.to_gray(Image.open(os.path.join(SAMPLES, meta["sharp"])))
    return "sample:" + meta["name"], g, f, meta, notes


# ---------------------------------------------------------------- processing
def run_all(g):
    est, t_est = P.timed(P.estimate_blur, g)
    out = {"blurred": g}
    times = {"estimate": t_est}
    if np.isfinite(est["length"]):
        out["wiener"], times["wiener"] = P.timed(P.wiener_auto, g, est["length"], est["angle"])
        (out["kuv"], deblurred), times["kuv"] = P.timed(P.kuv_guard, g, est["length"], est["angle"],
                                                       est["radon_conf"], est["peak_margin"])
    else:
        out["wiener"], times["wiener"] = g, 0.0
        (out["kuv"], deblurred), times["kuv"] = P.timed(
            lambda x: (restoration.denoise(x, restoration.noise_sigma_patches(x)), False), g)
    ok, msg = deblurgan_v2.status()
    if ok:
        model = gan_model()
        out["gan"], times["gan"] = P.timed(deblurgan_v2.deblur_gray, model, g)
    return dict(est=est, out=out, times=times, deblurred=deblurred, gan_msg=msg,
                auto_k=restoration.auto_k(g))


def show_quality(sharp, img):
    q = P.quality(sharp, img)
    if q is not None:
        st.markdown(f"PSNR **{q[0]:.2f} dB** · SSIM **{q[1]:.3f}**")


def show_estimate(res, meta):
    e = res["est"]
    c = st.columns(4)
    known = meta is not None and meta.get("blur") == "motion"
    found = np.isfinite(e["length"])
    c[0].metric("Blur angle θ", f"{e['angle']:.1f}°" if found else "–",
                delta=(f"true {meta['theta']}°" if known else None), delta_color="off", delta_arrow="off")
    c[1].metric("Blur length L", f"{e['length']:.1f} px" if found else "–",
                delta=(f"true {meta['length']} px" if known else None), delta_color="off", delta_arrow="off")
    c[2].metric("Confidence", P.confidence_label(e))
    c[3].metric("Estimation time", fmt_time(res["times"]["estimate"]))
    st.caption(f"Radon peak confidence {e['radon_conf']:.1f} (guard needs ≥ {restoration.GUARD_RADON:g}), "
               f"cepstral peak margin {e['peak_margin']:.2f} (guard needs ≥ {restoration.GUARD_PEAK:g}). "
               "The estimate is shared by both Wiener-based methods; its time is not included in theirs.")
    if meta is not None and meta.get("blur") != "motion":
        st.warning("This sample is not motion-blurred, so there is no true L and θ. "
                   "The estimate shown is meaningless for this image.")


def show_results(res, sharp, key):
    cols = st.columns(4)
    for col, (name, title) in zip(cols, METHODS):
        with col:
            st.markdown(f"**{title}**")
            if name not in res["out"]:
                st.info(f"Unavailable. {res['gan_msg']}")
                continue
            img = res["out"][name]
            st.image(P.to_uint8(img), width="stretch")
            show_quality(sharp, img)
            if name == "blurred":
                st.caption("Input after grayscale conversion")
            else:
                st.caption(f"Processing time: {fmt_time(res['times'][name])}")
            if name == "kuv":
                st.caption("Guard: estimate accepted, deblurred." if res["deblurred"]
                           else "Guard: estimate rejected, denoised input shown instead.")
            if name != "blurred":
                st.download_button("Download PNG", png_bytes(img), file_name=f"{key}_{name}.png",
                                   mime="image/png", key=f"dl_{name}")


def show_manual(g, sharp, res, key):
    e = res["est"]
    with st.expander("Manual adjustment", expanded=False):
        st.write("Set the blur and the Wiener constant by hand. The restorations update when a slider moves.")
        theta0 = float(np.round(e["angle"] * 2) / 2) if np.isfinite(e["length"]) else 0.0
        length0 = float(np.clip(np.round(e["length"] * 2) / 2, P.L_MIN, P.L_MAX_SLIDER)) \
            if np.isfinite(e["length"]) else 10.0
        logk0 = float(np.clip(np.round(np.log10(res["auto_k"]), 1), -6.0, 0.0))
        s = st.columns(3)
        theta = s[0].slider("Angle θ (°)", 0.0, 180.0, theta0, 0.5, key=f"theta_{key}")
        length = s[1].slider("Length L (px)", float(P.L_MIN), float(P.L_MAX_SLIDER), length0, 0.5, key=f"len_{key}")
        logk = s[2].slider("Wiener constant K (log₁₀)", -6.0, 0.0, logk0, 0.1, key=f"k_{key}",
                           help=f"Auto K for this image: {res['auto_k']:.2e}")
        w, tw = P.timed(P.wiener_manual, g, length, theta, 10.0 ** logk)
        k, tk = P.timed(P.kuv_manual, g, length, theta)
        c = st.columns(4)
        for col, (title, img, t, name) in zip(
                c[:2], [(f"Wiener (manual PSF, K = {10.0 ** logk:.1e})", w, tw, "manual_wiener"),
                        ("K(u,v) (manual PSF, no guard)", k, tk, "manual_kuv")]):
            with col:
                st.markdown(f"**{title}**")
                st.image(P.to_uint8(img), width="stretch")
                show_quality(sharp, img)
                st.caption(f"Processing time: {fmt_time(t)}")
                st.download_button("Download PNG", png_bytes(img), file_name=f"{key}_{name}.png",
                                   mime="image/png", key=f"dl_{name}")


def show_about():
    with st.expander("About / Limitations", expanded=False):
        st.markdown(
            """
**Method.** The blur direction θ comes from the Radon transform of the thresholded modified cepstrum of the
image, and the blur length L from the first strong peak of the cepstrum along that direction. The image is
then restored with a Wiener filter whose regularisation K(u,v) follows a power-law model of the image
spectrum and an estimate of the noise level. A guard checks how reliable the blur estimate is; if it is not
reliable, the method returns the wavelet-denoised input instead of a deblurred image.

**Comparison methods.** *Wiener (estimated PSF + auto K)* uses the same blur estimate with a constant
K = noise variance / signal variance. *DeblurGAN-v2* is a pretrained neural network (FPN-MobileNet, Kupyn et
al., ICCV 2019) that does not estimate a blur kernel.

**Limitations.**
- Works best for **uniform linear motion blur** (the whole image moved along one straight line).
- Not suitable for defocus blur, camera shake with curved paths, or moving objects in a still scene.
- Some ringing can appear in flat regions and near strong edges.
- Colour images are processed in grayscale, and images larger than 1024 px are downscaled.
"""
        )


# ---------------------------------------------------------------- page
st.title("Blind Motion Deblurring")
st.write("Estimate the direction and length of linear motion blur in a grayscale image and restore it with "
         "my Wiener-based method, compared with a constant-K Wiener filter and a pretrained DeblurGAN-v2.")

inp = read_input()
if inp is not None:
    key, g, sharp, meta, notes = inp
    for n in notes:
        st.info(n)
    if st.session_state.get("result_key") != key:
        st.session_state.pop("result", None)
    if st.button("Run", type="primary"):
        with st.spinner("Estimating the blur and restoring the image …"):
            st.session_state["result"] = run_all(g)
            st.session_state["result_key"] = key
    res = st.session_state.get("result")
    if res is None:
        st.image(P.to_uint8(g), caption=f"Input ({g.shape[1]} × {g.shape[0]} px)", width=min(g.shape[1], 420))
    else:
        st.subheader("Blur estimate")
        show_estimate(res, meta)
        st.subheader("Results")
        stem = meta["name"] if meta is not None else "upload_" + key[:8]
        show_results(res, sharp, stem)
        show_manual(g, sharp, res, stem)

show_about()
st.caption(f"© {AUTHOR}. DeblurGAN-v2 code and weights by Kupyn, Martyniuk, Wu and Wang (BSD licence).")
