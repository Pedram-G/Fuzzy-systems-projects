# Changelog

## 1.2.0 — 2027-01-01

- Evaluation extended to three real ultrasound scans (gallbladder and
  liver, CC0; kidney, CC BY 4.0), with per-scan and aggregate results.
- Fixed SRAD returning NaNs when the corner region used for the
  speckle-scale estimate is black (found via the liver scan); the
  estimate now falls back to the median local coefficient of variation.
- Learned-denoiser comparison: a compact residual CNN (DnCNN-style,
  optional `deep` extra) trained on synthetic phantoms only, evaluated
  on the phantom and the real scans; weights and results committed.
- Parameter tuning: full grid search on disjoint validation phantoms,
  held-out evaluation of the winner; original parameters kept as the
  default because the tuned set does not generalise to real scans.
- Removed the Persian README.

## 1.1.0 — 2026-12-31

- Real ultrasound evaluation on a CC0 gallbladder scan (pseudo-reference
  speckle protocol + no-reference ENL/edge-preservation metrics).
- SRAD and non-local-means baselines, implemented from the primary
  sources, in the phantom and real-image evaluations.
- Closed-loop simulations: fuzzy MPPT vs perturb-and-observe on a
  single-diode PV model; fuzzy-PI LFC vs open loop.
- Interactive Gradio demo (`app.py`, optional `demo` extra).
- Persian RTL README (`README.fa.md`).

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
