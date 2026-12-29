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
# The pinned runner calls Path.with_suffix on a versioned executable.
python3 - "$stage" <<'PY'
import sys, shutil
from pathlib import Path
stage = Path(sys.argv[1])
binary = Path((stage/'.work/simulator-path').read_text().strip())
shutil.copyfile(stage/'.work/simulator-build.txt', binary.with_suffix('.build.txt'))
PY
cat "$stage/.work/simulator-build.txt"
