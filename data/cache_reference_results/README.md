# 第五章数据索引

| 数据版本 | FIFO 容量扫描 | 七种策略全程统计 | 运行参数 |
|---|---|---|---|
| 按表 5-1 复测 | [13 个档位](cache_capacity_experiments/fifo-cache-capacity-scan.csv) | [42 条分流记录](priority_experiments/packet_level_cache_priority_60min_by_stream.csv) | 默认 |
| 已交付 PDF 图 5、表 5-3、附表 4 | [13 个档位](delivered_pdf/cache_capacity_experiments/fifo-cache-capacity-scan.csv) | [42 条分流记录](delivered_pdf/priority_experiments/packet_level_cache_priority_60min_by_stream.csv) | `--archive-v1` |

两版各有三张优先级结果表。请使用 `packet_level_cache_priority_60min_by_stream.csv` 核对全程丢失率。其余两张表分别记录三个区间的总体及分流数据。三个区间属于同一次仿真，不能作为独立重复。容量目录的 `source_data.csv` 取 0 至 120 MB、每隔 20 MB 一个点，供绘图使用。

[输入参数与编译方法](../../03_cache_mechanism/README.md)说明了两版差异。[链路时序](../../03_cache_mechanism/link_conditions/dynamic-link-fluctuation.csv)保持不变。[容量实验报告](../../03_cache_mechanism/cache_capacity_experiments/experiment_report.md)和[优先级实验报告](../../03_cache_mechanism/priority_experiments/experiment_report.md)按版本对照展示。计算每组指标时只使用该版本的记录。第六章使用独立的文件级输入。
