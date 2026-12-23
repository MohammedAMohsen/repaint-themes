<p align="center">
  <img src="data/icons/io.github.mohammedamohsen.Repaint.svg" width="112" alt="Repaint icon">
</p>

<h1 align="center">Repaint</h1>

<p align="center"><b>Color themes for Ubuntu — dark and light, built on Yaru</b></p>

<p align="center">
  <a href="https://github.com/MohammedAMohsen/repaint-themes/releases/latest"><img src="https://img.shields.io/github/v/release/MohammedAMohsen/repaint-themes?color=E95420&label=release" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04%2B-E95420?logo=ubuntu&logoColor=white" alt="Ubuntu 24.04 and newer">
  <img src="https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white" alt="Python 3">
  <img src="https://img.shields.io/badge/GTK-4-4A86CF?logo=gtk&logoColor=white" alt="GTK 4">
  <img src="https://img.shields.io/badge/libadwaita-1.5%2B-3584E4?logo=gnome&logoColor=white" alt="libadwaita">
  <img src="https://img.shields.io/badge/Shell-Bash-4EAA25?logo=gnubash&logoColor=white" alt="Bash">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-blue" alt="GPL-3.0 license"></a>
  <a href="https://github.com/MohammedAMohsen/repaint-themes/stargazers"><img src="https://img.shields.io/github/stars/MohammedAMohsen/repaint-themes?style=flat&logo=github" alt="Stars"></a>
</p>

<p align="center">
  <img src="docs/screenshots/main.png" width="860" alt="Repaint: pick a theme and preview it on your own wallpaper">
</p>

Repaint recolors your whole Ubuntu desktop in one click — the system menus, your apps, folder icons, the dock and the terminal. Every theme is built on Ubuntu's own **Yaru** theme, so everything keeps the polish of Ubuntu, only in new colors. Pick one of 45 hand-tuned themes, let your wallpaper choose the colors, or make your own.

## Features

- 🎨 **45 hand-tuned themes** — Everforest, Gruvbox, Nord, Catppuccin, Tokyo Night, Rosé Pine, Dracula, Kanagawa and many more, each with a **dark and a light version**.
- 🖼️ **From your wallpaper** — a theme made from your picture, rebuilt automatically when the wallpaper changes. Choose among several accent colors it finds.
- ✏️ **Make your own** — three colors are enough: background, text and accent.
- 🖥️ **The whole desktop** — GNOME Shell menus, GTK3 and GTK4/libadwaita apps, folder and app icons, the Ubuntu Dock and the terminal (Ptyxis or GNOME Terminal). The top bar stays exactly as Ubuntu ships it.
- 🌗 **Follows dark and light** — switch in Quick Settings and the theme follows. For light, keep Ubuntu's pure white surfaces or use the theme's own light colors.
- 👀 **Live preview** — see a theme on your real wallpaper before applying, and compare up to four themes side by side.
- ✅ **Readable by design** — text contrast is checked for every theme, in both styles; filter for themes that are easy on the eyes.
- ⚡ **Fast and smooth** — themes are built in the background, cached, and switched in one step, without flicker.
- ↩️ **Always reversible** — one click (or `repaint undo`) brings back Ubuntu's original look. Repaint writes only inside your home folder.
- 🌍 **Arabic and English**, with a light, dark or system-following app appearance.

## Screenshots

| Your desktop, light | Your desktop, dark |
|:---:|:---:|
| <img src="docs/screenshots/desktop-light.png" width="420" alt="Files and Quick Settings in a light theme"> | <img src="docs/screenshots/desktop-dark.png" width="420" alt="Settings in a dark theme"> |

| Light style | Pure white or theme colors | Compare themes |
|:---:|:---:|:---:|
| <img src="docs/screenshots/light.png" width="280" alt="Light style preview"> | <img src="docs/screenshots/light-styles.png" width="280" alt="Choosing the light style"> | <img src="docs/screenshots/compare.png" width="280" alt="Four themes side by side"> |

