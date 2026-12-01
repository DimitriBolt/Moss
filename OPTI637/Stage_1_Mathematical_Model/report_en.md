# Automatic Correction of Radial Lens Distortion in Biosphere 2 LEO Phenocamera Images

Dimitri Bolt · OPTI 637, University of Arizona · Stage 1 · 1 December 2026

## 1. Objective and scope

Estimate a single effective radial distortion coefficient from projections of straight lines, then use the estimate to remap an image. Stage 1 uses simulated data throughout. The target for subsequent evaluation is C-slope PiCam 27 at $4056\times3040$ pixels. The [Stage 0 audit](../Stage_0_Data_Audit/audit_report_en.md) identified three potential references: a top metal member T and two side members L and R. Physical straightness of those specific members is a working assumption. The optical center, lens parameters, focal length, intrinsics and prior geometric processing are unknown. The simulated landmarks use a similar distribution of orientations and locations, with an inset that maintains a fixed observed point set over the tested distortions.

## 2. Related work

Fitzgibbon introduced the division model in a multi-view estimation problem [1]. Devernay and Faugeras used preservation of straight lines by perspective projection to motivate distortion removal in structured scenes [2]. This study uses the division mapping and the straight-line principle, with a one-dimensional equal-landmark orthogonal least-squares fit, a prescribed center, and independent synthetic holdouts.

## 3. Radial geometry

### 3.1 Coordinates and model choice

Pixel centers have coordinates $\mathbf p=(p_x,p_y)^T$ with top-left origin, rightward $x$ and downward $y$. At width $W$ and height $H$, set

$$
\mathbf c_0=\left((W-1)/2,(H-1)/2\right)^T,\qquad
s=\frac{\sqrt{(W-1)^2+(H-1)^2}}2,\qquad
\mathbf x=\frac{\mathbf p-\mathbf c_0}{s},\quad
\mathbf p=\mathbf c_0+s\mathbf x.
$$

For PiCam 27, $\mathbf c_0=(4055/2,3039/2)^T$ and $s=\sqrt{4055^2+3039^2}/2$ pixels. Substitution gives $\mathbf c_0+s(\mathbf p-\mathbf c_0)/s=\mathbf p$ and $((\mathbf c_0+s\mathbf x)-\mathbf c_0)/s=\mathbf x$. The centered corners have radius one. A single scale keeps Euclidean circles circular.

The polynomial model maps ideal coordinates forward via $\mathbf x_d=(1+a\|\mathbf x_u\|^2)\mathbf x_u$. The division model corrects coordinates directly as

$$
U_k(\mathbf x_d)=\frac{\mathbf x_d}{1+k\|\mathbf x_d\|^2},\qquad
r_u=\frac{r_d}{1+k r_d^2}.
$$

These are different one-parameter approximations. The division form provides explicit correction, an analytic physical inverse and a simple line constraint, using only image coordinates and no physical focal length. Its $k$ is dimensionless and depends on the specified normalization. For $k<0$, $r_u>r_d$ away from the center, so the observed image is compressed inward (barrel). For $k>0$, $r_u<r_d$, so the observed image is expanded outward (pincushion).

### 3.2 Forward branch, compositions, and stability

For $r_u>0,\ k\ne0$, $kr_u r_d^2-r_d+r_u=0$. The quadratic roots are $(1\pm\sqrt{1-4kr_u^2})/(2kr_u)$. Rationalizing the minus root gives

$$
r_d=\frac{1-\sqrt{1-4kr_u^2}}{2kr_u}
    =\frac{1-(1-4kr_u^2)}{2kr_u(1+\sqrt{1-4kr_u^2})}
    =\frac{2r_u}{1+\sqrt{1-4kr_u^2}}.
$$

This root tends to $r_u$ as $k\to 0$. The plus root diverges at that limit and, for positive $k$, lies beyond the monotone branch for the certified disk. For negative $k$, the plus root is negative. Preserving direction yields

$$
D_k(\mathbf x_u)=\frac{2\mathbf x_u}{1+\sqrt{1-4k\|\mathbf x_u\|^2}}.
$$

