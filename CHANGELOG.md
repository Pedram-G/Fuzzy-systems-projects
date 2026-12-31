# Changelog

## 1.0.0 — 2026-12-31

- Ported all three fuzzy-systems projects to a tested Python package
  (`src/fuzzy_systems/`): ultrasound speckle filter, PV Mamdani MPPT
  controller, multi-area LFC plant models.
- Fixed the original SSIM evaluation (mismatched [0, 1] vs [0, 255]
  scales) and the per-filter normalisation that destroyed dynamic range;
  legacy mode kept to quantify both flaws.
- Honest evaluation on a synthetic phantom with seeded speckle at three
  noise levels against classical baselines; text results in `RESULTS.md`
  and `results/`.
- Original MATLAB sources preserved unchanged under `legacy/`.
- Removed course/reference PDFs, Simulink binaries/caches, `.mat`
  controllers, reports and screenshots from the tree (kept in history).
- Added tests, Ruff, pre-commit, CI, MIT licence, CITATION.cff.
