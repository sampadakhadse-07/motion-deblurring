"""Screenshots of the web application with Cameraman (slide 20 of the presentation).

    streamlit run app.py --server.port 8599                 (from web_application/, in another terminal)
    python scripts/capture_screenshots.py [--url http://localhost:8599]

Needs the optional packages playwright (pip install playwright) and Microsoft Edge (headless).
Writes figures/s20_webapp_upload_crop.png, figures/s20_webapp_results_crop.png and
figures/s20_webapp.json (the values shown on the page: estimate, PSNR, SSIM, times).
"""
import argparse
import json
import os
import re

from playwright.sync_api import sync_playwright

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(APP, "figures")
DATA = FIG
SAMPLE = os.path.join(APP, "samples", "cameraman_blurred.png")
UPLOAD_CROP = (120, 200, 2880, 1500)        # title, input selector, file, Run button and preview


def wait_idle(page):
    page.wait_for_timeout(1500)
    page.wait_for_function("() => !document.querySelector('[data-testid=\"stStatusWidget\"]')", timeout=180000)
    page.wait_for_timeout(1000)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8599")
    url = ap.parse_args().url
    os.makedirs(FIG, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page(viewport={"width": 1500, "height": 950}, device_scale_factor=2)

        # 1. upload step
        page.goto(url)
        page.wait_for_selector("text=Blind Motion Deblurring", timeout=120000)
        wait_idle(page)
        page.get_by_text("Upload an image").click()
        wait_idle(page)
        page.set_input_files("input[type=file]", os.path.abspath(SAMPLE))
        page.wait_for_selector("text=Input (", timeout=60000)
        wait_idle(page)
        up = os.path.join(FIG, "s20_webapp_upload.png")
        page.screenshot(path=up, full_page=False)

        # 2. results with the Cameraman demo image (sharp original known: PSNR and SSIM shown)
        page.goto(url)
        page.wait_for_selector("text=Blind Motion Deblurring", timeout=120000)
        wait_idle(page)
        page.locator("[data-testid=stSelectbox]").click()
        page.get_by_role("option", name=re.compile("Cameraman")).click()
        wait_idle(page)
        page.get_by_role("button", name="Run").click()
        page.wait_for_selector("text=Results", timeout=300000)
        wait_idle(page)
        page.wait_for_selector("text=Processing time", timeout=300000)
        wait_idle(page)
        top = page.get_by_text("Blur estimate", exact=True).bounding_box()
        bottom = page.get_by_text("Manual adjustment").bounding_box()
        page.set_viewport_size({"width": 1500, "height": int(bottom["y"] + bottom["height"] + 40)})
        wait_idle(page)
        top = page.get_by_text("Blur estimate", exact=True).bounding_box()
        bottom = page.get_by_text("Manual adjustment").bounding_box()
        clip = dict(x=0, y=max(top["y"] - 20, 0), width=1500, height=bottom["y"] - top["y"] + 10)
        page.screenshot(path=os.path.join(FIG, "s20_webapp_results_crop.png"), clip=clip)
        text = page.inner_text("body")
        browser.close()

    from PIL import Image
    Image.open(up).crop(UPLOAD_CROP).save(os.path.join(FIG, "s20_webapp_upload_crop.png"))
    os.remove(up)
    psnr = re.findall(r"PSNR ([\d.]+) dB · SSIM ([\d.]+)", text)
    times = re.findall(r"Processing time: ([\d.]+ m?s)", text)
    info = dict(sample=os.path.basename(SAMPLE),
                psnr_ssim=[dict(psnr=float(a), ssim=float(b)) for a, b in psnr], times=times)
    m = re.search(r"Blur angle θ\s*([\d.]+)°", text)
    info["est_theta"] = float(m.group(1)) if m else None
    m = re.search(r"Blur length L\s*([\d.]+) px", text)
    info["est_L"] = float(m.group(1)) if m else None
    with open(os.path.join(DATA, "s20_webapp.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=2, ensure_ascii=False)
    print(json.dumps({k: v for k, v in info.items() if k != "page_text"}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
