#!/bin/sh
# Create .venv, install requirements, run the tests. Add --mask for the optional rembg model.
set -e
cd "$(dirname "$0")"
python3 -m venv .venv || { echo "python3-venv is missing: apt install -y python3-venv"; exit 1; }
.venv/bin/pip install -q -r requirements.txt
[ "$1" = "--mask" ] && .venv/bin/pip install -q -r requirements-mask.txt
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m foodphoto doctor
