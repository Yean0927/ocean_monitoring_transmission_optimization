#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output protocol-quic-grid "$@")
exec "$OCEAN_PYTHON" 01_adaptive_protocol_selection/protocol_scripts/run-quic-link-grid.py \
    --output "$output/quic-link-grid-results.csv" "$@"
