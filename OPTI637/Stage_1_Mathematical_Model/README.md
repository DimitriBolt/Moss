# Moss Stage 1 · radial distortion and synthetic validation

[English scientific report](report_en.md) · [Russian summary](summary_ru.md)

The point and raster experiments use generated data at a fixed normalization. All commands run from this directory and require only Python and the packages in [requirements.txt](requirements.txt).

## Reproduce

Use Python 3.11 or later. The reference run used Python 3.14.4, NumPy 2.3.5, SciPy 1.16.3, Matplotlib 3.10.7 (Debian package build) and Pillow 12.1.1.

```sh
python3 -m venv /tmp/moss-stage1-venv
. /tmp/moss-stage1-venv/bin/activate
python -m pip install -r requirements.txt
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python -m experiments.run
```

The final command writes ``results/`` and ``figures/``. Use ``--output /path/to/directory`` to reproduce them elsewhere. The PCG64 seed is 6372026 for point trials and 6372027 for the raster landmark samples. Floating-point last digits and image-encoding bytes may vary across platforms. The run stores all noisy trials, including boundary results and cases with no identifiable estimate.

## Outputs

| Output | Contents |
|---|---|
| [Point trials](results/point_trials.csv.gz) | 3,801 A–E case rows. Each includes the case ID, settings, estimate, signed, absolute and relative errors where applicable, cost, curvature, optimizer flags, fitted scale bounds and aggregate line and coordinate metrics. |
| [Line metrics](results/line_metrics.csv.gz) | 54,061 records. Join on ``case_id``, then filter by ``group`` (training or held out), ``line`` and ``state`` (before, estimated or oracle, where defined). |
| [Objective profiles](results/objective_profiles.csv.gz) | Full 1,001-point grids for 64 cases. Join by ``case_id``. ``q`` and ``q_shape`` use normalized coordinates. |
| [Monte Carlo summary](results/monte_carlo_summary.csv) | B and C statistics by coefficient, geometry and noise. ``q05``, ``q50`` and ``q95`` are empirical quantiles of $\hat k$; SD uses the sample denominator. Zero-noise B rows reuse A. The table also counts flat, failed and boundary cases and trials with worse coordinates than the identity baseline. |
| [Center sensitivity](results/sensitivity.csv) | D estimates, center offsets, residuals and true-center oracle. |
| [Model mismatch](results/model_mismatch.csv) · [Vector field](results/mismatch_vector_field.csv) | E polynomial coefficients, matching shifts, residual metrics, and native-pixel error vectors at known ideal coordinates. |
| [Image metrics](results/image_metrics.csv) · [Rasters and masks](results/rasters) | F images at reduced and native resolution. The intensity metric compares all three image states to the original on their common mask, with the same fixed pixel grid. Separate masks indicate each state's validity. |
| [Figures](figures) | Six result figures regenerated from the trial records and raster arrays. |

Gzip files contain UTF-8 CSV. For example, ``gzip -dc results/point_trials.csv.gz | head`` reads the schema and first rows. Numeric values use native pixels for ``*_px``, normalized units for ``q`` and its curvature, and dimensionless units for ``k``, scale and normalized intensity. An empty cell denotes a quantity that is inapplicable for that case. ``nan`` marks an undefined numeric result, such as unavailable local curvature or an unidentifiable fit. No polynomial coefficient is used as a division-model ground truth.

The raster PNGs reserve display value 0 for invalid pixels. Valid intensities $I\in[0,1]$ are encoded as $1+\operatorname{round}(254I)$. Mask PNGs mark valid pixels with 255. Metrics use the floating-point images before PNG conversion.

## Code

- [Geometry](src/geometry.py) defines the unit-disk domain, two coordinate mappings and Jacobian.
- [Synthetic generator](src/synthetic.py) produces known landmarks and uses a separate numerical forward map for point trials.
- [Estimation](src/estimation.py) fits straight lines by TLS and searches the bounded coefficient profile.
- [Raster processing](src/rasters.py) implements backward sampling and valid footprints. [Metrics](src/metrics.py) scores fixed estimates on the training and held-out tracks.
- [Experiment driver](experiments/run.py) writes data and calls the [plotting module](experiments/figures.py). [Tests](tests/test_model.py) cover math, estimation and raster sampling.
