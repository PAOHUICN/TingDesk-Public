#!/bin/bash
set -eu
cd "$(dirname "$0")"
if command -v python3.12 >/dev/null;then export PYTHON=python3.12;fi
exec bash build.sh "$@"
