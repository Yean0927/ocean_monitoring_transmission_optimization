# 第 6 章 · 八组系统消融复现

本目录提供最终 RTO 与发送容量修复版的源代码、实测输入、运行程序和独立 QUIC 库。五个种子（31–35）各运行八种配置，共 40 次。

## 实验设置

- 四节点 N0—N1—N2—N3：传感器源端、边缘组装/缓存节点、中间转发节点、岸端接收节点；N1—N2 为瓶颈。
- TCP CUBIC、TCP BBR 和外部 SIGNET QUIC BBR 均在 ns-3.42 中运行。最终 QUIC 已包含兼容性、可靠性扩展、指数退避、发送缓冲容量及 RTO 恢复判定修复，源码见 ../../third_party/quic；不是未经修改的标准 QUIC。
- H = 3600 s，排空期 0 s；有缓存组使用 50,000,000 B 文件等待队列、Priority-MaxF、非抢占服务。组装区和传输协议缓冲不计入该等待队列。
- 六类目标总源速率依次为 D1 0.000050665、D2 0.000028665、D3 0.0512、D4 0.0000694、V1 1.667848、I1 0.413944 Mbps。文本按真实记录字节长度控制到达；视频按 208,481 B/s，图片为中位大小 258,715 B、每 5 s 一张；设备数为参考设置，各类合并为一路。
- 文本最长组装等待 D1–D4 为 120、300、1、1800 s；同时受原样本文件大小上限约束。视频和图像收齐一个完整对象再压缩。
- 压缩产物由实际代码生成并校验，prepared 保留对应实测压缩/解压缩时间。N1 校验组装原文，N3 校验传输载荷，并按该对象处理时间回放解压缩。不是用报告平均压缩比替代数据。
- 模型预先为每个文件、每个链路状态生成预测，仿真按发送时刻读取对应状态结果；不是在线测量网络后再次调用模型。组间使用相同源事件与链路轨迹；种子控制链路随机丢包。

## 八组定义

| 组别 | 协议选择 | 压缩 | 文件等待队列 |
|:--|:--|:--|:--|
| FULL | XGBoost | 开启 | Priority-MaxF |
| WO_PROTOCOL | TCP CUBIC | 开启 | Priority-MaxF |
| WO_COMPRESSION | XGBoost，原始文件特征 | 关闭 | Priority-MaxF |
| WO_CACHE | XGBoost | 开启 | 关闭，忙时拒收 |
| BASELINE | TCP CUBIC | 关闭 | 关闭，忙时拒收 |
| ADD_PROTOCOL | XGBoost，原始文件特征 | 关闭 | 关闭，忙时拒收 |
| ADD_COMPRESSION | TCP CUBIC | 开启 | 关闭，忙时拒收 |
| ADD_CACHE | TCP CUBIC | 关闭 | Priority-MaxF |

## 文件与结果

- system-ablation.cc：与最终运行 provenance 的源码 SHA256 一致。
- `prepare.py` 生成载荷、源事件和预测，依赖第 3 章的 `xgboost_features/model/`、第 4 章的 `text_codecs.py` 与视频转码函数、`shared/image_codecs/` 和 `shared/link_profile.py`。本章单独需要的 D1/D3 列类型转换、D4 观测值提取及校验函数收在 `system_text_codecs.py`。
- prepared/：最终 40 次运行共用输入。files.json 和 files.tsv 中的载荷路径相对于 prepared/。保留清单引用的 3,045 组载荷。运行记录中的绝对路径仅用于追溯来源，重新准备输入时读取仓库中的精调模型。run_experiment.py 以 prepared 为子进程工作目录。
- runtime/：从最终修复构建留档中原样复制的 macOS arm64 程序和独立 QUIC 库；不重新链接。源码、QUIC 库和最终补丁与历史 provenance 匹配，但当前留档程序哈希与历史记录不一致，原因尚未确认；双值与检查结论见 package-provenance.json。运行入口通过 DYLD_LIBRARY_PATH 优先加载 runtime/lib，并从 OCEAN_NS3_ROOT/build/lib 加载其余 ns-3 依赖。
- run_experiment.py：执行单个种子的八组，支持 --seed、--variants、--binary、--quic-lib-dir、--skip-summary。
- run_five_seeds.py：运行五种子、校验已有轨迹、重新汇总总体及分类型结果。
- audit_results.py：核对源事件字节、时间顺序、协议预测、summary 与原始轨迹一致性、缓存容量及日志。超过 600 s 的传输项单列诊断；只有显式 --fail-on-stall 才以此判失败。
- [最终结果目录](../results/final_five_seeds/README.md) 与 [正式报告](../reports/system_ablation_final_rto_fixed_five_seeds_report.md)。

