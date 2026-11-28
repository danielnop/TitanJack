# Playing on Linux with TitanJack

[Español](LINUX.es.md)

TitanJack runs **Crash of the Titans** natively on Linux using the MojoRecomp
recompiled runtime. Nothing is emulated: the Xbox 360 code is translated to C++
and compiled on your own computer from **your own game disc image**.

> [!IMPORTANT]
> TitanJack does not include the game. You need your own legally obtained Xbox 360
> copy of **Crash of the Titans** as an `.iso` file.

## Contents

1. [Requirements](#1-requirements)
2. [Quick install (recommended)](#2-quick-install-recommended)
3. [Manual install by distribution](#3-manual-install-by-distribution)
4. [First run: installing the game](#4-first-run-installing-the-game)
5. [Using TitanJack](#5-using-titanjack)
6. [Where your files are](#6-where-your-files-are)
7. [Updating and uninstalling](#7-updating-and-uninstalling)
8. [Troubleshooting](#8-troubleshooting)

## 1. Requirements

| Item | Minimum |
| --- | --- |
| CPU | 64-bit x86 (x86_64) with AVX |
| GPU | Vulkan 1.3 driver (Mesa for AMD/Intel, proprietary driver for NVIDIA) |
| Disk | About 15 GB free while installing (ISO + extracted game + build files) |
| Desktop | Any Wayland or X11 desktop |
| Libraries | GTK 4, libadwaita 1.6 or newer, SDL3 |

Distributions known to ship everything needed:

| Distribution | Status |
| --- | --- |
| Arch Linux, CachyOS, EndeavourOS, Manjaro | Tested (CachyOS) |
| Fedora 41 or newer | Should work |
| Debian 13 (trixie) or newer | Should work |
| Ubuntu 25.04 or newer (and derivatives) | Should work |
| openSUSE Tumbleweed | Should work |
| Ubuntu 24.04 LTS, Debian 12, Linux Mint 22 | Too old (no SDL3 / old libadwaita) |

"Should work" means the packages exist but the full flow was only tested on CachyOS.
Reports are welcome.

## 2. Quick install (recommended)

Open a terminal and run:

```bash
git clone --recursive https://github.com/danielnop/TitanJack.git
cd TitanJack
./install.sh
```

The installer:

1. Detects your distribution and installs the required packages (asks for your password).
2. Builds the recompilation tools (a few minutes, only once).
3. Adds **TitanJack** to your applications menu.

The installer starts by asking for your language (English, Español, Português); the
suggested option is the language of your system, and your choice is also used for the
launcher. To skip the question: `./install.sh --lang es` (or `en`, `pt_br`).

If you only want to see which packages it would install: `./install.sh --print-deps`.

## 3. Manual install by distribution

Install `git` first, clone the repository, then install the packages for your system.

```bash
git clone --recursive https://github.com/danielnop/TitanJack.git
cd TitanJack
```

### Arch Linux / CachyOS / EndeavourOS / Manjaro

```bash
sudo pacman -S --needed git cmake ninja clang lld python rsync patch p7zip sdl3 freetype2 fontconfig vulkan-icd-loader python-gobject gtk4 libadwaita
```

GPU driver: `vulkan-radeon` (AMD), `vulkan-intel` (Intel) or `nvidia-utils` (NVIDIA).

### Fedora

```bash
sudo dnf install git cmake ninja-build clang lld python3 rsync patch p7zip p7zip-plugins SDL3-devel freetype-devel fontconfig-devel vulkan-loader mesa-vulkan-drivers python3-gobject gtk4 libadwaita
```

### Debian 13+ / Ubuntu 25.04+ / derivatives

```bash
sudo apt install git cmake ninja-build clang lld python3 rsync patch p7zip-full libsdl3-dev libfreetype-dev libfontconfig-dev libvulkan1 mesa-vulkan-drivers python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
```

### openSUSE Tumbleweed

```bash
sudo zypper install git cmake ninja clang lld python3 rsync patch 7zip SDL3-devel freetype2-devel fontconfig-devel libvulkan1 python3-gobject python3-gobject-Gdk typelib-1_0-Gtk-4_0 typelib-1_0-Adw-1
```

### Optional extras (all distributions)

- `gamemode`: asks the system to optimise performance while playing.
- `mangohud`: on-screen FPS and hardware monitor.

Both appear in TitanJack under **Launch Options** when installed.

### Finish the manual install

```bash
./install.sh --no-deps
```

## 4. First run: installing the game

1. Open **TitanJack** from your applications menu.
2. Select **Crash of the Titans** and click **SET UP**.
3. Choose **Install from ISO** and pick your `.iso` file
   (or **Use Extracted Folder** if you already extracted the disc).
4. TitanJack extracts the disc, verifies every important file with SHA-256 and then
   builds the native runtime. The first build takes roughly 10 to 20 minutes depending
   on your CPU; you can follow it in **Details**.
5. Click **PLAY**. The first time, choose the game language.

Your ISO is only read, never modified. Once installed you can delete or archive it.

### Getting the ISO from a `.7z` archive

If your backup is compressed:

```bash
7z x "Crash of the Titans.7z"
```

## 5. Using TitanJack

| Tab | What it does |
| --- | --- |
| **Overview** | Play, time played, last session, verify files, open game/saves folders, view the log |
| **Settings** | Display mode, aspect ratio, internal resolution, VSync, anti-aliasing, texture filtering, frame rate |
| **Languages** | Launcher language (English, Español, Português) and game language (English, Deutsch, Français, Español, Italiano, Nederlands; Brazilian Portuguese with the MojoRecomp Localization Pack) |
| **Launch Options** | GameMode, MangoHud, extra arguments, environment variables, rebuild the runtime, optional "Optimize for this CPU" build (experimental) |

Controls: an Xbox, PlayStation or generic controller works out of the box. Keyboard
bindings are listed in the main [README](../README.md#controls).

## 6. Where your files are

| Data | Location |
| --- | --- |
| Installed game | `~/Games/MojoRecomp-Games/cot` (change it in **Library Folder**) |
| Saves | `~/.local/share/MojoRecomp/saves/cot` |
| Game settings | `~/.config/MojoRecomp/cot/settings.toml` |
| Logs | `~/.local/state/MojoRecomp/cot/logs` |
| Launcher settings | `~/.config/TitanJack/launcher.json` |

## 7. Updating and uninstalling

Update:

```bash
cd TitanJack
git pull --recurse-submodules
```

Then open TitanJack, go to **Launch Options** and click **Rebuild**.

Uninstall with the included uninstaller:

```bash
./uninstall.sh
```

It asks for your language, then lets you choose what to remove and shows a summary
before deleting anything:

| Item | Removed by default |
| --- | --- |
| Applications menu entry and icon | Yes |
| Launcher settings (language, library, play time) | Yes |
| Game graphics settings, cache and logs | Yes (asks) |
| Installed game files | No (asks) |
| Saved games | No (asks, cannot be undone) |
| The TitanJack folder itself | No (asks) |

Your ISO is never touched, and system packages are not removed because other
applications may use them.

Non-interactive options: `./uninstall.sh --yes` (defaults only), `./uninstall.sh --all`
(also game files and the TitanJack folder; saves only with `--remove-saves`).

To remove only the menu entry: `launcher-linux/uninstall-desktop-entry.sh`.

## 8. Troubleshooting

**TitanJack does not open / says GTK 4 or libadwaita is missing.**
Install the launcher packages for your distribution (section 3). libadwaita must be 1.6
or newer.

**The runtime build fails with `SDL3` not found.**
Your distribution is too old to ship SDL3. Use one of the distributions listed in
section 1.

**The game window opens black or closes immediately.**
Check that Vulkan works: `vulkaninfo --summary` (package `vulkan-tools`). Then open
**Overview > View last log** and look for lines with `Vulkan` or `error`.

**No sound.**
TitanJack uses SDL3, which works with PipeWire and PulseAudio. Make sure your desktop's
audio output is not muted and check the log for `XAudio host output`.

**"This ISO does not look like Crash of the Titans" / verification failed.**
The disc image is damaged or is a different game or region build. The supported image
is the USA/Europe release (`default.xex` SHA-256
`e76824b242c6c628738c373bdf052d456945d8e343eb934100617fd423e86373`).

**I moved the TitanJack folder and the menu entry stopped working.**
Run `launcher-linux/titanjack.sh` once from the new location; the entry fixes itself.
