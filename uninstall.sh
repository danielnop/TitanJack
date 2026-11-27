#!/usr/bin/env bash
# TitanJack uninstaller for Linux.
#
#   ./uninstall.sh              interactive: choose what to remove
#   ./uninstall.sh --yes        remove the menu entry, launcher settings, game
#                               settings and logs; keep game files, saves and this folder
#   ./uninstall.sh --all        also remove installed game files and this folder
#                               (saves are only removed with --remove-saves)
#   ./uninstall.sh --lang es    language: en, es, pt_br
#
# Your ISO is never touched. Distribution packages are not removed because
# other applications may use them.
set -euo pipefail

ROOT="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
LANG_CHOICE=""
ASSUME_YES=0
REMOVE_ALL=0
REMOVE_SAVES=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --lang) shift; LANG_CHOICE="${1:-}" ;;
        --lang=*) LANG_CHOICE="${1#--lang=}" ;;
        -y|--yes) ASSUME_YES=1 ;;
        --all) ASSUME_YES=1; REMOVE_ALL=1 ;;
        --remove-saves) REMOVE_SAVES=1 ;;
        -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
        *) echo "Unknown option: $1" >&2; exit 2 ;;
    esac
    shift
done

# --------------------------------------------------------------------------
# Language (same rules as install.sh)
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

INTERACTIVE=0
[[ $ASSUME_YES -eq 0 && -t 0 ]] && INTERACTIVE=1

DETECTED="$(detect_language)"
if [[ -n "$LANG_CHOICE" ]]; then
    UI="$(normalize_language "$LANG_CHOICE")"
    [[ -n "$UI" ]] || { echo "Unknown language '$LANG_CHOICE' (use en, es or pt_br)." >&2; exit 2; }
elif [[ $INTERACTIVE -eq 1 ]]; then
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

t() {
    case "$UI:$1" in
        es:title) echo "Desinstalador de TitanJack" ;;
        pt_br:title) echo "Desinstalador do TitanJack" ;;
        *:title) echo "TitanJack uninstaller" ;;

        es:menu) echo "Entrada del menú de aplicaciones e icono" ;;
        pt_br:menu) echo "Atalho do menu de aplicativos e ícone" ;;
        *:menu) echo "Applications menu entry and icon" ;;

        es:launcher_cfg) echo "Ajustes del launcher (idioma, biblioteca, tiempo jugado)" ;;
        pt_br:launcher_cfg) echo "Configurações do launcher (idioma, biblioteca, tempo jogado)" ;;
        *:launcher_cfg) echo "Launcher settings (language, library, play time)" ;;

        es:game_cfg) echo "Ajustes gráficos del juego, caché y logs" ;;
        pt_br:game_cfg) echo "Configurações gráficas do jogo, cache e logs" ;;
        *:game_cfg) echo "Game graphics settings, cache and logs" ;;

        es:game_files) echo "Archivos del juego instalado" ;;
        pt_br:game_files) echo "Arquivos do jogo instalado" ;;
        *:game_files) echo "Installed game files" ;;

        es:saves) echo "Partidas guardadas" ;;
        pt_br:saves) echo "Saves (progresso do jogo)" ;;
        *:saves) echo "Saved games" ;;

        es:folder) echo "Carpeta de TitanJack (código y runtime compilado)" ;;
        pt_br:folder) echo "Pasta do TitanJack (código e runtime compilado)" ;;
        *:folder) echo "TitanJack folder (source and compiled runtime)" ;;

        es:ask_game_cfg) echo "¿Borrar los ajustes del juego, la caché y los logs?" ;;
        pt_br:ask_game_cfg) echo "Apagar as configurações do jogo, o cache e os logs?" ;;
        *:ask_game_cfg) echo "Remove game settings, cache and logs?" ;;

        es:ask_game_files) echo "¿Borrar los archivos del juego instalado? (podrás reinstalarlo desde tu ISO)" ;;
        pt_br:ask_game_files) echo "Apagar os arquivos do jogo instalado? (você pode reinstalar pela sua ISO)" ;;
        *:ask_game_files) echo "Remove the installed game files? (you can reinstall from your ISO)" ;;

        es:ask_saves) echo "¿Borrar tus partidas guardadas? ESTO NO SE PUEDE DESHACER" ;;
        pt_br:ask_saves) echo "Apagar seus saves? ISSO NÃO PODE SER DESFEITO" ;;
        *:ask_saves) echo "Remove your saved games? THIS CANNOT BE UNDONE" ;;

        es:ask_folder) echo "¿Borrar también la carpeta de TitanJack?" ;;
        pt_br:ask_folder) echo "Apagar também a pasta do TitanJack?" ;;
        *:ask_folder) echo "Also remove the TitanJack folder?" ;;

        es:will_remove) echo "Se va a borrar:" ;;
        pt_br:will_remove) echo "Será apagado:" ;;
        *:will_remove) echo "The following will be removed:" ;;

        es:will_keep) echo "Se conserva:" ;;
        pt_br:will_keep) echo "Será mantido:" ;;
        *:will_keep) echo "The following is kept:" ;;

        es:iso_note) echo "Tu ISO nunca se toca." ;;
        pt_br:iso_note) echo "Sua ISO nunca é alterada." ;;
        *:iso_note) echo "Your ISO is never touched." ;;

        es:confirm) echo "¿Continuar?" ;;
        pt_br:confirm) echo "Continuar?" ;;
        *:confirm) echo "Continue?" ;;

        es:cancelled) echo "Cancelado. No se borró nada." ;;
        pt_br:cancelled) echo "Cancelado. Nada foi apagado." ;;
        *:cancelled) echo "Cancelled. Nothing was removed." ;;

        es:removing) echo "Borrando" ;;
        pt_br:removing) echo "Apagando" ;;
        *:removing) echo "Removing" ;;

        es:running) echo "TitanJack o el juego están abiertos. Ciérralos antes de desinstalar." ;;
        pt_br:running) echo "O TitanJack ou o jogo estão abertos. Feche-os antes de desinstalar." ;;
        *:running) echo "TitanJack or the game is running. Close them before uninstalling." ;;

        es:done) echo "TitanJack se ha desinstalado." ;;
        pt_br:done) echo "O TitanJack foi desinstalado." ;;
        *:done) echo "TitanJack has been uninstalled." ;;

        es:packages) echo "Los paquetes del sistema (SDL3, GTK4, clang...) no se quitan porque otras aplicaciones pueden usarlos." ;;
        pt_br:packages) echo "Os pacotes do sistema (SDL3, GTK4, clang...) não são removidos porque outros aplicativos podem usá-los." ;;
        *:packages) echo "System packages (SDL3, GTK4, clang...) are not removed because other applications may use them." ;;

        es:reinstall) echo "Para volver a instalar: ./install.sh" ;;
        pt_br:reinstall) echo "Para instalar de novo: ./install.sh" ;;
        *:reinstall) echo "To install again: ./install.sh" ;;

        es:reinstall_clone) echo "Para volver a instalar: git clone --recursive https://github.com/danielnop/TitanJack.git && cd TitanJack && ./install.sh" ;;
        pt_br:reinstall_clone) echo "Para instalar de novo: git clone --recursive https://github.com/danielnop/TitanJack.git && cd TitanJack && ./install.sh" ;;
        *:reinstall_clone) echo "To install again: git clone --recursive https://github.com/danielnop/TitanJack.git && cd TitanJack && ./install.sh" ;;

        es:yes_no) echo "[s/N]" ;;
        pt_br:yes_no) echo "[s/N]" ;;
        *:yes_no) echo "[y/N]" ;;
        es:yes_no_default_yes) echo "[S/n]" ;;
        pt_br:yes_no_default_yes) echo "[S/n]" ;;
        *:yes_no_default_yes) echo "[Y/n]" ;;
    esac
}

