# How it works

1. **Mask.** Finds the food, tray and bowls. It only has to hold the right things; the edge is cleaned at the end.
2. **Grade.** Five small steps, each with its own sheet: contrast, greens and whites, background, highlights and shadows, sharpening. Food and background use separate color tables (LUTs), so a dark table does not darken the food.
3. **Generate.** An image tool replaces the scene. It gets the photo and a prompt, one image per approval.
4. **Compare.** Matches thousands of small details between the real and generated dish. This shows whether the food was moved, redrawn or bent, and whether a second dish appeared.
5. **Compose.** Places your real, graded food on the generated scene. The scene bends to fit the food, never the other way round.
6. **Refine.** Shifts the scene the last few pixels, then takes only the thin outer rim (about 0.6% of the photo) from it. That removes old background color from leaf tips. Leftovers near the edge, such as a hand, go too.

## Decisions

Each approval is tied to a fingerprint of the work. Change an earlier step and the later approvals reopen. An agent may get permission to work alone, but a bad result still comes back to you, and the final choice is always yours.

## What was measured

On three dishes and six generated images: a wrong dish matches fewer than 5 points, the right one hundreds. An image where the generator copied the reference dish scored 155 reference points against 3 or 4 for clean ones. These limits come from few photos, so trust your eyes first.
