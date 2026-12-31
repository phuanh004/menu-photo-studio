#!/usr/bin/env python3
"""Probe rembg on one photo under a RAM limit, outside any job, and choose
rembg or hand shapes for the real mask step. Writes mask, sheet and report to
--out, which must not be inside jobs/, so no mask gate is touched."""
import argparse, importlib.util, json, shlex, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from foodphoto import images, masks, qa, system  # noqa: E402

DEFAULT_RAM_LIMIT_MB = 768  # u2netp peaked near 490 MB on a 1000px photo here


def run_limited(cmd, ram_limit_mb, timeout_s):
    """Run a child, sampling its RSS and killing it over the limit or timeout."""
    start, peak, killed, timed_out = time.time(), 0, False, False
    with tempfile.TemporaryFile("w+") as out, tempfile.TemporaryFile("w+") as err:  # files, so a chatty child cannot block
        proc = subprocess.Popen(cmd, stdout=out, stderr=err)
        while proc.poll() is None:
            peak = max(peak, system.rss_mb(proc.pid) or 0)
            killed, timed_out = peak > ram_limit_mb, time.time() - start > timeout_s
            if killed or timed_out:
                proc.kill()
                break
            time.sleep(0.05)
        proc.wait()
        out.seek(0); err.seek(0)
        stdout, stderr = out.read(), err.read()
    return {"exit": proc.returncode, "seconds": round(time.time() - start, 2),
            "peak_rss_mb_sampled": peak, "killed_for_ram": killed, "timed_out": timed_out,
            "stdout": stdout, "stderr_tail": stderr.strip().splitlines()[-3:]}


def coverage(mask):
    return round(100 * float((mask > 128).mean()), 1)


def child(photo, out, model):
    start = time.time()
    rgb = images.load(photo, masks.WORK)
    mask = masks.rembg_mask(rgb, model)
    out.mkdir(parents=True, exist_ok=True)
    images.Image.fromarray(mask).save(out / "mask.png")
    sheet = qa.sheet([("photo", rgb), (f"{model} kept (pink = background)", qa.cutout(rgb, mask))], 900)
    images.save(out / "mask-sheet.jpg", sheet)
    print(json.dumps({"size": [rgb.shape[1], rgb.shape[0]], "coverage_pct": coverage(mask),
                      "maxrss_mb": system.peak_rss_mb(),
                      "seconds_inside": round(time.time() - start, 2)}))
    return 0


def decide(result, shapes):
    """rembg only when it finished inside the limit with a sane mask. Even then
    the sheet needs eyes: pale or tall parts (rice paper, herbs) can be lost."""
    if result is None:
        return "shapes", "rembg not run (not installed or skipped)"
    if result["killed_for_ram"]:
        return "shapes", f"rembg passed the {result['ram_limit_mb']} MB RAM limit and was killed"
    if result["timed_out"]:
        return "shapes", "rembg timed out"
    if result["exit"] != 0:
        return "shapes", f"rembg exited {result['exit']}"
    cov = result.get("coverage_pct")
    if cov is None or not 1 <= cov <= 95:
        return "shapes", f"rembg mask coverage {cov}% is not sane"
    extra = " with shapes seeding the pale/tall parts" if shapes else "; add shapes for pale/tall parts it may drop"
    return "rembg", f"rembg fit the RAM limit with {cov}% coverage{extra}"


def command(choice, job, model, shapes):
    parts = [".venv/bin/python -m foodphoto mask", job if job == "<job>" else shlex.quote(job)]
    if choice == "rembg":
        parts += ["--rembg", model]
    parts += [f"--shape {shlex.quote(s)}" for s in shapes] or ([] if choice == "rembg" else ["--shape <agent picks from the photo>"])
    return " ".join(parts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--photo", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="u2netp")
    ap.add_argument("--ram-limit-mb", type=int, default=DEFAULT_RAM_LIMIT_MB)
    ap.add_argument("--timeout", type=float, default=180)
    ap.add_argument("--shape", action="append", default=[])
    ap.add_argument("--job", default="<job>", help="job name used only in the printed command")
    ap.add_argument("--skip-rembg", action="store_true")
    ap.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    out = Path(a.out)
    if a.child:
        return child(a.photo, out, a.model)
    if (ROOT / "jobs") in out.resolve().parents or out.resolve() == ROOT / "jobs":
        raise SystemExit("refused: --out must be outside jobs/, so the real mask gate is not touched")
    out.mkdir(parents=True, exist_ok=True)
    result, installed = None, bool(importlib.util.find_spec("rembg"))
    free_before = system.free_ram_mb()
    if installed and not a.skip_rembg:
        cmd = [sys.executable, str(Path(__file__).resolve()), "--child",
               "--photo", a.photo, "--out", str(out), "--model", a.model]
        result = run_limited(cmd, a.ram_limit_mb, a.timeout)
        result["ram_limit_mb"] = a.ram_limit_mb
        try:
            result.update(json.loads(result["stdout"].strip().splitlines()[-1]))
        except (ValueError, IndexError):
            pass
        result["peak_rss_mb"] = max(result["peak_rss_mb_sampled"], result.get("maxrss_mb", 0))
    choice, reason = decide(result, a.shape)
    report = {"photo": Path(a.photo).name, "model": a.model, "rembg_installed": installed,
              "ram_limit_mb": a.ram_limit_mb, "free_ram_mb_before": free_before,
              "free_ram_mb_after": system.free_ram_mb(),
              "seconds": None if result is None else result["seconds"],
              "peak_rss_mb": None if result is None else result["peak_rss_mb"],
              "coverage_pct": None if result is None else result.get("coverage_pct"),
              "exit": None if result is None else result["exit"],
              "killed_for_ram": bool(result and result["killed_for_ram"]),
              "choice": choice, "reason": reason,
              "command": command(choice, a.job, a.model, a.shape),
              "outputs": [n for n in ("mask.png", "mask-sheet.jpg", "report.json") if (out / n).exists() or n == "report.json"]}
    (out / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
