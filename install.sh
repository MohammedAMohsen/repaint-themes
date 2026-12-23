#!/bin/bash
# Repaint — install from the source folder into your home folder (no root needed).
#   ./install.sh               install or update
#   ./install.sh --uninstall   remove the app (run "repaint undo" first to bring back Ubuntu's own look)
# https://github.com/MohammedAMohsen/repaint-themes · GPL-3.0-or-later
set -euo pipefail

APP_ID=io.github.mohammedamohsen.Repaint
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="${PREFIX:-$HOME/.local}"
BIN="$PREFIX/bin"
SHARE="$PREFIX/share"
APP="$SHARE/repaint"
DESKTOP="$SHARE/applications/$APP_ID.desktop"
ICON="$SHARE/icons/hicolor/scalable/apps/$APP_ID.svg"
METAINFO="$SHARE/metainfo/$APP_ID.metainfo.xml"

ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$1"; }

if [ "${1:-}" = "--uninstall" ]; then
  if [ -x "$BIN/repaint" ]; then
    "$BIN/repaint" service off >/dev/null 2>&1 || true
    "$BIN/repaint" wallpaper-service off >/dev/null 2>&1 || true
  fi
  rm -rf "$APP"
  rm -f "$BIN/repaint" "$DESKTOP" "$ICON" "$METAINFO"
  update-desktop-database "$SHARE/applications" >/dev/null 2>&1 || true
  echo "Repaint removed. The applied theme stays until you choose another one in Settings › Appearance."
  exit 0
fi

echo "Installing Repaint into $PREFIX"

# what Repaint needs from Ubuntu
missing=()
python3 -c "import gi; gi.require_version('Gtk','4.0'); gi.require_version('Adw','1'); from gi.repository import Gtk, Adw" 2>/dev/null \
  || missing+=(python3-gi gir1.2-gtk-4.0 gir1.2-adw-1)
python3 -c "import PIL" 2>/dev/null || missing+=(python3-pil)
command -v gresource >/dev/null || missing+=(libglib2.0-bin)
command -v gtk-update-icon-cache >/dev/null || missing+=(gtk-update-icon-cache)
[ -d /usr/share/themes/Yaru-blue-dark ] || missing+=(yaru-theme-gtk)
[ -d /usr/share/gnome-shell/theme/Yaru-dark ] || missing+=(yaru-theme-gnome-shell)
if [ ! -d /usr/share/gnome-shell/extensions/user-theme@gnome-shell-extensions.gcampax.github.com ]; then
  if grep -q 'VERSION_ID="24' /etc/os-release 2>/dev/null; then missing+=(gnome-shell-extensions); else missing+=(gnome-shell-extension-user-theme); fi
fi

mkdir -p "$BIN" "$APP" "$(dirname "$DESKTOP")" "$(dirname "$ICON")" "$(dirname "$METAINFO")"
install -m 755 "$SRC/bin/repaint" "$BIN/repaint"
install -m 644 "$SRC"/src/{app.py,engine.py,preview.py,i18n.py,themes.json,light.json} "$APP/"
install -m 644 "$SRC/data/icons/$APP_ID.svg" "$ICON"
install -m 644 "$SRC/data/$APP_ID.metainfo.xml" "$METAINFO"
sed "s|@BINDIR@|$BIN|" "$SRC/data/$APP_ID.desktop.in" > "$DESKTOP"
update-desktop-database "$SHARE/applications" >/dev/null 2>&1 || true
gtk-update-icon-cache -q -t -f "$SHARE/icons/hicolor" >/dev/null 2>&1 || true
ok "command: $BIN/repaint"
ok "app: $APP"
ok "menu entry: Repaint"

# coming from "Ubuntu Themes" (the earlier name): carry your settings over, then rebuild the applied theme once
"$BIN/repaint" migrate >/dev/null 2>&1 || true
"$BIN/repaint" refresh 2>/dev/null | grep -v '^timing' | tail -n 1 | sed 's/^/  /' || true

if [ ${#missing[@]} -gt 0 ]; then
  echo
  warn "Repaint needs a few Ubuntu packages. Install them with:"
  echo "    sudo apt install ${missing[*]}"
fi
case ":$PATH:" in *":$BIN:"*) ;; *) warn "$BIN is not in your PATH yet: log out and in once to use the repaint command." ;; esac
echo
echo "Done. Open Repaint from your apps, or run: repaint"
