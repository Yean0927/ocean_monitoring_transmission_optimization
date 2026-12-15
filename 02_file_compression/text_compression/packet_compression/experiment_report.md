# 历史实验 A　先分片后压缩

**归档的 36 个场景中，Gzip 的端到端时延均最短。** 本实验先将完整记录装入包，再对每个包独立编码、解码和校验。结果用于比较分包顺序。第六章的编码器选择另见[系统消融复现说明](../../../04_ablation_experiments/system_20260928/README.md#压缩算法来源)。

[运行和核验](README.md) · [分包记录](../../../data/compression_reference_results/compression_experiment_formal_cpu100/packet_summary.csv) · [60 组实测](../../../data/compression_reference_results/compression_experiment_formal_cpu100/compression_measurements.csv) · [180 条时延](../../../data/compression_reference_results/compression_experiment_formal_cpu100/end_to_end_results.csv) · [36 项选型](../../../data/compression_reference_results/compression_experiment_formal_cpu100/best_algorithm_by_scenario.csv)

## 输入与分片

使用 6 份源文件。D4 合并三份海流日志。分片时按原顺序追加完整记录，下一条放不下就另起一包。单条超长记录独立成包，D4 最大包为 17,008 B，目标大小允许被单条记录超过。

| 数据集 | 记录数 | 512 B 包数 | 1448 B 包数 | 4096 B 包数 |
|---|---:|---:|---:|---:|
| D1 大浮标气象 | 526,939 | 87,791 | 29,245 | 10,148 |
| D2 UTF-16 气象 | 117,950 | 23,574 | 7,565 | 2,620 |
| D3 波浪传感器 | 19,515 | 6,293 | 1,816 | 632 |
| D4 海流日志 | 876 | 750 | 744 | 740 |

## 计时和校验

每个数据集、分片大小、算法组合测量一次，CPU 标签为 100。Gzip 核对原始字节，Gorilla、Chimp 核对解析出的时间戳和数值，Parquet+ZSTD、Parquet+Snappy 核对类型化表格。保留字段的完整性校验与原文逐字节还原的要求不同。

在每组内累加各包的编码和解码耗时，传输时间按压缩后总字节数乘以 8 再除以带宽（bit/s）估算。总时延为三者之和。只在校验通过的算法中选最短总时延，缩短率以原文件直传为基准。三档带宽共用同一次测量。

## 结果

表中为 2 Mbps 下 Gzip 相对直传的时延缩短率。点击数据集可查看五种算法在 2、4、10 Mbps 下的原始趋势图。

| 数据集 | 512 B | 1448 B | 4096 B |
|---|---:|---:|---:|
| [D1](images/10A-latency-reduction-bandwidth-packet-grid-D1_big_buoy_weather.png) | 55.789% | 66.017% | 69.770% |
| [D2](images/10A-latency-reduction-bandwidth-packet-grid-D2_weather_utf16.png) | 68.357% | 81.195% | 85.477% |
| [D3](images/10A-latency-reduction-bandwidth-packet-grid-D3_wave_sensor.png) | 49.037% | 63.004% | 67.014% |
| [D4](images/10A-latency-reduction-bandwidth-packet-grid-D4_ocean_current_log.png) | 85.443% | 85.472% | 85.483% |

## 与先压缩后分片的对照

在 [4096 B 历史对照表](../../../data/compression_reference_results/compression_strategy_comparison_cpu100/A_vs_BCD_strategy_comparison_4096.csv) 的 12 项对比中，批量压缩在 11 项中更快。例外是 D1 在 10 Mbps 下，逐包压缩耗时 10.761 s，批量压缩耗时 10.914 s。4096 B 对逐包方案表示压缩前目标包长，对批量方案只表示压缩后的传输分片大小。

![四类数据在三档带宽下的两种处理顺序对照](images/A_vs_BCD_best_total_latency_4096.png)

两组可选的预处理和参数也有差异。例如，历史 CD 的 D4 Chimp 只保留 ADCP 观测字段。这里的对照反映两套配置的整体差异，无法将时延变化全部归因于分片顺序。归档数据来自完整仓库提交 `bd42339c`，保留当时的计时结果。