Let $t=kr_d^2$ and $\mathcal K=[-1/4,1/4]$. On the closed distorted unit disk, $1+t\ge 3/4$ and $1-t\ge 3/4$. The quotient rule gives

$$
r_u'(r_d)=\frac{1+kr_d^2-r_d(2kr_d)}{(1+kr_d^2)^2}
=\frac{1-kr_d^2}{(1+kr_d^2)^2}>0.
$$

The ideal radius range of this disk is $[0,1/(1+k)]$. If $k>0$, the discriminant there is at least $(1-k)^2/(1+k)^2>0$. If $k\le0$ it is at least one. Restricting to this range matters even when the discriminant is positive. An actual rectangular source imposes the additional in-frame condition on the mapped pixel.

To check $D_k(U_k(\mathbf x_d))$, substitute $r_u=r_d/(1+t)$. The discriminant is $((1+t)^2-4t)/(1+t)^2=(1-t)^2/(1+t)^2$. Thus $\sqrt{1-4k r_u^2}=(1-t)/(1+t)$. The denominator of $D_k$ becomes $2/(1+t)$, and its numerator is $2\mathbf x_d/(1+t)$, giving $\mathbf x_d$. For the other composition put $z=\sqrt{1-4k r_u^2}$ and $r_d=2r_u/(1+z)$. Then $kr_d^2=(1-z^2)/(1+z)^2=(1-z)/(1+z)$, so $1+kr_d^2=2/(1+z)$. Dividing $2\mathbf x_u/(1+z)$ by this factor gives $\mathbf x_u$. Both maps fix the center because the numerator vanishes there and the denominator is positive. At $k=0$, $U_0(\mathbf x)=\mathbf x/1=\mathbf x$ and $D_0(\mathbf x)=2\mathbf x/(1+\sqrt1)=\mathbf x$, so both compositions and the pixel remap are identities on their respective domains.

To obtain the Jacobian, differentiate $x_i(1+kr^2)^{-1}$ with respect to $x_j$. The result is $\delta_{ij}/(1+kr^2)-2kx_ix_j/(1+kr^2)^2$, or

$$
J_{U_k}(\mathbf x)=\frac{I}{1+kr^2}-\frac{2k\mathbf x\mathbf x^T}{(1+kr^2)^2}.
$$

A tangent vector annihilates the outer-product term. For a radial vector the term acts by multiplication by $r^2$. Thus $\lambda_t=1/(1+t)$ and $\lambda_r=(1-t)/(1+t)^2$, with both equal to one at the center. As functions of $t$, their derivatives are $-1/(1+t)^2$ and $(t-3)/(1+t)^3$, respectively. Evaluating endpoints gives

$$
\frac45\le\lambda_t\le\frac43,\qquad
\frac{12}{25}\le\lambda_r\le\frac{20}{9}.
$$

These positive bounds exclude folds and arbitrarily small local scales on the certified domain. The range is a conservative modeling choice. A boundary minimum triggers diagnosis of the geometry, model and search range. Output dimensions, center and scale are fixed for each raster, with no estimated scale factor.

## 4. Forward imaging model

Let $f:\Omega_u\to\mathbb R$ describe the ideal two-dimensional perspective image and write $g_c(\mathbf x_d)=[\mathcal W_k f](\mathbf x_d)=f(U_k(\mathbf x_d))$ where the source is defined. For an operator $\mathcal S$ measuring pixel values,

$$
\mathbf g=\mathcal S\mathcal W_k f+\boldsymbol\eta
=\mathcal H_k f+\boldsymbol\eta,\qquad
g_m=\int_{\Omega_d}q_m(\mathbf x_d) f(U_k(\mathbf x_d))\,d^2\mathbf x_d+\eta_m.
$$

An idealized uniform pixel response is $q_m=\mathbf 1_{P_m}/|P_m|$ on pixel footprint $P_m$. The implemented simulation uses a center-sample approximation and a bilinear representation of an already sampled ideal raster. In the discrete operator $\mathbf g=H_k\mathbf f+\boldsymbol\eta$, a valid row of $H_k$ has at most four nonzero weights, products of the fractional offsets and their complements. The weights sum to one. Invalid samples, including any positively weighted missing neighbor, are tracked by a mask. The implementation computes only source coordinates and weights.

