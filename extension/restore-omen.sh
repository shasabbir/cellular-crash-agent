#!/usr/bin/env bash
# Restore archived files only. No package installation, simulator or model calls.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
case "${1:-quick}" in
  quick) args=(--groups readiness) ;;
  full)  args=() ;;
  *) echo 'Usage: bash extension/restore-omen.sh [quick|full]' >&2; exit 2 ;;
esac
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,12) else "Use Python 3.12 or later")'
git rev-parse HEAD
df -h .
python3 results/restore.py "${args[@]}"
python3 extension/check.py
python3 results/reanalyze.py
if [[ ${1:-quick} == full ]]; then
    # Run the historical writer in a temporary tree, preserving the reference CSVs.
    python3 - <<'PY'
import subprocess, sys, tempfile
from pathlib import Path
root = Path.cwd()
with tempfile.TemporaryDirectory() as td:
    scratch = Path(td)
    for d in ('study', 'runs', '.work'):
        (scratch/d).symlink_to(root/d, target_is_directory=True)
    subprocess.run([sys.executable, str(root/'results/verify.py')], cwd=scratch, check=True)
    outputs = sorted((scratch/'results').iterdir())
    assert len(outputs) == 5
    for file in outputs:
        if file.read_bytes() != (root/'results'/file.name).read_bytes():
            raise SystemExit(f'Regenerated {file.name} differs. Check Python version and evidence.')
    print('Verified raw job hashes and matched all five regenerated files byte for byte.')
PY
fi
echo "Restore and offline checks passed. Read extension/checkpoints/current.json before continuing."
