# 图片压缩实验

本目录补充 `02_file_compression` 的图片压缩部分，与已有的文本、视频和弱 CPU 实验并列。使用之前从 8 个 MP4 文件抽取的 8 张 PNG 帧，对比 **8 种图片编码配置**和 **7 种通用/结构化压缩方法**。

- 查看结论：[图文实验报告](experiment_report.md)
- 查看检查情况：[验证记录](VALIDATION.md)
- 查看历史来源和实现边界：[来源说明](provenance/README.md)

**范围：这是逐帧压缩基准及带宽时延估算，不是视频编码实验，也不是逐网络包压缩或新一轮 NS-3 网络仿真。** 运行本模块不需要 NS-3、原始视频、FFmpeg 或第一阶段模型权重。

## 1. 环境配置

推荐 Python 3.12，要求 Python 3.10 或以上。以下命令从仓库根目录执行，适用于 macOS/Linux：

```bash
cd 02_file_compression/image_compression
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell 将激活命令替换为 `.venv\Scripts\Activate.ps1`。依赖需要支持 WebP 的 Pillow；官方 wheel 通常已包含。首次绘图可能需要建立字体缓存。

`requirements-tested.txt` 记录本次实际测试版本。需要尽量贴近本次环境时，可改为安装该文件；跨平台 wheel 的底层 JPEG/WebP 库与硬件仍可能不同。无需安装 GPU/CUDA。

## 2. 按顺序运行

### 第一步：核对已归档实验

```bash
python code/verify_reference.py
```

核对 120 条历史记录的文件大小、压缩比、空间节省率，24 个无损图片结果、40 个有损结果的 PSNR/SSIM，以及两组历史时延表。七算法历史输出文件未保存，检查器不会把历史记录中的通过标记冒充为本次字节回放；下一步复跑会重新做字节校验。

### 第二步：用历史数据重新生成图表

```bash
python code/summarize.py --output outputs/reference-replot
```

使用 `results/reference/measurements.csv`，不重新压缩。生成 UTF-8 BOM CSV、汇总表和 8×6 英寸 PNG/PDF 图。报告默认引用已附带的 `results/reference/figures/`，因此直接打开报告也能看图。

### 第三步：真正重新运行压缩测试

```bash
python code/run_experiment.py --suite all --repeat 3 --output outputs/my-run
```

全部运行产生 8×(8+7)=120 条测量、120 个编码文件及两档带宽下的 240 条时延估算。每个配置预热一次、正式测量三次，编码和解码各取中位数；跨图片再取算术平均。Gorilla/Chimp 为 Python 位级实现，运行明显较慢。

已有结果目录不会被覆盖；重复执行请换一个 `--output` 名称。`outputs/` 已被 `.gitignore` 忽略。

可选命令：

```bash
# 只运行图片专用编码
python code/run_experiment.py --suite image --output outputs/image-only

# 只运行七算法
python code/run_experiment.py --suite generic --output outputs/generic-only

# 单帧快速检查
python code/run_experiment.py --limit 1 --repeat 1 --output outputs/smoke

# 使用自己的 PNG，改变估算带宽（Mbps）
python code/run_experiment.py --input /path/to/png_frames --bandwidths 2 10 1000 --output outputs/custom
```

输入按文件名排序，读取目录第一层的 `*.png`。图片编码路径统一转换 RGB，适用于随包的 8-bit RGB 观测帧；**不用于检验透明通道、16-bit 图像或原始元数据的无损保真**。若另行抽帧，请记录视频校验值、FFmpeg 版本和抽帧时间，本包不声称能重现缺少时间戳的历史抽帧过程。

## 3. 结果在哪里

| 路径 | 内容 |
| --- | --- |
| `screenshots/` | 8 张原始参考 PNG |
| `compressed_images/` | 历史图片编码输出，共 64 个 |
| `results/reference/measurements.csv` | 统一字段的 120 条历史记录，报告主数据 |
| `results/reference/summary.csv` | 方法级汇总；包含等权平均和字节加权节省率 |
| `results/reference/end_to_end.csv` | 2/1000 Mbps 下逐图片时延估算 |
| `results/reference/figures/` | 最新统一样式图表，PNG 和 PDF |
| `results/validation-run/` | 本次完整复跑的测量、环境与汇总，不替换历史数据 |
| `figures/` | 早期报告图及截图总览，供追溯 |
| `provenance/` | 旧报告、旧脚本、来源清单；不是运行入口 |
| `code/` | 当前可运行代码 |
| `outputs/<run-name>/` | 自己运行的 CSV、图表、编码输出及版本信息 |

主要字段：`source_image` 为图片文件名；`suite` 区分 image/generic；`original_png_bytes`、`output_bytes` 为输入/输出字节；`compression_time_ms`、`decompression_time_ms` 为本机计时；`psnr_db`、`ssim`、`structure_loss_pct` 为质量；`integrity_scope` 指明像素无损还是文件字节无损。

## 4. 指标与口径

```text
压缩比 = 输出文件字节 / 原始 PNG 文件字节
空间节省率 (%) = (1 - 压缩比) × 100
编解码吞吐率 (MiB/s) = 原始 PNG 字节 / 2^20 / 用时秒数
T_direct_ms = 原始 PNG 字节 × 8 / (带宽 Mbps × 10^6) × 1000
T_total_ms = T_encode_ms + 输出字节 × 8 / (带宽 Mbps × 10^6) × 1000 + T_decode_ms
时延缩短率 (%) = (1 - T_total_ms / T_direct_ms) × 100
结构相似度下降率 (%) = (1 - SSIM) × 100
```

负节省率表示文件膨胀；负时延缩短率表示变慢。`(1-SSIM)` 不是“丢了多少百分比的真实细节”。各图默认按图片等权平均；平均比例不等于总字节比例，平均时延缩短率也不等于两组平均时延的比例。

图片编码组解码计时到 RGB 像素，七算法组只恢复 PNG 文件字节，二者计时终点不同，不应混成一张公平速度排行榜。直接传输基线仅含 PNG 的链路串行化时间，不包含接收端 PNG 显示解码；因此它是明确限定的估算基线，而非完整应用可视时延。

## 5. 复现边界与上传

历史图表可从附带结果重新计算；历史 8 方法完整运行脚本未找到，本次补齐了参数显式的统一入口。库版本、JPEG 参数及测量流程变化会导致复跑数据与旧图不逐字节相同。不要混合不同运行的数据，也不要以本机时间代替低功耗 ARM 实测。详见[来源说明](provenance/README.md)。

将整个 `image_compression/` 放到新仓库 `02_file_compression/` 下即可，不需要替换 `text_compression/`、`video_compression/` 或 `weak_cpu_docker/`。附带压缩包不包含 `.venv/` 和临时 `outputs/`。

数值编码移植自项目 GPL-2.0-only 实现，保留 [LICENSE](LICENSE)。截图是历史实验附件，未核实原始视频的公开再分发许可；公开上传前应由数据持有人确认授权，代码许可不自动授予视频画面版权。