Composition by a fixed $U_k$ distributes over linear combinations of $f$, as does integration or bilinear sampling on a fixed valid region. The operator is therefore linear in intensity for fixed $k$ and support, while its geometric dependence on $k$ is nonlinear. The raster experiment sets intensity noise $\boldsymbol\eta$ to zero. Perturbations of landmark locations are a separate noise process.

The coordinate inverse preserves continuous geometry. Sampling and bilinear resampling can smooth narrow edges, and the rectangular field of view can lose information. The corrected raster uses backward sampling, $\widehat f(\mathbf x_u)=g_c(D_{\widehat k}(\mathbf x_u))$, with a domain and footprint mask. This is a geometric remap, with no exact matrix inverse assumed.

## 5. Plumb-line inverse problem

A nondegenerate perspective image of a physical line is straight, with arbitrary orientation and offset. For observed landmark $j$, define $\mathbf z_{ji}=U_k(\mathbf x_{d,ji})$ and fit the line $\mathbf n_j^T\mathbf z-b_j=0$, $\|\mathbf n_j\|=1$. Unit normals give perpendicular distances and exclude the trivial zero normal. Define the centroid $\overline{\mathbf z}_j=N_j^{-1}\sum_i\mathbf z_{ji}$ and scatter matrix $C_j=N_j^{-1}\sum_i(\mathbf z_{ji}-\overline{\mathbf z}_j)(\mathbf z_{ji}-\overline{\mathbf z}_j)^T$. Then

$$
\frac1{N_j}\sum_i(\mathbf n_j^T\mathbf z_{ji}-b_j)^2
=\mathbf n_j^TC_j\mathbf n_j+(\mathbf n_j^T\overline{\mathbf z}_j-b_j)^2.
$$

The cross term vanishes because the centered points sum to zero. The second term gives the optimal offset $b_j=\mathbf n_j^T\overline{\mathbf z}_j$. Write $\mathbf n_j=\alpha_1\mathbf v_1+\alpha_2\mathbf v_2$ in the orthonormal eigenbasis of $C_j$, with $\lambda_1\le\lambda_2$ and $\alpha_1^2+\alpha_2^2=1$. The first term is $\lambda_1+(\lambda_2-\lambda_1)\alpha_2^2$, minimized by a smallest-eigenvalue direction. This is total least squares (TLS) and handles vertical and oblique lines in the same way. The reduced problem is

$$
\widehat k=\operatorname*{arg\,min}_{k\in\mathcal K}Q(k),\qquad
Q(k)=\sum_j\lambda_{\min}(C_j(k)).
$$

The $1/N_j$ factors give each landmark the same weight in the sum of mean squared distances. The shape diagnostic

$$
Q_{\mathrm{shape}}(k)=\sum_j\lambda_{\min}(C_j(k))/\operatorname{tr}(C_j(k))
$$

is used when all traces are positive. An isotropic rescaling multiplies both eigenvalues and the trace by the same squared scale, which cancels in this ratio. This diagnostic can expose a shift of the minimum due to scale-dependent distances. The main fit uses fixed-scale $Q$.

### 5.1 Identifiability

For $b=0$, multiplication by any radial factor preserves the direction of every point, so a line through the center is straight for every candidate $k$. Its exact $Q$ vanishes on the whole interval. A noisy center line can yield a nonflat numerical profile and even a boundary minimum without supplying geometric information about $k$.

For $b\ne0$ the observed points obey $\mathbf n^T\mathbf x_d=b(1+k\|\mathbf x_d\|^2)$. When $bk\ne0$, completing the square gives a circle with center $\mathbf n/(2bk)$ and squared radius $\|\mathbf n/(2bk)\|^2-1/k$. Three distinct observed points on this arc determine the circle. The constant coefficient $1/k$ of its monic Cartesian equation fixes $k$. For a noiseless off-center line observed with $k=0$, three distinct collinear points exclude any candidate nonzero $k$: a circle intersects a line in at most two points and a center line would require observed points collinear with the center. This idealized uniqueness can be poorly conditioned. The radial factor varies little over a short arc or narrow span of radii, so measured bowing can be below the localization noise. A collection of several such lines offers limited leverage.

