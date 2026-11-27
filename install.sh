#!/usr/bin/env bash
# TitanJack installer for Linux.
#
#   ./install.sh                 install dependencies, build the toolchain, add the menu entry
#   ./install.sh --deps-only     only install distribution packages
#   ./install.sh --no-deps       skip distribution packages (install them yourself)
#   ./install.sh --print-deps    show the package command for this distribution and exit
#   ./install.sh --lang es       installer and launcher language: en, es, pt_br
#   ./install.sh --yes           do not ask questions (uses the detected language)
#
# Supported families: Arch (CachyOS, Manjaro, EndeavourOS...), Debian/Ubuntu
# (Mint, Pop!_OS, Zorin...), Fedora (Nobara...), openSUSE.
set -euo pipefail

ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
MODE="all"
LANG_CHOICE=""
ASSUME_YES=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --deps-only) MODE="deps" ;;
        --no-deps) MODE="nodeps" ;;
        --print-deps) MODE="print" ;;
        --lang) shift; LANG_CHOICE="${1:-}" ;;
        --lang=*) LANG_CHOICE="${1#--lang=}" ;;
        -y|--yes) ASSUME_YES=1 ;;
        -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
        *) echo "Unknown option: $1" >&2; exit 2 ;;
    esac
    shift
done

# --------------------------------------------------------------------------
# Language
# --------------------------------------------------------------------------
detect_language() {
    local raw="${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}"
    case "${raw,,}" in
        es*) echo "es" ;;
        pt*) echo "pt_br" ;;
        *) echo "en" ;;
    esac
}

normalize_language() {
    case "${1,,}" in
        en|english|1) echo "en" ;;
        es|espanol|español|spanish|2) echo "es" ;;
        pt|pt_br|pt-br|portugues|português|portuguese|3) echo "pt_br" ;;
        *) echo "" ;;
    esac
}

DETECTED="$(detect_language)"
if [[ -n "$LANG_CHOICE" ]]; then
    UI="$(normalize_language "$LANG_CHOICE")"
    if [[ -z "$UI" ]]; then
        echo "Unknown language '$LANG_CHOICE' (use en, es or pt_br)." >&2
        exit 2
    fi
elif [[ "$MODE" != "print" && $ASSUME_YES -eq 0 && -t 0 ]]; then
    default_index=1
    [[ "$DETECTED" == "es" ]] && default_index=2
    [[ "$DETECTED" == "pt_br" ]] && default_index=3
    echo
    echo "  TitanJack"
    echo
    echo "  1) English"
    echo "  2) Español"
    echo "  3) Português (Brasil)"
    echo
    read -r -p "  Language / Idioma [$default_index]: " answer || answer=""
    UI="$(normalize_language "${answer:-$default_index}")"
    [[ -n "$UI" ]] || UI="$DETECTED"
else
    UI="$DETECTED"
fi

