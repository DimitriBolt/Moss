# Automatic correction of radial lens distortion in Biosphere 2 LEO phenocamera images

**Dimitri Bolt · University of Arizona · OPTI 637 · Fall 2026**

The division-model fit shares one effective coefficient across four PiCam 27 photographs. The pooled fit decreases straightness RMSE from 17.673 to 3.217 px. Testing each date with the coefficient from the other three yields decreases of 80.60–82.52%.

| Material | Files |
|---|---|
| Report | [Public PDF](Final_Report/Final_Report_Public.pdf) · [LaTeX](Final_Report/Final_Report.tex) · [Appendices](Final_Report/Appendices.tex) |
| Conference-style talk | [University slides with PiCam 27 photographs](Final_Presentation/Final_Presentation_University.pdf) · [Beamer source](Final_Presentation/Final_Presentation.tex) |
| Speaking preparation | [Expanded rehearsal script](Final_Presentation/Presentation_Script.md) · [Пособие по слайдам (RU)](Final_Presentation/Presentation_Study_Guide_RU.md) · [Questions and answers (EN)](Final_Presentation/Questions_and_Answers.md) · [Questions and answers (RU/EN)](Final_Presentation/Questions_and_Answers_RU_EN.md) |
| Numerical materials | [Reproduction guide](Supplementary_Materials/README.md) · [Package builder](Supplementary_Materials/package_materials.py) · [Figure code](Supplementary_Materials/make_figures.py) |
| Checks | [Claim traceability](Quality_Assurance/Claim_Traceability.csv) · [Final QA](Quality_Assurance/Final_QA_Checklist.md) · [Submission checklist](Quality_Assurance/Submission_Checklist.md) |

The nine-slide university presentation includes the authorized PiCam 27 photographs. From this directory, run `sh build_pdf.sh presentation` to rebuild it from the Beamer source, the photographic panels and teaching diagrams in `Final_Presentation/figures`, and the shared charts in `Final_Report/figures`.

The expanded rehearsal script contains approximately 1117 spoken words, with a planned duration of 12:10 including figure pauses. The official course format remains ten minutes plus five minutes for questions; rehearse and shorten if strictly required. The [teaching figure source](Final_Presentation/make_teaching_figures.py) regenerates the four vector diagrams using NumPy, SciPy and Matplotlib. Each TLS panel uses the same illustrative points with fresh orthogonal line fits. The real photographs, synthetic raster comparison and held-out bars come from the accepted experiment.

The SPIE report has public and university editions. Run `sh build_pdf.sh public` for the public report and the presentation. For the university report, place its image panels in `University_Local/figures` and run `sh build_pdf.sh university`. Both commands build the same presentation in `Final_Presentation`. Report builds require the SPIE class and NewTX fonts.
