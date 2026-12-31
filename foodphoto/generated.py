"""Line a generated image up with the original, find changed food, and put the real food back on it."""
import cv2, numpy as np
from .images import lab
from .refine import blend, rim, settle

def _gray(rgb): return cv2.createCLAHE(2, (8, 8)).apply(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY))

def _shrink(a, edge=1200):
    s = min(1, edge / max(a.shape[:2]))
    return cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), s

def align(original, mask, gen):
    """Fit original -> generated from food features. Returns (M, S): M may bend to match, S only moves, turns and scales."""
    o, so = _shrink(original); g, sg = _shrink(gen)
    m = cv2.resize(mask, o.shape[1::-1], interpolation=cv2.INTER_AREA)
    sift = cv2.SIFT_create(6000)
    ka, da = sift.detectAndCompute(_gray(o), (m > 200).astype(np.uint8)); kb, db = sift.detectAndCompute(_gray(g), None)
    if da is None or db is None or len(kb) < 2: return None, {"inliers": 0}
    good = [p[0] for p in cv2.BFMatcher().knnMatch(da, db, k=2) if len(p) == 2 and p[0].distance < .75 * p[1].distance]
    if len(good) < 12: return None, {"inliers": len(good)}
    A, B = np.float32([ka[i.queryIdx].pt for i in good]), np.float32([kb[i.trainIdx].pt for i in good])
    cv2.setRNGSeed(1)
    M, ok = cv2.estimateAffinePartial2D(A, B, method=cv2.RANSAC, ransacReprojThreshold=4)
    n = 0 if M is None else int(ok.sum())
    if n < 25: return None, {"inliers": n}
    M = S = np.vstack([M, [0, 0, 1]]); bend = 0
    P, okp = cv2.findHomography(A, B, cv2.RANSAC, 3)
    if P is not None and okp.sum() >= n:
        h, w = o.shape[:2]; box = np.float32([[[0, 0]], [[w, 0]], [[w, h]], [[0, h]]])
        b = float(np.abs(cv2.perspectiveTransform(box, P) - cv2.perspectiveTransform(box, M)).max() / max(g.shape[:2]))
        if b < .2: M, n, bend = P, int(okp.sum()), b
    M, S = [np.diag([1 / sg, 1 / sg, 1]) @ X @ np.diag([so, so, 1]) for X in (M, S)]
    return (M, S), {"inliers": n, "inlier_share": round(n / len(good), 2), "scale": round(float(np.hypot(*S[:2, 0])), 3), "bend_pct": round(100 * bend, 1)}

def drift(original, mask, gen, fit, cells=16):
    """Structure match per grid cell (1 = same). Low cells are food that was redrawn, moved or removed."""
    g, sg = _shrink(gen, 1000); h, w = g.shape[:2]
    T = np.diag([sg, sg, 1]) @ fit[0]
    s = np.hypot(*T[:2, 0])
    o = cv2.GaussianBlur(original, (0, 0), max(.5, .4 / s)) if s < 1 else original
    o = cv2.warpPerspective(o, T, (w, h)); m = cv2.warpPerspective(mask, T, (w, h))
    a, b = [cv2.GaussianBlur(_gray(x).astype(np.float32), (0, 0), 2) for x in (o, g)]
    def grad(x): return cv2.Sobel(x, cv2.CV_32F, 1, 0), cv2.Sobel(x, cv2.CV_32F, 0, 1)
    (ax, ay), (bx, by) = grad(a), grad(b)
    size, low, scores = max(h, w) / cells, [], []
    for r in range(int(np.ceil(h / size))):
        for c in range(int(np.ceil(w / size))):
            k = np.s_[int(r * size):int((r + 1) * size), int(c * size):int((c + 1) * size)]
            if (m[k] > 200).mean() < .6: continue
            num = (ax[k] * bx[k] + ay[k] * by[k]).sum()
            v = float(num / (np.sqrt((ax[k] ** 2 + ay[k] ** 2).sum() * (bx[k] ** 2 + by[k] ** 2).sum()) + 1e-6))
            scores.append(v)
            if v < .5: low.append((r, c, v))
    la, lb, inside = lab(o), lab(g), m > 200
    shift = [round(float(np.median(lb[..., i][inside]) - np.median(la[..., i][inside])), 1) for i in range(3)]
    view = np.hstack([o, g]).copy()
    for r, c, _ in low:
        for x0 in (0, w): cv2.rectangle(view, (int(c * size) + x0, int(r * size)), (int((c + 1) * size) + x0, int((r + 1) * size)), (255, 0, 0), 3)
    s = np.array(scores) if scores else np.zeros(1)
    return {"match_median": round(float(np.median(s)), 2), "match_p10": round(float(np.percentile(s, 10)), 2),
            "changed_cells_pct": round(100 * len(low) / max(1, len(scores)), 1), "food_shift_lab": shift}, view

def extras(reference, mask, gen, fit):
    """Things that should not be in the scene: food copied from the reference, or clutter around the dish."""
    _, copied = align(reference, np.full(reference.shape[:2], 255, np.uint8), gen)
    g, sg = _shrink(gen, 800); h, w = g.shape[:2]
    food = cv2.warpPerspective(mask, np.diag([sg, sg, 1]) @ fit[0], (w, h))
    around = cv2.dilate(food, np.ones((41, 41), np.uint8)) < 20
    bright = lab(cv2.GaussianBlur(g, (0, 0), 2))[..., 0] > 45
    return {"reference_points": copied["inliers"], "clutter_pct": round(100 * float((bright & around).sum() / max(1, around.sum())), 1)}

def _trim(out, valid, food):
    """Cut edges the bent scene does not cover, but never into the food."""
    ys, xs = np.where(food > 20); t, b, l, r = 0, out.shape[0], 0, out.shape[1]
    bad = lambda v: (v < 255).mean() > .03
    while t < ys.min() and bad(valid[t, l:r]): t += 1
    while b - 1 > ys.max() and bad(valid[b - 1, l:r]): b -= 1
    while l < xs.min() and bad(valid[t:b, l]): l += 1
    while r - 1 > xs.max() and bad(valid[t:b, r - 1]): r -= 1
    return out[t:b, l:r]

def composite(graded, mask, gen, fit, max_edge=6200, refine=False):
    """Real graded food at native size. The scene bends to fit the food, never the other way round."""
    M, S = fit
    k = min(1 / np.hypot(*S[:2, 0]), max_edge / max(gen.shape[:2]))
    W, H = round(gen.shape[1] * k), round(gen.shape[0] * k)
    T = np.diag([k, k, 1]) @ S
    out = cv2.warpPerspective(gen, T @ np.linalg.inv(M), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    food = cv2.warpPerspective(graded, T, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    r = max(1, round(max(W, H) / 1500)); a = cv2.warpPerspective(mask, T, (W, H))
    core = cv2.GaussianBlur(cv2.erode(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)), (0, 0), r)
    valid = cv2.warpPerspective(np.full(gen.shape[:2], 255, np.uint8), T @ np.linalg.inv(M), (W, H))
    plain = _trim(blend(food, out, core), valid, a)
    if not refine: return plain
    out = settle(food, a, out)
    return _trim(blend(food, out, rim(food, a, out)), valid, a), plain, _trim(a, valid, a)
