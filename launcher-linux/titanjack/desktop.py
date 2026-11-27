"""Applications-menu integration (freedesktop .desktop entry and icon).

TitanJack integrates itself on first launch from wherever it was downloaded,
and rewrites the entry if the folder is later moved, similar to how many
portable Linux apps behave.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

APP_ID = "io.github.titanjack.Launcher"
LAUNCHER_DIR = Path(__file__).resolve().parents[1]
LAUNCH_SCRIPT = LAUNCHER_DIR / "titanjack.sh"
ICON_SOURCE = LAUNCHER_DIR / "data" / f"{APP_ID}.svg"

_DATA_HOME = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
APPLICATIONS_DIR = _DATA_HOME / "applications"
ICON_DIR = _DATA_HOME / "icons" / "hicolor" / "scalable" / "apps"
DESKTOP_FILE = APPLICATIONS_DIR / f"{APP_ID}.desktop"
ICON_FILE = ICON_DIR / f"{APP_ID}.svg"


def _quote_exec(path: Path) -> str:
    # Desktop Entry spec: quote arguments and escape reserved characters.
    text = str(path)
    for char in ("\\", '"', "`", "$"):
        text = text.replace(char, "\\" + char)
    return f'"{text}"'


def entry_text() -> str:
    return "\n".join([
        "[Desktop Entry]",
        "Type=Application",
        "Version=1.5",
        "Name=TitanJack",
        "GenericName=Game Launcher",
        "GenericName[es]=Lanzador de juegos",
        "GenericName[pt_BR]=Inicializador de jogos",
        "Comment=Play the native Linux port of Crash of the Titans",
        "Comment[es]=Juega al port nativo para Linux de Crash of the Titans",
        "Comment[pt_BR]=Jogue o port nativo para Linux de Crash of the Titans",
        f"Exec={_quote_exec(LAUNCH_SCRIPT)}",
        f"TryExec={LAUNCH_SCRIPT}",
        f"Path={LAUNCHER_DIR}",
        f"Icon={APP_ID}",
        "Terminal=false",
        "Categories=Game;ActionGame;",
        "Keywords=Crash;Titans;MojoRecomp;Xbox;Recomp;",
        f"StartupWMClass={APP_ID}",
        "StartupNotify=true",
        "SingleMainWindow=true",
        "X-TitanJack-Managed=true",
        "",
    ])


def is_integrated() -> bool:
    """True when an entry exists and points at this copy of TitanJack."""
    try:
        return (DESKTOP_FILE.read_text(encoding="utf-8") == entry_text() and
                ICON_FILE.read_bytes() == ICON_SOURCE.read_bytes())
    except OSError:
        return False


def _refresh_caches() -> None:
    # KDE Plasma keeps its own application database (sycoca); rebuild it so a
    # replaced icon or moved launcher shows up without logging out.
    for command in (["update-desktop-database", "-q", str(APPLICATIONS_DIR)],
                    ["gtk-update-icon-cache", "-q", "-t", "-f",
                     str(ICON_DIR.parents[1])],
                    ["kbuildsycoca6"],
                    ["kbuildsycoca5"]):
        if shutil.which(command[0]):
            subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           check=False)


def install() -> bool:
    """Create or update the menu entry. Returns True when something changed."""
    if is_integrated():
        return False
    APPLICATIONS_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ICON_SOURCE, ICON_FILE)
    tmp = DESKTOP_FILE.with_suffix(".tmp")
    tmp.write_text(entry_text(), encoding="utf-8")
    tmp.chmod(0o755)
    tmp.replace(DESKTOP_FILE)
    _refresh_caches()
    return True


def uninstall() -> bool:
    removed = False
    for path in (DESKTOP_FILE, ICON_FILE):
        try:
            path.unlink()
            removed = True
        except FileNotFoundError:
            pass
    if removed:
        _refresh_caches()
    return removed