### 5.2 Optimization and noise

Evaluate $Q$ on 1,001 equally spaced $k$ values, refine each grid-local minimum with bounded scalar minimization, and compare refined points, grid-local points and both endpoints. This practical search supplies no proof of global optimality for arbitrary noisy data. The saved profiles record minimum, span and a local centered second difference where feasible. A profile span no larger than $10^{-25}$ in normalized units triggers a numerical flat flag and suppresses the estimate. A boundary estimate is retained with its flag.

Each observed point is independently perturbed with Gaussian coordinate noise of standard deviation $\sigma_{\rm px}$ in pixels, so in normalized coordinates $\Sigma_d=(\sigma_{\rm px}/s)^2 I$. First-order propagation gives $\Sigma_u\approx J_{U_k}\Sigma_dJ_{U_k}^T$. Corrected-coordinate covariance varies with point and parameter. Equal-landmark TLS is therefore a geometric estimator, with no exact Gaussian likelihood interpretation asserted. The Monte Carlo trials measure its empirical bias and variability.

## 6. Implementation and experimental design

The point generator solves $d-r_u(1+kd^2)=0$ independently by Brent on $[0,1]$. The estimator receives only the labeled observations, frame and search interval. Two oblique landmarks H1 and H2 stay held out until the estimate is fixed. Every line uses 61 points. Point crops and point counts are fixed for each case. No trial-dependent clipping or rejection is used. The code computes TLS by the principal axis angle of the $2\times2$ scatter matrix, then evaluates the short-axis residual directly to avoid subtracting nearly equal eigenvalue terms.

| Experiment | Design |
|---|---|
| A | Seven noiseless coefficients from $-1/5$ to $1/5$, including the identity. |
| B | The same seven coefficients and $\sigma_{\rm px}\in\{1/2,1,2,5\}$. Each nonzero setting has 100 trials. A supplies the zero-noise references. |
| C | Eight geometries, $k=\pm1/10$, $\sigma_{\rm px}=0,1,5$. One noiseless or 30 noisy trials per setting. Short peripheral segments retain the middle sixth of the original lines. |
| D | The generator center moves by $0,1,2,5\%$ of width or height in the positive x or y direction for $k=\pm1/10$; the estimator remains centered. All sampled observations stay in the frame and in both certified disks. |
| E | Polynomial generation with weak and moderate distortion of either sign. Match each polynomial to a division model at ideal radius $3/4$, using $a=(D_k(3/4)/(3/4)-1)/(3/4)^2$ with the scalar radial inverse. On $r_u\le1$ both $1+a r_u^2$ and $1+3a r_u^2$ are positive for the chosen $a$. Evaluation uses coordinate truth and straightness. |
| F | A synthetic raster with landmarks, grid, stripes and texture. Forward distortion and correction each use bilinear resampling. Resolution is $1014\times760$ for both signs and $4056\times3040$ for a barrel case. Each estimate uses synthetic training observations with 1 native pixel localization SD. |

The straightness RMSE is $s\sqrt{\lambda_{\min}(C_j)}$ per line, with a root-mean-square aggregate across lines. Coordinate RMSE is $\sqrt{N^{-1}\sum_i\|\widehat{\mathbf p}_{u,i}-\mathbf p_{u,i}^{\rm true}\|^2}$ across points. Both are reported in native pixels, including the point tests accompanying smaller rasters. The image intensity RMSE uses the same output mask for the distorted, estimated-correction and true-parameter oracle panels: the intersection of all three states' valid regions. This mask is slightly stricter than the separate correction masks. Intensity measurements use the floating-point arrays on $[0,1]$. The saved PNGs encode a separate display value for invalid pixels. Jacobian extrema are disk-wide theoretical extrema in each fit, not statistics of the frame mask.

## 7. Results

### 7.1 Matched division model and localization noise (A–B)

