#!/usr/bin/env bash
# Adds TitanJack to the applications menu without opening it.
# (TitanJack also does this automatically the first time it starts.)
set -euo pipefail
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$HERE"
exec python3 -m titanjack --install-desktop