# Translated messages. Keys are short identifiers; English is the fallback.
t() {
    local key="$1"
    case "$UI:$key" in
        es:title) echo "Instalador de TitanJack" ;;
        pt_br:title) echo "Instalador do TitanJack" ;;
        *:title) echo "TitanJack installer" ;;

        es:unknown_distro) echo "No se detectó tu distribución automáticamente. Instala los paquetes de docs/LINUX.es.md y luego ejecuta: ./install.sh --no-deps" ;;
        pt_br:unknown_distro) echo "Sua distribuição não foi detectada automaticamente. Instale os pacotes de docs/LINUX.md e depois execute: ./install.sh --no-deps" ;;
        *:unknown_distro) echo "Your distribution is not detected automatically. Install the packages listed in docs/LINUX.md, then run: ./install.sh --no-deps" ;;

        es:no_osrelease) echo "No se puede detectar la distribución (falta /etc/os-release)." ;;
        pt_br:no_osrelease) echo "Não foi possível detectar a distribuição (/etc/os-release ausente)." ;;
        *:no_osrelease) echo "Cannot detect the distribution (/etc/os-release missing)." ;;

        es:installing_pkgs) echo "Instalando los paquetes necesarios (se te pedirá la contraseña)" ;;
        pt_br:installing_pkgs) echo "Instalando os pacotes necessários (sua senha será solicitada)" ;;
        *:installing_pkgs) echo "Installing required packages (you will be asked for your password)" ;;

        es:optional) echo "Extras opcionales para la pestaña Opciones:" ;;
        pt_br:optional) echo "Extras opcionais para a aba Opções:" ;;
        *:optional) echo "Optional extras for the Launch Options page:" ;;

        es:gpu) echo "Drivers Vulkan: AMD/Intel usan Mesa; NVIDIA necesita el driver propietario de tu distribución." ;;
        pt_br:gpu) echo "Drivers Vulkan: AMD/Intel usam Mesa; NVIDIA precisa do driver proprietário da sua distribuição." ;;
        *:gpu) echo "Vulkan drivers: AMD/Intel use Mesa; NVIDIA needs the proprietary driver from your distribution." ;;

        es:checking) echo "Comprobando requisitos" ;;
        pt_br:checking) echo "Verificando requisitos" ;;
        *:checking) echo "Checking requirements" ;;

        es:missing) echo "Falta:" ;;
        pt_br:missing) echo "Faltando:" ;;
        *:missing) echo "Missing:" ;;

        es:not_git) echo "Esta carpeta no es un clon de git. Descárgala con: git clone --recursive https://github.com/danielnop/TitanJack.git" ;;
        pt_br:not_git) echo "Esta pasta não é um clone do git. Baixe com: git clone --recursive https://github.com/danielnop/TitanJack.git" ;;
        *:not_git) echo "This folder is not a git clone. Download it with: git clone --recursive https://github.com/danielnop/TitanJack.git" ;;

        es:toolchain) echo "Preparando las herramientas de recompilación (unos minutos la primera vez)" ;;
        pt_br:toolchain) echo "Preparando as ferramentas de recompilação (alguns minutos na primeira vez)" ;;
        *:toolchain) echo "Preparing the recompilation toolchain (takes a few minutes the first time)" ;;

        es:menu) echo "Añadiendo TitanJack a tu menú de aplicaciones" ;;
        pt_br:menu) echo "Adicionando o TitanJack ao seu menu de aplicativos" ;;
        *:menu) echo "Adding TitanJack to your applications menu" ;;

        es:done) cat <<EOF
TitanJack está instalado.

  1. Abre "TitanJack" desde tu menú de aplicaciones
     (o ejecuta: $ROOT/launcher-linux/titanjack.sh)
  2. Pulsa INSTALAR y selecciona tu propia ISO de Crash of the Titans (Xbox 360)
  3. TitanJack la verifica, compila el runtime nativo y ya puedes JUGAR
EOF
        ;;
        pt_br:done) cat <<EOF
O TitanJack está instalado.

  1. Abra "TitanJack" no menu de aplicativos
     (ou execute: $ROOT/launcher-linux/titanjack.sh)
  2. Clique em INSTALAR e selecione a sua própria ISO de Crash of the Titans (Xbox 360)
  3. O TitanJack verifica a ISO, compila o runtime nativo e você já pode JOGAR
EOF
        ;;
        *:done) cat <<EOF
TitanJack is installed.

  1. Open "TitanJack" from your applications menu
     (or run: $ROOT/launcher-linux/titanjack.sh)
  2. Click SET UP and select your own Crash of the Titans Xbox 360 ISO
  3. TitanJack verifies it, builds the native runtime and you can PLAY
EOF
        ;;
    esac
}

say() { printf '\n\033[1;33m==> %s\033[0m\n' "$*"; }
die() { printf '\n\033[1;31m%s\033[0m\n' "$*" >&2; exit 1; }

# --------------------------------------------------------------------------
# Distribution packages
# --------------------------------------------------------------------------
[[ -r /etc/os-release ]] || die "$(t no_osrelease)"
# shellcheck disable=SC1091
. /etc/os-release
FAMILY=""
for id in ${ID:-} ${ID_LIKE:-}; do
    case "$id" in
        arch|archlinux|cachyos|manjaro|endeavouros|garuda) FAMILY="arch"; break ;;
        debian|ubuntu|linuxmint|pop|zorin|elementary|neon) FAMILY="debian"; break ;;
        fedora|rhel|nobara|ultramarine) FAMILY="fedora"; break ;;
        opensuse*|suse|sles) FAMILY="suse"; break ;;
    esac
