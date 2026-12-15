# Result tables

Per-frame arithmetic means. Timing scope differs between suites; see README.

| Method | Suite | Saving (%) | Encode (ms) | Decode (ms) | PSNR (dB) | SSIM |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| PNG optimized | image | 26.302 | 55.458 | 3.869 | inf | 1.00000 |
| Gzip on PNG | image | 0.199 | 4.417 | 4.346 | inf | 1.00000 |
| WebP lossless | image | 47.653 | 363.578 | 3.619 | inf | 1.00000 |
| JPEG q90 | image | 86.310 | 3.286 | 1.541 | 43.858 | 0.98245 |
| JPEG q75 | image | 91.594 | 2.683 | 1.238 | 40.667 | 0.96955 |
| JPEG q50 | image | 94.185 | 2.368 | 1.102 | 37.932 | 0.95318 |
| WebP q80 | image | 94.555 | 23.128 | 1.626 | 40.987 | 0.97113 |
| WebP q60 | image | 96.112 | 20.675 | 1.430 | 38.770 | 0.95892 |
| LZ4 | generic | 0.096 | 0.183 | 0.050 | inf | 1.00000 |
| ZSTD-3 | generic | 0.129 | 0.194 | 0.082 | inf | 1.00000 |
| Gzip | generic | 0.198 | 4.322 | 0.143 | inf | 1.00000 |
| Gorilla | generic | -25.403 | 315.734 | 380.774 | inf | 1.00000 |
| Chimp | generic | -36.287 | 885.839 | 433.700 | inf | 1.00000 |
| Parquet+ZSTD | generic | -10.254 | 3.479 | 545.280 | inf | 1.00000 |
| Parquet+Snappy | generic | -10.320 | 0.327 | 0.489 | inf | 1.00000 |
