"""Tests of the processing steps of the web application and of the page itself."""
import json
import os

import numpy as np
import pytest
from PIL import Image

import pipeline as P
from src import blur
from models import deblurgan_v2

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(APP, "samples")
with open(os.path.join(SAMPLES, "samples.json"), encoding="utf-8") as fh:
    META = json.load(fh)
MOTION = [m for m in META if m["blur"] == "motion"]


def load(name):
    return np.asarray(Image.open(os.path.join(SAMPLES, name)).convert("L"), dtype=float) / 255.0


def test_samples_complete():
    assert 4 <= len(META) <= 6
    for m in META:
        assert os.path.isfile(os.path.join(SAMPLES, m["blurred"]))
        assert os.path.isfile(os.path.join(SAMPLES, m["sharp"]))


def test_colour_to_gray_and_downscale():
    rgb = Image.fromarray(np.random.default_rng(0).integers(0, 256, (1500, 2000, 3), dtype=np.uint8))
    g, size, scaled = P.to_gray(rgb)
    assert scaled and size == (2000, 1500) and g.shape == (768, 1024)
    assert g.min() >= 0.0 and g.max() <= 1.0
    small, _, scaled = P.to_gray(rgb.resize((300, 200)))
    assert not scaled and small.shape == (200, 300)


@pytest.mark.parametrize("m", MOTION, ids=[m["name"] for m in MOTION])
def test_estimate_on_motion_samples(m):
    e = P.estimate_blur(load(m["blurred"]))
    da = (e["angle"] - m["theta"] + 90.0) % 180.0 - 90.0
    assert abs(da) <= 3.0 and abs(e["length"] - m["length"]) <= 1.5


def test_non_square_image():
    f = load("parrots_sharp.png")[:, :400]
    g = np.real(np.fft.ifft2(np.fft.fft2(f) * blur.otf(15, 30, f.shape)))
    e = P.estimate_blur(g)
    assert abs(e["angle"] - 30) <= 3 and abs(e["length"] - 15) <= 1.5
    out, _ = P.kuv_guard(g, e["length"], e["angle"], e["radon_conf"], e["peak_margin"])
    w = P.wiener_auto(g, e["length"], e["angle"])
    assert out.shape == w.shape == g.shape


def test_my_method_improves_motion_samples_on_average():
    gains = []
    for m in MOTION:
        g, f = load(m["blurred"]), load(m["sharp"])
        e = P.estimate_blur(g)
        out, _ = P.kuv_guard(g, e["length"], e["angle"], e["radon_conf"], e["peak_margin"])
        gains.append(P.quality(f, out)[0] - P.quality(f, g)[0])
    assert np.mean(gains) > 0


def test_manual_filters():
    g = load("cameraman_blurred.png")
    assert P.wiener_manual(g, 10, 110, 1e-2).shape == g.shape
    assert P.kuv_manual(g, 1, 0).shape == g.shape          # L = 1: identity PSF


@pytest.mark.skipif(not deblurgan_v2.status()[0], reason="PyTorch or DeblurGAN-v2 weights not available")
def test_deblurgan_runs():
    model = deblurgan_v2.load_model()
    g = load("cameraman_blurred.png")[:100, :150]
    out = deblurgan_v2.deblur_gray(model, g)
    assert out.shape == g.shape and 0.0 <= out.min() and out.max() <= 1.0


def test_deblurgan_status_without_weights(monkeypatch):
    monkeypatch.setattr(deblurgan_v2, "WEIGHTS", os.path.join(APP, "no_such_file.h5"))
    ok, msg = deblurgan_v2.status()
    assert not ok and msg


@pytest.mark.parametrize("index", range(len(META)), ids=[m["name"] for m in META])
def test_page_runs_on_every_sample(index):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(os.path.join(APP, "app.py"), default_timeout=180)
    at.run()
    assert not at.exception
    at.selectbox[0].select(META[index]["title"]).run()
    at.button[0].click().run()
    assert not at.exception
    labels = [m.label for m in at.metric]
    assert "Blur angle θ" in labels and "Blur length L" in labels and "Confidence" in labels
    text = " ".join(md.value for md in at.markdown)
    for title in ("Blurred input", "Wiener (estimated PSF + auto K)", "K(u,v) + guard (my method)",
                  "DeblurGAN-v2 (pretrained)"):
        assert title in text
    assert "PSNR" in text and "SSIM" in text


def _run_sample(at, index=0):
    at.run()
    at.selectbox[0].select(META[index]["title"]).run()
    at.button[0].click().run()
    return at


def test_manual_sliders_update_restoration():
    from streamlit.testing.v1 import AppTest

    at = _run_sample(AppTest.from_file(os.path.join(APP, "app.py"), default_timeout=180))
    before = [md.value for md in at.markdown if md.value.startswith("PSNR")]
    at.slider[1].set_value(30.0).run()          # length slider
    after = [md.value for md in at.markdown if md.value.startswith("PSNR")]
    assert not at.exception and len(at.slider) == 3
    assert before[:4] == after[:4] and before[4:] != after[4:]


def test_page_without_weights(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(deblurgan_v2, "WEIGHTS", os.path.join(APP, "no_such_file.h5"))
    at = _run_sample(AppTest.from_file(os.path.join(APP, "app.py"), default_timeout=180))
    assert not at.exception
    assert any("Unavailable" in i.value for i in at.info)
