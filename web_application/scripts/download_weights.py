"""Download the pretrained DeblurGAN-v2 weights (FPN-MobileNet, about 13.5 MB).

The weights are published by the DeblurGAN-v2 authors
(https://github.com/VITA-Group/DeblurGANv2) on Google Drive. The file is saved as
models/deblurgan_v2/weights/fpn_mobilenet.h5. The application also runs without
it; the DeblurGAN-v2 column is then shown as unavailable.

Usage (from the web_application folder):  python scripts/download_weights.py [--force]
"""
import argparse
import os
import re
import sys
import urllib.request
from http.cookiejar import CookieJar

FILE_ID = "1JhnT4BBeKBBSLqTo6UsJ13HeBXevarrU"   # fpn_mobilenet.h5, link from the authors' README
URL = "https://drive.google.com/uc?export=download&id=" + FILE_ID
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, "models", "deblurgan_v2", "weights", "fpn_mobilenet.h5")
MIN_BYTES = 10_000_000


def fetch(url, opener):
    with opener.open(urllib.request.Request(url)) as r:
        return r.headers.get("Content-Type", ""), r.read()


def main():
    ap = argparse.ArgumentParser(description="Download the DeblurGAN-v2 FPN-MobileNet weights.")
    ap.add_argument("--force", action="store_true", help="download again even if the file exists")
    args = ap.parse_args()
    if os.path.isfile(TARGET) and os.path.getsize(TARGET) >= MIN_BYTES and not args.force:
        print("Weights already present:", os.path.relpath(TARGET, ROOT))
        return 0

    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    ctype, data = fetch(URL, opener)
    if "text/html" in ctype:   # Google Drive asks for a confirmation for some files
        m = re.search(rb'name="confirm" value="([^"]+)"', data) or re.search(rb"confirm=([0-9A-Za-z_-]+)", data)
        uuid = re.search(rb'name="uuid" value="([^"]+)"', data)
        url = ("https://drive.usercontent.google.com/download?export=download&id=" + FILE_ID
               + ("&confirm=" + m.group(1).decode() if m else "&confirm=t")
               + ("&uuid=" + uuid.group(1).decode() if uuid else ""))
        ctype, data = fetch(url, opener)
    if len(data) < MIN_BYTES or "text/html" in ctype:
        print("Download failed. Please download fpn_mobilenet.h5 by hand from the DeblurGAN-v2 README and save it as")
        print("  " + os.path.relpath(TARGET, ROOT))
        return 1
    os.makedirs(os.path.dirname(TARGET), exist_ok=True)
    with open(TARGET, "wb") as fh:
        fh.write(data)
    print(f"Saved {len(data) / 1e6:.1f} MB to", os.path.relpath(TARGET, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
