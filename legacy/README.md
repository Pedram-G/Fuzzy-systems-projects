# Legacy MATLAB sources

Original course-project sources, preserved unchanged. The Python package
in `src/fuzzy_systems/` is a port of these; see `docs/what_was_wrong.md`
for the audit of the original evaluation.

- `pv-mppt/PVB.fis` — Mamdani FIS for the PV MPPT charge controller
  (the Simulink plant `PV_battery.slx` is not redistributed).
- `load-frequency-control/` — `AREA1.m`, `AREA2.m`, `AREA3.m`, `Main.m`
  (Simulink models and trained `.mat` controllers not redistributed).
- `speckle-reduction/` — `Main.m`, `Stat.m`, `Fuzzy.m`, `Filter.m`
  (input images, reports and figures not redistributed).
