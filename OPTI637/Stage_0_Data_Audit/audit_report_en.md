# Moss — Stage 0 source data audit

**Automatic Correction of Radial Lens Distortion in Biosphere 2 LEO Phenocamera Images**

Dimitri Bolt · OPTI 637, University of Arizona · Advisor: Weimin Zhou

10 November 2026 · **CONDITIONAL**

## 1. Objective and scope

Establish which camera files and reference structures are available, trace the historical image products, and identify one camera and a reproducible set of captures for potential later work. Stage 0 used read-only file checks and visual inspection. Distortion correction, geometric fitting, calibration, image registration, stitching, segmentation and coverage estimation were outside scope. Source identifiers below refer to the [provenance register](data_provenance.md).

## 2. Source repositories and data access

The Moss checkout at `/home/dimitri/PycharmProjects/Moss` was on `main`. The initial local HEAD, cached `origin/main`, and authenticated GitHub `main` all resolved to `c32f50303b2d3e0b2f0f261fa8d0229fca3252ff`. The initial working tree had 30 untracked entries, including `AGENTS.md` and the photograph dataset brief, and zero tracked edits. The historical README at `e27957280dcccaf01a22f0c486ee747f819d736c` is a short project description without a camera manifest. [Audited commit](https://github.com/DimitriBolt/Moss/commit/c32f50303b2d3e0b2f0f261fa8d0229fca3252ff) · [Historical README](https://github.com/DimitriBolt/Moss/blob/e27957280dcccaf01a22f0c486ee747f819d736c/README.md) · [Reproducibility](reproducibility.md)

Box *Phenocam share* was accessible through University of Arizona sign-in. Its root contains `Dataset_C_slope`, `model_output_dataset_explanation.pdf` and `LEO-Update.pptx`. The inspection used listings and the PDF preview. Image integrity and file-level metadata come from the local sample and course copies. B1–B3, L1–L2.

## 3. Existing image-processing artifacts

| Procedure or artifact | Evidence found | Reproducibility |
|---|---|---|
| Historical RGB mosaics | The technical note lists three LEO1 mosaic dates, 2022-11-03, 2022-11-22 and 2022-12-07. One standalone derivative is present, `img/LEO_2022_11_22_cropped_rectified_rectangle.png` (1120 × 3000 RGB PNG). Fig. 1 on PDF p. 2 preserves smaller 597 × 1600 JPEG panels for all three dates. | Input filenames, frame-to-mosaic mapping and exact blending configuration are unknown. |
| Cropping, perspective and rescaling | The technical note describes cropping to soil, a perspective transformation and scaling into a rectangular bath domain. | Source-image correspondences, crop parameters, homography matrix and generation code were unavailable. |
| Stitching | The findings narrative describes five frames and SIFT/homography. The technical note and poster use a mosaic. | No saved feature correspondences, transforms, script or intermediate frames were found. |
| Radial lens correction | The findings narrative and poster layout text claim a calibrated per-camera step. | No camera calibration assets, coefficients or runnable correction code were recovered. The mosaic filename gives no evidence about which lens operation was applied. |
| Poster assembly | The builder loads existing raster figures. Three matching poster image payloads were confirmed byte-for-byte, including the 22 November mosaic. | Placement of those assets in the poster is established. |
| Historical geometry | The technical note names two ASCII rasters. The findings narrative describes a 0.1 m LiDAR DEM. | Neither raster, its header nor its registration was found. |

The three historical dates occur in the current Box folder listing. A local set of five C-slope JPEGs also exists for 2022-11-03. The legacy designation LEO1 has no verified mapping to C in the sources reviewed, and the common date gives no camera-to-mosaic linkage. The two other rectified JPEGs referenced by the TeX source were absent as standalone assets in the inspected paths. The earlier poster PDF also contains a camera-view example, a colored image product and a composite. Their exact source filenames and processing parameters are unknown. [Provenance details](data_provenance.md#historical-mosaics-and-poster-figures) · [Technical note, lines 82–120](https://github.com/DimitriBolt/Moss/blob/c32f50303b2d3e0b2f0f261fa8d0229fca3252ff/Poster/moss_technical_note_scientific_revision.tex#L82-L120) · [Compiled note, p. 2](https://github.com/DimitriBolt/Moss/blob/c32f50303b2d3e0b2f0f261fa8d0229fca3252ff/Poster/moss_technical_note_scientific_revision.pdf#page=2) · [Earlier poster](https://github.com/DimitriBolt/Moss/blob/c32f50303b2d3e0b2f0f261fa8d0229fca3252ff/Poster/previous-version.pdf)

## 4. Dataset organization

**Box folder census.** All 13 pages show 258 unique dated folders between 2022-10-08 and 2024-01-01, with gaps. Each shows 25 files recursively, for 6,450 files under `Dataset_C_slope`. The two endpoint folders each contain five RGB-named JPEGs and five IR-named JPEGs for PiCam 3, 9, 15, 21 and 27, plus `raw_masks`, `color_masks` and `overlays` with five entries each. All five raw-mask names were checked against the 2024-01-01 RGB entries. The per-camera breakdown was inspected at the endpoints. An archive-wide count by camera, file type or acquisition mode would require a per-file manifest. The older local brief's claim of 260 dates and 1,300 RGB photos does not match the live count of date folders. The reason is unknown. B1, L3. [Folder census](box_date_inventory.csv) · [Inventory summary](inventory_summary.csv)

**Local files.** L1 has 16 date folders from 2022-11-03 to 2024-01-01, all represented in Box. Each contains one RGB JPEG from each of the five cameras and the three derivative PNGs per JPEG. L2 adds three exact duplicate RGB JPEGs and one distinct IR-named JPEG from PiCam 27. Together they contain 324 image-file entries, representing 321 distinct SHA-256 hashes. No same-name different-byte pair was found locally. No East- or West-slope photos were identified in the audited share or local photo sets. C is the verified code. Center is an interpretation of that code, and the legacy bath mapping remains unresolved. L1–L2. [Local file inventory](local_file_inventory.csv)

Names use `<RGB|IR>-C-PICAM-<id>-YYYY-MM-DD-HHMMSS.jpg`. The slope code, camera ID, nominal filename timestamp and modality are identifiable. For the 80 local RGB captures, folder dates agree with filenames and EXIF calendar dates. Local filename times are around 06:00 or 08:00. The exact stem identifies the RGB and its mask. Clock timezone and cross-camera synchronization accuracy are unknown. B1, L1–L2. [Local file inventory](local_file_inventory.csv)

## 5. Camera and image metadata

Every local JPEG decoded successfully as 4056 × 3040, three channels, 8 bits per component. EXIF reports `RaspberryPi` and `RP_imx477` in all 84 JPEG entries. The local brief identifies the sensor family as Sony IMX477. No focal length, lens model, lens make, EXIF orientation tag or timezone offset was found in these files. The IR-named JPEG uses a three-channel encoding. The earlier poster refers to RGB plus near-infrared imagery in general. The spectral passband, filter and capture configuration of this JPEG are unknown. L1–L3. [Local file inventory](local_file_inventory.csv)

EXIF `DateTimeOriginal` is populated for all local JPEGs. It is 4–7 seconds later than the filename time in all RGB entries and 2 seconds later in the IR entry. No calendar-date conflicts or local resolution changes were observed. The difference between timestamp fields is reproducible. Its cause and the calibration of the capture clocks remain unknown. The five RGB JPEGs on 2024-01-01 share the nominal filename time 08:00:01 and have EXIF times 08:00:05 to 08:00:07. Their clocks may differ. L1–L2. [Local file inventory](local_file_inventory.csv)

All 324 image entries decoded. The 80 RGB previews showed no obvious decoding damage. Three duplicate basename groups had identical hashes across L1 and L2. The source-photo candidates preserve EXIF and full-frame margins. Box names and displayed sizes provide corroboration for the latest date. The acquisition pipeline and exact Box-to-local byte identity are unverified.

## 6. Segmentation-mask audit

All 80 raw PNGs are 4056 × 3040, single-channel 8-bit grayscale (PNG color type 0), with exactly the four values 0–3 in each mask. Each of the 80 color masks and 80 overlays is a three-channel, 8-bit RGB PNG of the same dimensions (PNG color type 2). No extra index or sentinel value was observed. No probability raster was found in the local sample. The exact RGB color at every pixel in each color mask matched the corresponding raw label under the following palette. The class names are documented in B2 and the values and colors are verified in L1.

| Index | Documented class | Observed RGB |
|---|---|---|
| 0 | Soil | (150, 150, 150) |
| 1 | Moss | (144, 238, 144) |
| 2 | Biocrust | (255, 255, 153) |
| 3 | Plastic | (153, 204, 255) |

All 80 exact-stem pairs match the source-image dimensions and have both visual derivatives. For PiCam 27 on 2022-11-03 and 2024-01-01, the stored overlays were inspected alongside the RGB frames and showed corresponding scene features. This establishes the file pairing. It does not establish the accuracy of the classifications. B2 identifies the masks as U-Net predictions. B3 slide 12 documents manual Ilastik masks for training, mostly C-slope imagery and seasonal fine-tuning. The exact architecture variant, training split, model weights/version and actual human-annotated files are `UNKNOWN` for this export. [Mask provenance](data_provenance.md#masks-and-overlays)

## 7. Geometric references

Visual inspection of all 80 RGB previews favored PiCam 27. Its upper transverse member and left and right metallic members are long, visible at the periphery, and present in two image orientations. PiCam 3, 9, 15 and 21 mainly show the lateral members, sometimes near clipping or brackets. PiCam 3 shows a framing change between the local 2023-05-25 and 2023-06-06 captures, visible from the orientation of the lower boundary and side members. The mount or capture changes causing this observation are unknown. L1. [Candidate catalog](candidate_test_set.csv)

The following approximate regions apply to the four PiCam 27 candidates in the stored 4056 × 3040 raster, with the origin at the upper left. They identify search regions. Brackets, joints, the soil boundary, the plastic sheet, cables and shadows are unsuitable reference edges.

| Candidate member | Approximate native region | Image location |
|---|---|---|
| Upper pale transverse rail-like member above the green rim | x ≈ 240–3750, y ≈ 195–325 | Near the upper margin, spans the center columns and approaches both upper corners |
| Left lateral metal member | x ≈ 0–220, y ≈ 540–2780 | Left margin, inspect continuous segments away from fittings |
| Right lateral metal member | x ≈ 3550–3920, y ≈ 540–2780 | Right margin, inspect continuous segments away from brackets |

Apparent bowing is visible in these regions. The structural documents confirm the existence of steel structures and rail/track systems. They do not identify a straightness tolerance or survey for the exact members visible in these images. These are candidate physical references. The central soil region offers no comparable validated straight edge, and the selection concentrates on the periphery. No line-fit residual or distortion sign was evaluated. [LEO facility description](https://biosphere2.org/research/research-initiatives/landscape-evolution-observatory-leo) · [Volkmann et al., Figs. 2–3](https://www.intechopen.com/chapters/58345)

## 8. Calibration-data availability

The native image dimensions and EXIF make/model are verified. Deployed lens, focal length, active sensor dimensions, field of view, principal point, intrinsic matrix `K`, radial `k1, k2, k3` and tangential `p1, p2` coefficients, camera poses, pose history and calibration-target photos were unavailable in the inspected sources. No survey ties the candidate structures to named control points or to the image raster. [Parameter register](known_unknown_parameters.csv)

The facility documents describe three nominally replicated hillslopes, about 30 × 11 m, with 10° mean inclination and about 1 m fill depth. Pangle et al. document terrestrial laser scans and show a DEM in Fig. 3. The legacy technical note references `LEO1_soil.asc` and `LEO1_container.asc`. The file-level availability, 0.1 m native resolution, CRS, epoch and mapping to the C images are unverified. Gomes et al. report an East-slope computational grid of 0.47 × 0.50 m derived from terrain data, which supplies no verification of the legacy C-slope resolution claim. [Biosphere 2 LEO facility](https://biosphere2.org/research/research-initiatives/landscape-evolution-observatory-leo) · [Pangle et al., Fig. 3](https://geomorphology.geo.arizona.edu/PAPERS/pangle_etal_15.pdf) · [Gomes et al., §2](https://doi.org/10.1029/2025WR041468)

## 9. Candidate test dataset

The four primary local source JPEGs are from PiCam 27 and have native dimensions of 4056 × 3040. The table uses EXIF clock readings with an unknown timezone. The catalog contains full paths, nominal times in the notes and local SHA-256 hashes.

| ID | Date and EXIF time | Reason for inclusion |
|---|---|---|
| P01 | 2022-11-03 08:00:05 | Early capture with all three candidate regions visible. Upper-edge glare warrants careful selection. Raw mask and overlay pair checked. |
| P02 | 2023-04-10 06:00:05 | Spring capture with clear top and side spans. |
| P03 | 2023-08-05 06:00:06 | Summer comparison under different illumination, with the same three reference regions visible. |
| P04 | 2024-01-01 08:00:06 | Latest capture, with a direct Box filename match and a checked raw mask/overlay pair. |

P04 and A01–A04 form a five-camera additional set for 2024-01-01. Their filename timestamp agrees, and their EXIF times span two seconds. They are near-contemporaneous by recorded time. Exact simultaneity has not been verified. The internal contact sheet marks the three approximate regions on the four primary frames. [Candidate catalog](candidate_test_set.csv) · [Contact sheet location and generation](reproducibility.md#visual-selection)

## 10. Limitations and missing information

- Establish that the selected PiCam 27 JPEGs are the geometry-preserving camera exports. An acquisition/export record from the data owner and a checksum manifest for the corresponding Box files would resolve this. Current support comes from the full-frame appearance, capture EXIF, names and matching folder dates.
- Obtain an independent geometric reference for the selected field of view. The minimum evidence is as-built documentation or survey measurements identifying straight segments that are visible in these frames, or a calibration-target set from the same optical configuration and capture mode.
- Full archive modality, camera counts, file-level metadata and integrity remain outside the verified scope. The full folder census and the directly checked local subset have separate tables.
- Numerical `K`, lens coefficients and a DEM are additional inputs if the later question requires physical calibration or image-to-terrain registration. The present single-camera inquiry does not require a full slope reconstruction. Mask training artifacts would support a separate classification assessment.

## 11. Stage 0 conclusion

**CONDITIONAL.** There are four reproducible PiCam 27 RGB candidates from four dates with full capture dimensions and visible candidate metal references in two orientations. This supports a limited single-camera investigation after independent Stage 0 review. Quantitative verification still needs independent straightness evidence or a suitable target for the same optics, along with confirmation of the camera export history. No prior calibration parameters are available for reuse. Stage 1 remains pending a separate decision.