done

OPTIONAL="gamemode mangohud"
case "$FAMILY" in
    arch)
        PKG=(sudo pacman -S --needed
             git cmake ninja clang lld python rsync patch p7zip
             sdl3 freetype2 fontconfig vulkan-icd-loader
             python-gobject gtk4 libadwaita) ;;
    debian)
        PKG=(sudo apt install
             git cmake ninja-build clang lld python3 rsync patch p7zip-full
             libsdl3-dev libfreetype-dev libfontconfig-dev libvulkan1 mesa-vulkan-drivers
             python3-gi gir1.2-gtk-4.0 gir1.2-adw-1) ;;
    fedora)
        PKG=(sudo dnf install
             git cmake ninja-build clang lld python3 rsync patch p7zip p7zip-plugins
             SDL3-devel freetype-devel fontconfig-devel vulkan-loader mesa-vulkan-drivers
             python3-gobject gtk4 libadwaita) ;;
    suse)
        PKG=(sudo zypper install
             git cmake ninja clang lld python3 rsync patch 7zip
             SDL3-devel freetype2-devel fontconfig-devel libvulkan1
             python3-gobject python3-gobject-Gdk typelib-1_0-Gtk-4_0 typelib-1_0-Adw-1) ;;
    *)
        PKG=() ;;
esac

if [[ "$MODE" == "print" ]]; then
    if [[ ${#PKG[@]} -eq 0 ]]; then
        t unknown_distro
    else
        echo "${PKG[*]}"
        echo "$(t optional) $OPTIONAL"
    fi
    exit 0
fi

echo
echo "$(t title) - ${PRETTY_NAME:-Linux}"

if [[ "$MODE" != "nodeps" ]]; then
    [[ ${#PKG[@]} -gt 0 ]] || die "$(t unknown_distro)"
    say "$(t installing_pkgs)"
    echo "${PKG[*]}"
    if [[ $ASSUME_YES -eq 1 ]]; then
        case "$FAMILY" in
            arch) PKG+=(--noconfirm) ;;
            debian|fedora) PKG+=(-y) ;;
            suse) PKG=(sudo zypper --non-interactive install "${PKG[@]:3}") ;;
        esac
    fi
    "${PKG[@]}"
    echo
    echo "$(t optional) $OPTIONAL"
    echo "$(t gpu)"
fi

[[ "$MODE" == "deps" ]] && exit 0

# --------------------------------------------------------------------------
# Requirements, toolchain, menu entry
# --------------------------------------------------------------------------
say "$(t checking)"
missing=()
for tool in git cmake ninja clang clang++ python3 rsync patch; do
    command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
done
python3 - <<'PY' 2>/dev/null || missing+=("PyGObject/GTK4/libadwaita>=1.6")
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Adw
assert (Adw.get_major_version(), Adw.get_minor_version()) >= (1, 6)
PY
if ! pkg-config --exists sdl3 2>/dev/null &&
   ! compgen -G "/usr/lib*/cmake/SDL3/SDL3Config.cmake" >/dev/null &&
   ! compgen -G "/usr/lib/*/cmake/SDL3/SDL3Config.cmake" >/dev/null; then
    missing+=("SDL3 (development files)")
fi
[[ ${#missing[@]} -eq 0 ]] || die "$(t missing) ${missing[*]}"

[[ -d "$ROOT/.git" || -f "$ROOT/.git" ]] || die "$(t not_git)"

say "$(t toolchain)"
"$ROOT/setup-linux.sh"

say "$(t menu)"
"$ROOT/launcher-linux/install-desktop-entry.sh"

# Use the installer language for the launcher too.
python3 - "$UI" <<'PY'
import json, os, sys
from pathlib import Path
config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "TitanJack"
config.mkdir(parents=True, exist_ok=True)
path = config / "launcher.json"
try:
    data = json.loads(path.read_text(encoding="utf-8"))
except (OSError, ValueError):
    data = {}
data["ui_language"] = sys.argv[1]
path.write_text(json.dumps(data, indent=2), encoding="utf-8")
PY

echo
t done
echo
