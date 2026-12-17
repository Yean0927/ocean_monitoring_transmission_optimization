# 图片压缩与传输时延

对应最终报告 §4.4、§7.3。使用同一批[八张 PNG](screenshots/)分别测试八种图片配置和七种通用压缩方法。可直接查阅[实验报告](experiment_report.md)、[逐帧测量](results/validation-run/measurements.csv)和[表 4-6 汇总](results/validation-run/summary.csv)。

## 按 PDF 第 7.3 节复跑

在仓库根目录中执行。建议 Python 3.12，Pillow 需要支持 WebP。原实验的软件版本见 [requirements-tested.txt](requirements-tested.txt)。

```bash
img=02_file_compression/image_compression/image_compression
python3 -m venv .venv-image
source .venv-image/bin/activate
python -m pip install -r "$img/requirements.txt"
python "$img/code/test_codecs.py"
mkdir -p runs
out=$(mktemp -d "$PWD/runs/report.XXXXXXXX")
bash scripts/image-compression.sh --repeat 3 --bandwidths 2 1000 \
  --output "$out/image"
bash scripts/image-generic-compression.sh --repeat 3 --bandwidths 2 1000 \
  --output "$out/image-generic"
```

图片编码和通用压缩各写入本次 `runs/report.*` 目录下的一个子目录。只需重算全部 120 项归档测量的表格和图时，用上面的环境执行 `python "$img/code/summarize.py"`，默认输出到模块内的 `outputs/replot/`。

## 测量范围

- 每张图、每种配置先预热一次，再测三次。编解码时间分别取中位数，最后对八张图等权平均。耗时不包括读写、像素校验和画质评价。
- 专用编码以解码后的 RGB 图像计算 SSIM 和 PSNR。三项无损配置要求 RGB 像素还原，七种通用方法要求恢复 PNG 文件的每个字节。
- [输入清单](provenance/input-manifest.csv)记录了文件名、分辨率及校验值。原始抽帧时间没有记录，复现应使用保存的 PNG。第六章的九张系统输入图片属于不同样本。

## 核验归档

从仓库根目录运行以下命令。脚本用 Python 标准库从 120 条逐帧测量复算 [表 4-6](results/validation-run/table-4-6.csv) 和 JPEG q50 的两档时延。

```bash
python3 02_file_compression/image_compression/image_compression/code/verify_report.py
```
