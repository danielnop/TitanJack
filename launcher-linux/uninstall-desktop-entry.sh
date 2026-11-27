#!/usr/bin/env bash
# Removes TitanJack from the applications menu. Game files, saves and settings are kept.
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$HERE"
exec python3 -m titanjack --uninstall-desktop
