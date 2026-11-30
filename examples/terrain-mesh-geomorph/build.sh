#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
engine=${1:-${TYRAX_ENGINE_ROOT:-}}
export PS2DEV=${2:-${PS2DEV:-}}
if [[ ! -f "$engine/Makefile.base" || ! -d "$PS2DEV/ps2sdk" ]]; then
    echo "Usage: build.sh <prepared Tyra root containing Makefile.base> <PS2DEV root>" >&2
    exit 2
fi
export PS2SDK="$PS2DEV/ps2sdk"
export PATH="$PS2DEV/bin:$PS2DEV/ee/bin:$PS2DEV/iop/bin:$PS2DEV/dvp/bin:$PS2SDK/bin:$PATH"
if [[ $(uname -s) == MSYS* ]]; then export PATH="$PATH:/mingw32/bin"; fi
make -j"${JOBS:-2}" ENGINEDIR="$engine/engine" TYRA_MAKEFILE="$engine/Makefile.base" all
