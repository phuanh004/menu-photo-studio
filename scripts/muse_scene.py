#!/usr/bin/env python3
"""Plan and check one Muse scene generation. The image tool itself is not callable
from a script, so this only prepares the exact request and checks the saved file.
See skills/food-photo/muse.md for the tool steps. Refuses unless the job's
'generate' gate is approved."""
import argparse, json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from PIL import Image  # noqa: E402
from foodphoto import gates  # noqa: E402

# Muse image tool limits, learned from its size setting: exact pixels only,
# no aspect-ratio picker. Sides round to a multiple of 16.
MIN_PIXELS, MAX_PIXELS, MULTIPLE, MAX_RATIO = 262_144, 4_608_000, 16, 4
EXT = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP", ".gif": "GIF", ".bmp": "BMP"}


def upright_size(path):
    """Pixel size as displayed, so an EXIF-rotated photo plans the right frame."""
    with Image.open(path) as im:
        w, h = im.size
        try:
            orientation = im.getexif().get(274, 1)
        except Exception:
            orientation = 1
    return (h, w) if orientation in (5, 6, 7, 8) else (w, h)


def plan_size(w, h):
    """Largest exact size the tool accepts at this frame shape, or None if the
    shape itself is outside the tool's long-to-short limit."""
    if max(w, h) > MAX_RATIO * min(w, h):
        return None
    scale = min(1.0, math.sqrt(MAX_PIXELS / (w * h)))
    if w * h * scale * scale < MIN_PIXELS:
        scale = math.sqrt(MIN_PIXELS / (w * h))
    size = [max(MULTIPLE, round(v * scale / MULTIPLE) * MULTIPLE) for v in (w, h)]
    while size[0] * size[1] > MAX_PIXELS:  # rounding up can cross the cap
        size[size.index(max(size))] -= MULTIPLE
    return size


def image_info(path):
    """Real bytes, format and size. A renamed text file or a truncated image fails."""
    path = Path(path)
    info = {"file": path.name, "bytes": path.stat().st_size if path.exists() else 0,
            "format": None, "size": None, "decodes": False}
    if not path.exists() or info["bytes"] == 0:
        return info
    try:
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            im.load()
            info.update(format=im.format, size=list(upright_size(path)), decodes=True)
    except Exception:
        pass
    return info


def _label(job, name):
    try:
        return str((job / name).relative_to(ROOT))
    except ValueError:
        return name


def plan(job):
    gates.require(job, "generate")
    photo = upright_size(job / "photo")
    size = plan_size(*photo)
    return {
        "job": job.name,
        "attach_only": _label(job, "photo"),
        "prompt_file": _label(job, "prompt.md"),
        "photo_size": list(photo),
        "exact_output_size": size,
        "exact_size_possible": size is not None,
        "tool": ["one call per generate approval; no retry without a new approval",
                 "no aspect-ratio picker: set the exact pixel size above",
                 "the result may come back as WebP; save it untouched at original size",
                 "it is a generative redraw, not a pixel edit: the real food goes back on in compose"],
    }


def check(job, image):
    gates.require(job, "generate")
    photo = upright_size(job / "photo")
    info, size = image_info(image), plan_size(*photo)
    gen = info["size"]
    ratio_diff = None if not gen else round(abs((gen[0] / gen[1]) / (photo[0] / photo[1]) - 1) * 100, 2)
    orient = lambda s: "portrait" if s[1] > s[0] else "landscape" if s[0] > s[1] else "square"  # noqa: E731
    suffix = Path(image).suffix.lower()
    checks = {
        "real image that decodes": info["decodes"],
        "format matches extension": suffix not in EXT or EXT[suffix] == info["format"],
        "orientation matches photo": bool(gen) and orient(gen) == orient(photo),
        "frame shape within 1% of photo": ratio_diff is not None and ratio_diff <= 1,
    }
    return {"job": job.name, "image": info, "photo_size": list(photo), "planned_size": size,
            "frame_shape_diff_pct": ratio_diff,
            "size_note": None if gen in (None, size) else "right shape matters more than size; compose scales it",
            "checks": {k: "pass" if v else "FAIL" for k, v in checks.items()},
            "verdict": "pass" if all(checks.values()) else "FAIL: show the human, do not retry on the same approval"}


def resolve_job(arg):
    path = Path(arg)
    return path if path.is_dir() else ROOT / "jobs" / arg


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "check"):
        p = sub.add_parser(name)
        p.add_argument("job")
        if name == "check":
            p.add_argument("image")
    a = ap.parse_args(argv)
    job = resolve_job(a.job)
    report = plan(job) if a.cmd == "plan" else check(job, a.image)
    print(json.dumps(report, indent=2))
    return 0 if a.cmd == "plan" or report["verdict"] == "pass" else 4


if __name__ == "__main__":
    sys.exit(main())
