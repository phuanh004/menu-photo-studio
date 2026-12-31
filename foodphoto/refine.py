"""Last step: clean food edges. With a generated scene the thin rim comes from it; without one, old background color is removed."""
import cv2, numpy as np
from .color import smooth
from .images import lab
from .masks import _points
from .render import STRIP

def _spread(x, w, s):
    """Average color of the known pixels, carried into the unknown ones."""
    num, den = np.zeros_like(x), np.zeros(x.shape[:2], np.float32)
    for k, gain in ((s, 1), (3 * s, 1e-3)):
        num += gain * cv2.GaussianBlur(x * w[..., None], (0, 0), k); den += gain * cv2.GaussianBlur(w, (0, 0), k)
    return num / (den[..., None] + 1e-9)

def touch_up(mask, cut=(), keep=()):
    """Polygons the agent adds after looking at the edge."""
    mask = mask.copy(); H, W = mask.shape
    for polys, v in ((cut, 0), (keep, 255)):
        for q in polys: cv2.fillPoly(mask, [_points(q, W, H)], v)
    return mask

def matte(rgb, mask, edge=1500):
    """Soft alpha and an edge-cleaned photo, for a photo that keeps its own background.
    Edge colors are estimated small and applied full size, so big photos stay fast."""
    H, W = mask.shape; k = min(1, edge / max(H, W)); size = (round(W * k), round(H * k)); r = max(4, round(max(size) * .004))
    x, m = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA).astype(np.float32) / 255, cv2.resize(mask, size, interpolation=cv2.INTER_AREA)
    solid = (m > 127).astype(np.uint8); ball = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    core, wide = cv2.erode(solid, ball), cv2.dilate(solid, ball)
    F, B = _spread(x, core.astype(np.float32), 1.5 * r), _spread(x, 1 - wide.astype(np.float32), 1.5 * r)
    p = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), r / 2.5)
    alpha, clean = np.where(mask > 127, 255, 0).astype(np.uint8), rgb.copy()
    def part(a, y, b):
        """Rows y to b of a small field, at full size."""
        t = np.float32([[1 / k, 0, .5 / k - .5], [0, 1 / k, .5 / k - .5 - y]])
        return cv2.warpAffine(a, t, (W, b - y), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    band_small = ((wide > 0) & (core == 0)).astype(np.float32)
    for y in range(0, H, STRIP):
        b = min(H, y + STRIP); band = part(band_small, y, b) > .5
        if not band.any(): continue
        z = rgb[y:b][band].astype(np.float32) / 255; f, g, q = part(F, y, b)[band], part(B, y, b)[band], part(p, y, b)[band]
        d = f - g; n = (d * d).sum(-1); sure = smooth(np.sqrt(n), .08, .3)
        a = sure * np.clip(((z - g) * d).sum(-1) / (n + 1e-4), 0, 1) + (1 - sure) * smooth(q, .25, .75)
        a = np.clip(a, smooth(q, .55, .95), smooth(q, .08, .5))[:, None]
        c = np.clip((z - (1 - a) * g) / np.maximum(a, .2), 0, 1); t = (1 - a) * .8
        alpha[y:b][band] = (a[:, 0] * 255 + .5).astype(np.uint8); clean[y:b][band] = (((c * (1 - t) + f * t) * a + z * (1 - a)) * 255 + .5).astype(np.uint8)
    return cv2.GaussianBlur(alpha, (0, 0), max(.6, r / k / 9)), clean

def settle(food, mask, scene, edge=1000):
    """Nudge the scene locally so its own dish lands exactly on the real one."""
    H, W = mask.shape; k = min(1, edge / max(H, W)); size = (round(W * k), round(H * k))
    f, g, m = [cv2.resize(a, size, interpolation=cv2.INTER_AREA) for a in (food, scene, mask)]
    gray = lambda a: cv2.createCLAHE(2, (8, 8)).apply(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY))
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    flow, back = dis.calc(gray(f), gray(g), None), dis.calc(gray(g), gray(f), None)
    v, u = np.mgrid[0:size[1], 0:size[0]].astype(np.float32)
    round_trip = np.linalg.norm(flow + cv2.remap(back, u + flow[..., 0], v + flow[..., 1], cv2.INTER_LINEAR), axis=-1)
    inside = cv2.erode(m, np.ones((15, 15), np.uint8)) > 200
    ok = inside & (round_trip < 1) & (np.linalg.norm(flow, axis=-1) < .025 * edge)
    if ok.mean() < .02: return scene
    flow = _spread(np.dstack([flow, flow[..., :1]]).astype(np.float32), ok.astype(np.float32), edge * .025)[..., :2]
    flow = cv2.resize(flow, (W, H)) / k
    out = np.empty_like(scene)
    for y in range(0, H, STRIP):
        b = min(H, y + STRIP); yy, xx = np.mgrid[y:b, 0:W].astype(np.float32)
        out[y:b] = cv2.remap(scene, xx + flow[y:b, :, 0], yy + flow[y:b, :, 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return out

def rim(food, mask, scene, edge=1000, width=.006, reach=.035):
    """Alpha for the real food: the thin outer rim, and anything near it the scene does not have, comes from the scene."""
    H, W = mask.shape; k = min(1, edge / max(H, W)); size = (round(W * k), round(H * k))
    f, g, m = [cv2.resize(a, size, interpolation=cv2.INTER_AREA) for a in (food, scene, mask)]
    depth = cv2.distanceTransform(cv2.copyMakeBorder((m > 127).astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_REPLICATE), cv2.DIST_L2, 5)[1:-1, 1:-1]
    n = max(size); a = smooth(depth, width * n * .4, width * n * 1.6)
    blur = lambda v: cv2.GaussianBlur(lab(v), (0, 0), 3)
    d = blur(f) - blur(g); d -= np.median(d[m > 200], 0)
    odd = smooth(np.linalg.norm(d * [.7, 1, 1], axis=-1), 18, 34) * (1 - smooth(depth, reach * n * .6, reach * n))
    a = cv2.GaussianBlur((a * (1 - odd)).astype(np.float32), (0, 0), 1.2)
    return (cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR).clip(0, 1) * 255).astype(np.uint8)

def blend(food, back, alpha):
    out = np.empty_like(back)
    for y in range(0, len(out), STRIP):
        q = alpha[y:y + STRIP, :, None].astype(np.float32) / 255
        out[y:y + STRIP] = (food[y:y + STRIP] * q + back[y:y + STRIP] * (1 - q) + .5).astype(np.uint8)
    return out

def edge_spots(alpha, count=8, size=260):
    """Boxes spread evenly around the food edge, for 100% before and after crops."""
    cs, _ = cv2.findContours((alpha > 127).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0]; H, W = alpha.shape
    return [(int(np.clip(x - size / 2, 0, max(0, W - size))), int(np.clip(y - size / 2, 0, max(0, H - size)))) for x, y in c[np.linspace(0, len(c), count, endpoint=False).astype(int)]]
