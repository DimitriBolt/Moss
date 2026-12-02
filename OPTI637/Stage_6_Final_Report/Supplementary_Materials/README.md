# Numerical supplementary materials

The package reproduces the synthetic and real-image experiments for *Automatic correction of radial lens distortion in Biosphere 2 LEO phenocamera images*. Extract it into a writable working directory. All commands below begin from that directory unless specified.

## 1. Package contents and versions

| Directory | Contents |
|---|---|
| Stage_0_Data_Audit | Four-entry source catalog with filenames, capture dates, dimensions and SHA-256 hashes |
| Stage_1_Mathematical_Model | Geometry, TLS optimization, synthetic generator, raster interpolation, experiment driver, tests, reference tables, and native synthetic rasters and masks |
| Stage_2_Real_Image_Correction | Landmark extraction, fitting, holdouts, sensitivity, RGB remapping, validation code, and full-precision reference tables |
| Stage_6_Final_Report | Figure-generation code and claim traceability with a numerical verification script |

The Stage 1 source revision is [56ef3dc8c6ea28c0d560d9b2bdd5996ea978491a](https://github.com/DimitriBolt/Moss/tree/56ef3dc8c6ea28c0d560d9b2bdd5996ea978491a/OPTI637/Stage_1_Mathematical_Model). The Stage 2 source revision is [84cdb0660d0cde098e8eccb51ed7d00e110c5d65](https://github.com/DimitriBolt/Moss/tree/84cdb0660d0cde098e8eccb51ed7d00e110c5d65/OPTI637/Stage_2_Real_Image_Correction).

Reference runs used Linux, Python 3.14.4, NumPy 2.3.5, SciPy 1.16.3, Pillow 12.1.1 and Matplotlib 3.10.7. The workflows support Python 3.11 or later. Point simulations use PCG64 seed 6372026. Raster landmark sampling uses PCG64 seed 6372027. The real-image workflow is deterministic. Last-place floating-point differences can result from library and platform changes.

## 2. Reproduce the synthetic experiment

~~~sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r Stage_1_Mathematical_Model/requirements.txt
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
synth_run=$(mktemp -d)
(
  cd Stage_1_Mathematical_Model
  python -m unittest discover -s tests -v
  python -m experiments.run --output "$synth_run"
)
python Stage_6_Final_Report/Quality_Assurance/verify_claims.py
~~~

The driver writes trials, aggregate metrics, diagnostic profiles, raster images, masks, and figures below the chosen output directory. The native raster illustration uses original, distorted and estimated PNGs. The intensity scores in the report are calculated before PNG encoding from the floating-point intensities on the common mask.

## 3. Reproduce the real-image experiment

The four source JPEGs are the P01–P04 PiCam 27 RGB records in the authenticated Biosphere 2 LEO Box *Phenocam share*, under **Dataset_C_slope**, or byte-identical audited copies. The dates and expected checksums are in the catalog. Access is managed by the dataset owner. If authorized to receive the companion **Restricted_Stage2_Data_And_Review.zip**, extract it alongside this archive. It contains the dated JPEG subdirectories under **source_data** and the frozen protocol under **Stage_2_Real_Image_Correction/review_private**, plus extraction and diagnostic files for comparison. Verify the companion payload with **sha256sum -c MANIFEST.sha256**.

~~~sh
python -m pip install -r Stage_2_Real_Image_Correction/requirements.txt
data_dir="$(pwd)/source_data"
real_run=$(mktemp -d)
(
  cd Stage_2_Real_Image_Correction
  python run.py --data-root "$data_dir" --output "$real_run"
  python check.py --output "$real_run"
)
~~~

If the audited inputs are already available on disk, point **--data-root** at the directory containing the dated folders and **--protocol** at the authorized frozen protocol. The program checks the source JPEG hashes. A successful run writes the fresh results and the private RGB remaps, validity masks, coordinates and diagnostics to distinct subdirectories. The frozen checksums and fold definitions describe the inputs used in the report.

## 4. Trace tables and figures

| Report result | Main records |
|---|---|
| Synthetic raster restoration | Stage 1 image_metrics.csv, case native, states distorted, estimated and oracle |
| Synthetic geometry and noise | Stage 1 point_trials.csv.gz, monte_carlo_summary.csv, sensitivity.csv and model_mismatch.csv |
| Pooled coefficient and straightness | Stage 2 fit_summary.csv and line_metrics.csv, fit all-dates |
| Held-out edges and dates | Stage 2 fold_manifest.csv and line_metrics.csv, R3 and R4 held_out rows |
| Center and point subset sensitivity | Stage 2 sensitivity.csv and center_date_holdouts.csv |
| Coverage and visibility | Stage 2 raster_metrics.csv and landmark_visibility.csv |

**Claim_Traceability.csv** records the exact rows, columns, calculation and report or slide usage. **make_figures.py** rebuilds the synthetic, geometric and held-out figures from frozen records. To rebuild the photo figures on an authorized workstation, first reproduce Stage 2 and make its verified **review_private/rgb/P04_pooled.png** and **landmark_points.csv** available in the Stage 2 directory. Then use the same data directory.

~~~sh
python Stage_6_Final_Report/Supplementary_Materials/make_figures.py --photo-root "$data_dir"
~~~
