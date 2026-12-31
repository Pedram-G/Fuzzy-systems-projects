# Results

Synthetic phantom (256x256), seeded speckle, PSNR/SSIM on shared [0, 255] scale,
mean ± sample std over seeds 42/1/7. Regenerate with `fuzzy-evaluate`.

## Speckle variance 0.01

| Method | PSNR (dB) | SSIM |
|--------|----------:|-----:|
| bilateral_log | 26.09 ± 0.03 | 0.953 ± 0.000 |
| fuzzy_fixed | 23.34 ± 0.01 | 0.855 ± 0.001 |
| fuzzy_legacy_rescaled | 6.47 ± 0.02 | 0.638 ± 0.001 |
| fuzzy_legacy_ssim_mismatched_scale | 7.23 ± 0.00 | 0.018 ± 0.000 |
| gaussian | 32.05 ± 0.01 | 0.897 ± 0.001 |
| mean_5x5 | 29.68 ± 0.02 | 0.924 ± 0.001 |
| median_5x5 | 35.97 ± 0.09 | 0.935 ± 0.000 |
| noisy | 27.17 ± 0.03 | 0.447 ± 0.001 |

## Speckle variance 0.04

| Method | PSNR (dB) | SSIM |
|--------|----------:|-----:|
| bilateral_log | 25.09 ± 0.05 | 0.880 ± 0.001 |
| fuzzy_fixed | 22.96 ± 0.02 | 0.766 ± 0.002 |
| fuzzy_legacy_rescaled | 6.64 ± 0.03 | 0.626 ± 0.002 |
| fuzzy_legacy_ssim_mismatched_scale | 7.22 ± 0.00 | 0.018 ± 0.000 |
| gaussian | 29.55 ± 0.01 | 0.732 ± 0.002 |
| mean_5x5 | 28.74 ± 0.02 | 0.835 ± 0.001 |
| median_5x5 | 30.21 ± 0.11 | 0.798 ± 0.001 |
| noisy | 21.20 ± 0.03 | 0.223 ± 0.001 |

## Speckle variance 0.09

| Method | PSNR (dB) | SSIM |
|--------|----------:|-----:|
| bilateral_log | 22.95 ± 0.02 | 0.569 ± 0.003 |
| fuzzy_fixed | 21.97 ± 0.03 | 0.630 ± 0.004 |
| fuzzy_legacy_rescaled | 6.82 ± 0.02 | 0.586 ± 0.004 |
| fuzzy_legacy_ssim_mismatched_scale | 7.22 ± 0.00 | 0.018 ± 0.000 |
| gaussian | 27.19 ± 0.02 | 0.579 ± 0.003 |
| mean_5x5 | 27.53 ± 0.02 | 0.728 ± 0.002 |
| median_5x5 | 27.17 ± 0.07 | 0.657 ± 0.001 |
| noisy | 17.73 ± 0.02 | 0.143 ± 0.001 |
