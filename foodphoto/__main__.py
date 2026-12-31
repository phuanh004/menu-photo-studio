"""python -m foodphoto <command> <job>. See PLAYBOOK.md for the order and who decides."""
import argparse, importlib.util, json, shutil, sys
from pathlib import Path
import cv2, numpy as np
from . import color, gates, generated, images, masks, qa, refine as edges, report as reports, system, tools as kit, versions as results
from .render import STAGES, render

ROOT = Path(__file__).resolve().parent.parent
PREVIEW = 1000

def job_dir(name): return ROOT / "jobs" / name

def show(path, rgb):
    images.save(path, rgb); print("look at:", path.relative_to(ROOT))

def ask(gate, q): print(f"NEEDS DECISION [{gate}]: {q}")

def doctor(a):
    print(json.dumps({"python": sys.version.split()[0], "opencv": cv2.__version__, "numpy": np.__version__,
                      "rembg_installed": bool(importlib.util.find_spec("rembg")), "ffmpeg": bool(shutil.which("ffmpeg")), "free_ram_mb": system.free_ram_mb()}))

def new(a):
    j = job_dir(a.job)
    if j.exists(): raise SystemExit(f"refused: {j} exists")
    j.mkdir(parents=True); shutil.copyfile(a.photo, j / "photo"); shutil.copyfile(a.reference, j / "reference")
    shutil.copyfile(ROOT / "looks" / f"{a.look}.json", j / "look.json")
    p, r = images.load(j / "photo", PREVIEW), images.load(j / "reference", PREVIEW)
    show(j / "qa/0-style.jpg", qa.sheet([("photo", p), ("style reference", r)]))
    for n, x in (("photo", p), ("reference", r)):
        L = images.lab(x)[..., 0]; print(n, "L 10/50/90:", *np.percentile(L, [10, 50, 90]).round().astype(int))
    ask("style", f"use this reference with the '{a.look}' look?")

def mask(a):
    j = job_dir(a.job); gates.require(j, "style"); rgb = images.load(j / "photo")
    if a.photoshop:
        kit.photoshop_mask(j / "photo", j / "photoshop.png"); a.file = j / "photoshop.png"
    m = images.load_mask(Path(a.file), rgb.shape) if a.file else masks.build(rgb, a.shape, a.rembg, a.add, a.remove)
    if a.file: m = edges.touch_up(m, a.remove, a.add)
    images.Image.fromarray(m).save(j / "mask.png"); cut = qa.cut_through(rgb, m)
    (j / "mask.json").write_text(json.dumps({"cut_through_pct": cut}))
    print(f"cut_through_pct: {cut}", "(ok; still check that no tray or bowl is missing)" if cut <= qa.CUT_LIMIT else "WARNING: the outline slices through something or keeps background. Add or move shapes")
    s = images.load(j / "photo", 1400); ms = images.load_mask(j / "mask.png", s.shape)
    show(j / "qa/1-mask.jpg", qa.sheet([("photo", s), ("kept food (pink = background)", qa.cutout(s, ms))], 1200))
    ask("mask", "is all the food, tray and bowls kept, and nothing else?")

def stage(a):
    j = job_dir(a.job); i = STAGES.index(a.stage); gates.require(j, STAGES[i - 1] if i else "mask")
    p = j / "look.json"; look = json.loads(p.read_text())
    for kv in a.set:
        k, v = kv.split("=", 1)
        if k not in look[a.stage]: raise SystemExit(f"refused: {a.stage} has no '{k}', only {list(look[a.stage])}")
        look[a.stage][k] = json.loads(v)
    p.write_text(json.dumps(look, indent=2))
    full = a.stage == "sharpen"
    x = images.load(j / "photo", None if full else PREVIEW); m = images.load_mask(j / "mask.png", x.shape)
    prev, cur = render(x, m, look, STAGES[:i]), render(x, m, look, STAGES[:i + 1])
    show(j / f"qa/{i + 2}-{a.stage}.jpg", qa.crops(prev, cur, m) if full else
         qa.sheet([("photo", x), ("step before", prev), (f"after {a.stage}", cur), ("reference", images.load(j / "reference", PREVIEW))]))
    if a.stage == "light":
        _, e = render(x, m, look, STAGES[:i + 1], masks=True)
        show(j / "qa/5-light-masks.jpg", qa.sheet([("highlights held back", qa.tint(x, e["highlight"], (255, 0, 0))), ("shadows opened", qa.tint(x, e["shadow"], (0, 120, 255)))]))
    print("settings:", json.dumps(look[a.stage])); ask(a.stage, "approve this step, or say what to change?")

