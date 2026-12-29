#!/usr/bin/env bash
# Prepare a machine for making videos. Safe to run again: finished steps are quick.
set -euo pipefail
cd "$(dirname "$0")/.."

need_packages=()
command -v ffmpeg >/dev/null || need_packages+=(ffmpeg)
command -v pkg-config >/dev/null || need_packages+=(pkg-config)
# Manim draws with cairo and sets type with pango; both are compiled on install.
pkg-config --exists cairo 2>/dev/null || need_packages+=(libcairo2-dev)
pkg-config --exists pangocairo 2>/dev/null || need_packages+=(libpango1.0-dev)

if ((${#need_packages[@]})); then
  if command -v apt-get >/dev/null; then
    sudo=""
    [ "$(id -u)" -eq 0 ] || sudo="sudo"
    $sudo apt-get update -qq
    $sudo apt-get install -y -qq "${need_packages[@]}" >/dev/null
  elif command -v brew >/dev/null; then
    brew install ffmpeg pkg-config cairo pango
  else
    echo "Install these first: ${need_packages[*]}" >&2
    exit 1
  fi
fi

if ! command -v uv >/dev/null; then
  echo "Install uv first: https://docs.astral.sh/uv/getting-started/installation/" >&2
  exit 1
fi
uv sync --quiet

# Captions are burned in with libass, which some ffmpeg builds leave out. Not piped
# into `grep -q`: that closes the pipe early, and pipefail then blames ffmpeg.
if [[ "$(ffmpeg -hide_banner -filters 2>/dev/null)" != *" ass "* ]]; then
  echo "This ffmpeg has no libass support, which burned-in captions need." >&2
  exit 1
fi

# Speak one line: downloads the voice model (~330 MB) once and proves it works.
sample="$(mktemp -d)"
uv run explainer audition "Ready when you are." --voice af_heart --out "$sample" >/dev/null 2>&1
test -s "$sample/af_heart.wav"
echo "Ready."
