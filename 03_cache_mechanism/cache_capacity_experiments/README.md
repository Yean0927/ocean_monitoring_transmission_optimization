# FIFO 缓存容量扫描

先按[共用说明](../README.md)编译 ns-3.42。下列命令从 0 MB 开始，每次增加 10 MB，按归档视频记录大小复核[实验报告](experiment_report.md)。

```sh
bash scripts/cache-capacity.sh --archive-v1
```

[完整 CSV](../../data/cache_reference_results/cache_capacity_experiments/fifo-cache-capacity-scan.csv) 中，110 MB 处仍有 7.310628 MB 淘汰，120 MB 是首次无淘汰且无源端丢弃的档位。物理链路丢包单列。峰值、总丢失量和送达量分别读取 `peak_cache_mb`、`total_loss_mb` 和 `delivered_mb`。

[扫描程序](code/fifo_cache_capacity_experiment.py) 支持 `--output-dir` 和 `--link-csv`。省略 `--archive-v1` 时使用表 5-1 的 208,481 B。
