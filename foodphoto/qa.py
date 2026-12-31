"""Side-by-side sheets and pass/fail numbers."""
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from .images import lab

def fit(a, h): return cv2.resize(a, (round(a.shape[1] * h / a.shape[0]), h), interpolation=cv2.INTER_AREA)

def sheet(items, height=900):
    font = ImageFont.load_default(24)
    ims = [(t, fit(a, height)) for t, a in items]
    s = Image.new("RGB", (sum(a.shape[1] for _, a in ims) + 12 * (len(ims) - 1), height + 40), (24, 24, 24))
    d, x = ImageDraw.Draw(s), 0
    for t, a in ims:
        s.paste(Image.fromarray(a), (x, 40)); d.text((x + 6, 6), t, font=font, fill="white"); x += a.shape[1] + 12
    return np.asarray(s)

def tint(rgb, m, col):
    w = m[..., None].astype(np.float32) / 255 * .6
    return (rgb * (1 - w) + np.float32(col) * w).astype(np.uint8)

def cutout(rgb, m):
    w = m[..., None].astype(np.float32) / 255
    return (rgb * w + np.float32([255, 0, 255]) * (1 - w)).astype(np.uint8)

def crops(before, after, mask, size=500):
    """100% crops at the three most detailed food spots."""
    s = 400 / max(mask.shape)
    g = cv2.resize(cv2.cvtColor(before, cv2.COLOR_RGB2GRAY), None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype(np.float32)
    m = cv2.resize(mask, g.shape[::-1], interpolation=cv2.INTER_AREA) > 200
    k = max(3, int(size * s))
    e = cv2.blur(np.abs(cv2.Laplacian(g, cv2.CV_32F)) * m, (k, k)); H, W = mask.shape; out = []
    e[~m] = 0
    for i in range(3):
        if e.max() <= 0: break
        y, x = np.unravel_index(e.argmax(), e.shape)
        e[max(0, y - k):y + k, max(0, x - k):x + k] = 0
        Y, X = [int(np.clip(v / s - size / 2, 0, max(0, n - size))) for v, n in ((y, H), (x, W))]
        out += [(f"{i + 1} before", before[Y:Y + size, X:X + size]), (f"{i + 1} after", after[Y:Y + size, X:X + size])]
    return sheet(out, size)

CUT_LIMIT = 7  # good masks scored 0 to 3, sliced ones 10 to 22

def cut_through(rgb, mask, edge=1000):
    """Share of the mask outline with no real edge under it, in percent. High means it slices through food or keeps background."""
    k = edge / max(mask.shape); size = (round(mask.shape[1] * k), round(mask.shape[0] * k))
    m = (cv2.resize(mask, size, interpolation=cv2.INTER_AREA) > 127).astype(np.uint8)
    found = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    if not found: return 100.0
    x, y = max(found, key=cv2.contourArea)[:, 0].T
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    d = cv2.GaussianBlur(d, (0, 0), 3); nx, ny = cv2.Sobel(d, cv2.CV_32F, 1, 0)[y, x], cv2.Sobel(d, cv2.CV_32F, 0, 1)[y, x]
    n = np.hypot(nx, ny) + 1e-6; color = cv2.GaussianBlur(lab(cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)), (0, 0), 1.5)
    at = lambda t: cv2.remap(color, (x + t * nx / n).astype(np.float32)[None], (y + t * ny / n).astype(np.float32)[None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0]
    step = np.linalg.norm(at(6) - at(-6), axis=1)[(x > 8) & (y > 8) & (x < size[0] - 9) & (y < size[1] - 9)]
    if len(step) < 50: return 100.0
    return round(100 * float((cv2.blur(step[None].astype(np.float32), (15, 1))[0] < 9).mean()), 1)

def region(rgb, m):
    p = lab(rgb)[m]; C, h = np.hypot(p[:, 1], p[:, 2]), np.degrees(np.arctan2(p[:, 2], p[:, 1])) % 360
    green, white = (h > 95) & (h < 150) & (C > 15), (p[:, 0] > 80) & (C < 30)
    med = lambda v: round(float(np.median(v)), 1) if len(v) > 50 else None
    return {"L": med(p[:, 0]), "a": med(p[:, 1]), "b": med(p[:, 2]), "chroma": round(float(C.mean()), 1),
            "green_hue": med(h[green]), "white_b": med(p[white, 2]), "clipped_pct": round(100 * float((rgb[m].min(-1) >= 254).mean()), 2)}

def grain(before, after, mask):
    """High-frequency noise after / before, on the smoothest food."""
    hp = lambda a: (lambda g: g - cv2.GaussianBlur(g, (0, 0), 1.5))(cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32))
    a, b = hp(before), hp(after); v = cv2.blur(a * a, (31, 31)); ok = mask > 250
    if ok.sum() < 1000: return None
    k = ok & (v <= np.percentile(v[ok], 20)) & (v > 1e-3)
    return round(float(b[k].std() / (a[k].std() + 1e-6)), 2) if k.sum() > 500 else None

def report(before, after, mask):
    s = min(1, 1500 / max(mask.shape))
    b, a = [cv2.resize(x, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) for x in (before, after)]
    m = cv2.resize(mask, b.shape[1::-1], interpolation=cv2.INTER_AREA)
    H, W = mask.shape; c = np.s_[H // 4:H // 4 + min(H // 2, 2000), W // 4:W // 4 + min(W // 2, 2000)]
    fb, fa, g = region(b, m > 200), region(a, m > 200), grain(before[c], after[c], mask[c])
    back = region(a, m < 20) if (m < 20).mean() > .02 else None
    between = lambda v, lo, hi: None if v is None else lo <= v <= hi
    checks = {"same size": before.shape == after.shape,
              "food brightness moved 8 L or less": abs(fa["L"] - fb["L"]) <= 8,
              "new clipping 0.5% or less": fa["clipped_pct"] - fb["clipped_pct"] <= .5,
              "whites cream, not blue or yellow (b 0 to 18)": between(fa["white_b"], 0, 18),
              "greens fresh (hue 98 to 122)": between(fa["green_hue"], 98, 122),
              "background dark (L 20 or less)": between(back and back["L"], 0, 20),
              "grain not raised over 1.6x": between(g, 0, 1.6)}
    name = lambda v: "not read" if v is None else "pass" if v else "FAIL"
    return {"food_before": fb, "food_after": fa, "background_after": back, "grain_ratio": g, "checks": {k: name(v) for k, v in checks.items()}}
