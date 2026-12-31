# Playbook

Run commands as `.venv/bin/python -m foodphoto <command> <job>`. Each step writes a sheet to `jobs/<job>/qa/` and ends with `NEEDS DECISION`.
**Stop there.** Show the person the sheet, wait for the answer, then record their own words:

```bash
.venv/bin/python -m foodphoto approve <job> <gate> --quote "their words"
```

The next step refuses to run without that approval. Changing anything reopens its gate and the later ones. `status <job>` lists them.

| # | Step | Who | Command | Decision | Look for |
|---|---|---|---|---|---|
| 0 | Set up | agent | `./setup.sh` |  | tests pass |
| 1 | Photo and reference | agent | `new <job> --photo P --reference R --look mahogany-table` | style | right dish, reference without logo or text |
| 2 | Food mask | agent | `mask <job> --shape ... [--rembg u2netp] [--remove ...]` | mask | whole tray, bowls, cup handle and herbs kept; hands and people gone. Rough edges are fine here, refine cleans them |
| 3 | Contrast and blacks | agent | `stage <job> tone` | tone | deeper blacks, food still bright |
| 4 | Greens and whites | agent | `stage <job> color` | color | fresh greens, cream whites, meat not orange |
| 5 | Background | agent | `stage <job> background` | background | dark red-brown, food untouched |
| 6 | Highlights and shadows | agent | `stage <job> light` | light | detail in rice paper and in dark sauce |
| 7 | Sharpening | agent | `stage <job> sharpen` | sharpen | crisp texture, no halos or grain at 100% |
| 8 | Full size, LUTs, checks | agent | `export <job>` |  | every check passes |
| 9 | Prompt for the scene | agent | `prompt <job> --agent muse --scene "..."` | generate | prompt names only this dish; whose account pays |
| 10 | Generate one image | person, then image tool | `image tool of the agent` |  | one image per approval |
| 11 | Compare with the real dish | agent | `check <job> image.png` | generated | same food, no second dish, tray not bent |
| 12 | Real food on the new scene | agent | `compose <job>` |  | food sits in the right place |
| 13 | Refine details | agent | `refine <job> [--cut ...] [--keep ...]` |  | clean edge all the way round, no fringe, no old background color, no double outline |
| 14 | Versions and choice | agent makes them, person chooses | `versions <job>, then choose <job> <number>` | final | which version fits which use |

Print this table any time with `steps`, or `steps <job>` to see approvals. It comes from `templates/steps.json`.

Steps 9 to 12 are optional. Skip them when the graded photo is good enough and go from 8 to 13.

## Work alone, then ask once

When the person says the agent may work alone, record their words:

```bash
.venv/bin/python -m foodphoto permit <job> --quote "their words"
```

Every step then runs without stopping, except when a result is bad: a mask that is empty, huge or sliced, a second dish in the scene, or a second image. Those come back to the person. A FAIL from `export` goes in the report. The final choice is always theirs.

## Four versions, one choice

| Version | What it is | Good for |
|---|---|---|
| 1 graded | real photo, color and light only | print from a large camera file, when the background is already clean |
| 2 generated | the image tool's result | drafts; the food is redrawn |
| 3 generated-graded | the same, food color pulled back to the real dish | mood boards, layout drafts |
| 4 hybrid | real food on the generated table | menus, delivery apps, social posts |

`versions <job>` makes them with a recommendation per use. The person picks one or more: `choose <job> 4 1 --quote "their words"`.

## Choose the path first

`tools [--live] [--agent muse|codex]` looks for Photoshop, rembg, free RAM, Codex and ffmpeg, and prints which path to use.

| Step | Path, best first |
|---|---|
| Mask | `mask <job> --photoshop`, then `--rembg u2netp` with shapes, then `--shape` only |
| Scene | the agent's own image tool, Codex CLI, or none: deliver the graded photo |
| Color, light, refine | Python everywhere |

If a path fails, say so and use the next one.

## Report every step in words

1. Copy `templates/step-report.json` to `jobs/<job>/report.json` and fill it in. Look at the sheet first; write what you see, not what you expect.
2. Run `report jobs/<job>/report.json`. It refuses blanks, and `mask` and `refine` need all four edges.
3. Send the person the words and tables it prints, with the sheet. Never send the JSON.

## Setting the steps

- **One change at a time.** `stage <job> color --set white_b=8` changes one value and redraws the sheet.
- **Look.** `mahogany-table` for photos already on a table, `mahogany-daylight` for outdoor photos.
- **Reference.** Crop out logo, text and borders. Keep the table or backdrop: it sets the background look.
- **Mask shapes** are rough outlines in 0-1 fractions; GrabCut finds the real edge. `doctor` only shows that rembg is installed; with little free RAM try `--rembg u2netp` first and fall back to shapes. Use one shape per part: tray, tall cup, herbs that stick out. Add `--remove` polygons for hands, gloves and people.
- **`cut_through_pct` over 7** means the outline slices through a bowl or tray, or keeps background. Fix the shapes. It cannot see a tray that is missing completely, so look.
- **Do not polish the mask edge.** The mask only has to hold the right things. `--remove` finds the real edge within about 1% of the photo, so draw close to it but not over food.
- **Refine last.** With a generated scene, the outer rim (about 0.6% of the photo) comes from the scene and everything inside is the real food. Leftovers near the edge that the scene does not have are dropped. Without a scene, old background color is taken out of the edge. Fix what is left with `refine --cut` or `--keep`.

## Quality checks

`export` stops with exit code 4 if a check says FAIL: size, food brightness, clipping, white and green color, background, grain, LUT files.
Fix the step that caused it. `background dark` often fails outdoors: that photo needs a new scene (steps 9 to 12). If the person prefers the result anyway, write that in the run note.

`check` measures the generated image against the real dish:

| Number | Same dish, real runs | Different dish |
|---|---|---|
| `inliers` | 900 to 1300 | under 5 (stops) |
| `bend_pct` | 1 to 18; over 5 can leave a double outline | |
| `match_median` | 0.81 to 0.94 | |
| `changed_cells_pct` | 0 to 20 | |
| `reference_points` | under 25; more means it copied the reference dish | |
| `clutter_pct` | 5 or less; more means extra objects around the dish | |

Red boxes mean the food moved or was redrawn. `compose` puts the real food back, so judge the scene, then look at the tray edge and shadow at 100%.

## Rules

- Never approve a gate for the person, and never guess their answer.
- Generate one image per approval. If the tool's result is unclear, look before trying again.
- Never edit the original photo. Never commit photos.
- Keep settings, numbers and lessons in `jobs/<job>/notes.md`. Git ignores that folder.
