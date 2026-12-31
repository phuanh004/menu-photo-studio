"""Render a photo stage by stage, in strips so a 36 MP file fits in a small VM."""
import cv2, numpy as np
from . import color

STAGES = ["tone", "color", "background", "light", "sharpen"]
LUMA = np.float32([.2126, .7152, .0722])
PAD, STRIP = 160, 768

def _strip(x, m, cubes, look, stages, sc):
    mm = m[..., None]
    c = mm * color.apply(cubes[0], x) + (1 - mm) * color.apply(cubes[1], x)
    blur = lambda y, s: cv2.GaussianBlur(y, (0, 0), s)
    Y = blur(c @ LUMA, max(1, 12 * sc))
    hi, lo = color.smooth(Y, .72, .95) * m, (1 - color.smooth(Y, .03, .22)) * m
    if "light" in stages:
        p = look["light"]
        c = c * (1 - p["highlight"] * hi[..., None])
        c = c + (p["shadow"] * lo * (1 - .4 * lo))[..., None] * np.float32([1, .92, .8])
    sh = m * (1 - hi) * color.smooth(Y, .03, .15)
    if "sharpen" in stages:
        p, y = look["sharpen"], c @ LUMA
        fine = y - blur(y, max(.6, 2.2 * sc))
        fine = np.sign(fine) * np.maximum(np.abs(fine) - p["grain_threshold"], 0)
        d = fine * p["fine"] + (y - blur(y, max(3, 28 * sc))) * p["local"]
        c = c + (np.clip(d, -.06, .06) * sh)[..., None]
    return c, hi, lo, sh

def render(rgb, mask, look, stages=STAGES, masks=False):
    H, W = rgb.shape[:2]
    cubes, sc = color.cubes(look, stages), max(H, W) / 6000
    out = np.empty_like(rgb)
    extra = {k: np.empty((H, W), np.uint8) for k in ("highlight", "shadow", "sharpen")} if masks else {}
    for y in range(0, H, STRIP):
        a, b = max(0, y - PAD), min(H, y + STRIP + PAD)
        e = min(H, y + STRIP)
        res = _strip(rgb[a:b], mask[a:b].astype(np.float32) / 255, cubes, look, stages, sc)
        cut = slice(y - a, e - a)
        out[y:e] = (np.clip(res[0][cut], 0, 1) * 255 + .5).astype(np.uint8)
        for k, v in zip(extra, res[1:]):
            extra[k][y:e] = (v[cut] * 255).astype(np.uint8)
    return (out, extra) if masks else out
