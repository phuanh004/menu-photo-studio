"""Find the tools on this machine and choose a path for each step. Installed is not the same as working: --live proves Photoshop."""
import importlib.util, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from . import images, system

REMBG_MB = 550  # u2netp peaked at 522 MB on a 1000 px photo

def _osascript(js, seconds):
    script = f'with timeout of {seconds} seconds\ntell application id "com.adobe.Photoshop" to do javascript {json.dumps(js, ensure_ascii=False)}\nend timeout'
    r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=seconds + 10)
    return r.stdout.strip() if r.returncode == 0 else f"error: {r.stderr.strip()[-200:]}"

def photoshop_app():
    if sys.platform == "darwin": found = Path("/Applications").glob("Adobe Photoshop */Adobe Photoshop *.app")
    elif sys.platform == "win32": found = Path(os.environ.get("ProgramFiles", "C:/Program Files"), "Adobe").glob("Adobe Photoshop */Photoshop.exe")
    else: return None
    return max((p.stem if sys.platform == "darwin" else p.parent.name for p in found), default=None)

def find(live=False):
    app = photoshop_app(); works = None
    if app and live and sys.platform == "darwin": works = not _osascript("app.version", 90).startswith("error")
    return {"photoshop": app, "photoshop_works": works, "photoshop_scriptable": bool(app) and sys.platform == "darwin",
            "rembg": bool(importlib.util.find_spec("rembg")), "free_ram_mb": system.free_ram_mb(),
            "codex": bool(shutil.which("codex")), "ffmpeg": bool(shutil.which("ffmpeg"))}

def decide(t, agent=None):
    """One path and one reason per step."""
    ram = t["free_ram_mb"]
    if t["photoshop_scriptable"] and t["photoshop_works"] is not False: mask = ("photoshop", "best edges; check that it kept the tray, add shapes with --add if not")
    elif t["rembg"] and (ram is None or ram >= REMBG_MB): mask = ("rembg", "add shapes for pale or tall parts it drops")
    elif t["rembg"]: mask = ("shapes", f"rembg needs about {REMBG_MB} MB, only {ram} MB free")
    else: mask = ("shapes", "no Photoshop or rembg here; draw rough shapes")
    if agent == "muse": scene = ("muse", "its own image tool, photo only")
    elif agent == "codex" or (agent is None and t["codex"]): scene = ("codex", "Codex CLI found") if t["codex"] else ("none", "Codex CLI not found; ask the person")
    else: scene = ("none", "no image tool found; deliver the graded photo or ask the person to generate")
    return {"mask": mask, "color and light": ("python", "same result on every machine"), "scene": scene,
            "refine": ("python", "edge from the scene, or edge cleanup when there is none")}

def photoshop_mask(photo, out, seconds=240):
    """Photoshop reads an sRGB copy, never the original."""
    with tempfile.TemporaryDirectory() as d:
        src, tmp = Path(d) / "photo.tif", Path(d) / "mask.png"
        images.Image.fromarray(images.load(photo)).save(src, icc_profile=images.SRGB_BYTES)
        js = (Path(__file__).resolve().parent.parent / "scripts/photoshop_mask.jsx").read_text()
        said = _osascript(js.replace("__SRC__", json.dumps(str(src))).replace("__OUT__", json.dumps(str(tmp))), seconds)
        if said != "ok" or not tmp.exists(): raise SystemExit(f"Photoshop mask failed ({said}). Use --rembg or --shape instead")
        shutil.copyfile(tmp, out)
