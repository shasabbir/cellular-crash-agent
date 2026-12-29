#!/usr/bin/env bash
# Isolate the adapter, CMake cache, patched upstream sources and build metadata.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
stage="$PWD/.work/v5-build"
mkdir -p "$stage/study"
cp study/{build.sh,disaster-study.cc} "$stage/study/"
cp -r study/patches "$stage/study/"
patch --batch -d "$stage" -p1 < extension/v5/adapter.patch
export NS3_DIR="${V5_BUILD_DIR:-$HOME/.local/share/cellular-v5-protocol/ns-3.49}"
export BUILD_JOBS="${BUILD_JOBS:-4}"
bash "$stage/study/build.sh"
cp "$stage/.work/simulator-build.txt" "$(cat "$stage/.work/simulator-path").build.txt"
cat "$stage/.work/simulator-build.txt"
