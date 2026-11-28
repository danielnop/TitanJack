#!/usr/bin/env bash
# Builds the native Linux runtime (cot-runtime) after setup-linux.sh.
#
#   ./build-linux.sh /path/to/extracted/game   # extracts default.xex if needed
#   ./build-linux.sh                            # uses game/default.xex
#
# The game directory is an extracted Xbox 360 ISO, e.g.:
#   thirdparty/build/extract-xiso/extract-xiso -x "Crash of the Titans.iso" -d /path/to/cot
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD="$ROOT/runtime/build-linux"
JOBS="${JOBS:-$(nproc)}"

if [[ $# -ge 1 ]]; then
    mkdir -p "$ROOT/game"
    cp -f "$1/default.xex" "$ROOT/game/default.xex"
fi
if [[ ! -f "$ROOT/game/default.xex" ]]; then
    echo "ERROR: game/default.xex is missing. Pass the extracted game directory." >&2
    exit 1
fi

if [[ ! -f "$ROOT/ppc/ppc_func_mapping.cpp" || "$ROOT/game/default.xex" -nt "$ROOT/ppc/ppc_func_mapping.cpp" ]]; then
    python3 "$ROOT/tools/recompile.py"
fi

# A build tree configured from another location (e.g. after moving the
# repository) is rejected by CMake; drop its cache so it reconfigures cleanly.
reset_stale_cache() {
    local source="$1" build="$2" cache="$2/CMakeCache.txt"
    if [[ -f "$cache" ]] && ! grep -qxF "CMAKE_HOME_DIRECTORY:INTERNAL=$source" "$cache"; then
        rm -rf "$cache" "$build/CMakeFiles"
    fi
}

reset_stale_cache "$ROOT/runtime" "$BUILD"

# Prefer LLVM's lld: ThinLTO with GNU ld needs the LLVMgold plugin, which not
# every distribution ships alongside clang.
LINKER_ARGS=()
if command -v ld.lld >/dev/null 2>&1; then
    LINKER_ARGS=(-DCMAKE_EXE_LINKER_FLAGS=-fuse-ld=lld -DCMAKE_SHARED_LINKER_FLAGS=-fuse-ld=lld)
fi
# MOJORECOMP_NATIVE_CPU=1 targets this machine's CPU (-march=native). Opt-in:
# measured on an Intel i3-10110U it gave no significant gain (the renderer's
# texture/vertex uploads dominate), and the binary then only runs on CPUs with
# the same instruction sets.
NATIVE_CPU=OFF
[[ "${MOJORECOMP_NATIVE_CPU:-0}" == "1" ]] && NATIVE_CPU=ON

cmake -S "$ROOT/runtime" -B "$BUILD" -DMOJORECOMP_NATIVE_CPU=$NATIVE_CPU -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=OFF \
    -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ "${LINKER_ARGS[@]}"
cmake --build "$BUILD" --target MojoRecompBootProbe MojoRecompSmoke --parallel "$JOBS"
"$BUILD/MojoRecompSmoke"

echo "Built $BUILD/cot-runtime"
