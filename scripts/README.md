# 实验复现脚本

每个入口独立运行一个子实验。脚本会自动定位仓库，默认将结果写入 `runs/<实验名>.<随机后缀>/`。运行 `scripts/<脚本名>.sh --help` 查看参数。自定义输入或输出时，建议传绝对路径。Docker 参数中的路径按容器内的工作目录解释。

在仓库根目录准备 Python 环境。推荐 Python 3.12。macOS 上的 XGBoost 需要 OpenMP 运行库。XGBoost 的历史权重及特征消融可使用该实验目录的独立依赖环境，详见对应说明。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

如果已准备好单独的解释器，可用 `OCEAN_PYTHON=/absolute/path/to/python` 指定。视频或重新生成系统输入时需提供原始媒体数据。文本和视频默认从 `data/` 读取，可设置 `OCEAN_DATA_DIR` 指向包含 `text_files/` 和 `video_samples/` 的目录。[数据目录说明](../data/README.md)

## 原有 Shell 脚本副本

- [ns-3.42 脚本](ns-3.42/)收录原工具链中的 17 个 Shell 脚本，按 ns-3.42 内的相对路径存放，并附有 [原许可证](ns-3.42/LICENSE)。依赖 ns-3 工程资源的工具请在原工程中运行。
- [Python 环境激活脚本](archived-python-venv/)收录案例研究归档虚拟环境中的三个 Shell 版本。副本仍指向原虚拟环境。

## 01 自适应协议选择

| 脚本 | 默认运行内容 |
|---|---|
| [protocol-evaluation.sh](protocol-evaluation.sh) | 随机发包间隔的 TCP CUBIC、TCP BBR、QUIC BBR 横向评测 |
| [protocol-quic-grid.sh](protocol-quic-grid.sh) | 独立的 QUIC 带宽、RTT 与丢包率网格 |
| [protocol-labels.sh](protocol-labels.sh) | 用 `--input` 传入评测输出的 `protocol-evaluation-results.csv`，生成标签 |
| [protocol-dynamic-link.sh](protocol-dynamic-link.sh) | 动态链路上的固定策略和自适应选择 |
| [protocol-training-data.sh](protocol-training-data.sh) | 从已归档的锚点标签生成 12,000 条训练样本，可用 `--anchor-input` 换成新标签 |
| [protocol-model-training.sh](protocol-model-training.sh) | 用已归档的 12,000 条样本训练模型，可用 `--input` 换成新样本 |

协议仿真需要设置 `NS3_ROOT` 和 `NS3_QUIC_ROOT` 并准备对应的 TCP 与 ns-3.32 QUIC 程序。仅跑 TCP 时可给横向评测或动态链路脚本传 `--skip-quic`。数据生成和模型训练可直接使用归档输入。[协议仿真构建和参数说明](../01_adaptive_protocol_selection/reports/adaptive_protocol_selection_report.md)

## 02 文件压缩

| 脚本 | 默认运行内容 |
|---|---|
| [text-packet-compression.sh](text-packet-compression.sh) | 逐包压缩基准 |
| [text-whole-file-compression.sh](text-whole-file-compression.sh) | 文本整文件压缩 |
| [text-parquet-optimization.sh](text-parquet-optimization.sh) | Parquet 配置扫描 |
| [text-timeseries-optimization.sh](text-timeseries-optimization.sh) | Gorilla、Chimp 时间序列配置扫描 |
| [text-best-compression.sh](text-best-compression.sh) | 用归档的最优配置重新测量 |
| [video-compression.sh](video-compression.sh) | S0–S3 视频基准，每种方案三次 |
| [image-compression.sh](image-compression.sh) | 八种图片编码配置 |
| [image-generic-compression.sh](image-generic-compression.sh) | 七种通用和结构化图片压缩方法 |
| [weak-cpu-text.sh](weak-cpu-text.sh) | 一个 Docker 资源规格下的整文件文本基准 |
| [weak-cpu-video.sh](weak-cpu-video.sh) | 一个 Docker 资源规格下的 S0–S2 视频基准 |

时间序列配置扫描和最优配置测量中的原生 Gorilla/Chimp 方案需要先构建 Rust 编码器。[文本依赖和 Rust 构建说明](../02_file_compression/text_compression/README.md)

视频默认使用 PATH 中的 `ffmpeg`，可通过 `FFMPEG` 或 `--ffmpeg` 指定。完整 S0–S3 需要 FFmpeg 支持 `libx264`、`libx265` 和 `libaom-av1`。图片入口需要随项目交付的图片实验包（含 `code/`、`screenshots/`、`requirements.txt`）。当前工作区的实验包在 `02_file_compression/image_compression/image_compression/`，可从该目录的 `requirements.txt` 安装依赖。

