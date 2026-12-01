# Moss Stage 2 · PiCam 27 radial correction

[English report](report_en.md) · [Russian summary](summary_ru.md)

1. Use the four P01–P04 JPEGs from the [Stage 0 catalog](../Stage_0_Data_Audit/candidate_test_set.csv) and the frozen extraction protocol from the authorized review materials. The local copy is `review_private/protocol.json`. Verify its SHA-256 against [protocol.sha256](results/protocol.sha256).
2. Run from this directory with Python 3.11 or newer. The reference run used Python 3.14.4, NumPy 2.3.5, SciPy 1.16.3, Pillow 12.1.1 and Matplotlib 3.10.7. No random sampling is used.

   ```sh
   python3 -m venv /tmp/moss-stage2-venv
   . /tmp/moss-stage2-venv/bin/activate
   python -m pip install -r requirements.txt
   ref_run=$(mktemp -d /tmp/moss-stage2-repeat.XXXXXX)
   PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python run.py --output "$ref_run"
   PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python check.py --output "$ref_run"
   ```

   Supply `--data-root` to `run.py` to use an alternative parent for the dated JPEG directories. Supply `--protocol` to both commands when the frozen protocol lives elsewhere. The source JPEGs are read in stored order without EXIF reorientation. The pipeline checks their hashes and produces numeric results, corrected images and masks.
3. Use the following outputs to verify the analysis. All errors and lengths labeled `_px` use native pixels. The coefficient, radius in normalized coordinates, normalized objectives and mask fractions are dimensionless. Empty cells represent inapplicable values. `nan` marks undefined numerical results.

   | Output | Contents |
   |---|---|
   | [Input verification](results/input_verification.csv) | File identity, native RGB format and capture metadata |
   | [Fold manifest](results/fold_manifest.csv) | Train and held-out group assignments keyed by date and landmark |
   | [Fit summary](results/fit_summary.csv) | R2–R4 coefficient estimates, objective minima, curvature and flags |
   | [Line metrics](results/line_metrics.csv) | All R2–R4 training and held-out scores, including line-wise and aggregate RMSE |
   | [Main profiles](results/objective_profiles.csv.gz) · [Center profiles](results/center_profiles.csv.gz) | 1,001 grid values per fit for both objectives |
   | [Sensitivity](results/sensitivity.csv) · [Settings](sensitivity_protocol.json) | Center shifts, common limits, fixed subsets, flags and metrics |
   | [Held-date center sensitivity](results/center_date_holdouts.csv) | Four independent-date folds under each of the nine prescribed centers |
   | [Raster metrics](results/raster_metrics.csv) · [Landmark visibility](results/landmark_visibility.csv) | Output validity, source-center coverage and mapped landmarks on the fixed canvas |

4. The authorized review directory contains the frozen protocol and its input hash manifest, point IDs and coordinates, candidates and reasons for rejection, exclusion spans, group diagnostics, signed residuals, image and overlay panels, and individual and pooled RGB corrections with masks. `artifact_manifest.csv` records relative paths, byte counts and SHA-256 hashes. The source JPEGs are referenced by their catalog identities. In the mask, 255 marks valid pixels and 0 marks invalid pixels. The RGB output uses black for invalid pixels, when present.
