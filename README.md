<div align="center">

# 🍜 menu-photo-studio

**Turn a real dish photo into a menu photo.<br>The food stays real. You make the decisions.**

![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![macOS and Linux](https://img.shields.io/badge/macOS%20%7C%20Linux-333333)
![Photoshop optional](https://img.shields.io/badge/Photoshop-optional-31A8FF)
[![MIT license](https://img.shields.io/badge/License-MIT-2E7D32)](LICENSE)

[🚀 Quick start](#-quick-start) · [🍲 Versions](#-four-versions-one-choice) · [📖 Playbook](PLAYBOOK.md) · [🩹 Troubleshooting](docs/troubleshooting.md)

</div>

## 📸 Before and after

<table align="center">
<tr><th>📷 Original photo</th><th>✨ Hybrid version</th></tr>
<tr>
<td align="center"><img src="docs/images/pork-before.jpg" alt="Grilled pork platter, original photo" width="380"></td>
<td align="center"><img src="docs/images/pork-after.jpg" alt="Grilled pork platter, same food on a dark wooden table" width="380"></td>
</tr>
<tr>
<td align="center"><img src="docs/images/rolls-before.jpg" alt="Fresh shrimp rolls, original photo" width="380"></td>
<td align="center"><img src="docs/images/rolls-after.jpg" alt="Fresh shrimp rolls, same food on a dark wooden table" width="380"></td>
</tr>
<tr>
<td align="center"><img src="docs/images/banhxeo-before.jpg" alt="Crispy pancake with skewers, original photo" width="380"></td>
<td align="center"><img src="docs/images/banhxeo-after.jpg" alt="Crispy pancake with skewers, same food on a dark wooden table" width="380"></td>
</tr>
</table>

<p align="center"><sub>The table on the right is AI-generated. The food is the original photo with color and light adjusted; only a thin rim at its edge comes from the generated image.</sub></p>

## 💡 Why

Image generators redraw everything, including the food. That is fine for a mood board, not for a menu. Here the generator only supplies the table, and your camera's own pixels of the dish go back on top. Guests get what they see.

## 🍲 Four versions, one choice

<table align="center">
<tr><th>1️⃣ Graded</th><th>2️⃣ Generated</th><th>3️⃣ Generated, graded</th><th>4️⃣ Hybrid</th></tr>
<tr>
<td align="center"><img src="docs/images/version-1.jpg" alt="Version 1, graded" width="200"></td>
<td align="center"><img src="docs/images/version-2.jpg" alt="Version 2, generated" width="200"></td>
<td align="center"><img src="docs/images/version-3.jpg" alt="Version 3, generated then graded" width="200"></td>
<td align="center"><img src="docs/images/version-4.jpg" alt="Version 4, hybrid" width="200"></td>
</tr>
<tr>
<td align="center">Real photo,<br>color and light only</td>
<td align="center">Image tool result,<br>food is redrawn</td>
<td align="center">Same, food color<br>matched to your dish</td>
<td align="center">Real food on the<br>generated table</td>
</tr>
<tr>
<td align="center">🖨️ Large prints with a<br>clean background</td>
<td align="center">✏️ Drafts</td>
<td align="center">🎨 Mood boards</td>
<td align="center">⭐ Menus, delivery apps,<br>social posts</td>
</tr>
</table>

You also get color LUTs (`.cube`) for Photoshop, Premiere or Resolve, and a before/after sheet for every step.

## 🔍 Clean edges

The last step removes leftovers, old background color and cut corners. No extra masking.

<table align="center">
<tr><th colspan="2">🥤 Cut corner restored</th><th colspan="2">🌿 Flowers behind the herbs gone</th><th colspan="2">🧺 Arm under the tray gone</th></tr>
<tr><td align="center">before</td><td align="center">after</td><td align="center">before</td><td align="center">after</td><td align="center">before</td><td align="center">after</td></tr>
<tr>
<td align="center"><img src="docs/images/edge-cup-before.jpg" alt="Rice paper edge, before" width="125"></td>
<td align="center"><img src="docs/images/edge-cup-after.jpg" alt="Rice paper edge, after" width="125"></td>
<td align="center"><img src="docs/images/edge-herbs-before.jpg" alt="Herb edge, before" width="125"></td>
<td align="center"><img src="docs/images/edge-herbs-after.jpg" alt="Herb edge, after" width="125"></td>
<td align="center"><img src="docs/images/edge-tray-before.jpg" alt="Tray edge, before" width="125"></td>
<td align="center"><img src="docs/images/edge-tray-after.jpg" alt="Tray edge, after" width="125"></td>
</tr>
</table>

## 🚀 Quick start

Python 3.10 or newer, macOS or Linux.

```bash
git clone https://github.com/phuanh004/menu-photo-studio && cd menu-photo-studio
./setup.sh
.venv/bin/python -m foodphoto tools     # what this computer has, and which path to use
```

### 🤖 With an AI agent

Works with Claude Code, Codex, Muse or similar. Open the folder and say:

> Read PLAYBOOK.md and edit `dish.jpg` in the style of `reference.jpg`. Ask me at every decision.

To be asked only once, at the end: "You may work alone until the final choice."

**Using Muse?** It needs no installation: paste the [Muse setup prompts](docs/muse-setup.md) into a new chat. Also in [Tiếng Việt](docs/muse-setup.md#-tiếng-việt).

### ✋ By hand

The shortest path needs no image generator:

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

## 🧰 What you need

| Tool | Needed? | Used for |
|:---|:---:|:---|
| 🐍 Python | ✅ | color, light, checks, compositing, edge cleanup |
| 🖌️ Photoshop on macOS | optional | the easiest food mask |
| ✂️ rembg (`./setup.sh --mask`) | optional | automatic mask without Photoshop, about 550 MB of free RAM |
| 🖼️ Image generator (Codex, Muse or any other) | optional | the new table; without one you get version 1 |

## 🧭 How it works

| | Step | Who decides |
|:---:|:---|:---:|
| 🎯 | Pick a photo and a style reference | 🙋 you |
| ✂️ | Mask the food | 🙋 you |
| 🎚️ | Grade in five small steps | 🙋 you |
| 🖼️ | Generate the table, one image per approval | 🙋 you |
| 🔎 | Compare with the real dish: moved, redrawn, extra food? | 🤖 checked, then you |
| 🧩 | Put the real food back and clean the edge | 🤖 automatic |
| ✅ | Choose a version for each use | 🙋 always you |

An agent may work alone if you say so. A bad result still comes back to you.

## 📚 Learn more

- 📖 [PLAYBOOK.md](PLAYBOOK.md): every step, command and decision
- ⚙️ [How it works](docs/how-it-works.md): what happens to your photo, and why
- 🩹 [Troubleshooting](docs/troubleshooting.md): common problems and fixes
- 💬 [Prompts](prompts): for the image generator

## 📝 Good to know

- 🔒 Photos stay in `jobs/`, which git ignores. Nothing is uploaded unless you use an AI agent or image generator; then the photo goes to that service.
- 🤝 Use a reference for its style only. Do not copy another restaurant's photo, logo or layout.
- 🎨 The two included looks are dark mahogany. For another style, copy a file in `looks/` and change the numbers.

<div align="center">

[MIT license](LICENSE) · photos in `docs/images/` are not covered by it

</div>