# ask "question" default(y|n) -> returns 0 for yes
ask() {
    local question="$1" default="$2" hint answer
    if [[ $INTERACTIVE -eq 0 ]]; then
        [[ "$default" == "y" ]]
        return
    fi
    [[ "$default" == "y" ]] && hint="$(t yes_no_default_yes)" || hint="$(t yes_no)"
    read -r -p "$question $hint " answer || answer=""
    answer="${answer,,}"
    [[ -z "$answer" ]] && answer="$default"
    [[ "$answer" == y* || "$answer" == s* ]]
}

# --------------------------------------------------------------------------
# Locations (match launcher-linux/titanjack/backend.py)
# --------------------------------------------------------------------------
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
STATE_HOME="${XDG_STATE_HOME:-$HOME/.local/state}"

MENU_ITEMS=("$DATA_HOME/applications/io.github.titanjack.Launcher.desktop"
            "$DATA_HOME/icons/hicolor/scalable/apps/io.github.titanjack.Launcher.svg")
LAUNCHER_CFG=("$CONFIG_HOME/TitanJack")
GAME_CFG=("$CONFIG_HOME/MojoRecomp" "$STATE_HOME/MojoRecomp")
for game_dir in "$DATA_HOME/MojoRecomp"/*/; do
    [[ -d "$game_dir" && "$(basename "$game_dir")" != "saves" ]] && GAME_CFG+=("${game_dir%/}")
done
SAVES=("$DATA_HOME/MojoRecomp/saves")

# Installed game folders recorded by the launcher.
GAME_FILES=()
if [[ -f "$CONFIG_HOME/TitanJack/launcher.json" ]] && command -v python3 >/dev/null 2>&1; then
    while IFS= read -r path; do
        [[ -n "$path" && -f "$path/default.xex" ]] && GAME_FILES+=("$path")
    done < <(python3 - "$CONFIG_HOME/TitanJack/launcher.json" <<'PY'
import json, sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
except (OSError, ValueError):
    sys.exit(0)
for game in data.get("games", {}).values():
    print(game.get("installed_path", ""))
PY
)
fi

exists_any() {
    local p
    for p in "$@"; do [[ -e "$p" ]] && return 0; done
    return 1
}

# Refuse to delete anything that is obviously not ours.
safe_remove() {
    local p
    for p in "$@"; do
        [[ -e "$p" ]] || continue
        case "$(readlink -f "$p")" in
            /|/home|/usr|/etc|"$HOME"|"$HOME/") echo "  skip unsafe path: $p" >&2; continue ;;
        esac
        echo "  - $p"
        rm -rf -- "$p"
    done
}

# --------------------------------------------------------------------------
# Choose
# --------------------------------------------------------------------------
echo
echo "$(t title)"
echo

if pgrep -f "python3 -m titanjack" >/dev/null 2>&1 || pgrep -x cot-runtime >/dev/null 2>&1; then
    printf '\033[1;31m%s\033[0m\n' "$(t running)" >&2
    exit 1
fi

DO_GAME_CFG=1
DO_GAME_FILES=$REMOVE_ALL
DO_SAVES=$REMOVE_SAVES
DO_FOLDER=$REMOVE_ALL

if [[ $INTERACTIVE -eq 1 ]]; then
    exists_any "${GAME_CFG[@]}" && { ask "$(t ask_game_cfg)" y && DO_GAME_CFG=1 || DO_GAME_CFG=0; }
    [[ ${#GAME_FILES[@]} -gt 0 ]] && { ask "$(t ask_game_files)" n && DO_GAME_FILES=1 || DO_GAME_FILES=0; }
    exists_any "${SAVES[@]}" && { ask "$(t ask_saves)" n && DO_SAVES=1 || DO_SAVES=0; }
    ask "$(t ask_folder)" n && DO_FOLDER=1 || DO_FOLDER=0
fi

list() { local p; for p in "$@"; do [[ -e "$p" ]] && echo "    $p"; done; return 0; }

echo
echo "$(t will_remove)"
echo "  $(t menu)"; list "${MENU_ITEMS[@]}"
echo "  $(t launcher_cfg)"; list "${LAUNCHER_CFG[@]}"
[[ $DO_GAME_CFG -eq 1 ]] && { echo "  $(t game_cfg)"; list "${GAME_CFG[@]}"; }
[[ $DO_GAME_FILES -eq 1 && ${#GAME_FILES[@]} -gt 0 ]] && { echo "  $(t game_files)"; list "${GAME_FILES[@]}"; }
[[ $DO_SAVES -eq 1 ]] && { echo "  $(t saves)"; list "${SAVES[@]}"; }
[[ $DO_FOLDER -eq 1 ]] && { echo "  $(t folder)"; echo "    $ROOT"; }

echo
echo "$(t will_keep)"
[[ $DO_GAME_CFG -eq 0 ]] && echo "  $(t game_cfg)"
[[ $DO_GAME_FILES -eq 0 && ${#GAME_FILES[@]} -gt 0 ]] && { echo "  $(t game_files)"; list "${GAME_FILES[@]}"; }
[[ $DO_SAVES -eq 0 ]] && exists_any "${SAVES[@]}" && { echo "  $(t saves)"; list "${SAVES[@]}"; }
[[ $DO_FOLDER -eq 0 ]] && { echo "  $(t folder)"; echo "    $ROOT"; }
echo "  $(t iso_note)"
echo

if [[ $INTERACTIVE -eq 1 ]] && ! ask "$(t confirm)" n; then
    echo "$(t cancelled)"
    exit 0
fi

# --------------------------------------------------------------------------
# Remove
# --------------------------------------------------------------------------
echo
echo "$(t removing):"
safe_remove "${MENU_ITEMS[@]}"
command -v update-desktop-database >/dev/null 2>&1 &&
    update-desktop-database -q "$DATA_HOME/applications" 2>/dev/null || true
command -v gtk-update-icon-cache >/dev/null 2>&1 &&
    gtk-update-icon-cache -q -t -f "$DATA_HOME/icons/hicolor" 2>/dev/null || true
safe_remove "${LAUNCHER_CFG[@]}"
[[ $DO_GAME_CFG -eq 1 ]] && safe_remove "${GAME_CFG[@]}"
[[ $DO_GAME_FILES -eq 1 && ${#GAME_FILES[@]} -gt 0 ]] && safe_remove "${GAME_FILES[@]}"
[[ $DO_SAVES -eq 1 ]] && safe_remove "${SAVES[@]}"
# Drop the now-empty MojoRecomp data folder, keeping it if saves remain.
rmdir "$DATA_HOME/MojoRecomp" 2>/dev/null || true

echo
printf '\033[1;32m%s\033[0m\n' "$(t done)"
echo "$(t packages)"

if [[ $DO_FOLDER -eq 1 ]]; then
    echo "$(t reinstall_clone)"
    cd "$HOME"
    safe_remove "$ROOT"
else
    echo "$(t reinstall)"
fi
echo
