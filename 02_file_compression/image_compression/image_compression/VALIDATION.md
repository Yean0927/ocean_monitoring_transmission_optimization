# 验证记录

日期：2026-11-29。平台：macOS 26.2、ARM64，Python 3.12.14。完整库版本见 `requirements-tested.txt`，本次测量环境另见 `results/validation-run/run_metadata.json`。

## 已执行

| 检查 | 结果 |
| --- | --- |
| 在新虚拟环境安装依赖，运行 `pip check` | 通过，无依赖冲突 |
| `python code/prepare_reference.py` | 生成 120 条统一字段历史记录 |
| `python code/verify_reference.py` | 120 条大小/比例检查、24 项无损像素检查、40 组 PSNR/SSIM 检查通过；历史时延公式核对通过 |
| `python code/summarize.py --output results/reference` | 已从历史记录生成汇总 CSV 和 8 组 PNG/PDF 图 |
| `python code/run_experiment.py --suite all --repeat 3 --output outputs/reproduction` | 全部 8 张图片、15 个方法完成；每项预热一次并正式计时三次 |
| 新运行完整性检查 | 56 项七算法 PNG 字节恢复、24 项图片无损像素恢复通过；40 项有损质量已计算 |
| `python code/test_codecs.py` | 4 个测试通过，覆盖 35 组通用方法/边界输入、8 个图片编码配置、SSIM 恒等与尺寸错误 |
| 图表抽查 | 已查看节省率、负收益、时延及质量图，主要标签未发生裁切/重叠 |
| 压缩包独立目录检查 | 解压到临时目录后，历史核验、4 个单元测试及单帧全部 15 个方法重新运行通过 |
| 图表尺寸 | 新生成的 8 张参考 PDF 均为 576×432 pt，即 8×6 英寸 |

复跑输出完整保存在 `results/validation-run/`，包括 `encoded/`、120 条 `measurements.csv`、240 条 `end_to_end.csv`、环境信息与图表。独立的历史文件仍在 `results/reference/` 和 `compressed_images/`。

## 与历史数据的差异

- 七算法共 56 个输出大小与旧记录一致。
- PNG optimized、WebP lossless、WebP q80/q60 共 32 个输出大小一致。
- JPEG 24 个输出大小有小幅差异；Gzip on PNG 有 2 个文件的大小不同。完整旧图片编码脚本缺失，不能断言仅由版本引起。
- 图片 PSNR 最大绝对差约 2.3e-7 dB，SSIM 一致，符合本次数值核验容差。
- 本次计时先预热并取三次中位数。Parquet+ZSTD 平均解码时间从旧表 545.280 ms 降到约 0.409 ms；没有单变量实验，不能确定差异完全来自预热。
- JPEG q50 的新 1000 Mbps 总时延约 1.94 ms，略低于直接传输约 2.05 ms；旧结果约 3.59 ms。这个边界对实现与计时敏感，不能混用新旧数据来选择性证明结论。

## 未验证范围

没有在 Linux、Windows、低功耗 ARM 板或 Docker 内实测，也没有新增 NS-3 网络仿真。没有复原缺失时间戳的抽帧过程。历史七算法编码文件当时未归档，不能回放旧文件，只能核验记录并用现有实现重新生成。

没有将文件推送至远端仓库。交付为可以合并到 `02_file_compression/` 的本地增量模块；这不等于整个新仓库已经做过端到端复现。
