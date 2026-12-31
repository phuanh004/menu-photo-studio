"""Turn a filled step report into words and tables for the person. JSON is for the agent only."""
import json
from pathlib import Path
from . import gates

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
STEPS = json.loads((TEMPLATES / "steps.json").read_text())

def table(head, rows):
    cell = lambda v: str(v).replace("|", "/").replace("\n", " ")
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(map(cell, r)) + " |" for r in rows), ""]

def check(r):
    ids = [s["id"] for s in STEPS]; bad = []
    if r.get("step") not in ids: bad.append(f"step must be one of {ids}")
    bad += [f"{k} is empty" for k in ("did", "recommend") if not str(r.get(k, "")).strip()]
    seen = r.get("looked_at") or []
    if not seen or any(not str(x.get("see", "")).strip() for x in seen): bad.append("looked_at: say what you see at every place")
    if r.get("step") in ("mask", "refine") and len(seen) < 4: bad.append("looked_at: mask and refine need all four edges")
    bad += [f"problems[{i}] needs where, problem and fix" for i, p in enumerate(r.get("problems") or []) if not all(str(p.get(k, "")).strip() for k in ("where", "problem", "fix"))]
    step = next((s for s in STEPS if s["id"] == r.get("step")), None)
    if step and step["gate"] and not str(r.get("question", "")).strip(): bad.append("question is empty")
    if bad: raise SystemExit("refused: " + "; ".join(bad))
    return step

def render(r):
    s = check(r); out = [f"**Step {STEPS.index(s)} of {len(STEPS) - 1}: {s['name']}**", "", r["did"], ""]
    out += table(["Where I looked", "What I see"], [(x["where"], x["see"]) for x in r["looked_at"]])
    if r.get("problems"): out += table(["Problem", "Where", "Fix"], [(p["problem"], p["where"], p["fix"]) for p in r["problems"]])
    else: out += ["No problems found.", ""]
    pairs = [*(r.get("settings") or {}).items(), *(r.get("numbers") or {}).items()]
    if pairs: out += table(["Setting or number", "Value"], pairs)
    out += [f"**I recommend:** {r['recommend']}"]
    if r.get("question"): out += ["", f"**Your decision ({s['gate']}):** {r['question']}" if s["gate"] else r["question"]]
    return "\n".join(out)

def steps(job=None):
    state = lambda g: "" if not g else gates.state(job, g) if job else g
    return "\n".join(table(["#", "Step", "Who", "Command", "Decision" if job is None else "Approval", "Look for"],
                           [(i, s["name"], s["who"], f"`{s['command']}`", state(s["gate"]), s["look_for"]) for i, s in enumerate(STEPS)]))