def export(a):
    j = job_dir(a.job); gates.require(j, "sharpen"); look = json.loads((j / "look.json").read_text())
    x = images.load(j / "photo"); m = images.load_mask(j / "mask.png", x.shape); out = render(x, m, look)
    images.save(j / "out/graded.jpg", out); worst = 0
    for part, c in zip(("food", "background"), color.cubes(look, STAGES)):
        f = j / f"out/{a.job}-{part}.cube"; color.write_cube(f, c, f"{a.job} {part}"); worst = max(worst, float(np.abs(color.read_cube(f) - c).max()))
    r = qa.report(x, out, m); r["lut_readback_error"] = worst; r["checks"]["LUT files read back"] = "pass" if worst < 1e-4 else "FAIL"
    (j / "out/qa.json").write_text(json.dumps(r, indent=2)); print(json.dumps(r, indent=2))
    fit = lambda v: qa.fit(v, 1000)
    show(j / "qa/7-graded.jpg", qa.sheet([("photo", fit(x)), ("graded", fit(out)), ("reference", images.load(j / "reference", PREVIEW))]))
    sys.exit(4 if "FAIL" in r["checks"].values() else 0)

def prompt(a):
    j = job_dir(a.job); gates.require(j, "mask")
    t = (ROOT / "prompts" / f"{a.agent}.md").read_text().split("---\n", 1)[1].replace("{scene}", a.scene)
    h, w = images.load(j / "photo", PREVIEW).shape[:2]; t = t.replace("{frame}", images.frame(w, h))
    (j / "prompt.md").write_text(t); print(t); ask("generate", f"generate one image with {a.agent}, on whose account, using this prompt?")

def check(a):
    j = job_dir(a.job); gates.require(j, "generate")
    if Path(a.image).resolve() != (j / "generated.png").resolve(): images.save(j / "generated.png", images.load(a.image))
    x, g = images.load(j / "photo"), images.load(j / "generated.png"); m = images.load_mask(j / "mask.png", x.shape)
    M, info = generated.align(x, m, g)
    if M is None: print(json.dumps(info)); raise SystemExit("FAIL: this does not look like the same dish")
    d, view = generated.drift(x, m, g, M); info.update(d, **generated.extras(images.load(j / "reference"), m, g, M), size=[g.shape[1], g.shape[0]])
    extra = info["reference_points"] >= 25 or info["clutter_pct"] > 5
    info["verdict"] = "extra food or objects in the scene: generate again" if extra else "tray was bent: generate again, or accept a tight crop" if info["bend_pct"] > 5 else "same dish" if d["match_median"] >= .8 and d["changed_cells_pct"] <= 10 else "food was redrawn: composite the real food or generate again"
    (j / "generated.json").write_text(json.dumps(info, indent=2)); print(json.dumps(info, indent=2))
    show(j / "qa/8-generated.jpg", view); ask("generated", "left is the real dish, right is generated, red boxes changed. Keep this scene?")

def compose(a):
    j = job_dir(a.job); gates.require(j, "generated")
    x, g = images.load(j / "photo"), images.load(j / "generated.png"); m = images.load_mask(j / "mask.png", x.shape)
    M, _ = generated.align(x, m, g); out = generated.composite(images.load(j / "out/graded.jpg"), m, g, M)
    images.save(j / "out/composite.jpg", out); print("size", out.shape[1], out.shape[0])
    show(j / "qa/9-composite.jpg", qa.sheet([("photo", qa.fit(x, 1000)), ("generated", qa.fit(g, 1000)), ("real food on generated scene", qa.fit(out, 1000))]))
    print("next: refine")

def refine(a):
    j = job_dir(a.job); scene = (j / "generated.png").exists(); gates.require(j, "generated" if scene else "sharpen")
    look = json.loads((j / "look.json").read_text()); x = images.load(j / "photo")
    m = edges.touch_up(images.load_mask(j / "mask.png", x.shape), a.cut, a.keep); full = np.full_like(m, 255)
    if scene:
        g = images.load(j / "generated.png"); fit, _ = generated.align(x, m, g)
        out, before, alpha = generated.composite(render(x, full, look), m, g, fit, refine=True)
    else:
        graded = j / "out/graded.jpg"; before = images.load(graded) if graded.exists() else render(x, m, look)
        alpha, clean = edges.matte(x, m); out = render(clean, alpha, look)
    images.save(j / "out/refined.jpg", out); print("size", out.shape[1], out.shape[0]); n = 260
    crops = [(f"{i + 1} {t}", v[b:b + n, c:c + n]) for i, (c, b) in enumerate(edges.edge_spots(alpha)) for t, v in (("before", before), ("after", out))]
    for part, k in (("a", 0), ("b", 8)): show(j / f"qa/10-refine-edges-{part}.jpg", qa.sheet(crops[k:k + 8], 420))
    show(j / "qa/11-refined.jpg", qa.sheet([("photo", qa.fit(x, 1200)), ("before refine", qa.fit(before, 1200)), ("refined", qa.fit(out, 1200))], 1200))
    print("next: versions")

