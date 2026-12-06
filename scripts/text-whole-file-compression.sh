#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output text-whole-file-compression "$@")
exec "$OCEAN_PYTHON" 02_file_compression/text_compression/code/run_whole_file_compression_experiment.py \
    --output-dir "$output" "$@"
