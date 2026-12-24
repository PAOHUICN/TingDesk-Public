#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
"${PYTHON:-python3}" -c 'import sys; assert (3,12)<=sys.version_info[:2]<(3,15), "Python 3.12-3.14 required"'
"${PYTHON:-python3}" -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: -r requirements-build.txt
.venv/bin/python tools/build.py "$@"
