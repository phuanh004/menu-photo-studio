"""Subject mask without Photoshop: rembg when installed, GrabCut inside rough shapes, polygon fixes by hand."""
import cv2, numpy as np
from PIL import Image

WORK = 1000

def _points(text, w, h):
    v = [float(t) for t in text.replace(";", ",").split(",")]
    return (np.array(v).reshape(-1, 2) * [w, h]).astype(np.int32)

def rembg_mask(rgb, model):
    from rembg import new_session, remove
    return np.asarray(remove(Image.fromarray(rgb), session=new_session(model), only_mask=True).convert("L"))

def _shape(text, w, h):
    """cx,cy,rx,ry is an ellipse; x,y;x,y;x,y is a polygon."""
    m = np.zeros((h, w), np.uint8)
    if ";" in text: return cv2.fillPoly(m, [_points(text, w, h)], 255)
    cx, cy, rx, ry = [float(v) for v in text.split(",")]
    return cv2.ellipse(m, (int(cx * w), int(cy * h)), (int(rx * w), int(ry * h)), 0, 0, 360, 255, -1)

def _inside(m, kernel):
    return cv2.erode(cv2.copyMakeBorder(m, 1, 1, 1, 1, cv2.BORDER_REPLICATE), kernel)[1:-1, 1:-1]

def grabcut_mask(rgb, shapes, seed=None, remove=()):
    h, w = rgb.shape[:2]
    g = np.full((h, w), cv2.GC_BGD, np.uint8)
    area = np.maximum.reduce([_shape(s, w, h) for s in shapes])
    ring = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(n * max(h, w)) + 1,) * 2)
    g[cv2.dilate(area, ring(.03)) > 0] = cv2.GC_PR_BGD
    g[area > 0] = cv2.GC_PR_FGD
    for s in shapes: g[_inside(_shape(s, w, h), ring(.035)) > 0] = cv2.GC_FGD
    if seed is not None: g[seed > 200] = cv2.GC_FGD
    for s in remove:  # sure background inside, real edge found near the outline
        cut = _shape(s, w, h)
        g[cut > 0] = cv2.GC_PR_BGD
        g[_inside(cut, ring(.012)) > 0] = cv2.GC_BGD
    cv2.setRNGSeed(1)
    cv2.grabCut(rgb[..., ::-1].copy(), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    m = np.where((g == cv2.GC_FGD) | (g == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    return cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, k), cv2.MORPH_OPEN, k)

def build(rgb, shapes=(), model=None, add=(), remove=()):
    H, W = rgb.shape[:2]
    s = min(1, WORK / max(H, W))
    small = cv2.resize(rgb, (round(W * s), round(H * s)), interpolation=cv2.INTER_AREA)
    if not (shapes or model): raise SystemExit("refused: give --shape, --rembg or --file")
    m = rembg_mask(small, model) if model else None
    if shapes: m = np.maximum(grabcut_mask(small, shapes, m, remove), 0)
    for polys, val in ((add, 255), (() if shapes else remove, 0)):
        for p in polys: cv2.fillPoly(m, [_points(p, small.shape[1], small.shape[0])], val)
    big = cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC)
    return cv2.GaussianBlur(big, (0, 0), max(.8, .6 / s))
