# 第 7 章实验入口

在仓库根目录使用 Bash。运行结果默认写入 `runs/` 下的独立目录。可用 `OCEAN_PYTHON` 指定解释器。更换虚拟环境时请同步更新该变量，或取消该设置并直接使用已激活环境的 `python3`。

## 7.2　协议评测、增强和训练

按[协议实验报告](../01_adaptive_protocol_selection/reports/adaptive_protocol_selection_report.md)准备 TCP 工程与 ns-3.32 QUIC 工程，设置 `NS3_ROOT`、`NS3_QUIC_ROOT`。若只从归档标签生成样本，直接运行第三步，省略 `--anchor-input`。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p runs
out=$(mktemp -d "$PWD/runs/report.XXXXXXXX")

bash scripts/protocol-evaluation.sh --output-dir "$out/eval"
bash scripts/protocol-labels.sh --input "$out/eval/protocol-evaluation-results.csv" --output "$out/labels.csv"
bash scripts/protocol-training-data.sh --anchor-input "$out/labels.csv" --output-dir "$out/train"
bash scripts/protocol-model-training.sh --input "$out/train/jittered-training-samples-12000.csv" --output-dir "$out/models"
```

五维网格共 4,000 个条件，发送 2 秒，无文件上限。增强种子为 2028，模型划分种子为 42。训练入口使用表 3-7 的精调参数。只运行 XGBoost 可加 `--xgboost-only`。

## 7.3　压缩

### 七种文本算法

在安装 Docker 的 x86 环境中构建一次镜像。下面五档分别是不限额基线与四组完成测量的资源配置。

```bash
docker build -t ocean-weak-cpu:local -f scripts/weak-cpu.Dockerfile 02_file_compression/weak_cpu_docker/code
for profile in host 4C-0.2V-2GB 4C-0.4V-2GB 4C-0.8V 4C-1.6V
do
  bash scripts/text-compression.sh --profile "$profile" --d4-mode aggregate
done
```

[文本复现说明](../02_file_compression/text_compression/README.md)包含两种 D4 模式、图 3 和图 4 的绘制及已有测量汇总。Docker 的 `--profile` 和 `bash scripts/weak-cpu-text.sh 4C-0.8V` 默认将三份日志聚合后压缩。表 4-3 和附表 1 用 `bash scripts/text-compression.sh --local --d4-mode per-file` 按文件分别压缩并等权平均。

**文本容器内存**　PDF 第 4.5 节写后续实验统一为 2 GB。历史配置和当前脚本中，`4C-1.6V` 为 **4 GB**，0.20、0.40、0.80 vCPU 三个完成档为 2 GB。原始低内存退出记录对应 `4C-0.2V`（512 MB）、`4C-0.4V`（1 GB）。详见[历史配置对照](../02_file_compression/weak_cpu_docker/experiment_report_without_decode.md#22-文本压缩-docker-规格)。

### 补充实验　先分片后压缩

[实验 A](../02_file_compression/text_compression/packet_compression/README.md)先按完整记录分包，再独立压缩各包。第一条命令核验历史测量，第二条使用 PyArrow 和 Python 时序后端做小样本测试。完整归档使用 Rust 时序后端，构建方法见实验说明。

```bash
bash scripts/text-packet-compression.sh --verify-only
bash scripts/text-packet-compression.sh --numeric-codec-backend python --max-packets 2
```

### 视频和图片

- [普通视频](../02_file_compression/video_compression/experiment_report.md)使用 `bash scripts/video-compression.sh --packet-sizes 4096`。需在 `data/video_samples/` 提供九段视频，并准备支持 libx264、libx265、libaom-av1 的 FFmpeg。可用 `FFMPEG` 指定程序路径。
- [受限视频](../02_file_compression/weak_cpu_docker/experiment_report_without_decode.md)使用相同 Docker 镜像，例如 `bash scripts/weak-cpu-video.sh 4C-1.6V`。表 4-5 的重编码方案计入解码时间。表 4-8 与附表 3 的宿主机和容器档都只计编码与传输。两组均执行完整解码校验。表 4-8 的文件 5、6、7、9 对应附表 3 的 6、5、9、7，请按文件名核对。
- [图片实验](../02_file_compression/image_compression/image_compression/README.md)在独立环境安装图片依赖后，分别运行 `bash scripts/image-compression.sh` 和 `bash scripts/image-generic-compression.sh`。默认预热一次、计时三次，带宽为 2 和 1,000 Mbps。

## 7.4　缓存

先按[缓存说明](../03_cache_mechanism/README.md)重新构建本分支的 ns-3.42 程序。以下两个命令共用[表 5-1 的六路输入](../03_cache_mechanism/cache_profile.py)。V1 每秒生成一条 208,481 B 的记录，D1 与 D2 的周期均为 12 s。

```bash
bash scripts/cache-capacity.sh
bash scripts/cache-priority.sh
```

将本次输出与[表 5-1 复测数据](../data/cache_reference_results/README.md)比较。只在核对已交付 PDF 的图 5、表 5-3 和附表 4 时，给两个命令各加 `--archive-v1`，对应[交付版数据](../data/cache_reference_results/delivered_pdf/)。表 5-3 的 Priority-Utility 对应 `Priority-Utility-Ti`。重建链路可用 `bash scripts/cache-link-profile.sh`。

## 7.5　系统消融

[压缩算法来源](../04_ablation_experiments/system_20260928/README.md#压缩算法来源)列出四类文本与九段视频的映射。文本沿用历史 CD 五算法在 2 Mbps、CPU 标签 100、压缩后传输分片 1448 B 下的结果，视频逐文件对应附表 3 的 2 Mbps 列。可运行 `python3 04_ablation_experiments/system_20260928/verify_codec_sources.py` 单独核对。

核验已交付表 6-1 和表 6-2 时，从根目录运行以下命令。第一条先核验归档编码器选型，再核查每次仿真的轨迹，第二条独立读取 40 份逐文件 CSV 复算两张表。这两步无需 ns-3 或原始视频。

```bash
bash scripts/system-ablation-five-seeds.sh --verify-only
python3 04_ablation_experiments/system_20260928/verify_report_tables.py
```

重新仿真需准备[视频和原始载荷](../data/README.md)及[匹配的 ns-3.42 与 QUIC 构建](../04_ablation_experiments/system_20260928/README.md)。

```bash
export OCEAN_NS3_ROOT=/path/to/ns-3.42-system-build
bash scripts/system-ablation-five-seeds.sh --seeds 31 32 33 34 35 --workers 2
```

如需重新测量编码时间，使用 `bash scripts/system-ablation-prepare.sh` 创建独立输入目录，并在五种子命令中用 `--prepared` 指定它。重新计时的结果应与归档测量分开保存。
