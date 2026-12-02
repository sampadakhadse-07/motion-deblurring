"""DeblurGAN-v2 (FPN-MobileNet generator) used as a learned comparison method.

The network code in fpn_mobilenet.py and mobilenet_v2.py is taken from the
authors' repository (Kupyn et al., ICCV 2019; BSD licence, see LICENSE).
This module only builds the generator, loads the pretrained weights and runs
inference in the same way as the authors' predict.py:

- input RGB uint8 scaled to [-1, 1];
- zero padding at the bottom and right to the next multiple of 32 above the size;
- the generator in training mode, so that the normalisation layers use the
  statistics of the image itself (as in the original predict.py);
- output mapped back to [0, 255] and cropped.

A grayscale image is given to the network as three identical channels, and the
output is converted back to grayscale with the ITU-R 601 luma weights.
"""
import functools
import os
import warnings

import numpy as np

WEIGHTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "weights", "fpn_mobilenet.h5")


def status():
    """(available, message). Available only if PyTorch and the weights file are both present."""
    try:
        import torch  # noqa: F401
    except Exception:
        return False, "PyTorch is not installed."
    if not os.path.isfile(WEIGHTS):
        return False, "The weights file is missing (run scripts/download_weights.py)."
    return True, ""


def load_model(weights=WEIGHTS):
    """Build the FPN-MobileNet generator and load the pretrained weights (CPU)."""
    import torch
    import torch.nn as nn

    from .fpn_mobilenet import FPNMobileNet

    norm_layer = functools.partial(nn.InstanceNorm2d, affine=False, track_running_stats=True)
    model = FPNMobileNet(norm_layer=norm_layer, pretrained=False)
    ckpt = torch.load(weights, map_location="cpu", weights_only=False)
    state = ckpt["model"] if isinstance(ckpt, dict) and "model" in ckpt else ckpt
    state = {(k[7:] if k.startswith("module.") else k): v for k, v in state.items()}
    model.load_state_dict(state, strict=True)
    model.train(True)
    return model


def deblur_gray(model, g):
    """Restore a grayscale image g (float, [0, 1]); returns a float image in [0, 1]."""
    import torch

    u8 = np.round(np.clip(g, 0.0, 1.0) * 255.0).astype(np.uint8)
    x = np.repeat(u8[:, :, None], 3, axis=2).astype(np.float32) / 127.5 - 1.0
    h, w, _ = x.shape
    hp, wp = (h // 32 + 1) * 32, (w // 32 + 1) * 32
    x = np.pad(x, ((0, hp - h), (0, wp - w), (0, 0)), mode="constant", constant_values=0)
    t = torch.from_numpy(np.ascontiguousarray(x.transpose(2, 0, 1)[None]))
    with torch.no_grad(), warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        y = model(t)
    y = y[0].cpu().float().numpy().transpose(1, 2, 0)
    y = ((y + 1.0) / 2.0 * 255.0).astype(np.uint8)[:h, :w, :].astype(float)
    gray = 0.299 * y[..., 0] + 0.587 * y[..., 1] + 0.114 * y[..., 2]
    return np.clip(gray / 255.0, 0.0, 1.0)