弱 CPU 实验先构建一次镜像，再按报告逐个运行资源规格。`weak-cpu-text.sh` 默认对整文件运行 Gorilla、Chimp、Gzip、Parquet+ZSTD、Parquet+Snappy、LZ4（`lz4`）和独立 ZSTD-3（`zstd_3`）七种方法，其中 Gorilla 和 Chimp 使用 Python 实现。视频入口使用报告的 4096 B 分片以及 S0/S1/S2 分别 10/10/5 次重复。容器的可见核数和配额需要 Docker 有足够的 CPU 资源。可用 `OCEAN_CPUSET` 指定容器可用的 CPU 编号。[弱 CPU 实验参数](../02_file_compression/weak_cpu_docker/experiment_report_with_decode.md)

```bash
docker build -t ocean-weak-cpu:local -f scripts/weak-cpu.Dockerfile 02_file_compression/weak_cpu_docker/code
scripts/weak-cpu-text.sh 4C-1.6V
scripts/weak-cpu-video.sh 4C-1.6V
```

## 03 缓存机制

| 脚本 | 默认运行内容 |
|---|---|
| [cache-capacity.sh](cache-capacity.sh) | FIFO 容量扫描，10 MB 步长，最多扫描至 400 MB |
| [cache-priority.sh](cache-priority.sh) | 正式 ns-3 包级优先级对照，七种策略共用连续 60 分钟链路 |
| [cache-priority-discrete.sh](cache-priority-discrete.sh) | 早期 Python 离散优先级仿真 |
| [cache-link-profile.sh](cache-link-profile.sh) | 用种子 31 重新生成默认链路 CSV |

容量和包级优先级实验共用一个 ns-3.42 可执行文件和仓库内的链路 CSV。可通过 `--link-csv` 使用新链路。若本机没有可用的程序，在已准备的 ns-3.42 工程中构建一次即可。默认查找 `$OCEAN_NS3_ROOT/build/scratch/ns3.42-packet-cache-priority-optimized`，其他构建名可用 `OCEAN_CACHE_BINARY` 指定绝对路径。

```bash
export OCEAN_NS3_ROOT=/absolute/path/to/ns-3.42
cp 03_cache_mechanism/cache_capacity_experiments/code/packet-cache-priority.cc "$OCEAN_NS3_ROOT/scratch/"
(cd "$OCEAN_NS3_ROOT" && ./ns3 configure --build-profile=optimized && ./ns3 build packet-cache-priority)

scripts/cache-capacity.sh
scripts/cache-priority.sh
scripts/cache-priority-discrete.sh --profiles P1 --capacities 50MB
```

## 04 消融实验

| 脚本 | 默认运行内容 |
|---|---|
| [xgboost-feature-ablation.sh](xgboost-feature-ablation.sh) | 按 `anchor_id` 分组并重新训练六个模型变体 |
| [system-ablation-prepare.sh](system-ablation-prepare.sh) | 测量压缩并生成新的 prepared 输入 |
| [system-ablation-single-seed.sh](system-ablation-single-seed.sh) | 使用归档 prepared 输入，运行种子 31 的八组系统对照 |
| [system-ablation-five-seeds.sh](system-ablation-five-seeds.sh) | 运行种子 31–35 的 40 组仿真，并校验与汇总 |

`scripts/system-ablation-five-seeds.sh --verify-only` 会直接校验归档轨迹。运行新仿真时需要与最终修复版 QUIC 匹配的 ns-3.42 程序，可用 `--binary`、`--quic-lib-dir` 指定。新生成的 prepared 输入可通过 `--prepared` 传给单种子或五种子脚本。[系统构建与运行说明](../04_ablation_experiments/system_20260928/README.md) [XGBoost 依赖与分组细节](../04_ablation_experiments/xgboost_features/README.md)

## 05 案例研究

[case-resource-sensitivity.sh](case-resource-sensitivity.sh) 基于 ns-3.42 系统消融构建记录编译分数 RTT 仿真器，再测量 RTT、带宽和 CPU 资源条件，默认每种条件重复五次。用 `OCEAN_NS3_ROOT` 指定已构建 `system-ablation` 并保留 `cmake-cache/compile_commands.json` 和链接命令的工程。用 `--prepared` 指定包含案例指定载荷的输入目录。可用 `--calibration-only` 先检查 CPU 标定。

需要再生成审计和报告时，请为后续命令指定同一个输出目录。

```bash
export OCEAN_CASE_RUN_DIR="$PWD/runs/case-resource-sensitivity-review"
scripts/case-resource-sensitivity.sh
python 05_Case_Study/audit_resource_experiment.py
python 05_Case_Study/build_measured_case_study.py
```

审计和报告入口使用完整五次重复的结果。[案例数据与审计说明](../05_Case_Study/README.md)
