#!/usr/bin/env bash
# Checks or installs the host packages used to assemble TyraX's pinned
# PS2DEV/OpenVCL toolchain. Installation is always an explicit opt-in.
set -euo pipefail

MODE=${1:---check}
case "$MODE" in
  --check|--install) ;;
  *) echo "usage: prepare-host.sh [--check|--install]" >&2; exit 2 ;;
esac

if [[ $(uname -s) == MSYS* ]]; then
  if [ "$MODE" = --install ]; then
    pacman -S --needed --noconfirm gcc cmake diffutils make rsync \
      mingw-w64-i686-libiconv mingw-w64-i686-libwinpthread mingw-w64-i686-mpc \
      mingw-w64-i686-isl mingw-w64-i686-zstd mingw-w64-i686-gcc-libs \
      mingw-w64-i686-expat mingw-w64-i686-xz
    if [ ! -f /mingw32/bin/libtermcap-0.dll ]; then
      # PS2DEV's GDB links termcap. MSYS2 still hosts the signed package in its
      # archive even though the current MINGW32 package index omits it.
      (
        temp=$(mktemp -d)
        trap 'rm -rf -- "$temp"' EXIT
        package=mingw-w64-i686-termcap-1.3.1-8-any.pkg.tar.zst
        curl --fail --location --retry 3 --output "$temp/$package" \
          "https://repo.msys2.org/mingw/mingw32/$package"
        echo "0ca17704d8ca67424488ae85ec30af1d980c4de635e61933130789a48e136103  $temp/$package" | sha256sum -c -
        pacman -U --needed --noconfirm "$temp/$package"
      )
    fi
  fi
  missing=()
  for tool in curl tar sha256sum cmake cmp make g++ gcc rsync; do
    command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
  done
  for dll in libiconv-2 libwinpthread-1 libgmp-10 libmpc-3 libmpfr-6 libisl-23 libzstd \
             libexpat-1 libgcc_s_dw2-1 liblzma-5 libstdc++-6 libtermcap-0; do
    [ -f "/mingw32/bin/$dll.dll" ] || missing+=("$dll.dll")
  done
  if [ "${#missing[@]}" -eq 0 ]; then
    echo "[toolchain] MSYS2 host prerequisites are ready."
    exit 0
  fi
  echo "[toolchain] missing MSYS2 tools: ${missing[*]}" >&2
  echo "[toolchain] Run tools/toolchain/prepare-host.ps1 -Install in PowerShell." >&2
  exit 1
fi

# macOS: the Xcode Command Line Tools give clang (as gcc/g++), and Homebrew
# gives cmake (OpenVCL's build). The system make 3.81 and rsync (openrsync
# since 15.4) build the engine and the games fine. The macOS
# PS2DEV archive is NOT self-contained: its gcc/binutils load gmp, mpfr,
# libmpc and zstd from Homebrew's opt/ prefix (otool -L), and without them the
# EE compiler dies on its first file with "Library not loaded: libmpc.3.dylib".
#
# A TyraX.app carries all of that in tools/macos (GNU make - /usr/bin/make is
# an xcode-select shim - the four libraries, prebuilt OpenVCL/vclpp/bin2s and
# machorelink; installer/macos/build-host-tools.sh), so an installed editor
# needs only real system tools: no Homebrew, no Command Line Tools.
if [ "$(uname -s)" = Darwin ]; then
  bundle="$(cd "$(dirname "$0")/.." && pwd)/macos"
  if [ -x "$bundle/bin/gmake" ] && [ -x "$bundle/bin/machorelink" ] \
     && [ -x "$bundle/bin/openvcl" ] && [ -f "$bundle/lib/libmpc.3.dylib" ]; then
    missing=()
    for tool in curl tar shasum rsync codesign; do
      command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
    done
    if [ "${#missing[@]}" -eq 0 ]; then
      echo "[toolchain] macOS host prerequisites are ready (bundled tools)."
      exit 0
    fi
    echo "[toolchain] missing system tools: ${missing[*]} - this macOS install is damaged." >&2
    exit 1
  fi
  for d in /opt/homebrew/bin /usr/local/bin; do
    [ -d "$d" ] && PATH="$d:$PATH"
  done
  missing=()
  xcode-select -p >/dev/null 2>&1 || missing+=(xcode-command-line-tools)
  for tool in curl tar shasum cmake make rsync; do
    command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
  done
  brew_prefix=$(brew --prefix 2>/dev/null || true)
  for lib in gmp/lib/libgmp.10 mpfr/lib/libmpfr.6 libmpc/lib/libmpc.3 zstd/lib/libzstd.1; do
    [ -n "$brew_prefix" ] && [ -f "$brew_prefix/opt/$lib.dylib" ] \
      || missing+=("$(basename "$lib").dylib")
  done
  if [ "${#missing[@]}" -eq 0 ]; then
    echo "[toolchain] macOS host prerequisites are ready."
    exit 0
  fi
  echo "[toolchain] missing host tools: ${missing[*]}" >&2
  if [ "$MODE" = --check ]; then
    echo "[toolchain] Run tools/toolchain/prepare-host.sh --install (Homebrew), or by hand:" >&2
    echo "[toolchain]   xcode-select --install; brew install cmake gmp mpfr libmpc zstd" >&2
    exit 1
  fi
  if ! xcode-select -p >/dev/null 2>&1; then
    echo "[toolchain] Install the Xcode Command Line Tools first: xcode-select --install" >&2
    exit 1
  fi
  if ! command -v brew >/dev/null 2>&1; then
    echo "[toolchain] Homebrew is required (https://brew.sh), then: brew install cmake gmp mpfr libmpc zstd" >&2
    exit 1
  fi
  echo "[toolchain] Installing host prerequisites with Homebrew..."
  brew install cmake gmp mpfr libmpc zstd
  exec bash "$0" --check
fi

required=(curl tar sha256sum cmake make g++ gcc rsync)
missing=()
for tool in "${required[@]}"; do
  command -v "$tool" >/dev/null 2>&1 || missing+=("$tool")
done

if [ "${#missing[@]}" -eq 0 ]; then
  echo "[toolchain] Linux host prerequisites are ready."
  exit 0
fi

echo "[toolchain] missing host tools: ${missing[*]}" >&2
if [ "$MODE" = --check ]; then
  echo "[toolchain] Run tools/toolchain/prepare-host.sh --install." >&2
  exit 1
fi

if ! command -v apt-get >/dev/null 2>&1; then
  echo "[toolchain] Automatic host setup currently supports apt-based Debian/Ubuntu distributions." >&2
  echo "[toolchain] Install equivalents of: build-essential cmake curl rsync ca-certificates" >&2
  exit 1
fi

if [ "$(id -u)" -eq 0 ]; then
  elevate=()
elif command -v sudo >/dev/null 2>&1; then
  elevate=(sudo)
else
  echo "[toolchain] sudo is required to install packages in this distribution." >&2
  exit 1
fi

echo "[toolchain] Installing host prerequisites with apt..."
"${elevate[@]}" apt-get update
"${elevate[@]}" apt-get install -y \
  build-essential ca-certificates cmake coreutils curl findutils gawk rsync tar

for tool in "${required[@]}"; do
  command -v "$tool" >/dev/null 2>&1 || {
    echo "[toolchain] host setup completed, but $tool is still unavailable" >&2
    exit 1
  }
done
echo "[toolchain] Linux host prerequisites are ready."
