# Presentation script

**Dimitri Bolt · OPTI 637 · University of Arizona**
Expanded rehearsal version: approximately 12 minutes 10 seconds including pointing and pauses. The official format remains ten minutes plus five minutes for questions; use a timed rehearsal to shorten if necessary.

## 1. Research question · 1:15

Biosphere 2 was originally built to study self-sustaining ecosystems for future space settlements, including possible settlements on the Moon and Mars.

Here, at the Landscape Evolution Observatory, or LEO, one major research question is how soil forms from initially barren crushed basalt. Basalt is also relevant to rocky materials on the Moon and Mars. Moss is one of the early colonizers. To monitor its spread, we need to measure the physical area covered by moss.

Several cameras collect images over time. A person can visually compensate for some geometric distortions in a single photograph, but manually correcting thousands of images is not practical. We need a mathematical correction operator that can process incoming images automatically.

My first step is to ask: can one radial distortion coefficient straighten the metal edges of this slope across different dates?

## 2. Why image geometry matters · 1:40

Start with the square grid. Barrel and pincushion distortion bend it in opposite ways. Both are radial. Tangential distortion bends it unevenly. Perspective changes the apparent shape of a square but keeps its sides straight.

Raw photographs are not yet suitable for reliable comparison of physical moss-covered areas. We need to account for these geometric effects. With complete camera calibration, geometric correction and mapping to a known slope would be much more straightforward.

But in our actual data we do not have a complete calibration:

- First, the precise camera position relative to the slope.
- Second, the precise camera orientation angles.
- Third, the focal length and other intrinsic camera parameters.
- Fourth, the true center of lens distortion.
- Fifth, the lens distortion coefficients.
- Finally, the complete history of previous image processing.

What we do have is photographs, their dimensions, and metal edges that we assume are physically straight. I use these edges to estimate radial distortion. Tangential distortion and perspective mapping remain future work.

## 3. Radial distortion · 0:50

Follow one orange arrow. The point moves along a ray through the center. Now follow the solid edge from end to end. Its points move by different amounts, so it bends. The dashed line goes through the center and stays straight. Long edges near the margins give us the visible bend we need to estimate the coefficient.

## 4. From geometry to pixels · 1:50

Let me define the notation. I measure position from the assumed image center and scale both axes so that the corners have radius one.

In the left formula, the two-dimensional vector x sub d is the position of a distorted point. The scalar k is the dimensionless radial distortion coefficient. The norm of x sub d is the distance from the center. The mapping U sub k sends this distorted coordinate to its corrected coordinate.

If I apply this mapping to every input pixel and round the positions, two pixels can land together while another output location stays empty. Look at the circled output.

Instead, in the right formula, the two-dimensional vector x sub u is a corrected output coordinate. The inverse mapping D sub k gives the corresponding distorted input coordinate. I use bilinear interpolation between neighboring input pixels to obtain its intensity.

The last equation is the forward imaging model from our course. The function f represents the ideal image intensity. The vector g contains measured pixel intensities. The continuous-to-discrete imaging operator H sub k combines geometric distortion and sampling. The vector eta represents measurement error.

For fixed k, operator H sub k is linear in intensity, but its dependence on k is nonlinear.

## 5. Distortion estimation algorithm · 1:25

The key idea of my method is to estimate the distortion coefficient using structural elements that are assumed to be physically straight. For each candidate coefficient, I correct the landmark coordinates, fit straight lines using Total Least Squares, and calculate the remaining straightness error. The optimal coefficient minimizes this error. Finally, I use the estimated coefficient to correct the entire image.

In the photographs, I mark guides and gaps by hand. Code finds gradient peaks and refines their positions to subpixel precision. Follow the top, left and right edges from A to C. In the small boxes, watch the orange distances shrink. I square them, average within each edge on each date, and sum those averages.

## 6. Synthetic validation · 1:10

Since the true undistorted geometry of the Biosphere 2 photographs is unknown, we cannot directly measure the accuracy of the reconstruction. Therefore, I first conducted controlled synthetic experiments with known ground truth and known distortion parameters.

I distorted the original on the left. The estimator used noisy landmarks without seeing the true coefficient. Compare the reconstruction on the right with the original. On the common valid region, intensity error fell by about eighty-nine percent. Using the true coefficient gave a slightly smaller error.

## 7. Real photograph: before and after · 1:20

This PiCam photograph was taken on January first, twenty twenty-four. Here it is before and after correction. Follow the lower rim of the upper beam in the two enlarged strips. The cyan dots are the same samples. The orange line is fitted separately in each view. On the right, the dots follow the line more closely. The frame size stays fixed, so some source pixels near the margins move outside it. Every output pixel still has a source to read.

## 8. Validation and limitations · 1:45

The previous slide shows a correction using the coefficient fitted to all four photographs. But does the coefficient also work on a photograph that was not used to estimate it?

Look at the first row of the table. P01 is the test photograph. I estimate the scalar coefficient using only P02, P03 and P04. Then I keep that coefficient fixed and correct the landmarks on P01. I fit new straight lines to its three corrected edges only to measure their residual error, not to change the coefficient.

I repeat this experiment for each of the four dates. Each pair of bars compares the original and corrected straightness error on the test photograph. The error decreases by about eighty-one to eighty-three percent in every case.

Separately, using all twelve edge groups to estimate one coefficient gives about minus zero point one six four. The pooled straightness error falls from about seventeen point seven to three point two pixels.

This supports the use of a shared coefficient for the same camera across the studied dates. It does not prove absolute coordinate accuracy. The true distortion center is unknown, the left edge has the largest residuals, and some peripheral source pixels are lost.

## 9. Conclusion and future work · 0:55

Point number one: completed. For PiCam 27, one shared radial distortion coefficient straightened the frame across four dates. All four held-out dates improved as well.

Point number two: our next step. We need to investigate the remaining lens and perspective effects and map image coordinates onto the slope using independent geometric references.

Point number three: our long-term goal. We can then identify moss patches and estimate their physical area within the retained field of view.

Thank you.