def versions(a):
    j = job_dir(a.job); gates.require(j, "generated" if (j / "generated.png").exists() else "sharpen")
    if not (j / "out/refined.jpg").exists(): raise SystemExit("refused: run refine first")
    made = {n: images.load(p) for n, p in results.build(j).items()}; sizes = {n: v.shape[1::-1] for n, v in made.items()}
    show(j / "qa/12-versions.jpg", qa.sheet([("photo", images.load(j / "photo", 1200)), *((f"{n} {results.NAMES[n]}", qa.fit(v, 1000)) for n, v in made.items())], 1000))
    print("\n".join(reports.table(["Version", "What it is", "Size"], [(f"{n} {results.NAMES[n]}", results.WHAT[n], f"{w} x {h}") for n, (w, h) in sizes.items()])
                    + reports.table(["Use", "I recommend", "Why"], [(u, f"{n} {results.NAMES[n]}", w) for u, n, w in results.advise(j, sizes)])))
    ask("final", "which version for which use?")

def choose(a):
    j = job_dir(a.job); picks = {n: j / f"out/versions/{n}-{results.NAMES[n]}.jpg" for n in a.version}
    if not all(p.exists() for p in picks.values()): raise SystemExit("refused: run versions first, then pick a number it made")
    (j / "choice.json").write_text(json.dumps({str(n): images.sha(p) for n, p in picks.items()})); gates.approve(j, "final", a.quote)
    for n, p in picks.items():
        f = j / f"out/final-{results.NAMES[n]}.jpg"; f.write_bytes(p.read_bytes()); print("final:", f.relative_to(ROOT))

def permit(a): gates.permit(job_dir(a.job), a.gates.split(","), a.quote); print("permitted:", a.gates, "| still yours: final")

def tools(a):
    t = kit.find(a.live); say = lambda v: "not read" if v is None else "yes" if v is True else "no" if v is False else v
    print("\n".join(reports.table(["Tool", "Here"], [("Photoshop", t["photoshop"] or "no"), ("Photoshop answers scripts", say(t["photoshop_works"]) if t["photoshop"] else "no"),
          ("rembg", say(t["rembg"])), ("Free RAM (MB)", say(t["free_ram_mb"])), ("Codex CLI", say(t["codex"])), ("ffmpeg", say(t["ffmpeg"]))])
          + reports.table(["Step", "Use", "Why"], [(k, *v) for k, v in kit.decide(t, a.agent).items()])))

def steps(a): print(reports.steps(job_dir(a.job) if a.job else None))

def report(a): print(reports.render(json.loads(Path(a.file).read_text())))

def approve(a):
    if a.gate == "final": raise SystemExit("refused: use choose <job> <version> --quote")
    gates.approve(job_dir(a.job), a.gate, a.quote); print("approved", a.gate)

def status(a):
    for g in gates.ORDER: print(f"{g:11}", gates.state(job_dir(a.job), g))

def main():
    ap = argparse.ArgumentParser(prog="foodphoto", description=__doc__); sub = ap.add_subparsers(dest="cmd", required=True)
    def add(fn, *args):
        p = sub.add_parser(fn.__name__); p.set_defaults(fn=fn)
        if fn not in (doctor, report, tools): p.add_argument("job", **({"nargs": "?"} if fn is steps else {}))
        for names, kw in args: p.add_argument(*names, **kw)
    o = lambda *n, **k: (n, k)
    add(doctor); add(status); add(export); add(compose); add(versions); add(steps)
    add(choose, o("version", type=int, nargs="+", choices=list(results.NAMES)), o("--quote", required=True))
    add(permit, o("--gates", default=",".join(g for g in gates.ORDER if g not in gates.ALWAYS_ASK)), o("--quote", required=True))
    add(tools, o("--live", action="store_true", help="start Photoshop and prove it answers"), o("--agent", choices=["muse", "codex"])); add(report, o("file", help="filled copy of templates/step-report.json"))
    add(refine, *(o(f"--{k}", action="append", default=[], help="polygon x,y;x,y;x,y as 0-1 fractions of the photo") for k in ("cut", "keep")))
    add(new, o("--photo", required=True), o("--reference", required=True), o("--look", default="mahogany-table"))
    add(mask, o("--shape", action="append", default=[], help="repeatable: ellipse cx,cy,rx,ry or polygon x,y;x,y;x,y as 0-1 fractions"), o("--rembg", help="model, e.g. u2netp"), o("--file"), o("--photoshop", action="store_true"),
        o("--add", action="append", default=[], help="polygon x,y;x,y;... as fractions"), o("--remove", action="append", default=[]))
    add(stage, o("stage", choices=STAGES), o("--set", action="append", default=[], help="key=value"))
    add(prompt, o("--agent", choices=["muse", "codex"], required=True), o("--scene", required=True)); add(check, o("image"))
    add(approve, o("gate", choices=gates.ORDER), o("--quote", required=True))
    a = ap.parse_args(); a.fn(a)

if __name__ == "__main__": main()
