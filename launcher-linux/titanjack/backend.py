"""Non-UI logic for TitanJack, the Linux launcher for the MojoRecomp ports.

Paths follow the XDG base directory spec and match run-cot-linux.sh, so the
launcher and the plain script share saves, settings and logs.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import threading
import time
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .i18n import _

REPO_ROOT = Path(__file__).resolve().parents[2]
ART_DIR = REPO_ROOT / "launcher" / "public" / "art"


def _xdg(name: str, fallback: str) -> Path:
    value = os.environ.get(name)
    return Path(value) if value else Path.home() / fallback


DATA_HOME = _xdg("XDG_DATA_HOME", ".local/share") / "MojoRecomp"
CONFIG_HOME = _xdg("XDG_CONFIG_HOME", ".config") / "MojoRecomp"
STATE_HOME = _xdg("XDG_STATE_HOME", ".local/state") / "MojoRecomp"
# Launcher-only state lives under its own name; game data stays in the shared
# MojoRecomp directories used by the runtime and run-cot-linux.sh.
LAUNCHER_STATE = _xdg("XDG_CONFIG_HOME", ".config") / "TitanJack" / "launcher.json"
DEFAULT_LIBRARY = Path.home() / "Games" / "MojoRecomp-Games"


# --------------------------------------------------------------------------
# Game catalog (mirrors launcher/resources/games/*.toml)
# --------------------------------------------------------------------------

@dataclass
class IntegrityEntry:
    path: str
    size: int
    sha256: str


@dataclass
class GameInfo:
    id: str
    name: str
    runtime_version: str
    status: str
    playable: bool
    required: list[str]
    integrity: list[IntegrityEntry]
    icon: Path
    logo: Path


def load_catalog() -> list[GameInfo]:
    games: list[GameInfo] = []
    for manifest in sorted((REPO_ROOT / "launcher" / "resources" / "games").glob("*.toml")):
        with manifest.open("rb") as handle:
            data = tomllib.load(handle)
        files = data.get("files", {})
        games.append(GameInfo(
            id=data["id"],
            name=data["name"],
            runtime_version=data.get("runtime_version", "?"),
            status=data.get("status", "dev"),
            playable=bool(data.get("playable", False)),
            required=list(files.get("required", [])),
            integrity=[IntegrityEntry(e["path"], int(e["size"]), e["sha256"].lower())
                       for e in files.get("integrity", [])],
            icon=ART_DIR / f"{data['id']}-icon.png",
            logo=ART_DIR / f"{data['id']}-logo.png",
        ))
    # Playable titles first, like the Tauri sidebar.
    games.sort(key=lambda g: (not g.playable, g.name))
    return games


LANGUAGES = [
    # (profile, xbox_language, native name, english name, needs localization pack)
    ("en", 1, "English", "English", False),
    ("de", 3, "Deutsch", "German", False),
    ("fr", 4, "Français", "French", False),
    ("es", 5, "Español", "Spanish", False),
    ("it", 6, "Italiano", "Italian", False),
    ("nl", 16, "Nederlands", "Dutch", False),
    # Text-only community translation; keeps English voices (xbox_language 1).
    ("pt_br", 1, "Português (Brasil)", "Brazilian Portuguese", True),
]


def language_entry(profile: str):
    return next((entry for entry in LANGUAGES if entry[0] == profile), LANGUAGES[0])


# --------------------------------------------------------------------------
# Launcher state (library location, playtime, launch options)
# --------------------------------------------------------------------------

@dataclass
class GameState:
    installed_path: str = ""
    language_chosen: bool = False
    playtime_seconds: int = 0
    last_played: float = 0.0
    use_gamemode: bool = False
    use_mangohud: bool = False
    extra_env: str = ""
    extra_args: str = ""
    localization_pack: str = ""
    native_cpu: bool = False


@dataclass
class LauncherState:
    library: str = str(DEFAULT_LIBRARY)
    ui_language: str = ""
    desktop_integration: bool = True
    games: dict[str, GameState] = field(default_factory=dict)

    def game(self, game_id: str) -> GameState:
        return self.games.setdefault(game_id, GameState())

    @classmethod
    def load(cls) -> "LauncherState":
        try:
            raw = json.loads(LAUNCHER_STATE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        state = cls(library=raw.get("library", str(DEFAULT_LIBRARY)),
                    ui_language=raw.get("ui_language", ""),
                    desktop_integration=bool(raw.get("desktop_integration", True)))
        for game_id, values in raw.get("games", {}).items():
            known = {k: v for k, v in values.items() if k in GameState.__dataclass_fields__}
            state.games[game_id] = GameState(**known)
        return state

    def save(self) -> None:
        LAUNCHER_STATE.parent.mkdir(parents=True, exist_ok=True)
        payload = {"library": self.library, "ui_language": self.ui_language,
                   "desktop_integration": self.desktop_integration,
                   "games": {k: v.__dict__ for k, v in self.games.items()}}
        tmp = LAUNCHER_STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(LAUNCHER_STATE)


# --------------------------------------------------------------------------
# Runtime settings.toml (same schema the Tauri launcher writes)
# --------------------------------------------------------------------------

@dataclass
class RuntimeSettings:
    profile: str = "en"
    xbox_language: int = 1
    mode: str = "windowed"
    resolution_scale: int = 1
    aspect_ratio: str = "16:9"
    vsync: bool = False
    anti_aliasing: str = "fxaa_extreme"
    texture_filtering: str = "8x"
    frame_rate: str = "30"
    logging_enabled: bool = True


def settings_path(game_id: str) -> Path:
    return CONFIG_HOME / game_id / "settings.toml"


def load_settings(game_id: str) -> RuntimeSettings:
    settings = RuntimeSettings()
    try:
        with settings_path(game_id).open("rb") as handle:
            data = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError):
        return settings
    loc = data.get("localization", {})
    disp = data.get("display", {})
    gfx = data.get("graphics", {})
    adv = data.get("advanced", {})
    settings.profile = str(loc.get("profile", settings.profile))
    settings.xbox_language = int(loc.get("xbox_language", settings.xbox_language))
    settings.mode = str(disp.get("mode", settings.mode))
    settings.resolution_scale = int(disp.get("resolution_scale", settings.resolution_scale))
    settings.aspect_ratio = str(disp.get("aspect_ratio", settings.aspect_ratio))
    settings.vsync = bool(disp.get("vsync", settings.vsync))
    settings.anti_aliasing = str(gfx.get("anti_aliasing", settings.anti_aliasing))
    settings.texture_filtering = str(gfx.get("texture_filtering", settings.texture_filtering))
    settings.frame_rate = str(gfx.get("frame_rate", settings.frame_rate))
    settings.logging_enabled = bool(adv.get("logging_enabled", settings.logging_enabled))
    return settings


def _toml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def save_settings(game_id: str, s: RuntimeSettings) -> None:
    path = settings_path(game_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = (
        "schema_version = 1\n\n"
        "[localization]\n"
        f"profile = {_toml_str(s.profile)}\n"
        f"xbox_language = {int(s.xbox_language)}\n\n"
        "[display]\n"
        f"mode = {_toml_str(s.mode)}\n"
        'monitor = "primary"\n'
        'output_resolution = "desktop"\n'
        f"resolution_scale = {int(s.resolution_scale)}\n"
        f"aspect_ratio = {_toml_str(s.aspect_ratio)}\n"
        f"vsync = {'true' if s.vsync else 'false'}\n\n"
        "[graphics]\n"
        f"anti_aliasing = {_toml_str(s.anti_aliasing)}\n"
        f"texture_filtering = {_toml_str(s.texture_filtering)}\n"
        f"frame_rate = {_toml_str(s.frame_rate)}\n\n"
        "[advanced]\n"
        f"logging_enabled = {'true' if s.logging_enabled else 'false'}\n"
    )
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


# --------------------------------------------------------------------------
# Runtime build / location
# --------------------------------------------------------------------------

def runtime_binary(game_id: str) -> Path:
    return REPO_ROOT / "runtime" / "build-linux" / f"{game_id}-runtime"


def toolchain_ready() -> bool:
    build = REPO_ROOT / "thirdparty" / "build"
    return ((build / "XenonRecomp" / "XenonRecomp" / "XenonRecomp").is_file() and
            (build / "extract-xiso" / "extract-xiso").is_file() and
            (build / "FFmpeg" / "libmojorecomp-ffmpeg.so").is_file())


def extract_xiso_binary() -> Path:
    return REPO_ROOT / "thirdparty" / "build" / "extract-xiso" / "extract-xiso"


def runtime_version_string(game_id: str) -> str | None:
    binary = runtime_binary(game_id)
    if not binary.is_file():
        return None
    try:
        out = subprocess.run([str(binary), "--version"], capture_output=True,
                             text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    for line in out.splitlines():
        if "runtime" in line.lower():
            return line.split()[-1]
    return out.strip() or None


# --------------------------------------------------------------------------
# Long-running jobs (run on a worker thread; callbacks are marshalled by UI)
# --------------------------------------------------------------------------

class Cancelled(Exception):
    pass


class Job:
    """A cancellable background task reporting progress and log lines."""

    def __init__(self, on_progress: Callable[[float, str], None],
                 on_log: Callable[[str], None]):
        self.on_progress = on_progress
        self.on_log = on_log
        self.cancelled = threading.Event()
        self.process: subprocess.Popen | None = None

    def cancel(self) -> None:
        self.cancelled.set()
        if self.process and self.process.poll() is None:
            self.process.terminate()

    def check(self) -> None:
        if self.cancelled.is_set():
            raise Cancelled()

    def run_command(self, args: list[str], cwd: Path | None = None,
                    line_hook: Callable[[str], None] | None = None) -> None:
        self.on_log("$ " + " ".join(args))
        self.process = subprocess.Popen(args, cwd=cwd, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, bufsize=0)
        buffer = b""
        assert self.process.stdout
        while True:
            chunk = self.process.stdout.read(4096)
            if not chunk:
                break
            buffer += chunk
            # Progress meters use carriage returns; treat them as line breaks.
            parts = re.split(rb"[\r\n]", buffer)
            buffer = parts.pop()
            for part in parts:
                line = part.decode("utf-8", "replace").strip()
                if not line:
                    continue
                if line_hook:
                    line_hook(line)
                else:
                    self.on_log(line)
        code = self.process.wait()
        self.check()
        if code != 0:
            raise RuntimeError(f"{Path(args[0]).name} exited with code {code}")


def sha256_with_progress(job: Job, path: Path, base: float, span: float, label: str) -> str:
    digest = hashlib.sha256()
    total = max(1, path.stat().st_size)
    done = 0
    with path.open("rb") as handle:
        while chunk := handle.read(8 << 20):
            job.check()
            digest.update(chunk)
            done += len(chunk)
            job.on_progress(base + span * done / total, label)
    return digest.hexdigest()


def verify_game(job: Job, game: GameInfo, root: Path, base: float = 0.0,
                span: float = 1.0) -> list[str]:
    """Return a list of human-readable problems (empty when valid)."""
    problems: list[str] = []
    for name in game.required:
        if not (root / name).is_file():
            problems.append(_("Missing {name}").format(name=name))
    if problems:
        return problems
    count = max(1, len(game.integrity))
    for index, entry in enumerate(game.integrity):
        target = root / entry.path
        step_base = base + span * index / count
        if target.stat().st_size != entry.size:
            problems.append(_("{path}: unexpected size").format(path=entry.path))
            continue
        actual = sha256_with_progress(job, target, step_base, span / count,
                                      _("Verifying {path}").format(path=entry.path))
        job.on_log(f"{entry.path}: sha256 {actual}")
        if actual != entry.sha256:
            problems.append(_("{path}: SHA-256 mismatch").format(path=entry.path))
    return problems


def install_from_iso(job: Job, game: GameInfo, iso: Path, destination: Path) -> None:
    tool = extract_xiso_binary()
    if not tool.is_file():
        raise RuntimeError(_("extract-xiso is not built yet. Build the runtime toolchain first."))
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and any(destination.iterdir()):
        raise RuntimeError(_("Destination folder is not empty: {path}").format(path=destination))

    # Listing gives the total payload size for an accurate progress bar.
    job.on_progress(0.0, _("Reading ISO"))
    listing = subprocess.run([str(tool), "-l", str(iso)], capture_output=True, text=True)
    sizes = [int(m.group(1)) for m in re.finditer(r"\((\d+) bytes\)", listing.stdout)]
    total = max(1, sum(sizes))
    if not any(f"/{name} " in listing.stdout for name in game.required):
        raise RuntimeError(_("This ISO does not look like {name}").format(name=game.name))

    staging = destination.with_name(destination.name + ".partial")
    shutil.rmtree(staging, ignore_errors=True)
    staging.parent.mkdir(parents=True, exist_ok=True)
    finished = 0
    current: tuple[str, int] | None = None
    pattern = re.compile(r"extracting (.+?) \((\d+) bytes\)(?: \[(\d+)%\])?")

    def hook(line: str) -> None:
        nonlocal finished, current
        match = pattern.search(line)
        if not match:
            if line.startswith(("extract-xiso", "extracting")) or "files in" in line:
                job.on_log(line)
            return
        name, size, pct = match.group(1), int(match.group(2)), match.group(3)
        if current is None or current[0] != name:
            if current is not None:
                finished += current[1]
            current = (name, size)
            job.on_log(f"extracting {name}")
        partial = size * int(pct) / 100 if pct else 0
        job.on_progress(0.75 * (finished + partial) / total,
                        _("Extracting {name}").format(name=Path(name).name))

    try:
        job.run_command([str(tool), "-x", str(iso), "-d", str(staging)], line_hook=hook)
        job.on_progress(0.75, _("Verifying files"))
        problems = verify_game(job, game, staging, base=0.75, span=0.25)
        if problems:
            raise RuntimeError(_("Verification failed: {problems}").format(problems="; ".join(problems)))
        if destination.exists():
            destination.rmdir()  # verified empty above
        staging.rename(destination)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    job.on_progress(1.0, _("Installed"))


def runtime_native_cpu() -> bool | None:
    """Whether the current runtime build targets this CPU (None if not built)."""
    cache = REPO_ROOT / "runtime" / "build-linux" / "CMakeCache.txt"
    try:
        for line in cache.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("MOJORECOMP_NATIVE_CPU:"):
                return line.split("=", 1)[1].strip().upper() in ("ON", "1", "TRUE", "YES")
    except OSError:
        return None
    return False


def build_runtime(job: Job, game_root: Path, native_cpu: bool = False) -> None:
    if not toolchain_ready():
        job.on_progress(0.05, _("Preparing build toolchain"))
        job.run_command(["bash", str(REPO_ROOT / "setup-linux.sh")], cwd=REPO_ROOT)
    job.on_progress(0.4, _("Recompiling game code and runtime"))
    steps = 0

    def hook(line: str) -> None:
        nonlocal steps
        job.on_log(line)
        match = re.match(r"\[(\d+)/(\d+)\]", line)
        if match:
            done, total = int(match.group(1)), int(match.group(2))
            job.on_progress(0.4 + 0.6 * done / max(1, total), _("Building runtime"))
        elif "Recompiling functions" in line:
            pct = re.search(r"([\d.]+)%", line)
            if pct:
                job.on_progress(0.4, _("Translating PowerPC code ({pct}%)").format(pct=f"{float(pct.group(1)):.0f}"))

    os.environ["MOJORECOMP_NATIVE_CPU"] = "1" if native_cpu else "0"
    job.run_command(["bash", str(REPO_ROOT / "build-linux.sh"), str(game_root)],
                    cwd=REPO_ROOT, line_hook=hook)
    job.on_progress(1.0, _("Runtime ready"))


# --------------------------------------------------------------------------
# Running the game
# --------------------------------------------------------------------------

class GameSession:
    """A running runtime process with log capture and playtime tracking."""

    def __init__(self, game: GameInfo, state: GameState, settings: RuntimeSettings,
                 on_exit: Callable[[int, float], None]):
        self.game = game
        self.on_exit = on_exit
        self.started = time.time()
        logs = STATE_HOME / game.id / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        self.log_path = logs / "runtime.log"

        save_root = DATA_HOME / "saves" / game.id
        roots = {
            "MOJORECOMP_SAVE_ROOT": save_root,
            "MOJORECOMP_CONTENT_ROOT": DATA_HOME / game.id / "content",
            "MOJORECOMP_CACHE_ROOT": DATA_HOME / game.id / "cache",
            "MOJORECOMP_UTILITY_ROOT": DATA_HOME / game.id / "utility",
            "MOJORECOMP_LOG_ROOT": logs,
        }
        env = dict(os.environ)
        for key, path in roots.items():
            path.mkdir(parents=True, exist_ok=True)
            env[key] = str(path)
        env["MOJORECOMP_VULKAN_PRESENT"] = "1"
        env["MOJORECOMP_FRAME_RATE"] = settings.frame_rate
        for line in state.extra_env.splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                env[key.strip()] = value.strip()

        command: list[str] = []
        if state.use_gamemode and shutil.which("gamemoderun"):
            command.append("gamemoderun")
        if state.use_mangohud and shutil.which("mangohud"):
            command.append("mangohud")
        command += [str(runtime_binary(game.id)), "--cpu",
                    "--config", str(settings_path(game.id)),
                    "--game-root", state.installed_path]
        if language_entry(settings.profile)[4]:
            pack = Path(state.localization_pack)
            if not state.localization_pack or not pack.is_dir():
                raise OSError(_("The Localization Pack folder is missing: {path}")
                              .format(path=state.localization_pack or "-"))
            command += ["--game-overlay", str(pack)]
        command += [arg for arg in state.extra_args.split() if arg]

        log = self.log_path.open("w", encoding="utf-8")
        log.write("=== MojoRecomp Runtime Log v1 (TitanJack launcher) ===\n")
        log.write(f"session_unix={int(self.started)}\ngame_id={game.id}\n")
        log.write("command=" + " ".join(command) + "\n")
        log.flush()
        target = log if settings.logging_enabled else subprocess.DEVNULL
        self.process = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL,
                                        stdout=target, stderr=target,
                                        start_new_session=True)
        log.close()
        threading.Thread(target=self._wait, daemon=True).start()

    def _wait(self) -> None:
        code = self.process.wait()
        self.on_exit(code, time.time() - self.started)

    def running(self) -> bool:
        return self.process.poll() is None

    def stop(self) -> None:
        if self.running():
            try:
                os.killpg(self.process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass


def format_playtime(seconds: int) -> str:
    if seconds < 60:
        return _("Never") if seconds == 0 else _("Less than a minute")
    hours, rem = divmod(seconds, 3600)
    minutes = rem // 60
    if hours:
        return f"{hours} h {minutes} min"
    return f"{minutes} min"


def format_last_played(timestamp: float) -> str:
    if not timestamp:
        return _("Never")
    delta = time.time() - timestamp
    if delta < 120:
        return _("Just now")
    if delta < 3600:
        return _("{n} min ago").format(n=int(delta // 60))
    if delta < 86400:
        return _("{n} h ago").format(n=int(delta // 3600))
    if delta < 86400 * 2:
        return _("Yesterday")
    return time.strftime("%Y-%m-%d", time.localtime(timestamp))
