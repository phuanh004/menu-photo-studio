# Agent guide

- Follow `PLAYBOOK.md`. A person approves every gate; `--quote` holds their real words.
- `foodphoto/`: `color` (LUTs), `render` (stages, in strips to save memory), `masks`, `generated` (align, compare, composite), `refine` (last step), `tools` (which path), `report` (JSON to words), `qa`, `gates`, `images`.
- Test: `.venv/bin/python -m unittest discover -s tests`. Run it before every commit.
- Photos stay in `jobs/`, which git ignores. Small commits, plain messages, no co-author lines.
- Changed a threshold or prompt? Say in the commit which kind of photo it was tested on.
