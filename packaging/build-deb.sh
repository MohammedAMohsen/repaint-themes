#!/bin/bash
# Builds dist/repaint_<version>_all.deb — install it by double-clicking (App Center)
# or with: sudo apt install ./dist/repaint_<version>_all.deb
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_ID=io.github.mohammedamohsen.Repaint
VERSION="$(sed -n "s/^TOOL_RELEASE = '\(.*\)'/\1/p" "$ROOT/bin/repaint")"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
PKG="$STAGE/repaint"

install -Dm755 "$ROOT/bin/repaint" "$PKG/usr/bin/repaint"
for f in app.py engine.py preview.py i18n.py themes.json light.json; do
  install -Dm644 "$ROOT/src/$f" "$PKG/usr/share/repaint/$f"
done
install -Dm644 "$ROOT/data/icons/$APP_ID.svg" "$PKG/usr/share/icons/hicolor/scalable/apps/$APP_ID.svg"
install -Dm644 "$ROOT/data/$APP_ID.metainfo.xml" "$PKG/usr/share/metainfo/$APP_ID.metainfo.xml"
mkdir -p "$PKG/usr/share/applications"
sed "s|@BINDIR@|/usr/bin|" "$ROOT/data/$APP_ID.desktop.in" > "$PKG/usr/share/applications/$APP_ID.desktop"
install -Dm644 "$ROOT/NOTICE" "$PKG/usr/share/doc/repaint/NOTICE"
cat > "$PKG/usr/share/doc/repaint/copyright" <<EOF
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Upstream-Name: Repaint
Source: https://github.com/MohammedAMohsen/repaint-themes

Files: *
Copyright: 2026 Mohammed Alaa Aldeen Mohsen
License: GPL-3.0-or-later
 With additional terms under section 7 of the GPL, see /usr/share/doc/repaint/NOTICE.
 On Debian and Ubuntu systems, the full text of the GNU General Public License
 version 3 can be found in /usr/share/common-licenses/GPL-3.
EOF
find "$PKG/usr" -name __pycache__ -prune -exec rm -rf {} +
SIZE="$(du -sk "$PKG/usr" | cut -f1)"

mkdir -p "$PKG/DEBIAN"
cat > "$PKG/DEBIAN/control" <<EOF
Package: repaint
Version: $VERSION
Section: gnome
Priority: optional
Architecture: all
Installed-Size: $SIZE
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.5), libglib2.0-bin, yaru-theme-gtk, yaru-theme-gnome-shell, yaru-theme-icon
Recommends: python3-pil, gtk-update-icon-cache, gnome-shell-extension-user-theme | gnome-shell-extensions
Maintainer: Mohammed Alaa Aldeen Mohsen <dev.albasha@gmail.com>
Homepage: https://github.com/MohammedAMohsen/repaint-themes
Description: Color themes for Ubuntu, dark and light
 Repaint recolors the whole Ubuntu desktop in one click: system menus,
 GTK3 and GTK4 apps, folder icons, the dock and the terminal. Every theme is
 built on Ubuntu's own Yaru theme. 45 hand-tuned themes, a theme made from
 your wallpaper, or your own colors; follows the dark/light switch; one click
 brings back Ubuntu's original look.
EOF
cat > "$PKG/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = "configure" ]; then
  command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/share/applications || true
  command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
fi
exit 0
EOF
cat > "$PKG/DEBIAN/prerm" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = "remove" ]; then
  echo "Repaint: to bring back Ubuntu's own look, run 'repaint undo' before removing (or pick a color in Settings › Appearance)."
fi
exit 0
EOF
chmod 755 "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/prerm"

mkdir -p "$ROOT/dist"
OUT="$ROOT/dist/repaint_${VERSION}_all.deb"
dpkg-deb --root-owner-group -Zxz --build "$PKG" "$OUT" >/dev/null
echo "built $OUT ($(du -h "$OUT" | cut -f1))"
