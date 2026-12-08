# Questions and answers

1. **Why choose the division model?**

   One parameter captures the dominant radial bowing visible in long edges. Its analytical inverse also gives a direct lookup for backward image sampling.

2. **Why estimate a single coefficient?**

   Four dates repeat the same three physical edge types. A scalar fit is transparent, and held-out dates directly test whether it captures useful common structure.

3. **Why use the geometric center?**

   It is fixed by the image dimensions and makes the corner radius one. Center shifts were tested separately. They characterize sensitivity to plausible choices of center.

4. **Why is the forward model linear for fixed geometry?**

   Evaluation at a prescribed coordinate preserves linear combinations. Sampling and the four fixed bilinear weights do too, on the fixed valid region.

5. **Why is fitting the coefficient nonlinear?**

   Each warped point has a denominator involving the unknown coefficient. Changing it alters the points, the scatter matrices, and the fitted lines.

6. **Why use TLS?**

   TLS uses perpendicular residuals without favoring either coordinate axis. This gives a common definition of straightness for the upper, left and right edges.

7. **Where does the analytical inverse come from?**

   Set the ideal radius equal to the distorted radius divided by one plus the coefficient times radius squared. Rearrange as a quadratic, choose the root continuous at zero distortion, and rationalize it.

8. **Is the transformation invertible?**

   The continuous radial map preserves direction and its radial derivative is positive over the specified source domain. Finite-grid resampling can mix intensities and trim source positions.

9. **Do straighter edges mean accurate coordinates?**

   The TLS residual measures distance to a refitted line. A displaced line can still have a very small residual. The synthetic shifted-center example gives 0.44 pixels of straightness error and 6.97 pixels of coordinate error to ground truth.

10. **What if a landmark passes through the center?**

    All its points remain on that same line, so noiseless straightness supplies no information about the coefficient.

11. **Why are the left-edge errors larger?**

    The edge has staining and interruptions. These can change the apparent gradient peak. Departures of the physical edge or the lens from the assumptions are also plausible explanations.

12. **How did you validate on unseen dates?**

    I fitted the coefficient on all groups from three dates, then scored the fourth date under the resulting map. The selected structures and extraction protocol stay fixed.

13. **How can all output pixels be valid while source coverage decreases?**

    Validity starts from the output and asks whether it can sample the source. Coverage starts from the source and asks whether each source center maps inside the output. A radial expansion can fill the output and send some source margins past its edge.

14. **Is the coefficient a physical lens parameter?**

    It is an effective coefficient of the chosen model, normalization, center, and landmarks. Physical calibration would use independent geometric reference data.

15. **Can this be used to measure physical moss area?**

    Within the retained field of view, the corrected images can support a later analysis. Physical area also requires a map from corrected image coordinates to the slope and identification of the moss patches.

16. **How does this connect to OPTI 637?**

    It applies continuous-to-discrete modeling, linearity at fixed geometry, eigenanalysis in total least squares, and bounded optimization for the inverse problem. The synthetic and held-out experiments evaluate distinct aspects of the result.

17. **What does the Jacobian tell you?**

   For radius $r$, the tangential stretch is $1/(1+kr^2)$ and the radial stretch is $(1-kr^2)/(1+kr^2)^2$. Both are positive on the normalized source disk for $\lvert k\rvert\le1/4$. The map preserves orientation and the radial order of points.

18. **Which quadratic root is physical?**

   Choose the root that stays finite and returns the input when the distortion goes to zero. Rationalization gives $r=2t/(1+\sqrt{1-4kt^2})$ for corrected radius $t$. It also gives $r=0$ at the center.

19. **What exactly is minimized in the three panels?**

   For each coefficient, refit the TLS line for every group. Square its perpendicular distances, average within the group, and add the group means. The small plot inside each fitted panel magnifies the top group’s normal offsets.

20. **Why is the oracle image still imperfect?**

   The oracle uses the generating coefficient. Both distortion and correction interpolate sampled intensities. Even exact continuous coordinates cannot restore every original sample after two interpolations. The oracle intensity RMSE is 0.01455 on the common mask.

21. **Why does perspective matter if the corrected edges are straight?**

   Perspective can keep a physical edge straight while changing position, scale and apparent area. Measuring square meters requires independent references on the slope and a map from corrected pixels to surface coordinates.
