# Data provenance

**Project** Automatic Correction of Radial Lens Distortion in Biosphere 2 LEO Phenocamera Images

**Audit date** 10 November 2026

**Study** Dimitri Bolt, OPTI 637, University of Arizona, advised by Weimin Zhou

## Source register

| ID | Evidence | Scope |
|---|---|---|
| B1 | University of Arizona, Biosphere 2 / Landscape Evolution Observatory, *Phenocam share*, Box, accessed 10 November 2026. Folder `Dataset_C_slope`. | Authenticated folder listing across all 13 pages, JPEG listings on both endpoint dates and raw-mask listing for 2024-01-01. Use the supplied share invitation or ask the data owner for access. |
| B2 | *model_output_dataset_explanation.pdf*, pp. 1–2, in the root of *Phenocam share*. A local copy is in `Sample_DataSet`. | U-Net prediction products and class legend. The PDF was read in Box and from the local copy. |
| B3 | *LEO-Update.pptx*, slide 12. Listed in the Box root. Local copy at `/home/dimitri/Documents/Bio2Projects/Moss/Reports/Report_March_1-15/LEO-Update.pptx`. | Reported Ilastik annotation, four classes, mostly C-slope training imagery and seasonal fine-tuning. Slide inspected in the local copy. |
| L1 | `/home/dimitri/Documents/Bio2Projects/Bio2Data/Sample_DataSet`. | 16 dated folders with 80 RGB JPEGs and 240 associated PNGs, plus the B2 PDF. |
| L2 | `/home/dimitri/Documents/OPTI_637_Principles_of_Image_Science` (course folder). | Four extra JPEG entries, three exact copies of L1 RGBs and one additional IR-named file. |
| L3 | `LEO_C_Slope_Photograph_Dataset_Brief.docx` in the Moss checkout. | Local secondary brief. Its 260 dates and 1,300 RGBs are historical claims. The current Box listing has 258 date folders. |
| R1 | [Moss at the audited commit](https://github.com/DimitriBolt/Moss/tree/c32f50303b2d3e0b2f0f261fa8d0229fca3252ff) and [historical README](https://github.com/DimitriBolt/Moss/blob/e27957280dcccaf01a22f0c486ee747f819d736c/README.md). | Legacy reports, layout code and processed figures. The pinned historical README was also read from the local Git object. |
| G1 | [Biosphere 2 LEO facility description](https://biosphere2.org/research/research-initiatives/landscape-evolution-observatory-leo), [Pangle et al. (2015), Fig. 3](https://geomorphology.geo.arizona.edu/PAPERS/pangle_etal_15.pdf), and [Volkmann et al., Figs. 2–3](https://www.intechopen.com/chapters/58345). | Nominal dimensions, terrestrial laser scans, and documented rail/track systems. |
| G2 | [Gomes et al. (2026), §2 and Fig. 2](https://doi.org/10.1029/2025WR041468). | LiDAR terrain input and computational discretization in an East-slope study. |

## Source photographs

B1 groups camera JPEGs by a folder date. In both inspected endpoint folders the ten JPEG names identify slope code C, PiCam 3/9/15/21/27, an RGB or IR designation and a nominal date/time. L1 contains full-frame RGB JPEGs in the same naming scheme. Each of the 16 L1 folder dates is in the Box listing. All five 2024-01-01 L1 RGB names and the L2 IR name were directly matched to Box listing entries. Byte identity with Box and camera-side processing history are unverified. The evidence supports using these local JPEGs as source-photo candidates. The RGB files retain full-frame structures and capture EXIF. Within the local sources, three L2 RGB files are byte-identical to L1 copies, as established by SHA-256. [Local inventory](local_file_inventory.csv)

The optical passband and filter of the IR-named JPEG remain unknown. This file decodes to three image channels and is carried as a separate modality by filename. The scene date and PiCam code remain part of the file identity even where EXIF seconds differ from the nominal time.

## Masks and overlays

L1 uses the RGB JPEG stem as the exact key for `raw_masks/<stem>_mask.png`, `color_masks/<stem>_mask_color.png` and `overlays/<stem>_overlay.png`. All 80 quartets match in dimensions. B2 describes raw masks as U-Net predictions, color masks as their display palette and overlays as blended displays. Raw masks are 8-bit grayscale class indices. The two visual pairing checks used the stored overlays for PiCam 27 on 2022-11-03 and 2024-01-01. B3 documents that manually generated Ilastik masks were used in training. The actual annotation files, splits, weights and version corresponding to this export were unavailable in the audited paths. The inspected masks have prediction provenance and cannot serve as independently verified labels. [Local inventory](local_file_inventory.csv)

## Historical mosaics and poster figures

The legacy technical note documents three stitched LEO1 observations, dated 2022-11-03, 2022-11-22 and 2022-12-07, plus cropping, a perspective transform and rescaling to a rectangular bath domain. The only matching standalone rectified image located was `img/LEO_2022_11_22_cropped_rectified_rectangle.png`, a 1120 × 3000 RGB PNG. The compiled technical-note PDF, p. 2, embeds three smaller 597 × 1600 JPEG panels captioned with those dates. The earlier poster PDF also displays a camera-view example, a colored image product and a composite without exact source identifiers. The dates appear in B1 and 2022-11-03 also appears in L1. Dates alone do not resolve input frames or the mapping between LEO1 and slope code C. No frame-to-mosaic manifest, homography, stitch parameters, radial calibration file or corresponding generation code was recovered. [Technical note, lines 82–120](https://github.com/DimitriBolt/Moss/blob/c32f50303b2d3e0b2f0f261fa8d0229fca3252ff/Poster/moss_technical_note_scientific_revision.tex#L82-L120)

SHA-256 equality links the mosaic, `img/persistent_moss_map.png` and `img/moss_cross_sections.png` to `ppt/media/image5.png`, `image6.png` and `image7.png`, respectively, in the historical poster PPTX. The poster builder loads pre-existing assets, fits them to the layout and adds labels. The text about radial correction and SIFT/homography is a legacy procedure claim. The archived files substantiate use of the raster figures in the poster. [Poster builder](https://github.com/DimitriBolt/Moss/blob/c32f50303b2d3e0b2f0f261fa8d0229fca3252ff/Poster/build_moss_poster.py) · [Findings narrative](https://github.com/DimitriBolt/Moss/blob/c32f50303b2d3e0b2f0f261fa8d0229fca3252ff/Poster/Findings-content.md.md)

## Geometry sources and derivatives

G1 establishes nominal slope geometry and the existence of laser surveys and engineered track systems. The study in G2 uses a LiDAR-derived terrain representation for the East slope with a separate computational grid. The historical technical note names `LEO1_soil.asc` and `LEO1_container.asc`, and the historical poster refers to a 0.1 m DEM. Neither raster, its header, its coordinate reference system, nor a link from that terrain grid to the present C-slope photos was recovered in the checked paths. The facility documents reviewed contain no straightness tolerance or as-built survey for the exact candidate edges in PiCam 27. [Parameter register](known_unknown_parameters.csv)
