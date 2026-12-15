# 七种缓存策略对照

按[共用说明](../README.md)编译 ns-3.42。在仓库根目录执行以下命令，按表 5-1 的默认参数复核[实验报告](experiment_report.md)和[全程分流统计](../../data/cache_reference_results/priority_experiments/packet_level_cache_priority_60min_by_stream.csv)。

```bash
bash scripts/cache-priority.sh
```

[运行程序](code/packet_level_cache_priority_experiment.py)比较 No-Cache、FIFO、Priority-SP、Priority-Aging、Priority-MaxF、Priority-Utility、Priority-Utility-Ti。每种策略连续运行一次，在 23.5、42、60 分钟记录检查点。区间统计见[总体数据](../../data/cache_reference_results/priority_experiments/packet_level_cache_priority_summary.csv)及[分流数据](../../data/cache_reference_results/priority_experiments/packet_level_cache_priority_by_stream.csv)。

若核对交付版表 5-3，使用 `bash scripts/cache-priority.sh --archive-v1` 并对照[交付版 CSV](../../data/cache_reference_results/delivered_pdf/priority_experiments/packet_level_cache_priority_60min_by_stream.csv)。取全程累计统计，效用策略选 `Priority-Utility-Ti`。各流丢失率用该流产生量作分母，总丢失率用六流丢失量之和除以六流产生量之和。
