# Presentation script

**Dimitri Bolt · OPTI 637 · University of Arizona**
Ten minutes including pointing and pauses. Five minutes for questions follow.

## 1. Research question · 0:30

Look at the metal frame around this basalt slope at Biosphere 2. We want to track how moss spreads across the surface. My question is about the camera. Can we use these edges to find one radial distortion coefficient that works for photographs taken on different dates?

## 2. Why image geometry matters · 1:15

Start with the square grid. Barrel and pincushion distortion bend it in opposite ways. Both are radial. Tangential distortion bends it unevenly. Perspective changes the apparent shape of a square but keeps its sides straight.

We have photographs, their dimensions, and metal edges that we assume are straight. We lack the focal length, the other camera settings, the true distortion center, and the processing history. That makes a full calibration difficult. In this project, I focus on radial lens distortion. Other geometric effects, such as tangential distortion and perspective deformation, will be considered in future work.

## 3. Radial distortion · 0:50

Follow one orange arrow. The point moves along a ray through the center. Now follow the solid edge from end to end. Its points move by different amounts, so it bends. The dashed line goes through the center and stays straight. Long edges near the margins give us the visible bend we need to estimate the coefficient.

## 4. From geometry to pixels · 1:05

I measure position from the image center and scale it so the corners have radius one. The left map corrects a landmark. If I push pixels forward and round their positions, two can land together while another location stays empty. Look at the circled output.

Instead, I start at each output pixel. The right map tells me where to read the input. I interpolate between neighboring samples. In the course model, H combines geometry and sampling, and eta represents measurement error. For fixed geometry, the model is linear in intensity.

## 5. Distortion estimation algorithm · 1:25

The key idea of my method is to estimate the distortion coefficient using structural elements that are assumed to be physically straight. For each candidate coefficient, I correct the landmark coordinates, fit straight lines using Total Least Squares, and calculate the remaining straightness error. The optimal coefficient minimizes this error. Finally, I use the estimated coefficient to correct the entire image.

In the photographs, I mark guides and gaps by hand. Code finds gradient peaks and refines their positions to subpixel precision. Follow the top, left and right edges from A to C. In the small boxes, watch the orange distances shrink. I square them, average within each edge on each date, and sum those averages.

## 6. Synthetic validation · 1:10

Since the true undistorted geometry of the Biosphere 2 photographs is unknown, we cannot directly measure the accuracy of the reconstruction. Therefore, I first conducted controlled synthetic experiments with known ground truth and known distortion parameters.

I distorted the original on the left. The estimator used noisy landmarks without seeing the true coefficient. Compare the reconstruction on the right with the original. On the common valid region, intensity error fell by about eighty-nine percent. Using the true coefficient gave a slightly smaller error.

## 7. Real photograph: before and after · 1:20

This PiCam photograph was taken on January first, twenty twenty-four. Here it is before and after correction. Follow the lower rim of the upper beam in the two enlarged strips. The cyan dots are the same samples. The orange line is fitted separately in each view. On the right, the dots follow the line more closely. The frame size stays fixed, so some source pixels near the margins move outside it. Every output pixel still has a source to read.

## 8. Validation and limitations · 1:30

Each row holds out one date. I fit the coefficient on the other three and score the edges on the date marked Test. Each pair of bars shows that date before and after correction. Straightness error fell by about eighty-one to eighty-three percent. The pooled coefficient is about minus zero point one six four. With all twelve groups pooled, it fell from about seventeen point seven to three point two pixels.

These are repeat views from one camera. The true center is unknown, and the left edge has the largest residuals. A straighter line can still be in the wrong place.

## 9. Conclusion and future work · 0:55

One coefficient straightened the frame across four dates. Next we need to study the remaining geometric effects and map image positions onto the slope. Then we can identify moss patches and estimate their physical area within the retained field of view. Thank you.
