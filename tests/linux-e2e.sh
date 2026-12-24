#!/usr/bin/env bash
# The text-only path needs neither a recording nor an audio server.
set -euo pipefail
unset TEST_TEXT
if [[ ${1:-} == --text ]]; then
    export TEST_TEXT=1 PULSE_SERVER=unix:/nonexistent
elif [[ -z ${TINGDESK_TEST_WAV:-} || ! -f $TINGDESK_TEST_WAV ]]; then
    echo "Set TINGDESK_TEST_WAV to an authorized local Mandarin WAV first." >&2
    exit 2
else
    export TINGDESK_TEST_WAV="$(realpath -- "$TINGDESK_TEST_WAV")"
    test -x /usr/bin/parecord
    for tool in pactl paplay; do command -v "$tool" >/dev/null; done
fi
cd "$(dirname "$0")/.."
test -f linux/libtingdesk.so
for tool in dbus-run-session xvfb-run fcitx5; do command -v "$tool" >/dev/null; done
unset TINGDESK_EXE TINGDESK_MODELS DBUS_SESSION_BUS_ADDRESS WAYLAND_DISPLAY SESSION_MANAGER
export PULSE_SERVER="${PULSE_SERVER:-unix:$XDG_RUNTIME_DIR/pulse/native}"
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
export XDG_RUNTIME_DIR="$d/run" XDG_CONFIG_HOME="$d/conf" XDG_DATA_HOME="$d/data" XDG_CACHE_HOME="$d/cache" HOME="$d/home"
export XDG_SESSION_TYPE=x11 QT_QPA_PLATFORM=xcb QT_IM_MODULE=fcitx
mkdir -m700 "$XDG_RUNTIME_DIR" "$HOME"
unset TEST_BAR QT_SCREEN_SCALE_FACTORS
export QT_SCALE_FACTOR=1
case "${1:-}" in
  --buttons|--icons)
    for tool in openbox xdotool; do command -v "$tool" >/dev/null; done
    export TEST_BAR="${1#--}"
    if [[ $TEST_BAR == icons ]]; then
      mkdir -p "$XDG_CONFIG_HOME/TingDesk"
      printf '[General]\niconsOnly=true\n' > "$XDG_CONFIG_HOME/TingDesk/TingDesk.conf"
    fi ;;
  ""|--text) ;;
  *) echo "Usage: bash tests/linux-e2e.sh [--text|--buttons|--icons]" >&2; exit 2 ;;
esac
bash start-linux.sh --check
bash linux/integrate.sh --autostart
xvfb-run -a dbus-run-session -- bash -euc '
  fcitx5 --disable all --enable tingdesk,keyboard,dbus,dbusfrontend >"$XDG_RUNTIME_DIR/loader.log" 2>&1 &
  pid=$!
  trap "kill $pid || true" EXIT
  for i in {1..50}; do test -S "$XDG_RUNTIME_DIR/local-voice-fcitx.sock" && break; sleep .1; done
  test -S "$XDG_RUNTIME_DIR/local-voice-fcitx.sock" || { cat "$XDG_RUNTIME_DIR/loader.log"; exit 1; }
  if [[ -n ${TEST_BAR:-} ]]; then
    openbox --sm-disable >"$XDG_RUNTIME_DIR/wm.log" 2>&1 &
    wm=$!
    sleep .5
    kill -0 "$wm" || { cat "$XDG_RUNTIME_DIR/wm.log"; exit 1; }
  fi
  /usr/bin/python3 tests/linux_desktop.py
'
bash linux/integrate.sh --remove
