# 第五章　缓存容量与优先级

**默认实验按 PDF 表 5-1 的记录大小和生成周期运行。** 交付版图 5、表 5-3 和附表 4 使用不同的分片时序和视频记录大小。两组结果分别保存，详见[数据索引](../data/cache_reference_results/README.md)。

| 实验 | 表 5-1 复测 | 已交付 PDF 的原数据 |
|---|---|---|
| [FIFO 容量扫描](cache_capacity_experiments/experiment_report.md) | [13 个容量点](../data/cache_reference_results/cache_capacity_experiments/fifo-cache-capacity-scan.csv) | [图 5、附表 4](../data/cache_reference_results/delivered_pdf/cache_capacity_experiments/fifo-cache-capacity-scan.csv) |
| [优先级调度](priority_experiments/experiment_report.md) | [7 种策略和 6 路数据](../data/cache_reference_results/priority_experiments/packet_level_cache_priority_60min_by_stream.csv) | [表 5-3](../data/cache_reference_results/delivered_pdf/priority_experiments/packet_level_cache_priority_60min_by_stream.csv) |

[补充说明第 3–4 页](../reports/实验参数与结果复核补充说明.pdf)汇总两组参数及结果。交付版中，Priority-SP 的 D4 送达量比 FIFO 多 8 条。按表 5-1 复测后，两组均送达 25 条，详见[逐条对照](priority_experiments/experiment_report.md#13-海流日志-d4-的送达情况)。

## 统一输入

[参数文件](cache_profile.py)从记录大小和周期推导载荷速率，避免将报告显示的舍入值用于调度。视频与图片按每条记录的开始时刻安排块的到达，最后一块发送剩余字节。

| 数据流 | 每条记录（B） | 最大传输载荷（B） | 生成周期（s） | 速率（Mbps） |
|---|---:|---:|---:|---:|
| D1 大浮标气象表 | 76 | 76 | 12 | 0.0000506667 |
| D2 UTF-16 气象表 | 43 | 43 | 12 | 0.0000286667 |
| D3 波浪传感器表 | 128 | 128 | 0.02 | 0.051200 |
| D4 海流日志 | 1,041 | 1,041 | 120 | 0.0000694 |
| V1 视频 | 208,481 | 1,472 | 1 | 1.667848 |
| I1 图片 | 258,715 | 1,472 | 5 | 0.413944 |

两项实验使用相同的[链路时序](link_conditions/README.md)和 [ns-3.42 程序](cache_capacity_experiments/code/packet-cache-priority.cc)。种子为 31，连续 60 分钟，链路容量 2 Mbps，每 30 秒更新 RTT 和丢包率。全程使用 UDP，不重传，停止发送后保留 2 秒确认在途数据。容量扫描每档相差 10 MB。策略对照的有缓存组均用 50 MB。

## 复跑表 5-1

从仓库根目录执行。将路径换为本机 ns-3.42 工程，并重新编译本分支的程序。若已使用该源码构建，也可将 `OCEAN_CACHE_BINARY` 指向程序的绝对路径。运行时需能加载对应版本的动态库。

```bash
export OCEAN_NS3_ROOT=/path/to/ns-3.42
cp 03_cache_mechanism/cache_capacity_experiments/code/packet-cache-priority.cc "$OCEAN_NS3_ROOT/scratch/"
(cd "$OCEAN_NS3_ROOT" && ./ns3 configure --build-profile=optimized && ./ns3 build packet-cache-priority)
bash scripts/cache-capacity.sh
bash scripts/cache-priority.sh
```

默认结果写入 `runs/` 下两个独立目录。各组总丢失率按六流字节加权。表 5-3 的 Priority-Utility 对应 `Priority-Utility-Ti`。

## 复核已交付版

使用下列命令仅复核原图表。原设置使用 4,354,778 B、约 20.89 s 一条的视频记录，按块取整时间间隔，D1、D2 速率分别为 0.000050665、0.000028665 Mbps。归档的阶段名称沿用历史标签，三段容量均为 2 Mbps。

```bash
bash scripts/cache-capacity.sh --archive-v1
bash scripts/cache-priority.sh --archive-v1
```

| 指标 | 表 5-1 复测 | 已交付版 |
|---|---:|---:|
| 首次满足无淘汰、无源端丢弃的容量 | 120 MB | 120 MB |
| 120 MB 档的峰值占用 | 117.391 MB | 117.310 MB |
| 120 MB 档总丢失量 | 132.968 MB | 133.163 MB |
| No-Cache 视频丢失率 | 24.608% | 22.556% |
| No-Cache 总丢失率 | 37.894% | 36.726% |

D1 和 D2 都从 0 秒开始，按 12 秒周期同步到达，D1 先进入调度。无缓存时，D2 的 300 条记录均在发送端忙碌时到达并被源端丢弃。此项对同一时刻的事件顺序敏感。第六章使用独立文件输入和文件级等待队列，详见[系统消融复核](../04_ablation_experiments/reports/system_ablation_final_rto_fixed_five_seeds_report.md)。
