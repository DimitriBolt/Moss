# Stage 2 · Radial distortion correction on four PiCam 27 images

**Automatic Correction of Radial Lens Distortion in Biosphere 2 LEO Phenocamera Images**

Dimitri Bolt · OPTI 637, University of Arizona · Advisor: Weimin Zhou

1 December 2026 · Submitted for independent review

## 1. Objective

Test whether a single-parameter division model reduces the apparent curvature of three metal edges in four real C-slope PiCam 27 photographs. We measure transfer to a held-out edge on the same image and to a held-out image from another date. The measurements concern straightness of the selected edges. The physical geometry and optical calibration of the scene remain unknown.

## 2. Inputs and provenance

All four JPEGs match their Stage 0 SHA-256 values and decode as stored 8-bit RGB rasters of $4056\times3040$ pixels. No EXIF orientation tag is present. The filename, camera ID and EXIF calendar date agree for each frame. The JPEGs are full native frames from the audited local copies. Their camera-side geometry and the byte identity of the Box copies remain unverified. The two LEO1 DEMs were outside the experiment. Their association with C-slope remains unresolved. [Input verification](results/input_verification.csv) · [Stage 0 audit](../Stage_0_Data_Audit/audit_report_en.md)

## 3. Landmark extraction

The same three candidate boundaries were followed on all four dates. T is the larger-$y$ rim of the pale upper cross member. L is the larger-$x$ boundary of the left pale panel at the cyan lip before the dark liner. R is the larger-$x$ rim of the wider bright right strip at the first dark gap. L is less distinct, with staining and fittings that interrupt its visible transition. Source-coordinate overlays were inspected before the first fit. The procedure is semi-automatic. The physical edges, common guide knots, individual endpoint offsets for framing differences, and exclusion spans were chosen visually. Point localization, group screening, fitting and remapping run automatically.

The intensity proxy on the decoded, gamma-encoded RGB samples is $(299R+587G+114B)/1000$. Vertical profiles for T and horizontal profiles for L and R are sampled every 12 native pixels. Each profile averages five longitudinal samples. The signed derivative of a discrete Gaussian-smoothed profile with $\sigma=2$ pixels identifies the edge. The search is within 9 pixels of the guide, narrowed to 6 pixels for L. The threshold is $9/5$ intensity units per pixel. A second peak at least 4 pixels away is considered ambiguous at $\geq82\%$ of the strongest peak. Profiles are screened for saturation and local offset jumps. A quadratic through the peak and its two neighbors gives the subpixel position. The guide limits the search and the local continuity check. Neither a straight line nor a circle constrains extraction.

A group requires at least 44 points and 1,300 pixels of longitudinal span. Counts for T, L and R are $162,59,135$ for P01, $185,57,135$ for P02, $184,53,135$ for P03 and $184,59,135$ for P04. All 12 groups are usable. Their longitudinal spans are 3,096–3,108 px for T, 1,884 px for L and 1,848 px for R. The frozen protocol, candidates, exclusions and fold manifest were recorded before fitting. The per-date offsets and other extraction decisions condition the validation. Repeated profiles along the same edge are spatially dependent.

## 4. Model and estimate

With $\mathbf c_0=(4055/2,3039/2)$ and $s=\sqrt{4055^2+3039^2}/2$, normalized points are $\mathbf x=(\mathbf p-\mathbf c_0)/s$. The Stage 1 model and its physical inverse are

$$
U_k(\mathbf x_d)=\frac{\mathbf x_d}{1+k\lVert\mathbf x_d\rVert^2},
\qquad
D_k(\mathbf x_u)=\frac{2\mathbf x_u}{1+\sqrt{1-4k\lVert\mathbf x_u\rVert^2}}.
$$

At $k=0$, the denominator of $U_0$ is 1 and that of $D_0$ is $1+\sqrt{1}=2$. Both maps therefore return their argument. The origin and scale in the pixel-to-normalized and normalized-to-pixel maps cancel in composition. Throughout, $k<0$ is the barrel-correction convention.

For each date–edge group $j$, $C_j(k)$ is the centered scatter matrix of the undistorted normalized points, divided by the number of points in that group. Orthogonal TLS gives $q_j(k)=\lambda_{\min}(C_j(k))$. The equal-group objective is $Q(k)=\sum_j q_j(k)$. We minimize on $[-1/4,1/4]$ by sampling 1,001 grid values, refining candidate minima with a bounded search, and comparing both endpoints. The grid and refinement locate the observed minimum numerically. The scale-normalized diagnostic $Q_{\mathrm{shape}}(k)=\sum_j q_j(k)/\operatorname{tr}(C_j(k))$ is evaluated separately and does not select the reported model.