| Make your own | From your wallpaper |
|:---:|:---:|
| <img src="docs/screenshots/custom.png" width="420" alt="Making a theme from three colors"> | <img src="docs/screenshots/wallpaper.png" width="420" alt="A theme made from the wallpaper"> |

## Install

**Requirements:** Ubuntu 24.04 LTS or newer, with the default Ubuntu desktop (GNOME and Yaru).

### Option 1 — Debian package (recommended)

1. Download the `.deb` file (for example `repaint_1.0.1_all.deb`) from the **Assets** of the [latest release](https://github.com/MohammedAMohsen/repaint-themes/releases/latest).
2. Double-click it to install with App Center, or run these in a terminal, from the folder you downloaded it to:

```bash
cd ~/Downloads
sudo apt install ./repaint_*_all.deb
```

### Option 2 — from source, no root needed

```bash
git clone https://github.com/MohammedAMohsen/repaint-themes.git
cd repaint-themes
./install.sh
```

The script installs into `~/.local` and tells you if an Ubuntu package is missing.

> **First time only:** to recolor the system menus, Repaint uses GNOME's *User Themes* extension. If it was just installed, log out and back in once, then apply your theme again. Repaint tells you when this is needed.

## Use

Open **Repaint** from your apps, pick a theme, look at the preview, and press **Apply**.

Everything is also available from the terminal:

| Command | What it does |
|---|---|
| `repaint` | Open the app |
| `repaint status` | Show the applied theme |
| `repaint doctor` | Check everything and explain what looks wrong |
| `repaint service on` | Follow the dark/light switch automatically |
| `repaint wallpaper-service on` | Rebuild the wallpaper theme when the picture changes |
| `repaint undo` | Remove everything Repaint added and bring back Ubuntu's look |

## Uninstall

1. Bring back Ubuntu's own look: **Preferences › Restore original Ubuntu** in the app, or `repaint undo`.
2. Remove the app: `sudo apt remove repaint` (Debian package) or `./install.sh --uninstall` (from source).

## Compatibility

| Ubuntu | Status |
|---|---|
| 26.04 LTS | ✅ Developed and tested |
| 26.10 | ✅ Supported |
| 24.04 LTS | ✅ Supported — GNOME Terminal colors; after switching dark/light, reopen apps to see their new colors |
| 22.04 LTS | ❌ Too old (libadwaita 1.1) |

Found a problem on your system? [Open an issue](https://github.com/MohammedAMohsen/repaint-themes/issues) and paste the output of `repaint doctor`.

## How it works

Repaint reads Ubuntu's Yaru theme files and writes recolored copies into your home folder (`~/.themes`, `~/.local/share/icons`), plus the color settings that libadwaita apps read (`~/.config/gtk-4.0/gtk.css`). It never changes system files. A small optional background service follows the dark/light switch and your wallpaper; it runs only while one of those features is on.

## Contributing

Ideas, bug reports, new themes and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). You are free to study and improve Repaint under its license; please keep the author's credit and do not present modified copies as the original (see [NOTICE](NOTICE)).

## Support the project

If Repaint makes your desktop nicer, please **⭐ star this repository** — it is a simple way to say thanks, and it helps other Ubuntu users find it.

## Credits

- Built on [Yaru](https://github.com/ubuntu/yaru), the Ubuntu community theme.
- Color palettes are based on the original themes by their authors; their names belong to them.
- Repaint is an independent project, not affiliated with or endorsed by Canonical. Ubuntu is a registered trademark of Canonical Ltd.

## License

Repaint is free software under the [GNU General Public License v3.0 or later](LICENSE), with the additional attribution terms in [NOTICE](NOTICE).

<p align="center">
  <a href="https://github.com/MohammedAMohsen">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/signature-dark.png">
      <img src="docs/signature-light.png" alt="Mohammed Mohsen" width="240">
    </picture>
  </a>
  <br>
  <sub>© 2026 Mohammed Mohsen</sub>
</p>
