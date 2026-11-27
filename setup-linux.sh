#!/usr/bin/env bash
# Linux counterpart of setup.bat: prepares patched work trees and builds the
# recompilation toolchain (XenonRecomp, FFmpeg/XMA, extract-xiso).
#
# Requirements: git, cmake (>= 3.25), ninja, clang/clang++, python3, patch,
# SDL3, FreeType and fontconfig development packages, a Vulkan driver.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
THIRD="$ROOT/thirdparty"
BUILD="$THIRD/build"
WORK="$THIRD/work"
JOBS="${JOBS:-$(nproc)}"

for tool in git cmake ninja clang clang++ python3 patch rsync; do
    command -v "$tool" >/dev/null || { echo "ERROR: Required tool is missing: $tool" >&2; exit 1; }
done

git -C "$ROOT" submodule update --init --recursive

mkdir -p "$BUILD" "$WORK"

sync_source() {
    local source="$1" work="$2"
    rm -rf "$work"
    mkdir -p "$work"
    rsync -a --exclude .git "$source/" "$work/"
    git -C "$work" init -q
}

# The maintained patches were authored against CRLF-normalized checkouts;
# `patch -l` tolerates the whitespace-only differences on LF checkouts.
apply_patch() {
    local work="$1" patchfile="$2"
    if ! (cd "$work" && git apply --check "$patchfile" 2>/dev/null && git apply "$patchfile"); then
        (cd "$work" && patch -p1 -l -s --forward < "$patchfile")
    fi
}

sync_source "$THIRD/XenonRecomp" "$WORK/XenonRecomp"
sync_source "$THIRD/XenosRecomp" "$WORK/XenosRecomp"
sync_source "$THIRD/extract-xiso" "$WORK/extract-xiso"

apply_patch "$WORK/XenonRecomp" "$ROOT/patches/xenonrecomp-mojorecomp-runtime.patch"
apply_patch "$WORK/XenosRecomp" "$ROOT/patches/xenosrecomp-mojorecomp-runtime.patch"
apply_patch "$WORK/extract-xiso" "$ROOT/patches/extract-xiso-mojorecomp-no-ftp.patch"

# A build tree configured from another location (e.g. after moving the
# repository) is rejected by CMake; drop its cache so it reconfigures cleanly.
reset_stale_cache() {
    local source="$1" build="$2" cache="$2/CMakeCache.txt"
    if [[ -f "$cache" ]] && ! grep -qxF "CMAKE_HOME_DIRECTORY:INTERNAL=$source" "$cache"; then
        rm -rf "$cache" "$build/CMakeFiles"
    fi
}

# Prefer LLVM's lld: ThinLTO with GNU ld needs the LLVMgold plugin, which not
# every distribution ships alongside clang.
LINKER_ARGS=()
if command -v ld.lld >/dev/null 2>&1; then
    LINKER_ARGS=(-DCMAKE_EXE_LINKER_FLAGS=-fuse-ld=lld -DCMAKE_SHARED_LINKER_FLAGS=-fuse-ld=lld)
fi

cmake_build() {
    local source="$1" build="$2"; shift 2
    reset_stale_cache "$source" "$build"
    cmake -S "$source" -B "$build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ "${LINKER_ARGS[@]}" "$@"
    cmake --build "$build" --parallel "$JOBS"
}

cmake_build "$WORK/XenonRecomp" "$BUILD/XenonRecomp"
cmake_build "$ROOT/tools/ffmpeg-rexglue" "$BUILD/FFmpeg" "-DFFMPEG_ROOT=$THIRD/FFmpeg"
cmake_build "$ROOT/tools/extract-xiso" "$BUILD/extract-xiso" "-DEXTRACT_XISO_ROOT=$WORK/extract-xiso"

echo "MojoRecomp recompilation toolchain is ready."
