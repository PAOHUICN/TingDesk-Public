#!/usr/bin/env bash
set -eu
base=$(cd "$(dirname "$0")" && pwd)
if [[ -n "${PYTHON:-}" ]]; then exec "$PYTHON" "$base/download-models.py" "$@"; fi
for py in "$base/.venv/bin/python" python3.12 python3.13 python3.14 python3; do
  if command -v "$py" >/dev/null 2>&1; then exec "$py" "$base/download-models.py" "$@"; fi
done
echo 'Please install Python 3.12 or later.' >&2
exit 1
