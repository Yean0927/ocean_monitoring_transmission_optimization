# 海洋观测平台自适应数据传输实验

本分支对应[最终版技术报告](reports/海洋观测平台数据传输技术报告最终版.pdf)第 3 至 6 章。第 7 章中的部分目录名和命令已更新，运行时请使用[复现入口](scripts/README.md)。

[实验参数与结果复核补充说明](reports/实验参数与结果复核补充说明.pdf)第 1 页说明系统消融和视频计时，第 2 页对照 D4 聚合压缩与逐文件平均压缩比，第 3–4 页列出已交付 PDF 与本次缓存复测的参数及结果。第五章默认按表 5-1 运行，[交付版数据](data/cache_reference_results/delivered_pdf/)单独保留。第六章使用原有文件级输入和 40 次运行记录，可独立复核。

| 报告位置 | 实验与结果 | 运行说明 |
|---|---|---|
| 第 3 章 | [协议评测、增强样本与模型选择](01_adaptive_protocol_selection/reports/adaptive_protocol_selection_report.md) | [协议实验](01_adaptive_protocol_selection/README.md) |
| §4.2、§4.5 | [七种文本算法](02_file_compression/text_compression/experiment_report.md)与 [Docker 资源配额](02_file_compression/weak_cpu_docker/experiment_report_without_decode.md) | [整文件压缩和结果汇总](02_file_compression/text_compression/README.md) |
| §4.3、§4.6 | [视频编码与选型](02_file_compression/video_compression/experiment_report.md) | [受限 CPU 与宿主机](02_file_compression/weak_cpu_docker/experiment_report_without_decode.md) |
| §4.4 | [图片编码和七种通用方法](02_file_compression/image_compression/image_compression/experiment_report.md) | [图片实验](02_file_compression/image_compression/image_compression/README.md) |
| 第 5 章 | [FIFO 容量](03_cache_mechanism/cache_capacity_experiments/experiment_report.md)与[优先级策略](03_cache_mechanism/priority_experiments/experiment_report.md) | [包级缓存](03_cache_mechanism/README.md) |
| 第 6 章 | [八组系统消融](04_ablation_experiments/reports/system_ablation_final_rto_fixed_five_seeds_report.md)与[五种子结果](04_ablation_experiments/results/final_five_seeds/) | [系统仿真](04_ablation_experiments/system_20260928/README.md) |

## 补充实验与第六章选型依据

[先分片后压缩](02_file_compression/text_compression/packet_compression/README.md)恢复了逐包压缩的代码、实验报告和 36 项选型。运行 `bash scripts/text-packet-compression.sh --verify-only` 可从原文和归档测量复核。

第六章的[编码器来源](04_ablation_experiments/system_20260928/README.md#压缩算法来源)可单独核查。文本沿用历史 CD 五算法优化结果，1448 B 用于压缩后分片。视频与附表 3 的 2 Mbps 列逐文件一致。第四章七算法实验仍使用原入口。

## 七算法文本实验

在仓库根目录运行。数据集包括三份气象及波浪表和三份海流日志。Docker 和本机复测共用一套整文件实现，比较 LZ4、ZSTD-3、Gzip、Gorilla、Chimp、Parquet+ZSTD 和 Parquet+Snappy。每种算法重复五次，压缩后按 4096 B 统计传输分片。D1–D3 各自独立压缩。D4 在 `--local` 下默认逐文件压缩并等权平均（表 4-3），在 `--profile` 下默认合并三份日志后压缩（表 4-7）。可用 [`--d4-mode` 切换](02_file_compression/text_compression/README.md#d4-海流日志)。

```bash
docker build -t ocean-weak-cpu:local -f scripts/weak-cpu.Dockerfile 02_file_compression/weak_cpu_docker/code
bash scripts/text-compression.sh --profile 4C-0.8V --d4-mode aggregate
```

结果保存在 `runs/text-seven-codecs.*/`。先看 `docker_codec_comparison.csv` 中的 84 组结果，再看 `best_algorithm_by_mean.csv` 中的 12 项选型。表 4-3 使用本机复测数据，表 4-7 使用 x86 主机的容器实验。

## 直接核验归档

只需 Python 3.12 和 Bash 即可执行下列命令。它们从保存的协议记录生成训练数据，重新汇总文本测量，并核对系统消融的 40 组轨迹。两个 `cmp` 命令相同时无输出。

```bash
mkdir -p runs
out=$(mktemp -d "$PWD/runs/check.XXXXXXXX")
bash scripts/protocol-training-data.sh --output-dir "$out/protocol"
cmp "$out/protocol/jittered-training-samples-12000.csv" \
    04_ablation_experiments/xgboost_features/data/jittered-training-samples-12000.csv

src=02_file_compression/text_compression/results
bash scripts/text-compression.sh --measurements "$src/compression_measurements.csv" --output-dir "$out/text"
cmp "$out/text/best_algorithm_by_mean.csv" "$src/best_algorithm_by_mean.csv"

bash scripts/system-ablation-five-seeds.sh --verify-only
python3 04_ablation_experiments/system_20260928/verify_report_tables.py
```

## 已保存的测量

文本目录中的 `docker_codec_comparison.csv` 是七算法程序在 macOS ARM 上的复测汇总，可从原始测量重算表 4-3 和图 3、图 4。表 4-7 的 x86 Docker 各档，以及普通和受限视频的完整逐次测量 CSV 未在原项目中找到。这些实验保留了报告中的汇总数据和复跑代码。

## 数据和依赖

- [数据说明](data/README.md)区分图片实验的八张 PNG 和系统消融的九张 PNG。视频原件单独提供。重新检出后，请先按说明校验视频并恢复媒体载荷。
- [模型目录](04_ablation_experiments/xgboost_features/README.md)提供表 3-7 的精调模型和第 6 章使用的输入。训练、图片复测及载荷重建的依赖版本各有差异，请使用各模块说明中的独立环境。
- `shared/` 提供系统链路和图片编码函数，`third_party/quic/` 提供系统仿真所需的 QUIC 源码。协议评测与系统消融使用各自的 ns-3 工程。
