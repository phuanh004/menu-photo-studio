# Generating a scene with Muse

Muse's image tool cannot be called from a script. The agent calls it in chat;
`scripts/muse_scene.py` prepares the request and checks the saved file.

## Before the call

1. The `generate` gate must be approved in the person's own words. One approval
   is one image. Never retry on the same approval, even if the result is bad.
2. Run `.venv/bin/python scripts/muse_scene.py plan <job>`. It refuses while
   the gate is open, and prints the exact output size to request.
3. Attach only `jobs/<job>/photo`. The prompt describes the table in words:
   with the reference attached, Muse once copied that dish into the scene.
4. Send the prompt from `jobs/<job>/prompt.md` word for word. Do not add
   details from the chat; the person approved that text.

## The call

- There is no aspect-ratio picker, only an exact pixel size. Set the size the
  plan printed. Asking for "3:4" in words alone once returned 4:5, and once
  returned near 3:4 with the reference tray copied into the background.
- The tool redraws the whole frame. It is not a pixel
  edit and does not keep the original food pixels, however faithful it looks.
  That is why `compose` puts the real food back on top.
- The result may be WebP. Save the file exactly as returned: no resize, no
  re-encode, no rename that changes the extension. Report its pixel size.

## After the call

1. Look at the image yourself before anything else. Check for the failures
   numbers miss: a second tray or the reference's food copied in, the tray
   tilted, stretched or re-centred, food added or missing, hands left in.
2. Run `.venv/bin/python scripts/muse_scene.py check <job> <saved-file>`.
   It refuses while the `generate` gate is open, and checks that it is
   a real image that decodes, and its format, orientation and frame shape. A FAIL goes to the person; it is not a retry.
3. Only then run the playbook's `check <job> <saved-file>`, which measures
   whether the food moved, was redrawn, or a second dish appeared, and stop at the `generated` gate.
