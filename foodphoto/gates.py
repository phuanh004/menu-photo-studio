"""Human approvals. Each one is tied to a fingerprint, so changing the work reopens its gate and every later one."""
import hashlib, json, time
from PIL import Image
from .images import sha
from .qa import CUT_LIMIT
from .render import STAGES

ALWAYS_ASK = ("final",)
ORDER = ["style", "mask", *STAGES, "generate", "generated", "final"]

class NeedsHuman(SystemExit):
    def __init__(self, gate, why):
        print(f"NEEDS DECISION: gate '{gate}' {why}. Show the human the files and ask.")
        super().__init__(3)

def fingerprint(job, gate):
    look = json.loads((job / "look.json").read_text())
    f = lambda *names: [sha(job / n) if (job / n).exists() else None for n in names]
    parts = f("photo", "reference")
    if gate != "style": parts += f("mask.png")
    if gate in STAGES: parts.append({s: look[s] for s in STAGES[:STAGES.index(gate) + 1]})
    if gate in ORDER[ORDER.index("generate"):]: parts += [look, *f("prompt.md")]
    if gate in ("generated", "final"): parts += f("generated.png")
    if gate == "final": parts += f("out/graded.jpg", "out/refined.jpg", "choice.json")
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()

def _read(job):
    p = job / "gates.json"
    return json.loads(p.read_text()) if p.exists() else {}

def approve(job, gate, quote):
    if not quote.strip(): raise SystemExit("refused: --quote must hold the human's own words")
    i = ORDER.index(gate)
    if i and gate not in ("generate", "final"): require(job, ORDER[i - 1])
    if gate == "generate": require(job, "mask")
    if gate == "final":
        require(job, "generated" if (job / "generated.png").exists() else "sharpen")
        if not (job / "choice.json").exists(): raise SystemExit("refused: run versions, then choose")
    g = _read(job)
    g[gate] = {"fingerprint": fingerprint(job, gate), "quote": quote.strip(), "at": time.strftime("%Y-%m-%d %H:%M %Z")}
    (job / "gates.json").write_text(json.dumps(g, indent=2, ensure_ascii=False))

def permit(job, names, quote):
    """Standing permission in the person's words, so the agent can work alone up to the final choice."""
    if not quote.strip(): raise SystemExit("refused: --quote must hold the human's own words")
    bad = [n for n in names if n not in ORDER or n in ALWAYS_ASK]
    if bad: raise SystemExit(f"refused: {bad} cannot be permitted in advance")
    g = _read(job); g["_standing"] = {"gates": names, "quote": quote.strip(), "at": time.strftime("%Y-%m-%d %H:%M %Z")}
    (job / "gates.json").write_text(json.dumps(g, indent=2, ensure_ascii=False))

def _standing(job, gate):
    """Permission covers normal results only. A bad one goes back to the person."""
    if gate not in _read(job).get("_standing", {}).get("gates", []): return False
    if gate == "style": return (job / "reference").exists()
    if gate == "mask":
        if not (job / "mask.json").exists() or json.loads((job / "mask.json").read_text())["cut_through_pct"] > CUT_LIMIT: return False
        with Image.open(job / "mask.png") as m: h = m.convert("L").resize((200, 200)).histogram()
        return .05 < sum(h[128:]) / 40000 < .85
    if gate == "generate": return (job / "prompt.md").exists() and not (job / "generated.png").exists()  # one image
    if gate == "generated":
        p = job / "generated.json"
        return p.exists() and not json.loads(p.read_text())["verdict"].startswith("extra")
    return (job / f"qa/{STAGES.index(gate) + 2}-{gate}.jpg").exists()

def state_only(job, gate):
    g = _read(job).get(gate); return bool(g) and g["fingerprint"] == fingerprint(job, gate)

def state(job, gate):
    g = _read(job).get(gate)
    if not state_only(job, gate) and _standing(job, gate): return "approved in advance"
    return "waiting" if not g else "approved" if g["fingerprint"] == fingerprint(job, gate) else "changed since approval"

def require(job, gate):
    s = state(job, gate)
    if not s.startswith("approved"): raise NeedsHuman(gate, f"is {s}")