All seven noiseless T+L+R fits met the predeclared criteria. The maximum coefficient error was $2.78\times10^{-17}$. The largest corrected coordinate RMSE was $2.31\times10^{-12}$ native px on training landmarks and $1.00\times10^{-12}$ native px on held-out landmarks. The maximum Euclidean error across both composition tests was $4.97\times10^{-16}$ in normalized coordinates on 204 disk samples per coefficient. Points and rasters at $k=0$ also passed identity tests. These values quantify numerical consistency for synthetic data generated within the fitted model.

| Native localization SD (px) | Coefficient RMSE range across true $k$ | Largest absolute mean bias |
|---:|---:|---:|
| $1/2$ | 0.000360–0.000619 | 0.000173 |
| 1 | 0.000621–0.001322 | 0.000379 |
| 2 | 0.001265–0.002500 | 0.001166 |
| 5 | 0.003719–0.008797 | 0.006235 |

All 2,800 noisy B trials yielded interior estimates. At $k=-1/10,\ \sigma_{\rm px}=5$, held-out median coordinate RMSE fell from 14.88 to 7.27 native px and straightness RMSE fell from 5.29 to 4.96 px. At true $k=0$ and the same noise level, estimated correction increased coordinate RMSE in 96 of 100 training evaluations and 70 of 100 held-out evaluations relative to keeping the observed coordinates. Small estimates from noisy landmarks can therefore degrade weakly distorted frames. At 5 px, illustrative B replicates showed differences between the two objective minima of up to 0.00703 in $k$.

![Coefficient estimates and noise response](figures/coefficient_and_noise.png)

![Coordinate and straightness errors on training and held-out landmarks](figures/geometric_metrics.png)

### 7.2 Geometry and conditioning (C)

For noiseless $k=-1/10$, the sampled local curvature of $Q$ was $5.39\times10^{-3}$ for T+L+R, $4.14\times10^{-3}$ for T alone, $6.05\times10^{-4}$ for L alone, $4.36\times10^{-6}$ for short peripheral lines and $6.02\times10^{-7}$ for central lines. The full interval span for the radial line was $2.21\times10^{-33}$. Both noiseless center-line trials were flagged flat and returned no coefficient.

At 5 px noise and true $k=-1/10$, coefficient RMSE was 0.00823 for T+L+R, 0.00649 for T alone, 0.01737 for L alone and 0.01888 for L+R (30 realizations per setting). Trial-to-trial variability and the geometry of the particular segment matter when comparing close results. For each sign at 5 px, short peripheral and radial configurations hit a boundary in 30/30 trials, and central lines in 29/30. For barrel distortion in these three configurations, median corrected held-out coordinate RMSE was 44.03–44.20 native px, compared with 14.83–15.03 before correction. Across all 976 C cases there were 246 boundary estimates and two flat cases. Boundary estimates remain in the statistics. The two flat cases have no finite coefficient or estimated-coordinate metrics, and their counts are retained.

