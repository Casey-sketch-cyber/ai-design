#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$(realpath "$0")")/../.." && pwd)"
cd "$repo"
source code/scripts/e01_env.sh
python="$AD_ROOT/envs/e01/bin/python"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}" MKL_NUM_THREADS="${MKL_NUM_THREADS:-4}"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-4}"
for arg in "$@"; do
    if [[ "$arg" == "--measure-only" || "$arg" == "--help" || "$arg" == "-h" ]]; then
        exec "$python" -u -m dielinediff.e02_unifold_v2_diag "$@"
    fi
done
exec 8>"$AD_ROOT/tmp/e01-gpu.lock"
flock 8
exec "$python" -u -m dielinediff.e02_unifold_v2_diag "$@"
