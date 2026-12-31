# What was wrong with the original evaluation

Audit of the original MATLAB project 3 (`Main.m`), kept in
`legacy/speckle-reduction/`.

## 1. SSIM across mismatched scales (the headline flaw)

```matlab
ofi = exp(ofi);
ofi = ofi ./ max(max(ofi));          % output now in [0, 1]
[ssimval, ssimmap] = ssim(ofi, double(Io));   % Io still in [0, 255]
```

SSIM's luminance term compares local means; with one image in [0, 1] and
the other in [0, 255] the means differ by ~100x regardless of image
quality, so the printed "SSIM value" was meaningless. On our phantom the
same computation gives SSIM ≈ 0.018 for every noise level — it measures
the scale mismatch, not denoising quality. A regression test
(`test_ssim_scale_mismatch_is_meaningless`) pins this down.

## 2. Per-filter normalisation destroys dynamic range

Before class-based selection, each filter output was divided by its own
maximum (`fi = hfi./max(max(hfi))` etc., in the log domain). That rescales
the three candidate images inconsistently and compresses the result;
rescaling the legacy output back to [0, 255] still yields PSNR ≈ 6.6 dB.
The fixed mode keeps all filter outputs in the log domain, exponentiates
once, and clips to [0, 255].

## 3. Not reproducible

Image name and parameters were hard-coded, the script prompted the user
mid-run (`input('add noise...')`), and speckle noise had no seed. The
Python port is a pure function with explicit parameters, and the
evaluation uses fixed seeds (42/1/7) at three noise levels.

## 4. No baselines, no ground truth

The original ran on a real ultrasound image with no clean reference, so
no PSNR/SSIM could be valid even with correct scaling, and no classical
baseline was shown. The corrected evaluation uses a synthetic phantom
with known ground truth and compares against mean/median/Gaussian/
bilateral baselines — which, honestly, beat the fuzzy filter on PSNR.

## 5. Repository hygiene

The tree carried course PDFs, reference-paper PDFs (copyright), Simulink
binaries and caches (`.slx`, `.mdl`, `.slxc`), ~1.1 MB of trained
controller `.mat` files, reports and screenshot figures, with very long
folder names and no licence, tests, CI or requirements. Those files were
removed from the tree (kept in git history); papers are linked instead.
