#!/usr/bin/env bash
# Run from a permanent unpacked location. Only modifies the user's profile.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
keys="${XDG_DATA_HOME:-$HOME/.local/share}/kglobalaccel"
conf="${XDG_DATA_HOME:-$HOME/.local/share}/fcitx5/addon"
auto="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
managed='X-TingDesk-Managed=1'
if [[ ${1:-} == --remove ]];then
  for f in "$apps"/tingdesk-{main,zh,en,cancelH,cancelJ}.desktop "$auto/tingdesk.desktop" "$conf/tingdesk.conf"; do
    if [[ -f $f ]] && grep -Fxq "$managed" "$f"; then
      link="$keys/${f##*/}"
      if [[ $(readlink "$link" || true) == "$f" ]];then unlink "$link";fi
      unlink "$f"
    fi
  done
  echo 'Removed TingDesk menu entries, shortcuts and plugin settings. Sign out and back in to apply.'
  exit
fi
if [[ -n ${TINGDESK_EXE:-} ]]; then
  bin=$TINGDESK_EXE
elif [[ -f $root/dist/TingDesk/TingDesk && -f $root/dist/TingDesk/_internal/ting-llm ]]; then
  bin="$root/dist/TingDesk/TingDesk"
else
  bin="$root/linux-x86_64/TingDesk"
fi
if [[ ! -f $bin || ! -x $bin ]];then echo 'Run bash start-linux.sh --check or set TINGDESK_EXE to an absolute executable path.';exit 1;fi
if [[ "$bin" != /* || "$bin" =~ [\"\$\%\`\\] ]];then echo 'Use an absolute path without special characters.';exit 1;fi
mkdir -p "$apps" "$keys"
desk(){
  local file=$1 name=$2 arg=$3 shortcut=$4
  if [[ -e $file ]] && ! grep -Fxq "$managed" "$file";then echo "File already exists: $file";exit 1;fi
  { printf '[Desktop Entry]\nType=Application\nName=%s\nExec="%s" %s\nIcon=%s/tools/app.png\nTerminal=false\nStartupNotify=false\nCategories=Utility;Accessibility;\n%s\n' "$name" "$bin" "$arg" "$root" "$managed"
    if [[ -n $shortcut ]];then printf 'X-KDE-Shortcuts=%s\n' "$shortcut";fi
  } > "$file"
}
desk "$apps/tingdesk-main.desktop" 'TingDesk' '' ''
if [[ -e "$conf/localvoice.conf" ]];then
  echo 'Keeping the existing Fcitx5 voice bridge.'
elif [[ -f "$root/linux/libtingdesk.so" ]] && command -v fcitx5 >/dev/null;then
  if [[ ! -e $conf/tingdesk.conf ]] || grep -Fxq "$managed" "$conf/tingdesk.conf"; then
    mkdir -p "$conf"
    printf '[Addon]\nName=TingDesk\nType=SharedLibrary\nLibrary=%s/linux/libtingdesk\nCategory=Module\nVersion=1.3.0\nOnDemand=False\nConfigurable=False\n%s\n' "$root" "$managed" > "$conf/tingdesk.conf"
  fi
else
  echo 'Fcitx5 or its plugin is missing. Use Copy in the results panel.'
fi
if [[ -e "$keys/localvoice-toggle.desktop" || -e "$keys/localvoice-english.desktop" ]];then
  echo 'LocalVoice already uses Win + H / J. Keeping these shortcuts. Use the bar or assign other keys to TingDesk.'
else
  for kind in zh en cancelH cancelJ;do
    case "$kind" in
      zh) name=Dictate; arg=zh; key=H;;
      en) name=Translate; arg=en; key=J;;
      cancelH) name='Cancel dictation'; arg=cancel; key=Shift+H;;
      cancelJ) name='Cancel translation'; arg=cancel; key=Shift+J;;
    esac
    f="tingdesk-$kind.desktop"
    desk "$apps/$f" "TingDesk · $name" "--$arg" "Meta+$key"
    if [[ ! -e $keys/$f && ! -L $keys/$f ]];then ln -s "$apps/$f" "$keys/$f";fi
  done
fi
if [[ ${1:-} == --autostart ]] || { [[ -f "$auto/tingdesk.desktop" ]] && grep -Fxq "$managed" "$auto/tingdesk.desktop"; }; then
  mkdir -p "$auto"
  desk "$auto/tingdesk.desktop" 'TingDesk' '--tray' ''
fi
if command -v kbuildsycoca6 >/dev/null && [[ -n ${DBUS_SESSION_BUS_ADDRESS:-} ]];then kbuildsycoca6 || true; fi
echo 'Menu added. Sign out and back in to enable KDE shortcuts and the input method plugin.'
