# 七种文本压缩算法对比

[表 4-3 和图 3、图 4](experiment_report.md) 使用 macOS ARM 主机上的复测结果。[表 4-7](../weak_cpu_docker/experiment_report_without_decode.md) 使用 x86 主机和 Docker 的测量。两组使用相同的整文件程序，分别计时和选优。所有命令从仓库根目录执行。

本目录 `results/` 中的 CSV 来自 macOS ARM 复测，`cpu_limit` 为 `macOS-arm64-unlimited`。文件名中的 Docker 表示沿用同一套程序。原项目保留了 x86 Docker 各档的报告汇总，未找到完整的逐次测量 CSV。

## D4 海流日志

| 对应结果 | 默认入口 | 可显式指定 | 三份日志的处理方式 | 汇总列 `file_aggregation` |
|---|---|---|---|---|
| 表 4-3、图 3–4、附表 1 | `--local` | `--d4-mode per-file` | 每份分别压缩，先对各自的重复测量取均值，再对三份等权平均 | `equal_files` |
| 表 4-7 | `--profile`、`weak-cpu-text.sh` 或直接调用 Docker 测量程序 | `--d4-mode aggregate` | 按文件名前缀 1、2、3 的顺序合并记录，每次只压缩一次，压缩比的分母为三份日志的总字节数 | `aggregate` |

两种入口均可切换模式。只测 D4 时加 `--datasets D4_ocean_current_log`。D1–D3 的处理方式不受此选项影响。每次新测量使用独立输出目录。示例命令如下。

```bash
bash scripts/text-compression.sh --profile 4C-0.8V --datasets D4_ocean_current_log --d4-mode aggregate
bash scripts/text-compression.sh --local --datasets D4_ocean_current_log --d4-mode per-file
```

在 `packet_summary.csv` 中，两种模式均列出全部源文件名。使用仓库的三份日志时，`compression_unit_count` 分别为 3（逐文件）和 1（聚合）。聚合模式下两份 `log_file_*.csv` 只含表头，请查 `compression_measurements.csv`。用 `--measurements` 汇总时，程序根据已有记录识别处理方式，不能用 `--d4-mode` 将历史数据转换为另一种测量。

## 历史分片实验

[先分片后压缩复现](packet_compression/README.md)和[实验报告](packet_compression/experiment_report.md)包含 512、1448、4096 B 三档逐包压缩及历史批量对照。两套五算法结果见[数据索引](../../data/compression_reference_results/README.md)。[第六章](../../04_ablation_experiments/system_20260928/README.md#压缩算法来源)采用批量优化实验的选型。以下命令仅用于第四章七算法。

## 核验已有测量

只重新汇总时，Python 标准库即可处理归档的 140 条数据集记录与 105 条 D4 逐文件记录。下面的命令会创建独立的输出目录，两个 `cmp` 均应成功。

```bash
src=02_file_compression/text_compression/results
mkdir -p runs
out=$(mktemp -d "$PWD/runs/text-check.XXXXXXXX")
bash scripts/text-compression.sh --measurements "$src/compression_measurements.csv" --output-dir "$out"
cmp "$src/best_algorithm_by_mean.csv" "$out/best_algorithm_by_mean.csv"
cmp "$src/docker_codec_comparison.csv" "$out/docker_codec_comparison.csv"
```

## Docker 七算法对比

准备六份源文件到 `data/text_files/`，或用 `OCEAN_DATA_DIR` 指向包含 `text_files/` 的目录。构建一次镜像后即可分别测量不限额容器和四个受限档。各档的 CPU 配额、内存和失败记录见[受限实验报告](../weak_cpu_docker/experiment_report_without_decode.md)。

```bash
docker build -t ocean-weak-cpu:local -f scripts/weak-cpu.Dockerfile 02_file_compression/weak_cpu_docker/code
for profile in host 4C-0.2V-2GB 4C-0.4V-2GB 4C-0.8V 4C-1.6V
do
  bash scripts/text-compression.sh --profile "$profile" --d4-mode aggregate
done
```

PDF 第 4.5 节将后续文本实验的内存统一写为 2 GB。上述 `4C-1.6V` 按历史配置使用 **4 GB**，其余三个受限完成档均为 2 GB。不限额容器不设内存上限。

每次运行独立写入 `runs/text-seven-codecs.*`。每个压缩输入与算法组合默认重复五次。输出的 `docker_codec_comparison.csv` 包含四类数据、七种算法、三个带宽的 84 组结果。`best_algorithm_by_mean.csv` 包含 12 个最优方案。若要核对测量过程，可按第 7.3 节直接运行 `bash scripts/weak-cpu-text.sh 4C-0.8V`，再对测量目录中的 `compression_measurements.csv` 使用 `--measurements`。

## 在本机复测并绘图

在已激活的 Python 3.12 环境执行下列命令。绘图需要中文字体。Gorilla 和 Chimp 默认使用 Python 实现。目录中的 Rust 编码器为可选后端，归档结果使用 Python。

```bash
python -m pip install -r 02_file_compression/text_compression/code/requirements.txt
export OCEAN_PYTHON="$(command -v python)"
bash scripts/text-compression.sh --local --figures
```

传入 `--measurements` 时也可加 `--figures`，从一批完整测量重新绘制图 3 和图 4。不同处理器、容器限额和库版本会影响实测耗时。
