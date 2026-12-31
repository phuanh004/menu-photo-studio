#!/usr/bin/env python3
"""One evidence snapshot for a job: environment, gate states, settings, file
sizes and QA numbers, as JSON or a run-note skeleton. No photos, no gate
quotes, no machine paths, so it is safe to paste into chat."""
import argparse, importlib.util, json, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import cv2, numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from foodphoto import gates, system  # noqa: E402

KNOWN = ["photo", "reference", "mask.png", "prompt.md", "generated.png",
         "out/graded.jpg", "out/composite.jpg", "out/qa.json", "generated.json"]


def environment():
    model = Path.home() / ".rembg/models/u2netp/u2netp.onnx"
    return {"python": sys.version.split()[0], "opencv": cv2.__version__, "numpy": np.__version__,
            "rembg_installed": bool(importlib.util.find_spec("rembg")),
            "u2netp_model_cached": model.exists(),
            "u2netp_model_bytes": model.stat().st_size if model.exists() else None,
            "ffmpeg": bool(shutil.which("ffmpeg")), "free_ram_mb": system.free_ram_mb()}


def git_info(root):
    def run(*args):
        try:
            out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10)
            return out.stdout.strip() if out.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            return None
    branch, head, status = run("branch", "--show-current"), run("rev-parse", "--short", "HEAD"), run("status", "--porcelain")
    if head is None:
        return None
    return {"branch": branch, "head": head, "clean": status == "",
            "changed_files": 0 if not status else len(status.splitlines())}


def file_info(job, name):
    path = job / name
    if not path.exists():
        return None
    info = {"name": name, "bytes": path.stat().st_size}
    try:
        with Image.open(path) as im:
            info["size"] = list(im.size)
            info["format"] = im.format
    except Exception:
        pass
    return info


def snapshot(job, root=ROOT):
    states = {}
    for gate in gates.ORDER:
        try:
            states[gate] = gates.state(job, gate)
        except Exception:
            states[gate] = "unknown"
    names = KNOWN + [f"qa/{p.name}" for p in sorted((job / "qa").glob("*.jpg"))] if (job / "qa").exists() else KNOWN
    numbers = {}
    for name in ("out/qa.json", "generated.json"):
        if (job / name).exists():
            try:
                numbers[name] = json.loads((job / name).read_text())
            except ValueError:
                numbers[name] = "unreadable"
    look = json.loads((job / "look.json").read_text()) if (job / "look.json").exists() else None
    return {"job": job.name, "at": time.strftime("%Y-%m-%d %H:%M %Z"),
            "environment": environment(), "git": git_info(root), "gates": states,
            "look": look, "files": [f for f in (file_info(job, n) for n in names) if f],
            "numbers": numbers}


def markdown(snap):
    lines = [f"# Run note: {snap['job']} ({snap['at']})", "", "## Environment", "",
             "```json", json.dumps(snap["environment"], indent=2), "```", "",
             f"Git: {json.dumps(snap['git'])}", "", "## Gates", ""]
    lines += [f"- {gate}: {state}" for gate, state in snap["gates"].items()]
    lines += ["", "## Look settings", "", "```json", json.dumps(snap["look"], indent=2), "```",
              "", "## Files", "", "| File | Bytes | Size |", "|---|---|---|"]
    lines += [f"| {f['name']} | {f['bytes']} | {'x'.join(map(str, f['size'])) if 'size' in f else ''} |"
              for f in snap["files"]]
    lines += ["", "## Numbers", "", "```json", json.dumps(snap["numbers"], indent=2), "```",
              "", "## Lessons", "", "- ", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("job")
    ap.add_argument("--format", choices=["json", "md"], default="json")
    ap.add_argument("--out", help="write here instead of printing, e.g. notes.md")
    a = ap.parse_args(argv)
    job = Path(a.job) if Path(a.job).is_dir() else ROOT / "jobs" / a.job
    if not job.is_dir():
        raise SystemExit(f"refused: no such job: {a.job}")
    snap = snapshot(job)
    text = markdown(snap) if a.format == "md" else json.dumps(snap, indent=2)
    if a.out:
        out = Path(a.out)
        if job.resolve() in out.resolve().parents:
            raise SystemExit("refused: --out must be outside the job folder")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        print(f"wrote {out.name} ({len(text)} chars)")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
