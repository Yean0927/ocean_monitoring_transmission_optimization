# 七种缓存策略对照

先按[共用说明](../README.md)编译 ns-3.42。在仓库根目录运行以下命令，复核[实验报告](experiment_report.md)和[全程分流统计](../../data/cache_reference_results/priority_experiments/packet_level_cache_priority_60min_by_stream.csv)。

```sh
bash scripts/cache-priority.sh --archive-v1
```

[运行程序](code/packet_level_cache_priority_experiment.py) 比较 No-Cache、FIFO、Priority-SP、Priority-Aging、Priority-MaxF、Priority-Utility、Priority-Utility-Ti。记录大小按 D1、D2、D3、D4、V1、I1 排列，单位为 B。省略 `--archive-v1` 时 V1 采用表 5-1 的 208,481 B。

每种策略连续运行一次，23.5、42、60 分钟记录检查点。表 5-3 使用全程累计统计，按每条流的产生字节作为该流丢失率的分母。请区分[区间汇总](../../data/cache_reference_results/priority_experiments/packet_level_cache_priority_summary.csv)和[区间分流统计](../../data/cache_reference_results/priority_experiments/packet_level_cache_priority_by_stream.csv)。
