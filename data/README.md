# 复现实验所用输入

| 输入 | 使用位置 | 说明 |
|---|---|---|
| [text_files](text_files/) | §4.2、§4.5、第 6 章 | 共六份原始文件。D1、D2、D3 各一份，D4 有三份海流日志 |
| [五算法历史数据](compression_reference_results/README.md) | 补充实验与第 6 章 | 实验 A 按包压缩，历史 CD 提供系统文本编码器的选型依据 |
| [八张参考帧](../02_file_compression/image_compression/image_compression/screenshots/) | §4.4 | 八个 MP4 视频各一张。文件名和 SHA-256 见[输入清单](../02_file_compression/image_compression/image_compression/provenance/input-manifest.csv) |
| [images](images/) | 第 6 章 | 九段视频各取一帧，含 MKV。生成系统载荷时按图片大小选中位数 258,715 B。抽帧信息见 [frame_metadata.tsv](images/frame_metadata.tsv) |
| `video_samples/` | §4.3、§4.6、第 6 章 | 八个 MP4、一个 MKV。视频原件单独存放，Git 只记录[文件名及 SHA-256](video_samples.sha256) |
| [缓存数据索引](cache_reference_results/README.md) | 第 5 章 | 默认目录保存按表 5-1 复测的 FIFO 和七策略结果，`delivered_pdf/` 保留交付时的对照数据。表 5-3 的 Priority-Utility 对应 CSV 中的 Priority-Utility-Ti |

## 在新的检出目录中准备视频

将清单中的九个原文件放在 `data/video_samples/`，从仓库根目录核对文件，再恢复系统仿真所需的媒体载荷。

```bash
shasum -a 256 -c data/video_samples.sha256
python3 04_ablation_experiments/system_20260928/restore_media.py
```

第三章的样本、第四章的文本及图片实验、第五章的缓存实验和第六章已归档轨迹的核验均可独立进行。复跑视频压缩或重新运行完整系统仿真需要视频原件。系统准备目录中的文本载荷已随 Git 保存，视频和图片载荷从上述输入恢复。

`OCEAN_DATA_DIR` 可将文本与视频的读取目录指向另一份包含 `text_files/`、`video_samples/` 的数据根目录。第六章重新生成输入使用的九张图片可用 `OCEAN_IMAGE_DIR` 指定。
