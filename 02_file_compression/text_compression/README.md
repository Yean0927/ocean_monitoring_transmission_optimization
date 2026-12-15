# 七种文本压缩算法对比

本实验比较 LZ4、ZSTD-3、Gzip、Gorilla、Chimp、Parquet+ZSTD 和 Parquet+Snappy。主入口复用弱 CPU 模块的整文件实现。Gorilla／Chimp 使用 Python 后端，时间序列解析和 Parquet 建表计入压缩时间。

## 复现报告第 4.2 节

在仓库根目录运行。输入为 `data/text_files/` 的六个源文件，可用 `OCEAN_DATA_DIR` 指定数据根目录。

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r \
  02_file_compression/text_compression/code/requirements.txt
bash scripts/text-compression.sh --local --figures
```

每个源文件和算法组合测量五次。脚本按 4096 B 统计压缩后的传输分片，在 2、4、10 Mbps 下按字节数估算传输时间。D4 三份日志独立转换、压缩、解压和校验。汇总时先求每份日志的五次均值，再对三份日志等权平均。每档带宽按平均端到端时延缩短率选取最优算法。

默认输出到 `runs/text-seven-codecs.*`，可用 `--output-dir` 指定目录。

- `best_algorithm_by_mean.csv` 保存表 4-3 所需的 12 个最优算法及指标。
- `docker_codec_comparison.csv` 保存 84 组对比结果，含压缩比、压解耗时、传输时间、时延缩短率及两种排名。
- `compression_measurements.csv` 保存数据集级测量，`log_file_compression_measurements.csv` 保存 D4 逐文件测量。
- `figures/` 保存报告图 3 的 10 Mbps 时延缩短率图与图 4 的压缩比图，包含 PNG 和 PDF。图中文字需要系统中文字体。

同一入口支持 `--profile` 运行已有镜像的 Docker 资源规格。已有原始测量时，可用 `--measurements` 重新汇总，并将 D4 逐文件测量 CSV 放在同一目录。报告本轮数据来自 macOS ARM 上的本机复测，压解时延随运行环境变化。

[旧版五类文本实验归档](../../historical_versions/02_file_compression/text_compression/README.md)
