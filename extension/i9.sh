#!/usr/bin/env bash
# Run one offline verification or preparation step. Never launch the simulator.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
step=${1:-quick}
if (( $# > 1 )); then echo "Choose a single step." >&2; exit 2; fi
export CUDA_VISIBLE_DEVICES="" HIP_VISIBLE_DEVICES="" ROCR_VISIBLE_DEVICES=""
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1 BLIS_NUM_THREADS=1 MPLBACKEND=Agg
case "$step" in
    quick|full)
        bash extension/restore-omen.sh "$step"
        ;;
    build)
        python3 extension/check.py
        export NS3_DIR="${V5_NS3_DIR:-$HOME/.local/share/cellular-v5-i9/ns-3.49}"
        export BUILD_JOBS="${BUILD_JOBS:-4}"
        bash study/build.sh
        test -x "$(cat .work/simulator-path)"
        cat .work/simulator-build.txt
        ;;
    checks)
        python3 extension/check.py
        py="${V5_PYTHON:-.work/cpu-env/bin/python}"
        "$py" -m pip check
        "$py" -m compileall -q study
        "$py" study/check.py
        ;;
    *) echo "Usage: bash extension/i9.sh [quick|full|build|checks]" >&2; exit 2 ;;
esac
python3 extension/cpu.py --inventory "$step"
