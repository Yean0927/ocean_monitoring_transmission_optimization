#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"
source "$OCEAN_ROOT/scripts/_docker.bash"

usage() {
    printf '%s\n' '用法：weak-cpu-text.sh PROFILE [Python 实验参数]' \
        'PROFILE：host、4C-0.2V、4C-0.4V、4C-0.2V-2GB、4C-0.4V-2GB、4C-0.8V、4C-1.6V' \
        '表 4-7 默认用 --d4-mode aggregate 聚合 D4 日志，可用 --d4-mode per-file 逐文件处理。' \
        '文本 4C-1.6V 沿用历史 4 GB 配置，其他三个完成档为 2 GB。' \
        '例如 weak-cpu-text.sh 4C-1.6V --algorithms gzip --repeats 1'
}

profile=${1:-}
case "$profile" in
    -h|--help) usage; exit 0 ;;
    host) quota=0; memory=0 ;;
    4C-0.2V) quota=20000; memory=512m ;;
    4C-0.4V) quota=40000; memory=1g ;;
    4C-0.2V-2GB) quota=20000; memory=2g ;;
    4C-0.4V-2GB) quota=40000; memory=2g ;;
    4C-0.8V) quota=80000; memory=2g ;;
    4C-1.6V) quota=160000; memory=4g ;;
    *) usage >&2; exit 2 ;;
esac
shift

run_weak_cpu "$profile" 4 "$quota" "$memory" whole_file \
    --packet-sizes 4096 --bandwidths-mbps 2,4,10 --repeats 5 \
    --cpu-limit-label "$profile" --numeric-codec-backend python "$@"
