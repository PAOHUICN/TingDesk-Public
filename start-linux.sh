#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
if [ -n "${TINGDESK_EXE:-}" ]; then
  [[ "$TINGDESK_EXE" = /* && -f "$TINGDESK_EXE" && -x "$TINGDESK_EXE" ]] || { echo 'Set TINGDESK_EXE to the absolute path of an executable.' >&2; exit 1; }
  exec "$TINGDESK_EXE" "$@"
fi
for dir in dist/TingDesk linux-x86_64; do
  if [ -f "$dir/TingDesk" ] && [ -f "$dir/_internal/ting-llm" ]; then
    for file in "$dir/TingDesk" "$dir/_internal/ting-llm"; do
      if [ ! -x "$file" ]; then chmod u+x "$file"; fi
    done
    exec "$dir/TingDesk" "$@"
  fi
done
echo 'App files missing. Run bash build.sh first.' >&2
exit 1
