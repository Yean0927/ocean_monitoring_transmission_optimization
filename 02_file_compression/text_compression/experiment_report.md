# 整文件文本压缩实验

本节对应技术报告第 4.2 节、图 3–4 和附表 1。表中数值来自 Apple M5 主机的五次复测。受限环境下同一组算法的选型见 [Docker 实验报告](../weak_cpu_docker/experiment_report_without_decode.md)。

## 数据和计时

D1 为大浮标气象表，D2 为 UTF-16 气象表，D3 为波浪传感器表，D4 为三份海流日志。每份文件分别测量 LZ4、ZSTD-3、Gzip、Gorilla、Chimp、Parquet+ZSTD 和 Parquet+Snappy。字节流方法核对原始字节，时序方法核对时间戳和保留的数值列，Parquet 核对类型化记录。解析和建表计入压缩时间。4096 B 仅用于统计传输分片数。

直传时延等于原始字节数乘以 8 再除以链路比特率。压缩传输时延包括压缩耗时、压缩后字节的传输时间和解压耗时。时延缩短率按相对直传减少的时间计算。先取每份文件五次测量的平均缩短率，再对同一数据集的文件等权平均。D4 的三份日志各占三分之一。

## 表 4-3　各带宽的最优方案与平均时延缩短率

| 数据集 | 2 Mbps | 4 Mbps | 10 Mbps |
|---|---|---|---|
| D1 | Parquet+ZSTD 78.525% | Parquet+ZSTD 76.054% | Gzip 69.333% |
| D2 | Parquet+ZSTD 90.821% | Parquet+ZSTD 89.078% | ZSTD-3 87.594% |
| D3 | Parquet+ZSTD 79.409% | Parquet+ZSTD 78.035% | Parquet+ZSTD 73.911% |
| D4 | Gzip 89.106% | Gzip 88.956% | ZSTD-3 88.600% |

在 2 和 4 Mbps 下，D1–D3 均以 Parquet+ZSTD 最快。在 10 Mbps 下，D1 改选 Gzip，D2 和 D4 改选 ZSTD-3。带宽升高时，每减少一字节所节省的传输时间随之下降，编解码成本对选型的影响增大。

![图 3　10 Mbps 下各算法的端到端时延缩短率](results/figures/fig3-latency-reduction-10mbps.png)

![图 4　各算法的压缩比，按压缩字节数除以原始字节数计算](results/figures/fig4-compression-ratio.png)

[最优方案](results/best_algorithm_by_mean.csv)和[全部组合](results/docker_codec_comparison.csv)可通过[复现说明](README.md)从[测量记录](results/compression_measurements.csv)和 [D4 逐文件明细](results/log_file_compression_measurements.csv)重新生成。计算附表 1 时，D1–D3 取测量记录，D4 取逐文件明细，按数据集和算法对各指标取均值。
