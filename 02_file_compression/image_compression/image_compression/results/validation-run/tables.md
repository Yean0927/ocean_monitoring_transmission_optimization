# Result tables

Per-frame arithmetic means. Timing scope differs between suites; see README.

| Method | Suite | Saving (%) | Encode (ms) | Decode (ms) | PSNR (dB) | SSIM |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| PNG optimized | image | 26.302 | 60.568 | 4.376 | inf | 1.00000 |
| Gzip on PNG | image | 0.198 | 5.058 | 4.732 | inf | 1.00000 |
| WebP lossless | image | 47.653 | 396.720 | 4.040 | inf | 1.00000 |
| JPEG q90 | image | 86.152 | 1.706 | 0.796 | 43.858 | 0.98245 |
| JPEG q75 | image | 91.687 | 1.328 | 0.835 | 40.667 | 0.96955 |
| JPEG q50 | image | 94.362 | 1.220 | 0.607 | 37.932 | 0.95318 |
| WebP q80 | image | 94.555 | 23.710 | 1.875 | 40.987 | 0.97113 |
| WebP q60 | image | 96.112 | 21.709 | 1.752 | 38.770 | 0.95892 |
| LZ4 | generic | 0.096 | 0.091 | 0.021 | inf | 1.00000 |
| ZSTD-3 | generic | 0.129 | 0.127 | 0.010 | inf | 1.00000 |
| Gzip | generic | 0.198 | 4.571 | 0.142 | inf | 1.00000 |
| Gorilla | generic | -25.403 | 274.533 | 336.810 | inf | 1.00000 |
| Chimp | generic | -36.287 | 758.804 | 371.119 | inf | 1.00000 |
| Parquet+ZSTD | generic | -10.254 | 0.381 | 0.409 | inf | 1.00000 |
| Parquet+Snappy | generic | -10.320 | 0.258 | 0.394 | inf | 1.00000 |
