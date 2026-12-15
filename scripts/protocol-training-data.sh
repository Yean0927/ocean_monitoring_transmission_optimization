#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output protocol-training-data "$@")
exec "$OCEAN_PYTHON" 01_adaptive_protocol_selection/dataset_generators/build-jitter-from-real-anchors.py \
    --samples 12000 --seed 2028 --output-dir "$output" "$@"
