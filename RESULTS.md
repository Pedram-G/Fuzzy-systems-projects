# Results

Synthetic phantom (256x256), seeded speckle, PSNR/SSIM on shared [0, 255] scale,
mean ± sample std over seeds 42/1/7. Regenerate with `fuzzy-evaluate`.

## Phantom, speckle variance 0.01

| Method | PSNR (dB) | SSIM |
|--------|----------:|-----:|
| noisy | 27.17 ± 0.03 | 0.447 ± 0.001 |
| fuzzy_fixed | 23.34 ± 0.01 | 0.855 ± 0.001 |
| mean_5x5 | 29.68 ± 0.02 | 0.924 ± 0.001 |
| median_5x5 | 35.97 ± 0.09 | 0.935 ± 0.000 |
| gaussian | 32.05 ± 0.01 | 0.897 ± 0.001 |
| bilateral_log | 26.09 ± 0.03 | 0.953 ± 0.000 |
| srad | 33.47 ± 0.06 | 0.951 ± 0.001 |
| nlm_log | 40.47 ± 0.17 | 0.989 ± 0.000 |
| fuzzy_legacy_rescaled | 6.47 ± 0.02 | 0.638 ± 0.001 |
| fuzzy_legacy_ssim_mismatched_scale | 7.23 ± 0.00 | 0.018 ± 0.000 |

## Phantom, speckle variance 0.04

| Method | PSNR (dB) | SSIM |
|--------|----------:|-----:|
| noisy | 21.20 ± 0.03 | 0.223 ± 0.001 |
| fuzzy_fixed | 22.96 ± 0.02 | 0.766 ± 0.002 |
| mean_5x5 | 28.74 ± 0.02 | 0.835 ± 0.001 |
| median_5x5 | 30.21 ± 0.11 | 0.798 ± 0.001 |
| gaussian | 29.55 ± 0.01 | 0.732 ± 0.002 |
| bilateral_log | 25.09 ± 0.05 | 0.880 ± 0.001 |
| srad | 31.09 ± 0.05 | 0.863 ± 0.003 |
| nlm_log | 29.59 ± 0.18 | 0.952 ± 0.001 |
| fuzzy_legacy_rescaled | 6.64 ± 0.03 | 0.626 ± 0.002 |
| fuzzy_legacy_ssim_mismatched_scale | 7.22 ± 0.00 | 0.018 ± 0.000 |

## Phantom, speckle variance 0.09

| Method | PSNR (dB) | SSIM |
|--------|----------:|-----:|
| noisy | 17.73 ± 0.02 | 0.143 ± 0.001 |
| fuzzy_fixed | 22.01 ± 0.06 | 0.630 ± 0.010 |
| mean_5x5 | 27.53 ± 0.02 | 0.728 ± 0.002 |
| median_5x5 | 27.17 ± 0.07 | 0.657 ± 0.001 |
| gaussian | 27.19 ± 0.02 | 0.579 ± 0.003 |
| bilateral_log | 22.95 ± 0.02 | 0.569 ± 0.003 |
| srad | 28.95 ± 0.07 | 0.764 ± 0.006 |
| nlm_log | 25.78 ± 0.06 | 0.880 ± 0.002 |
| fuzzy_legacy_rescaled | 6.82 ± 0.02 | 0.590 ± 0.013 |
| fuzzy_legacy_ssim_mismatched_scale | 7.22 ± 0.00 | 0.018 ± 0.000 |

## Real ultrasound (CC0 gallbladder scan)

Pseudo-reference protocol: seeded speckle added to the real scan,
PSNR/SSIM against the original (mean over seeds 42/1/7). The original
already contains speckle, so this measures robustness on real anatomy,
not clinical denoising quality. Image: Mikael Häggström, CC0 1.0
(see `data/ATTRIBUTION.md`).

### var=0.01

| Method | PSNR (dB) | SSIM |
|--------|----------:|-----:|
| bilateral_log | 31.07 ± 0.03 | 0.889 ± 0.000 |
| fuzzy_fixed | 27.36 ± 0.00 | 0.885 ± 0.001 |
| gaussian | 40.30 ± 0.10 | 0.964 ± 0.001 |
| mean_5x5 | 38.05 ± 0.06 | 0.938 ± 0.001 |
| median_5x5 | 38.20 ± 0.04 | 0.940 ± 0.000 |
| nlm_log | 37.29 ± 0.08 | 0.928 ± 0.001 |
| noisy | 31.94 ± 0.04 | 0.831 ± 0.001 |
| srad | 38.02 ± 0.10 | 0.941 ± 0.001 |

### var=0.04

| Method | PSNR (dB) | SSIM |
|--------|----------:|-----:|
| bilateral_log | 30.08 ± 0.04 | 0.877 ± 0.001 |
| fuzzy_fixed | 27.05 ± 0.00 | 0.865 ± 0.001 |
| gaussian | 36.03 ± 0.13 | 0.920 ± 0.002 |
| mean_5x5 | 36.27 ± 0.11 | 0.917 ± 0.001 |
| median_5x5 | 35.30 ± 0.03 | 0.905 ± 0.001 |
| nlm_log | 34.11 ± 0.08 | 0.895 ± 0.000 |
| noisy | 25.92 ± 0.04 | 0.669 ± 0.002 |
| srad | 35.39 ± 0.19 | 0.910 ± 0.003 |

### var=0.09

| Method | PSNR (dB) | SSIM |
|--------|----------:|-----:|
| bilateral_log | 27.93 ± 0.05 | 0.794 ± 0.002 |
| fuzzy_fixed | 26.29 ± 0.01 | 0.827 ± 0.002 |
| gaussian | 32.94 ± 0.14 | 0.868 ± 0.003 |
| mean_5x5 | 34.34 ± 0.15 | 0.889 ± 0.002 |
| median_5x5 | 32.93 ± 0.05 | 0.863 ± 0.001 |
| nlm_log | 31.30 ± 0.08 | 0.862 ± 0.001 |
| noisy | 22.42 ± 0.04 | 0.566 ± 0.002 |
| srad | 33.37 ± 0.24 | 0.878 ± 0.004 |

### No-reference, untouched scan

ENL and speckle index in a homogeneous liver ROI; edge preservation is
the gradient-magnitude correlation with the original.

| Method | ENL (ROI) | Speckle index | Edge preservation |
|--------|----------:|--------------:|------------------:|
| mean_5x5 | 45.35 | 0.1485 | 0.8921 |
| median_5x5 | 43.48 | 0.1517 | 0.9448 |
| gaussian | 42.66 | 0.1531 | 0.9662 |
| bilateral_log | 54.61 | 0.1353 | 0.8147 |
| srad | 40.40 | 0.1573 | 0.9317 |
| nlm_log | 43.25 | 0.1521 | 0.9538 |
| fuzzy_fixed | 45.58 | 0.1481 | 0.4814 |
| original | 39.28 | 0.1596 | 1.0000 |

## Closed-loop simulations

PV MPPT (single-diode module, boost converter, irradiance steps
1000→600→850→400 W/m²): fuzzy tracking efficiency
**0.9971**, perturb-and-observe
**0.9994**.

LFC fuzzy PI vs open loop (load steps 0.3/0.1/0.01 pu, 60 s): final
frequency deviation 4.46e-06 pu
closed vs 1.60e-04 pu open;
total IAE 0.0214 closed vs
0.0397 open.
