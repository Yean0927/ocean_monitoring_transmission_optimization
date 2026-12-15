# 历史五算法实验数据

下列 CSV 保留完整仓库 `bd42339c` 中的原始内容。第四章[七算法整文件复测](../../02_file_compression/text_compression/results/)单独存放。

| 数据 | 分片大小的含义 | 用途 |
|---|---|---|
| [实验 A](compression_experiment_formal_cpu100/) | 压缩前按记录分包的目标大小 | [先分片后压缩](../../02_file_compression/text_compression/packet_compression/README.md)，保存分包汇总、测量、时延与选型 |
| [历史 CD 优化实验](compression_experiment_CD_optimized_cpu100/) | 文件或时间序列压缩后的传输分片大小 | [第六章文本选型依据](../../04_ablation_experiments/system_20260928/README.md#压缩算法来源)，保留各算法配置、时延明细与选型 |
| [4096 B 顺序对照](compression_strategy_comparison_cpu100/A_vs_BCD_strategy_comparison_4096.csv) | 两种含义分别对应 A 和 BCD 列 | 四类文本在三档带宽下的对照，供解释处理顺序差异 |

第六章取历史 CD 表中 `bandwidth_mbps=2`、`cpu_limit=100`、`packet_size=1448` 的选型。实际载荷和耗时来自系统实验自己的[测量清单](../../04_ablation_experiments/system_20260928/prepared/codec-measurements.json)。
