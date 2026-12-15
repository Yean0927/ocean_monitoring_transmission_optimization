# FIFO 缓存容量扫描

按[共用说明](../README.md)编译 ns-3.42。在仓库根目录执行以下命令，按表 5-1 的生成周期从 0 MB 开始，以 10 MB 为步长扫描。首次同时满足缓存淘汰量和源端丢弃量为零时停止。

```bash
bash scripts/cache-capacity.sh
```

[实验报告](experiment_report.md)并排列出两版的 13 个容量档位。按表 5-1 运行的结果见[复测 CSV](../../data/cache_reference_results/cache_capacity_experiments/fifo-cache-capacity-scan.csv)。峰值占用、总丢失量和送达量分别读取 `peak_cache_mb`、`total_loss_mb` 和 `delivered_mb`。容量以十进制 MB 计。

若核对已交付 PDF 的图 5 和附表 4，使用 `bash scripts/cache-capacity.sh --archive-v1` 并对照[交付版 CSV](../../data/cache_reference_results/delivered_pdf/cache_capacity_experiments/fifo-cache-capacity-scan.csv)。[扫描程序](code/fifo_cache_capacity_experiment.py)支持 `--output-dir` 和 `--link-csv`。
