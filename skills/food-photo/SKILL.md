---
name: food-photo
description: Turn a real dish photo into a menu photo in a reference style, step by step, with the person approving each step. Use for restaurant food photos, menu posters, color matching to a reference, or LUT export.
---

# Menu photo

1. Read `PLAYBOOK.md` in full, run `./setup.sh` once, then `tools` to choose the path for this machine.
2. Look at the photo and the reference yourself. Say in one or two sentences what differs: background, light, whites, greens, sharpness.
3. Follow the steps in order. At each `NEEDS DECISION`, fill the JSON report, send the words and tables from `report` with the sheet, and stop.
4. The scripts do color, masks, checks and compositing. You choose mask shapes and settings by looking at the sheets; numbers alone miss bad edges.
5. For generation, use `prompts/<your agent>.md`. Generate only after the person approves the `generate` gate. Muse agents: follow `muse.md` in this folder and check the saved file with `scripts/muse_scene.py`.
6. `refine` is the last step: clean the edge there, not in the mask.
7. With `permit`, work through to `versions` alone and send one report. Never choose for the person.
8. Keep notes for the next photo in `jobs/<job>/notes.md`.
