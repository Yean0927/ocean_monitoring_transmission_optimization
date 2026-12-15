# 第 5 章 · 缓存容量与优先级

| 第 7 章复现内容 | 实验与报告 | 归档结果 |
|---|---|---|
| FIFO 容量扫描 | [运行说明](cache_capacity_experiments/README.md) · [实验报告](cache_capacity_experiments/experiment_report.md) | [13 个容量点](../data/cache_reference_results/cache_capacity_experiments/fifo-cache-capacity-scan.csv) |
| 七种缓存策略对照 | [运行说明](priority_experiments/README.md) · [实验报告](priority_experiments/experiment_report.md) | [全程分流统计](../data/cache_reference_results/priority_experiments/packet_level_cache_priority_60min_by_stream.csv) |

两个实验共用[链路时序](link_conditions/README.md)和同一个 ns-3.42 [UDP 仿真程序](cache_capacity_experiments/code/packet-cache-priority.cc)。种子为 31，连续运行 60 分钟，状态间保留缓存。容量扫描在首次无缓存淘汰、无源端丢弃时停止。优先级对照中有缓存的策略使用 50 MB。

## 编译与运行

在仓库根目录执行，先把路径换成外部 ns-3.42 工程。已有对应程序时可直接用 `OCEAN_CACHE_BINARY` 指定绝对路径。运行时须能加载同一工程的 ns-3 动态库。

```sh
export OCEAN_NS3_ROOT=/path/to/ns-3.42
cp 03_cache_mechanism/cache_capacity_experiments/code/packet-cache-priority.cc "$OCEAN_NS3_ROOT/scratch/"
(cd "$OCEAN_NS3_ROOT" && ./ns3 configure --build-profile=optimized && ./ns3 build packet-cache-priority)
```

**复核 PDF 图表与归档 CSV** 时使用生成这些结果的 V1 视频记录大小。下列命令将输出写入 `runs/` 下各自的新目录。

```sh
bash scripts/cache-capacity.sh --archive-v1
bash scripts/cache-priority.sh --archive-v1
```

**按 PDF 表 5-1 的输入运行** 时，直接使用两个入口的默认值。

```sh
bash scripts/cache-capacity.sh
bash scripts/cache-priority.sh
```

## V1 记录大小与结果差异

表 5-1 的 V1 每条为 208,481 B，周期 1 s。归档报告按九段视频的文件大小中位数取 4,354,778 B，周期约 20.89 s。两种设置的速率都是 1.667848 Mbps，最大分块都是 1,472 B。归档代码（Git 提交 `f92e3c32`）逐块取整生成间隔，表 5-1 的默认实现从每条视频记录的起点计算各块的时间偏移。记录边界和取整方式都会影响包到达时刻。请重新编译本分支的 C++ 程序，用 `--archive-v1` 一并恢复归档记录大小和定时方式。

| 指标 | 表 5-1 默认值 | 归档设置 |
|---|---:|---:|
| 120 MB 容量处的 FIFO 峰值（MB） | 117.391 | 117.310 |
| No-Cache 视频全程丢失率 | 24.614% | 22.556% |

表 5-3 的六行取自第 7 章要求的七种策略。其中效用策略的数字对应 `Priority-Utility-Ti`，使用每类数据的生成周期作为时延要求。`Priority-Utility` 使用另设的时延要求，保留在七策略对照中。
