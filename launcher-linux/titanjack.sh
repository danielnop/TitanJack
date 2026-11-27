#!/usr/bin/env bash
# Starts TitanJack, the GTK4/libadwaita launcher for the MojoRecomp Linux runtime.
# On first launch TitanJack adds itself to the applications menu.
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$HERE"

missing=""
if ! command -v python3 >/dev/null 2>&1; then
    missing="python3"
elif ! python3 - <<'PY' 2>/dev/null
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw
assert (Adw.get_major_version(), Adw.get_minor_version()) >= (1, 6)
PY
then
    missing="PyGObject, GTK 4 and libadwaita 1.6+"
fi

if [[ -n "$missing" ]]; then
    message="TitanJack needs: $missing.
Arch: sudo pacman -S python-gobject gtk4 libadwaita
Debian/Ubuntu: sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1
Fedora: sudo dnf install python3-gobject gtk4 libadwaita"
    echo "$message" >&2
    if command -v zenity >/dev/null 2>&1; then
        zenity --error --title="TitanJack" --text="$message" 2>/dev/null || true
    elif command -v kdialog >/dev/null 2>&1; then
        kdialog --title "TitanJack" --error "$message" 2>/dev/null || true
    elif command -v notify-send >/dev/null 2>&1; then
        notify-send "TitanJack" "$message" || true
    fi
    exit 1
fi

exec python3 -m titanjack "$@"