In two noisy radial-line examples (C-3144 and C-3632), $Q$ minimized at $+1/4$, while $Q_{\mathrm{shape}}$ minimized at $-1/4$. The objectives favor different boundary scales in these examples, despite describing the same landmark. The full profiles and summarized geometry comparisons are available in the [machine-readable outputs](README.md#outputs).

![Objective profiles for peripheral, central, and radial landmarks](figures/identifiability_profiles.png)

### 7.3 Fixed-center sensitivity (D)

| True $k$ | Center displacement | Estimated $k$ | Held-out coordinate RMSE, before → estimated (px) | Held-out straightness after (px) |
|---:|---|---:|---:|---:|
| $-1/10$ | $+5\%$ width | −0.09954 | 17.72 → 6.78 | 0.41 |
| $-1/10$ | $+5\%$ height | −0.11087 | 11.47 → 4.23 | 1.07 |
| $+1/10$ | $+5\%$ width | +0.09997 | 19.93 → 6.97 | 0.44 |
| $+1/10$ | $+5\%$ height | +0.11097 | 12.46 → 4.27 | 1.11 |

The 5% offsets are $1014/5$ px horizontally and 152 px vertically. For the positive $k$ horizontal case, the coefficient error is only $3.20\times10^{-5}$ and the held-out line residual is 0.44 px, yet point locations miss their true positions by 6.97 px RMS. The oracle with the true center restored held-out coordinates to better than $10^{-11}$ px in the tested cases. The two objectives differed by at most 0.00406 in $k$ among the D cases.

![Center displacement and residual errors](figures/center_sensitivity.png)

### 7.4 Polynomial generator mismatch (E)

| Radial shift at $r_u=3/4$ (px) | Fitted division $k$ | Held-out coordinate RMSE, before → estimated (px) | Held-out straightness, before → estimated (px) |
|---:|---:|---:|---:|
| −137.91 | −0.15572 | 17.62 → 2.54 | 2.64 → 0.33 |
| −50.63 | −0.05068 | 6.47 → 0.31 | 0.96 → 0.04 |
| +56.68 | +0.04926 | 7.24 → 0.35 | 1.07 → 0.05 |
| +194.91 | +0.14273 | 24.91 → 3.70 | 3.66 → 0.47 |

The moderate tests show coherent residual displacement that varies with position, even when fitted landmarks have subpixel straightness. Estimated $k$ is a coefficient of the fitted division model. The reference shift defines the matching experiment, with no coefficient error relative to polynomial $a$.

![Spatial coordinate residuals under polynomial mismatch](figures/model_mismatch.png)

### 7.5 Raster recovery (F)

| Case | $\widehat k$ | Estimated valid (%) | Common valid (%) | Intensity RMSE distorted → estimated → oracle | Held-out coordinate RMSE estimated / oracle (native px) |
|---|---:|---:|---:|---:|---:|
| Barrel $1014\times760$ | −0.10099 | 99.65 | 88.45 | 0.14124 → 0.03049 → 0.02962 | 1.51 / 1.51 |
| Pincushion $1014\times760$ | +0.10043 | 87.72 | 87.72 | 0.14823 → 0.02671 → 0.02649 | 1.47 / 1.48 |
| Barrel $4056\times3040$ | −0.10054 | 99.94 | 88.59 | 0.14521 → 0.01654 → 0.01455 | 1.41 / 1.42 |

The native barrel correction retained more of the output than the valid region of the simulated distorted raster, as the correction expands the valid central part of the source. The common mask is used only for comparing intensity scores across the three states. A true-parameter oracle can retain intensity residuals from two rounds of bilinear resampling. In a few point samples the estimated parameter slightly improves over the oracle because both are evaluated on noisy observations and the parameter error can partially offset the point noise. The native estimated correction had a theoretical unit-disk scale range of 1 to 1.3603. Image masks measure raster coverage only.

![Synthetic raster for both signs of distortion](figures/raster_comparison.png)

## 8. Discussion and limitations

The estimates are well constrained when long off-center landmarks provide measurable bowing. The failure controls show how geometry, noise and model error can affect the result. Apparent straightness can improve while coordinate accuracy remains limited by the center assumption or the radial model. Double interpolation and finite support affect intensity even under perfect coordinate knowledge. The experiments do not quantify lens decentering, tangential distortion, focus changes, true structural deflection, acquisition transforms or noise levels specific to PiCam 27. Stage 1 draws no inference about the physical area of the slope.

The 12 internal tests cover analytic versus independent Brent forward coordinates, both compositions, finite-difference derivatives, monotonicity, sign and the circle constraint, TLS against SVD, flat and boundary profiles, and bilinear mask behavior. The tested noisy distributions are conditional on the selected simulated geometry and noise levels.

**Internal recommendation: READY WITH LIMITATIONS.** The noiseless accuracy and held-out validation justify evaluating the method on the four PiCam 27 frames after independent review. The center sensitivity and conditioning findings define diagnostics for that evaluation.

## 9. Stage 2 protocol for PiCam 27

1. Use P01 (2022-11-03), P02 (2023-04-10), P03 (2023-08-05) and P04 (2024-01-01). Verify native dimensions and the source file identities against the [Stage 0 catalog](../Stage_0_Data_Audit/candidate_test_set.csv). Keep native top-left pixel coordinates.
2. Start with the Stage 0 search windows T $x=240$–3750, $y=195$–325, L $x=0$–220, $y=540$–2780 and R $x=3550$–3920, $y=540$–2780. In each window record which physical metal edge is selected and mask fittings, joints, glare, shadows, wires and occlusions. Use the same edge on every date when visible. Keep the annotated ROI and exclusions.
3. Sample along the length of the selected member and locate the dominant gradient across it (vertical scan for T, horizontal scan for L/R as a first pass). Keep the expected gradient polarity and restrict the search to the selected edge. Where neighboring gradient samples are well defined, use a local quadratic fit about the peak for subpixel localization. Record spacing, thresholds and rejected spans. Overlay the points at native coordinates and verify that each follows the chosen edge before fitting.
4. Use a CSV with ``image_id,width,height,line_id,edge_id,x_px,y_px,role,exclusion_id``. Keep a companion table with ``image_id,line_id,edge_id,roi_x0,roi_x1,roi_y0,roi_y1,span_start_px,span_end_px,reason``. Record the assignment to training or validation before computing the coefficient.
5. Fit each date independently and inspect $Q$, $Q_{\mathrm{shape}}$, local curvature, boundary flags, line residuals and masks. Assess repeatability across dates, including a three-date fit with the fourth held out and leave-one-line-out checks within dates. Compare against identity, and test small predetermined changes to center and landmark selections. Review residuals along the line and their systematic curvature, and inspect the corrected overlays on the fixed grid. Report both per-date and pooled results before considering a single camera coefficient.
6. On real frames report holdout straightness, residual structure, repeatability, sensitivity and valid coverage. The ideal real-frame coordinates and structural tolerances are unknown, so the absolute coordinate RMSE measured in simulation is unavailable.

## 10. Course connections and references

| OPTI 637 material | Connection |
|---|---|
| Lecture 3 | Euclidean norms and inner products define normalized coordinates and the orthogonal TLS residual. |
| Lecture 4 | Fixed-$k$ linear imaging operator and the distinction between its inverse and a coordinate inverse. |
| Lectures 5–6 | Eigenanalysis of the scatter matrix, TLS/SVD cross-check, stability and the continuous-to-discrete operator. |
| Lectures 7–8 | Continuous image representation and discrete sampling/interpolation. |
| Lecture 10 | Covariance of the localization error and its first-order propagation. |
| Lectures 13–14 | Optimization-based inverse problems, least-squares loss and elimination of nuisance parameters. |
| Lectures 16–17 | Feasible interval, endpoint checks and the distinction between local and global optimality. |

The local OPTI 637 final-project handout requests an imaging model, forward or inverse formulation, computational methods, quantitative experiments and a discussion of limitations, plus simulation code and data. This report and its supplementary files address the Stage 1 portions of those requirements.

1. A. W. Fitzgibbon. “Simultaneous Linear Estimation of Multiple View Geometry and Lens Distortion.” CVPR, 2001. [Oxford VGG entry](https://www.robots.ox.ac.uk/~vgg/publications/2001/Fitzgibbon01b/) · [DOI](https://doi.org/10.1109/CVPR.2001.990465).
2. F. Devernay and O. Faugeras. “Straight lines have to be straight.” *Machine Vision and Applications* 13, 14–24, 2001. [DOI](https://doi.org/10.1007/PL00013269).
3. H. H. Barrett and K. J. Myers. *Foundations of Image Science*. Wiley, 2004, ISBN 9780471153009. Chapters 1, 7, 8 and 15 cover linear algebra, deterministic imaging models, random vectors and inverse problems. Wiley lists its hardcover release in October 2003 and library catalogs date the same ISBN 2004. [Wiley](https://www.wiley.com/en-us/foundations-of-image-science-p-9780471153009) · [University of Michigan catalog copy](https://books.google.com/books?id=pHBTAAAAMAAJ).
4. W. Zhou. OPTI 637 lecture notes and Fall 2026 final-project handout, University of Arizona. Local course copies consulted for the topics above.
