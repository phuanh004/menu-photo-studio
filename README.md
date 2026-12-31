# menu-photo-studio

Turn a real dish photo into a menu photo in a style you like. An AI agent (or you) runs the steps; you make the decisions.

**The food stays real.** Image generators redraw everything, including the food. Here the generator only supplies the table. Your camera's own pixels of the dish go back on top, so guests get what they see.

## What you get

| Version | What it is | Good for |
|---|---|---|
| 1 graded | your photo, color and light only | large prints |
| 2 generated | the image tool's result | drafts |
| 3 generated-graded | the same, food color pulled back to your dish | mood boards |
| 4 hybrid | your real food on the generated table | menus, delivery apps, social posts |

You also get color LUTs (`.cube`) for Photoshop, Premiere or Resolve, and before/after sheets for every step.

## Quick start

Python 3.10 or newer, macOS or Linux.

```bash
git clone https://github.com/phuanh004/menu-photo-studio && cd menu-photo-studio
./setup.sh
.venv/bin/python -m foodphoto tools     # what this computer has, and which path to use
```

**With an AI agent** (Claude Code, Codex, Muse or similar), open the folder and say:

> Read PLAYBOOK.md and edit `dish.jpg` in the style of `reference.jpg`. Ask me at every decision.

To be asked only once, at the end: "You may work alone until the final choice."

**By hand**, the shortest path needs no generator:

```bash
F() { .venv/bin/python -m foodphoto "$@"; }
F new soup --photo dish.jpg --reference reference.jpg
F permit soup --quote "I am running this myself"
F mask soup --shape 0.52,0.61,0.49,0.30
```

`--shape` is an ellipse just around the whole dish, tray included: center x, center y, radius x, radius y, as fractions of the photo. **Open `jobs/soup/qa/1-mask.jpg` now.** If a bowl is sliced or the tray is missing, run `mask` again with a bigger or second `--shape`. Everything after depends on this. Then:

```bash
for s in tone color background light sharpen; do F stage soup $s; done
F export soup; F refine soup; F versions soup
F choose soup 1 --quote "my choice"
```

`NEEDS DECISION` lines are reminders to look; after `permit` you can go on.

Look at `jobs/soup/qa/` after each step. Results are in `jobs/soup/out/`.

## What you need

| Tool | Needed? | Used for |
|---|---|---|
| Python | yes | color, light, checks, compositing, edge cleanup |
| Photoshop on macOS | no | the easiest food mask |
| rembg (`./setup.sh --mask`) | no | automatic mask without Photoshop, about 550 MB of free RAM |
| Image generator (Codex, Muse or any other) | no | the new table; without one you get version 1 |

## Learn more

- [PLAYBOOK.md](PLAYBOOK.md): every step, command and decision
- [docs/how-it-works.md](docs/how-it-works.md): what happens to your photo, and why
- [docs/troubleshooting.md](docs/troubleshooting.md): common problems and fixes
- [prompts/](prompts): generation prompts

## Good to know

- Photos stay in `jobs/`, which git ignores. Nothing is uploaded unless you use an image generator, and then the photo goes to that service.
- Use a reference for its style only. Do not copy another restaurant's photo, logo or layout.
- The two included looks are dark mahogany. For another style, copy a file in `looks/` and change the numbers.

[MIT](LICENSE)
