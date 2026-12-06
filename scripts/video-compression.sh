#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output video-compression "$@")
exec "$OCEAN_PYTHON" 02_file_compression/video_compression/code/run_video_compression_experiment.py \
    --input-dir "${OCEAN_DATA_DIR:-$OCEAN_ROOT/data}/video_samples" --ffmpeg "${FFMPEG:-ffmpeg}" \
    --schemes S0,S1,S2,S3 --repeats 3 --output-dir "$output" "$@"
