# Fuzzy Systems Projects

[فارسی](README.fa.md)

![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)
![version](https://img.shields.io/badge/version-1.1.0-blue)

Three fuzzy-systems course projects, originally implemented in MATLAB /
Simulink, ported to a tested Python package with an honest, reproducible
evaluation. The original MATLAB sources are preserved unchanged under
[`legacy/`](legacy/); reference papers are linked, not redistributed.

| # | Project | Reference | Python port |
|---|---------|-----------|-------------|
| 1 | PV fuzzy-logic MPPT + PI charge controller | [Renewable & Sustainable Energy Reviews (2018)](https://www.sciencedirect.com/science/article/abs/pii/S1364032117311978) | Mamdani FIS from `PVB.fis` re-implemented exactly (`fuzzy_systems.pv`) |
| 2 | Load-frequency control of a multi-area power system | [IEEE (2013)](https://ieeexplore.ieee.org/abstract/document/6717058) | State-space area plants from `AREA1–3.m` (`fuzzy_systems.lfc`) |
| 3 | Adaptive speckle reduction in ultrasound images using fuzzy logic on coefficient of variation | [Biomedical Signal Processing and Control (2016)](https://www.sciencedirect.com/science/article/abs/pii/S1746809415001354) | Full filter port + corrected evaluation (`fuzzy_systems.speckle`) |

## Headline result: the original SSIM was meaningless

The original `Main.m` (project 3) normalised the denoised image to [0, 1]
and then computed `ssim(ofi, double(Io))` against the [0, 255] reference.
SSIM is not invariant to that scale mismatch — the luminance term compares
means two orders of magnitude apart — so the reported number carried no
information. Quantified on the phantom below, the legacy pipeline scores
**SSIM ≈ 0.018** under the original mismatched computation, and even after
rescaling its output to [0, 255] its PSNR is only **≈ 6.6 dB**, because
normalising each filter output by its maximum before selection destroys
the image's dynamic range. See [`docs/what_was_wrong.md`](docs/what_was_wrong.md).

## Corrected evaluation (project 3)

Synthetic ultrasound-like phantom (256×256, known ground truth), seeded
speckle noise, PSNR/SSIM on a shared [0, 255] scale, mean ± sample std
over 3 seeds. Full table in [`RESULTS.md`](RESULTS.md) and
[`results/summary.json`](results/summary.json).

Speckle variance 0.04:

| Method | PSNR (dB) | SSIM |
|--------|----------:|-----:|
| Noisy input | 21.20 ± 0.03 | 0.223 ± 0.001 |
| **Fuzzy CV filter (fixed)** | **22.96 ± 0.02** | **0.766 ± 0.002** |
| Mean 5×5 | 28.74 ± 0.02 | 0.835 ± 0.001 |
| Median 5×5 | 30.21 ± 0.11 | 0.798 ± 0.001 |
| Gaussian (σ=1) | 29.56 ± 0.01 | 0.732 ± 0.002 |
| Bilateral (log domain) | 25.09 ± 0.05 | 0.880 ± 0.001 |
| SRAD (Yu & Acton 2002) | 31.09 ± 0.05 | 0.863 ± 0.003 |
| Non-local means (log domain) | 29.59 ± 0.08 | 0.952 ± 0.000 |
| Fuzzy legacy, mismatched SSIM (original) | 7.23 ± 0.00 | 0.018 ± 0.000 |

Honest reading: the fuzzy filter improves SSIM substantially over the
noisy input and beats Gaussian smoothing on SSIM at every noise level,
but classical baselines beat it on PSNR, and median/bilateral/SRAD/NLM
also beat it on SSIM (NLM reaches SSIM 0.952 at this noise level). It is a faithful course-project
implementation, not a state-of-the-art denoiser — and now that is
measurable instead of hidden behind an invalid metric.

![Speckle panel](figures/speckle_panel.png)

### Real ultrasound image

The same evaluation on a real gallbladder scan (Mikael Häggström, CC0
1.0; see [`data/ATTRIBUTION.md`](data/ATTRIBUTION.md)): seeded speckle
added to the scan, scored against the original, plus no-reference
ENL/edge-preservation metrics on the untouched image. At variance 0.04
the fuzzy filter improves SSIM 0.669 → 0.865, but SRAD (0.910), NLM
(0.895) and even Gaussian smoothing (0.921) score higher — the phantom
ranking holds on real anatomy. Full tables in [`RESULTS.md`](RESULTS.md).

![Real ultrasound panel](figures/real_ultrasound_panel.png)

## Projects 1 and 2

The PV controller's Mamdani system (2 inputs × 7 membership functions,
49 rules, centroid defuzzification) is transcribed verbatim from
`PVB.fis` and evaluated in Python; the Simulink plant itself is not
redistributed.

![PV control surface](figures/pv_control_surface.png)

The three LFC area plants (7/7/4 states, tie-line coupling) are ported
from `AREA1–3.m`; the trained neural controllers were binary `.mat`
files and are not redistributed, so the figure shows the open-loop plant
response to the original load steps.

![LFC step response](figures/lfc_step_response.png)

### Closed-loop simulations

Both loops are also closed with transparent plant models
(`fuzzy_systems.closed_loop`): the PV fuzzy FIS drives a boost
converter on a single-diode module under irradiance steps
(1000→600→850→400 W/m²), reaching **99.71%** tracking efficiency vs
**99.94%** for perturb-and-observe; a fuzzy-PI controller on each LFC
area restores frequency to ≈4×10⁻⁶ pu (open loop: 1.6×10⁻⁴ pu) and
halves total IAE (0.0214 vs 0.0397).

![Closed loop](figures/closed_loop.png)

## Quick start

```bash
pip install -e ".[dev]"
pytest -q
fuzzy-evaluate   # writes results/*.csv/json (phantom, real image, closed loop)
fuzzy-figures    # writes figures/*.png
```

Interactive demo (add speckle, denoise live, compare fuzzy/SRAD/NLM):

```bash
pip install -e ".[demo]"
python app.py
```

```python
from fuzzy_systems import fuzzy_speckle_denoise, pv_fuzzy_output, simulate_step

denoised = fuzzy_speckle_denoise(noisy_image)  # [0,255] in, [0,255] out
duty_increment = pv_fuzzy_output(error=5.0, change_of_error=0.0)
t, df = simulate_step(load_steps=(0.3, 0.1, 0.01))  # frequency deviation per area
```

## Repository layout

```
src/fuzzy_systems/   speckle.py  baselines.py  real_image.py  closed_loop.py
                     metrics.py  pv.py  lfc.py  experiments.py  figures.py
data/                CC0 real ultrasound sample + attribution
app.py               Gradio demo (optional `demo` extra)
tests/               pytest suite (metrics, speckle, PV, LFC)
results/             results.csv, summary.json (text results, no screenshots)
figures/             generated PNGs
legacy/              original MATLAB sources, unchanged (see legacy/README.md)
docs/                what_was_wrong.md — audit of the original evaluation
```

## What was removed from the tree

Course PDFs, reference-paper PDFs, Simulink binaries/caches (`.slx`,
`.mdl`, `.slxc`), trained-controller `.mat` files, reports/presentation
and screenshot figures were removed from the working tree (they remain in
git history). Reference papers are linked above instead of redistributed.

## Licence

MIT — see [LICENSE](LICENSE).
