# 数据和实现来源

## 历史来源

本模块整理自原项目 `scratch/final-submission/03_compression_evaluation/video-frame-compression/`，保留截图、64 个图片编码输出、原始 CSV 和早期图。历史报告见 [legacy-report.md](legacy-report.md)，它的相对链接和旧脚本中的绝对路径仅用于追溯，不是新目录的运行说明。

旧脚本 `video-frame-seven-codec-image-comparison.py`、`video-frame-lossy-quality-ssim.py` 来自原项目压缩目录的 `code/`。新的 `code/generic_codecs.py` 和 `code/quality.py` 保留对应算法逻辑；SSIM 注释改正为实际 13×13 高斯支持范围，计算未改变。

`code/numeric_codecs.py` 从原项目 `scratch/ns3-simulation-ocean-upload/ocean_compression_experiments/scripts/run_edge_compression_experiment.py` 提取 BitWriter/BitReader、浮点位转换、Gorilla/Chimp 编解码函数，保留 GPL-2.0-only 声明及许可。这里的 Chimp 为该项目 Python 历史窗口实现，不声称是官方优化库。

## 新增与校正

1. 新增统一 `run_experiment.py`，支持两组方法、预热、重复计时、完整性校验、版本信息和独立输出目录。历史图片专用编码完整入口未找到，新入口是重建版本，不能反推所有旧参数。
2. 新增 `prepare_reference.py`，合并旧表为 `results/reference/measurements.csv`；不覆盖旧表。需要重新标准化时先运行它，再运行 `summarize.py`。
3. `summarize.py` 从字节数重新计算节省率和时延，输出图表、PNG/PDF 与 UTF-8 BOM CSV。默认平均按图片等权，另输出总字节加权节省率。
4. PNG/WebP 无损指 RGB 像素一致，不等于保留 PNG 文件字节和元数据。旧表的 `byte_exact` 描述不能原样用于这些方法。
5. 旧吞吐列使用除以 1024² 的计算，其实际单位是 MiB/s；新表显式使用 `encode_MiB_s`、`decode_MiB_s`。
6. 旧七算法未保存编码文件；新运行会保存并验证。历史七算法校验结果来自旧表，不是假装回放了不存在的文件。
7. 新计时不包括 I/O、质量指标和完整性比较；旧七算法解码计时包含完整性比较，早期结果还可能含初始化开销。不得把版本差异解释成算法改进。

## 数据记录与发布限制

[input-manifest.csv](input-manifest.csv) 给出 PNG 文件名、对应 MP4 文件名、分辨率、大小和 SHA-256。历史抽帧时间未记录。`source-manifest.json` 给出主要保留附件的相对路径及校验值。

8 张图片为本项目历史测试附件，本模块没有核实源视频的版权、拍摄地点或采集设备。代码许可不适用于自动授权画面再分发；公开上传前应确认原始视频/图片授权。
