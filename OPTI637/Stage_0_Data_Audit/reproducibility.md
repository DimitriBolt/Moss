# Reproducing the Stage 0 audit

## Repository and access

The read-only baseline was `/home/dimitri/PycharmProjects/Moss`, branch `main`, at `c32f50303b2d3e0b2f0f261fa8d0229fca3252ff`. Its cached `origin/main` resolved to the same commit, with zero commits on either side. An authenticated GitHub comparison of `main` against `main` returned that same SHA. A direct shell `git ls-remote` could not resolve GitHub in the task environment. The original checkout had 30 untracked entries and zero tracked edits. `AGENTS.md` was present and untracked. Work under the workbook and database instructions was outside the image-audit scope.

```sh
git -C /home/dimitri/PycharmProjects/Moss status --porcelain=v1 -b --untracked-files=all
git -C /home/dimitri/PycharmProjects/Moss rev-parse HEAD origin/main
git -C /home/dimitri/PycharmProjects/Moss rev-list --left-right --count HEAD...origin/main
git -C /home/dimitri/PycharmProjects/Moss ls-remote origin refs/heads/main
git -C /home/dimitri/PycharmProjects/Moss ls-tree -r --name-only c32f50303b2d3e0b2f0f261fa8d0229fca3252ff
git -C /home/dimitri/PycharmProjects/Moss log --all --format= --name-only
git -C /home/dimitri/PycharmProjects/Moss show e27957280dcccaf01a22f0c486ee747f819d736c:README.md
```

Recheck against the pinned baseline when the working branch advances. Read the local instructions and preserve unrelated entries. The working-tree material used in the audit is identified in the [source register](data_provenance.md).

Use the original Box invitation and the University of Arizona login. In *Phenocam share*, open `Dataset_C_slope`, step through 13 pages and record date-folder names and reported recursive file counts. Sort and deduplicate dates, then compare against [the folder listing](box_date_inventory.csv). Open 2022-10-08 and 2024-01-01 to check each JPEG filename, camera and modality, and the three derivative folder counts. On 2024-01-01 open `raw_masks` and match its five names to the RGB entries. Read `model_output_dataset_explanation.pdf` in the share root. The browser exposed folder-level metadata and filenames in inspected folders. Per-file EXIF, native dimensions and checksums across the archive would require an authorized export or selective local copies. The share URL and access credentials are omitted. No archive payload was downloaded during the audit.

## Local file checks

Read L1 recursively for `*.jpg` and `*.png`, and read the four top-level `*-C-PICAM-*.jpg` files in L2. Use Python 3 with Pillow 12.1.1 and NumPy 2.3.5 for these read-only diagnostics.

1. Parse `(RGB|IR)-C-PICAM-<id>-YYYY-MM-DD-HHMMSS` and the optional suffix `_mask`, `_mask_color` or `_overlay`. Confirm the date in the L1 parent folder. Retain both filename time and EXIF time.
2. Read Pillow `format`, `mode`, `size`, `getbands()`, JPEG `bits` or the PNG IHDR bit depth and color type (byte offsets 24–25). Call `Image.load()` for every entry. Read EXIF IFD0 and `image.getexif().get_ifd(34665)`. Check `Make`, `Model`, `DateTimeOriginal`, `DateTimeDigitized`, timezone offsets, focal length, orientation and lens fields. Compute EXIF minus filename time in seconds without supplying a timezone.
3. Hash exact file bytes with `sha256sum` or Python `hashlib.file_digest(stream, "sha256")`. Group by basename and hash, keeping local roots separate. Compare fields against [the local file inventory](local_file_inventory.csv). JPEG bit depth refers to components of the saved encoding. PNG depth refers to stored samples.
4. Join each RGB file to its three PNGs by exact date folder and stem. Compare dimensions. Use `numpy.unique(numpy.asarray(raw_mask))` to identify labels. For each label, compare the minimum and maximum RGB values at its positions in the paired color mask. Inspect the stored overlay beside the original for both mask pairs listed in [the candidate catalog](candidate_test_set.csv).
5. Inspect Git file history and filenames for calibration assets and inspect the three legacy image assets with `identify`. Compare SHA-256 of each asset with entries under `ppt/media/` in the archived poster using Python `zipfile.ZipFile`. Inspect the poster source for where pre-existing assets enter the layout. Use `pdfimages -list` and inspect Fig. 1 on p. 2 of the compiled technical note, plus p. 1 of `Poster/previous-version.pdf`, to distinguish embedded previews from standalone derivatives. Read the local deck's `ppt/slides/slide12.xml` for training provenance and extract the local mask PDF with `pdftotext -layout`. Search the Moss checkout, `Documents`, `PycharmProjects` and `Downloads` for `LEO1_soil.asc`, `LEO1_container.asc`, rectified and calibration artifacts. Additional geometry or processing files outside the checked sources may exist.

## Visual selection

Review the 80 RGB frames in a date-by-camera grid using aspect-preserving previews. Prefer multiple long, visible segments in at least two orientations, with distinct regions of the frame and limited interruption. Inspect PiCam 27 on the four listed dates at 1352 × 1014 display pixels. Refer to native coordinates in the candidate table and report, with `x` rightward and `y` downward from the stored top-left pixel. Use the metadata table to confirm native resolution and check file hashes before reusing the selection.

`P01–P04` are the single-camera candidates. `P04` and `A01–A04` share a filename time and form a near-contemporaneous additional set. The two mask checks are attached to `P01` and `P04`. The internal course copy of the contact sheet is at `/home/dimitri/Documents/OPTI_637_Principles_of_Image_Science/OPTI637/Stage_0_Internal/contact_sheet.jpg`. It was generated by downsizing the four unmodified JPEGs and adding markers for candidate regions. Coordinates and markers are visual approximations for inspection. No geometric correction, feature fitting, calibration, stitching, or segmentation was run.

## Access needed to extend verification

A Box manifest with paths, sizes and checksums would allow archive-wide JPEG and PNG verification without a bulk download. A source export record for PiCam 27 would establish the image-processing history of the selected files. For independent geometric validation, obtain as-built geometry or survey evidence for the marked members, or calibration-target captures using the same PiCam 27 optical configuration and capture mode. For image-to-terrain registration, request the C-slope terrain file, header, survey epoch, coordinate system and image-to-site control points.
