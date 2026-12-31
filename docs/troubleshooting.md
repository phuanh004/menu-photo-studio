# Troubleshooting

| Problem | Try |
|---|---|
| Part of the food is missing from the mask | add a `--shape` for that part: tall cup, herbs, handle |
| A hand, person or wall is in the mask | `--remove` polygon close to it, not over the food |
| Pale fringe on leaves or tray | nothing in the mask step; `refine` cleans it |
| Something is left after `refine` | `refine <job> --cut "x,y;x,y;x,y"` in 0-1 fractions of the photo |
| `background dark` fails | the photo has a bright or busy background; generate a scene |
| The generator added a second dish | attach only your photo, describe the table in words |
| The tray was bent or stretched | set the exact output size in pixels; or try another generator |
| The crop is tight | the scene was bent; a straighter one leaves more room |
| rembg is killed or slow | low memory; use `--shape` only |
| Photoshop does not answer | allow automation in System Settings > Privacy & Security, then `tools --live` |
| `NEEDS DECISION` and exit code 3 | not an error: a person has to approve that step |
