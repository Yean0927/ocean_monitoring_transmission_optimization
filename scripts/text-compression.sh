#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

exec "$OCEAN_PYTHON" 02_file_compression/text_compression/code/compare_docker_text_compression.py "$@"