## 复现命令

在仓库根目录执行以下命令，用 Python 标准库校验 40 次归档运行。这个步骤只读轨迹和准备清单，无需视频或 ns-3。

```sh
bash scripts/system-ablation-five-seeds.sh --verify-only
```

## 恢复载荷及重放

实测压缩载荷都在 `prepared/assets/` 中。文本原始载荷随仓库保存，视频与图片的原始载荷从原文件恢复。将 9 段原片放在 `data/video_samples/`，PNG 放在 `data/images/`。也可用 `--data-dir` 指定包含这两类文件的目录，或用 `--image-dir` 单独指定 PNG 目录。

```sh
python3 04_ablation_experiments/system_20260928/restore_media.py
```

该脚本按 [codec-measurements.json](prepared/codec-measurements.json) 的文件名和 SHA-256 恢复九段视频和一张中位大小图片。已存在的载荷只校验，不覆盖。缺少原片时仍可核查归档统计。

将下方路径替换为外部 ns-3.42 工程，使用空的输出目录重放全部种子。

```sh
export OCEAN_NS3_ROOT=/path/to/ns-3.42
bash scripts/system-ablation-five-seeds.sh --output runs/system-replay --workers 2
```

完成后自动生成每种子报告、五种子总体均值/样本标准差和三类数据送达率。文本先合并 D1–D4 的成功字节与生成字节再相除。

重新汇总上一步的结果时运行 `bash scripts/system-ablation-five-seeds.sh --aggregate-only --results runs/system-replay`。该命令会写入汇总文件，请先指定结果副本或新的运行目录。

## 重新测量处理时间

若要从原始材料重新生成输入，还需安装 [Python 依赖](requirements.txt)，并配置支持 H.264 和 H.265 的 FFmpeg 及运行 XGBoost 所需的 OpenMP。可通过 `--ffmpeg` 或环境变量 `FFMPEG` 指定程序。使用新目录，避免混入归档统计。归档 Parquet 文件由 PyArrow 25.0.1 写入。版本字符串也会写进文件，其他版本生成的文件即使字段和大小相同，哈希也可能不同。

```sh
bash scripts/system-ablation-prepare.sh --duration 3600 --drain 0 --cache-bytes 50000000 --text-waits 120,300,1,1800 --image-period 5 --image-quality 75 --video-bytes-per-second 208481 --output runs/系统消融新输入
bash scripts/system-ablation-five-seeds.sh --prepared runs/系统消融新输入 --output runs/系统消融新输入五种子 --workers 2
```

跨平台需在 ns-3.42 中使用本包 third_party/quic 重新编译模块及本目录 C++，并用 `--binary` 和 `--quic-lib-dir` 指定对应程序与库目录。随附 runtime 只适用于当前 macOS arm64 工具链，仍依赖其余 ns-3 动态库；不是跨平台独立安装包。旧 quic-ns3.42.patch 与最终 candidate-rto-capacity.patch 均保留作来源记录，不应再次应用到已修复源码。

## 指标口径与边界

G 为源端实际生成原始字节；D 为 H 前完成完整文件接收、校验和解压缩的原始等价字节；L 为应用层拒收/淘汰字节；P = G − D − L。三项比例均除以 G；物理包丢失但仍可重传的数据不直接计入 L。受限平均送达时间按原始字节加权，成功项为完成时间减首字节生成时间，未送达项为 H 减首字节生成时间。各种子先独立计算，再取算术均值和样本标准差。

本章按实测清单重放 D1/D3 的 Parquet+ZSTD、D2 的 gzip 和 D4 的 Chimp。Parquet 保留规范化字段，Chimp 保留 ADCP 数值观测，没有有效观测时回退 gzip。图像和视频采用有损压缩。第 4 章七算法的 Docker 耗时不用于替换系统实测值。FULL 本次模型选择始终为 QUIC BBR，结果不能单独证明在线协议切换的收益。
