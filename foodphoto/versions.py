"""The four results side by side, with a recommendation per use. The person chooses."""
import json
import cv2, numpy as np
from . import color, generated, images

NAMES = {1: "graded", 2: "generated", 3: "generated-graded", 4: "hybrid"}
WHAT = {1: "real photo, color and light only", 2: "image tool result, untouched", 3: "generated image, food color pulled back to the real dish",
        4: "real food on the generated table, edges refined"}

def match_food(gen, graded, mask, fit):
    """Move the generated food toward the color of the real graded food. The table stays as it is."""
    H, W = gen.shape[:2]; m = cv2.warpPerspective(mask, fit[0], (W, H)); real = cv2.warpPerspective(graded, fit[0], (W, H))
    inside = cv2.erode(m, np.ones((9, 9), np.uint8)) > 200
    a, b = images.lab(gen), images.lab(real); q = [10, 50, 90]
    L = np.interp(a[..., 0], [0, *np.percentile(a[..., 0][inside], q), 100], [0, *np.percentile(b[..., 0][inside], q), 100])
    ab = a[..., 1:] + np.clip(np.median(b[inside][:, 1:], 0) - np.median(a[inside][:, 1:], 0), -10, 10)
    out = np.clip(color._join(L, ab[..., 0], ab[..., 1]), 0, 1) * 255
    w = cv2.GaussianBlur(m, (0, 0), max(1, max(H, W) / 700))[..., None].astype(np.float32) / 255
    return (out * w + gen * (1 - w) + .5).clip(0, 255).astype(np.uint8)

def build(job):
    """Writes out/versions/ and returns {number: path}."""
    d = job / "out/versions"; d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*.jpg"): old.unlink()
    path = lambda n: d / f"{n}-{NAMES[n]}.jpg"
    if not (job / "generated.png").exists():
        path(1).write_bytes((job / "out/refined.jpg").read_bytes()); return {1: path(1)}
    path(1).write_bytes((job / "out/graded.jpg").read_bytes()); path(4).write_bytes((job / "out/refined.jpg").read_bytes())
    x, g, graded = images.load(job / "photo"), images.load(job / "generated.png"), images.load(job / "out/graded.jpg")
    m = images.load_mask(job / "mask.png", x.shape); fit, _ = generated.align(x, m, g)
    images.save(path(2), g); images.save(path(3), match_food(g, graded, m, fit))
    return {n: path(n) for n in NAMES}

def advise(job, sizes):
    """(use, version, why) rows. Food people order from a menu must be the real food."""
    info = json.loads((job / "generated.json").read_text()) if (job / "generated.json").exists() else None
    checks = json.loads((job / "out/qa.json").read_text())["checks"] if (job / "out/qa.json").exists() else {}
    messy = checks.get("background dark (L 20 or less)") == "FAIL"
    if 4 not in sizes: return [("Everything", 1, "only version made" + ("; its background is still busy, a generated table would help" if messy else ""))]
    big = max(sizes[1]) >= 3000
    rows = [("Menu, delivery app", 4, "shows the real dish on a clean table"),
            ("Large print", 1 if big and not messy else 4, f"{max(sizes[1])} px of real detail" if big and not messy else "real food; check the size for the print shop"),
            ("Social post", 4, "real food with the poster look"),
            ("Mood board, layout draft", 3 if max(np.abs(info["food_shift_lab"])) > 3 else 2, "food is redrawn, so do not sell from it")]
    if info["bend_pct"] > 5: rows.append(("Careful", 4, f"tray was bent {info['bend_pct']}%, so the crop is tighter; compare with another scene"))
    return rows
