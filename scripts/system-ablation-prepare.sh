#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output system-ablation-prepare "$@")
exec "$OCEAN_PYTHON" 04_ablation_experiments/system_20260928/prepare.py \
    --output "$output" "$@"
