#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"
source "$OCEAN_ROOT/scripts/_docker.bash"

usage() {
    printf '%s\n' '用法：weak-cpu-video.sh PROFILE [Python 实验参数]' \
        'PROFILE：host、4C-1.6V、4C-3.2V、8C-3.2V、4C-4V、8C-6.4V、8C-8V、10C-8V、10C-10V' \
        '例如：weak-cpu-video.sh 4C-1.6V --max-videos 1 --schemes S1 --scheme-repeats S1=1'
}

profile=${1:-}
case "$profile" in
    -h|--help) usage; exit 0 ;;
    host) cores=0; quota=0 ;;
    4C-1.6V) cores=4; quota=160000 ;;
    4C-3.2V) cores=4; quota=320000 ;;
    8C-3.2V) cores=8; quota=320000 ;;
    4C-4V) cores=4; quota=400000 ;;
    8C-6.4V) cores=8; quota=640000 ;;
    8C-8V) cores=8; quota=800000 ;;
    10C-8V) cores=10; quota=800000 ;;
    10C-10V) cores=10; quota=1000000 ;;
    *) usage >&2; exit 2 ;;
esac
shift

run_weak_cpu "$profile" "$cores" "$quota" 4g video \
    --input-dir data/video_samples --ffmpeg ffmpeg --packet-sizes 4096 \
    --schemes S0,S1,S2 --scheme-repeats S0=10,S1=10,S2=5 "$@"
