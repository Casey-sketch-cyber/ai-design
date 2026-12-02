#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "$(dirname "$(realpath "$0")")/../.." && pwd)"
cd "$repo"
source code/scripts/e01_env.sh
python="$AD_ROOT/envs/e01/bin/python"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-4}" MKL_NUM_THREADS="${MKL_NUM_THREADS:-4}"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-4}"
export E01_OCR_PYTHON="${E01_OCR_PYTHON:-$AD_ROOT/envs/e01-ocr/bin/python}"
module=dielinediff.e02_step2_k3
case "${1:-all}" in
    phase0) shift; module=dielinediff.e02_step2_phase0 ;;
    audit|register-sets) module=dielinediff.e02_step2_phase0 ;;
esac
case "${1:-all}" in
    paths|audit|register-sets) ;;
    *)
        exec 8>"$AD_ROOT/tmp/e01-gpu.lock"
        flock 8
        "$python" -m dielinediff.metrics.prepare_image_reward ;;
esac
"$python" -u -m "$module" "$@"