Since native residuals equal $s$ times normalized residuals, $E_j^2=s^2q_j$ and the equal-group RMS is $E_{\mathrm{agg}}=s\sqrt{Q/J}$ on the fitted groups. These metrics quantify perpendicular distance to a refitted TLS line in each condition. They use identical point IDs before and after improvement is computed. [Stage 1 derivations and protocol](../Stage_1_Mathematical_Model/report_en.md)

## 5. Individual and pooled results

The pooled fit uses one TLS line for each of the 12 separate date–edge groups. Identity, individual and pooled columns for the same date use the same three source groups. The last RMSE comes from a separate fit with the indicated date held out.

| Image | Individual $\hat k$ | $k_{\mathrm{shape}}$ | Identity RMSE, px | Individual RMSE, px | Pooled RMSE, px | Held-out date RMSE, px | Individual gain | Valid output |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| P01 | −0.165102 | −0.160768 | 18.081 | 3.151 | 3.156 | 3.160 | 82.57% | 100% |
| P02 | −0.162281 | −0.157920 | 17.500 | 3.387 | 3.392 | 3.396 | 80.65% | 100% |
| P03 | −0.164267 | −0.158649 | 17.548 | 3.075 | 3.076 | 3.076 | 82.48% | 100% |
| P04 | −0.163281 | −0.160010 | 17.556 | 3.236 | 3.236 | 3.237 | 81.57% | 100% |

The mean and median of the four individual coefficients are −0.163733 and −0.163774. Their sample standard deviation is 0.001221 and their range width is 0.002821. Across all groups the pooled fit $\hat k_{\rm all}=-0.163743$ reduces RMSE from 17.673 to 3.217 px and gives $k_{\mathrm{shape}}=-0.159317$. The individual shape minima differ from $\hat k$ by 0.00327–0.00562. All 21 primary minima are interior and numerically identifiable. Profiles can nevertheless be shallow near the minimum. A change of $\pm1/100$ increases the pooled training RMSE by at most 0.240 px and the individual training RMSE by 0.227–0.253 px at the two probes. The declared 0.25 px tolerance flags three of four individual profiles and the pooled profile as practically shallow at that perturbation scale. These probes are resolution diagnostics.

T and R retain 1.92–2.22 px of RMS error in the individual fits. L retains 4.49–5.01 px, with structured residual variation across the sampled intervals. Residual plots show that the broad bowed trend declines, while local structure persists. Uneven edge quality, documented exclusions and departures from the model may contribute. [Fit summary](results/fit_summary.csv) · [Per-line metrics](results/line_metrics.csv)

![Primary objective profiles](results/objective_profiles.png)

## 6. Held-out verification

For R3, the coefficient is estimated from two lines and then applied to the third. The held-out TLS line is refitted in each condition for scoring. All 12 held-out lines improved. The smaller gains on L persist across the four dates.

| Image | Held edge | Fitted $k$ | Identity, px | Held-out, px | Gain |
|---|---|---:|---:|---:|---:|
| P01 | T | −0.152381 | 26.504 | 3.820 | 85.59% |
| P01 | L | −0.173462 | 10.957 | 5.228 | 52.29% |
| P01 | R | −0.162613 | 12.580 | 2.226 | 82.31% |
| P02 | T | −0.148434 | 25.419 | 4.039 | 84.11% |
| P02 | L | −0.172251 | 10.728 | 5.782 | 46.11% |
| P02 | R | −0.159231 | 12.552 | 2.396 | 80.91% |
| P03 | T | −0.153406 | 25.500 | 3.310 | 87.02% |
| P03 | L | −0.172122 | 10.826 | 5.034 | 53.50% |
| P03 | R | −0.161555 | 12.506 | 2.266 | 81.88% |
| P04 | T | −0.150587 | 25.515 | 3.795 | 85.13% |
| P04 | L | −0.172298 | 10.941 | 5.406 | 50.59% |
| P04 | R | −0.160522 | 12.405 | 2.297 | 81.48% |

For R4 the fit leaves out all three groups of the indicated date. Every date and all 12 constituent held-out groups improve. The largest difference from the corresponding individual-fit aggregate RMSE is less than 0.01 px.

| Held date | Trained $k$ | Identity, px | Held-out, px | Gain |
|---|---:|---:|---:|---:|
| P01 | −0.163272 | 18.081 | 3.160 | 82.52% |
| P02 | −0.164227 | 17.500 | 3.396 | 80.60% |
| P03 | −0.163572 | 17.548 | 3.076 | 82.47% |
| P04 | −0.163895 | 17.556 | 3.237 | 81.56% |

The folds evaluate coefficient transfer with fixed extraction rules. The four dates share a camera and the same physical structures, so these checks cannot certify optical calibration or statistically independent replication. [Fold assignments](results/fold_manifest.csv) · [All train and held-out metrics](results/line_metrics.csv)

![Individual and held-out results](results/validation.png)

## 7. Sensitivity

