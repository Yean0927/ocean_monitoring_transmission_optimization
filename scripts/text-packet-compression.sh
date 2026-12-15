#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output text-packet-compression "$@")
exec "$OCEAN_PYTHON" 02_file_compression/text_compression/packet_compression/code/run_edge_compression_experiment.py \
    --output-dir "$output" "$@"
