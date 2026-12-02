# Automatic correction of radial lens distortion in Biosphere 2 LEO phenocamera images

**Dimitri Bolt · University of Arizona · OPTI 637 · Fall 2026**

The division-model fit shares one effective coefficient across four PiCam 27 photographs. The pooled fit decreases straightness RMSE from 17.673 to 3.217 px. Testing each date with the coefficient from the other three yields decreases of 80.60–82.52%.

| Material | Files |
|---|---|
| Report | [Public PDF](Final_Report/Final_Report_Public.pdf) · [LaTeX](Final_Report/Final_Report.tex) · [Appendices](Final_Report/Appendices.tex) |
| Conference-style talk | [Public slide PDF](Final_Presentation/Final_Presentation_Public.pdf) · [Beamer source](Final_Presentation/Final_Presentation.tex) |
| Speaking preparation | [Ten-minute script](Final_Presentation/Presentation_Script.md) · [Questions and answers](Final_Presentation/Questions_and_Answers.md) |
| Numerical materials | [Reproduction guide](Supplementary_Materials/README.md) · [Package builder](Supplementary_Materials/package_materials.py) · [Figure code](Supplementary_Materials/make_figures.py) |
| Checks | [Claim traceability](Quality_Assurance/Claim_Traceability.csv) · [Final QA](Quality_Assurance/Final_QA_Checklist.md) · [Submission checklist](Quality_Assurance/Submission_Checklist.md) |

The public report and deck use geometric and synthetic illustrations. The university PDFs use the same analysis and include real PiCam 27 photographs. They are built locally from the LaTeX source and the authorized image panels. The source uses the SPIE Proceedings class linked from the course handout. The slide source uses Beamer.

Build the public PDFs with **sh build_pdf.sh public** from this directory. For the local university version, the figure assets belong in **University_Local/figures**. With authorized access to the audited input JPEGs and the Stage 2 review outputs, generate those panels using the commands in the supplementary guide, then run **sh build_pdf.sh university**. TeX Live needs the SPIE class, the NewTX fonts, and Beamer. The edit-ready university source bundle is structured the same way.