For R5, use the geometric center and the eight single-axis shifts by $\pm1/100$ and $\pm1/50$ of the corresponding width or height. The pixel-scale $s$ remains fixed. For each center $c$, $R(c)$ is the largest normalized radius among the four rectangle corners. The maximum was 1.025800, and all nine configurations were fit on the same conservative interval $\lvert k\rvert\le 1/(4R_{\max}^2)\approx0.237583$. Therefore every configuration satisfies $\lvert k\rvert R(c)^2\le1/4$, with positive denominator $1+kr^2$ and positive derivative numerator $1-kr^2$ on the enclosing disk.

Under the auxiliary substitution $\widetilde{\mathbf x}=\mathbf x/R$, $\widetilde k=kR^2$, one has $\widetilde k\lVert\widetilde{\mathbf x}\rVert^2=k\lVert\mathbf x\rVert^2$. Multiplying the forward or inverse unit-disk output by $R$ thus recovers coordinates in the original normalization. Scatter eigenvalues scale by $R^2$ on return, while the ratio to the trace is invariant. The accepted Stage 1 solver is evaluated in the auxiliary coordinates and its profiles are reported in the original normalization.

All 45 intended center fits were obtained. Pooled $k$ spans −0.168041 to −0.159440, with pooled in-sample RMSE 2.933–3.551 px. Across all individual center fits the coefficient spans −0.169523 to −0.158115. The nominal center is used for the main fits. The better in-sample RMSE at some shifted centers does not identify the principal point. Repeating four held-date folds for all nine center configurations gives 36 improvements, ranging from 78.61% to 84.09%. The held-date RMSE spans 2.809–3.743 px. [Held-date center sensitivity](results/center_date_holdouts.csv)

R6 uses the named variants prescribed by the Web protocol. It fits every second accepted point, trims either longitudinal tenth, or removes one of five equal-length longitudinal blocks in turn, subject to the original group count and span. The full set is repeated as a control. Twenty-one of 45 requested fit/variant pairs are applicable. Thinning is inapplicable in all five cases because the left edge drops below 44 points. Other inapplicable cases are recorded explicitly. Usable pooled variants yield $k$ from $-0.165176$ to $-0.162867$ and RMSE 3.217–3.222 px when scored on all original points. The table also gives scores on the selected subset. The full-set scores overlap the fitting points and are sensitivity diagnostics. These empirical ranges do not imply confidence intervals. [Sensitivity records](results/sensitivity.csv) · [Prescribed variants](sensitivity_protocol.json)

![Center and landmark sensitivity](results/sensitivity.png)

## 8. RGB output and retained field of view

Backward sampling uses the Stage 1 physical inverse and a single bilinear coordinate map for R, G and B. Output sampling stays at the same pixel centers, dimensions and normalization. PNG files contain the individually corrected images and the four pooled comparisons, each with a binary mask. All four identity remaps exactly match the decoded RGB arrays. All 12,330,240 output pixels are valid for each individual and pooled correction.

Output validity measures whether each output pixel can sample the source. To assess retained field of view, we also mapped every source-grid center with $U_k$ and counted those landing inside the fixed output rectangle. For the individual fits the retained fraction is 82.80–83.03%. All selected T points are visible on output. All selected L points and 49–100% of selected R points fall beyond the fixed rectangle. The point-space straightness metrics use these mapped points, including those beyond the canvas. The diagnostic views show the canvas boundary explicitly. This inherent loss of source margins under the fixed-grid radial expansion matters for any analysis near a side rail. [Raster metrics](results/raster_metrics.csv) · [Landmark visibility](results/landmark_visibility.csv)

## 9. Conclusion and reproducibility

A pooled effective coefficient near −0.164 can be used for straightness correction on the four studied images when the analysis uses the retained field of view. It gives consistent improvements across these dates and held-out edges. Stronger claims require measured edge geometry, independent optical calibration, and a record of camera-side geometric processing. The coefficient belongs to this model and normalization. The observed left-edge residuals and the loss of peripheral coverage constrain downstream use. Absolute ideal coordinates, intensity errors and physical surface areas cannot be inferred from these data.

The computation connects the course’s forward imaging model and inverse coordinate map to a linear interpolation operator for fixed $k$, with a nonlinear dependence on $k$. TLS eliminates line orientation and position through a scatter eigenproblem. The bounded scalar fit and sensitivity probes characterize the numerical inverse problem. Continuous coordinate invertibility does not establish invertibility of bilinear sampling on a finite grid.

The same numerical pipeline can be rerun with the audited JPEGs and the hash-pinned private protocol. Program checks compare TLS to SVD, verify the objective totals and the folds, and read back PNG dimensions and masks. Reproducible commands and table semantics are in the [README](README.md). The accepted [Stage 0 audit](../Stage_0_Data_Audit/audit_report_en.md) and [Stage 1 report](../Stage_1_Mathematical_Model/report_en.md) give provenance, mathematical derivations and course references.
