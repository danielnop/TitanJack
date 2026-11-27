#!/usr/bin/env bash
# Launches the native Linux runtime the same way the Windows launcher does.
#
#   ./run-cot-linux.sh /path/to/extracted/game [extra cot-runtime options]
#
# Saves:    $XDG_DATA_HOME/MojoRecomp/saves/cot      (~/.local/share/...)
# Settings: $XDG_CONFIG_HOME/MojoRecomp/cot/settings.toml (used if present)
# Logs:     $XDG_STATE_HOME/MojoRecomp/cot/logs
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUNTIME="${MOJORECOMP_RUNTIME:-$ROOT/runtime/build-linux/cot-runtime}"

if [[ $# -lt 1 || ! -f "$1/default.xex" ]]; then
    echo "usage: $0 /path/to/extracted/game [cot-runtime options]" >&2
    exit 2
fi
GAME_ROOT="$(cd "$1" && pwd)"
shift

DATA="${XDG_DATA_HOME:-$HOME/.local/share}/MojoRecomp"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/MojoRecomp/cot"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/MojoRecomp/cot"
mkdir -p "$DATA/saves/cot" "$DATA/cot/content" "$DATA/cot/cache" "$DATA/cot/utility" \
         "$CONFIG_DIR" "$STATE/logs"

args=(--cpu --game-root "$GAME_ROOT")
if [[ -f "$CONFIG_DIR/settings.toml" ]]; then
    args+=(--config "$CONFIG_DIR/settings.toml")
fi

export MOJORECOMP_VULKAN_PRESENT=1
export MOJORECOMP_SAVE_ROOT="$DATA/saves/cot"
export MOJORECOMP_CONTENT_ROOT="$DATA/cot/content"
export MOJORECOMP_CACHE_ROOT="$DATA/cot/cache"
export MOJORECOMP_UTILITY_ROOT="$DATA/cot/utility"
export MOJORECOMP_LOG_ROOT="$STATE/logs"

exec "$RUNTIME" "${args[@]}" "$@" 2> >(tee "$STATE/logs/runtime.log" >&2)
