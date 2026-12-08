# Final quality checks

## 1. Report and slides

- [x] The report uses the SPIE Proceedings LaTeX class named in the course handout, with US Letter, one column, the class text block and embedded Times-style fonts.
- [x] Five pages cover the abstract, introduction, related work, methods, experiments, conclusions and references. Two appendix pages provide derivations and additional results.
- [x] The abstract is a single 166-word paragraph with six keywords. References are numbered in order of first citation. The manuscript has no running headers, footers or page numbers.
- [x] The main text uses the original number (7.227) for the displayed equation from Barrett and Myers, *Foundations of Image Science*. Appendix citations retain (7.228), (8.51), and (15.4). The project equations have their own numbering.
- [x] All seven pages of each report and all nine university slides were rendered and inspected. Figure captions, tables, math symbols, plot labels and margins were checked at the final layout. The university edition includes the P04 full-frame pair and the upper-rim detail at a common scale.
- [x] The Beamer source, the 713-word script with a 10:00 timing plan, and 21 oral Q&A prompts are included. The timing is planned.

## 2. Mathematics and numerical validation

- [x] Reviewed coordinate normalization, barrel sign, inverse branch, identity, Jacobian eigenvalues, admissible domain, interpolation, and fixed-grid validity.
- [x] Reviewed centered scatter, the Rayleigh quotient, equal-group weighting, held-out membership and the distinction between the three RMSE measures.
- [x] All 12 Stage 1 model tests and all four Stage 2 checks passed.
- [x] A fresh Stage 2 run from the two delivered archives verified four JPEG hashes, reproduced 12 usable groups, and regenerated five key CSVs byte for byte: fit summary, line metrics, center/date holdouts, raster metrics and landmark visibility.
- [x] The reference tables support 24 numerical claims recorded in the claim map. P02 uses 3.395 px at three decimals from the stored 3.3954587385643213 px. Its gain remains 80.60%.
- [x] The public report uses geometric figures and synthetic rasters. The published university presentation includes the authorized PiCam 27 photo panels. The restricted data companion remains in University_Local.

## 3. Coverage of the course rubric

| Criterion | Points available | Report | Presentation |
|---|---:|---|---|
| Scientific relevance and problem definition | 20 | Abstract, sections 1–2 | Slides 1–3 |
| Modeling and mathematical formulation | 20 | Section 3 and appendices A–B | Slides 3–5 |
| Numerical experiments | 25 | Sections 4.1–4.3 and 4.5, Appendix C | Slides 6–8 |
| Analysis and critical discussion | 20 | Sections 4.4–4.5 and 5, Appendix C | Slides 8–9 |
| Clarity of report and presentation | 15 | SPIE manuscript, numbered equations, five university figures, two tables and references | Nine slides with a timed script and Q&A |

Complete instructor-side reproducibility requires authorized delivery of the real-photo data companion. Its payload is ready and hash-verified.
