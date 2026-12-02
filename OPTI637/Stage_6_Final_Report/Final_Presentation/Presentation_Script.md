# Presentation script

**Dimitri Bolt · OPTI 637 · December 8, 2026**

**Planned duration** 10 minutes, including pauses to point to figures. The Q&A follows.

## 1. Research question · 0:30

My project asks whether one number can straighten metal edges in photographs from the same camera on different dates. These images come from the Landscape Evolution Observatory at Biosphere 2. Below, I explain how the distortion model works, how I estimated its coefficient, and how I tested the correction on dates left out of the fit.

## 2. Why the geometry matters · 0:55

Biosphere 2 has three experimental hillslopes filled with crushed basalt. Fixed cameras photograph the evolving surface. One long-term goal is to track how moss spreads across that surface. To do that quantitatively, we eventually need to connect positions in the photographs to positions on the slope.

Here, the metal structure around the slope gives us a reference. In perspective projection, a straight spatial edge should appear as a straight line. Some long frame edges are visibly bowed. My question starts with that observable feature. Can we use the edges themselves to estimate a radial correction that works across dates?

## 3. What radial distortion does · 0:55

In the diagram, both panels show the same two lines. Follow the teal line from left to right. The line bows after the distortion. The dashed line passes through the center and stays straight. Each point moves inward or outward along its own ray. Because that direction is preserved, points on a line through the center remain on the same line for any coefficient in the model.

That explains why landmark selection matters. Long edges away from the center can show a visible change in curvature across their length. An edge through the center cannot provide that signal by itself.

## 4. From geometry to pixels · 1:15

First I subtract the geometric center of the image and use the same normalization scale in both directions. In these coordinates the image corners have radius one. The map on the left, U, takes a detected point from distorted coordinates to corrected coordinates. The map on the right, D, sends a position the other way. It comes from solving a quadratic for the radius and choosing the branch that gives the identity at zero distortion.

To fill a corrected image, I start at each desired output pixel. I use D to find where that pixel came from and interpolate four neighboring input samples. For a fixed coefficient, the locations and weights are fixed. The forward operator is linear in intensity. The coefficient changes the locations nonlinearly.

## 5. How I estimate the coefficient · 1:15

In each photograph I use the upper, left and right metal edges. I choose guides and gaps by hand. Code finds local gradient peaks and refines each position to subpixel precision.

For a trial coefficient, I move all the points and fit a line to each group. Each group represents one edge on one date. Total least squares measures distance perpendicular to the line, so it works for the upper and side edges in the same way. The smallest eigenvalue of the centered scatter matrix gives the mean squared distance. Adding those errors gives equal influence to each group, even when their point counts differ. I search a grid of coefficients, refine the candidate minima, and check the endpoints.

## 6. Synthetic image with known ground truth · 1:00

Before testing the real photographs, I distorted a synthetic pattern with a known coefficient. I estimated the coefficient from noisy synthetic edge points, then reconstructed the image. Look at the long line segments in the three panels. The corrected pattern recovers much of the original layout.

On the common valid region, the intensity error fell by about eighty-nine percent. Using the true coefficient gave a slightly smaller error. There is still some intensity error because distortion and correction both use interpolation. This test is possible because the original synthetic image is available at known coordinates.

## 7. Before and after on a real photo · 1:20

Here is the PiCam 27 photograph from January first, 2024. The original is on the left. The image on the right uses the single coefficient fitted across all four dates. The two views have the same pixel dimensions.

Now look at the two strips below. They follow the lower rim of the upper metal member in the same horizontal window. The cyan dots mark the same edge samples, and each orange line is fitted separately. The change is easiest to see by following the cyan points from the ends to the middle. The bowed pattern becomes much flatter. The image also illustrates the peripheral crop. As the map expands the margins, some source positions move beyond the fixed output rectangle.

## 8. Held-out evidence and limits · 1:45

Across all twelve date and edge groups, the pooled straightness error decreased from about seventeen point seven pixels to three point two. To test transfer, I set one date aside and fitted the coefficient on the other three. I then used the three edges on the held-out date only for scoring. I repeated this for every date. In the plot, the paired bars show error before and after that procedure. The reductions range from about eighty-one to eighty-three percent.

These are repeat views of the same metal structures from one camera. The left edge consistently has larger residuals. Sampling and coverage also answer different questions. Every output pixel can look up a valid source sample. About eighty-three percent of source centers land inside the chosen output canvas. The peripheral points can still contribute to the straightness score in coordinate space.

## 9. Conclusion · 1:05

A pooled coefficient near minus zero point one six four straightened the observed landmarks across the four dates. The result transfers in the held-out tests with the same camera and extraction protocol. The coefficient belongs to this model and the chosen center. For a practical application, I would keep track of which part of the original frame survives the warp, especially near the side edges.

This gives future moss analysis a geometrically more consistent image within the retained field of view. Measuring a physical area would also require independent information to map that part of the corrected image to the slope. Thank you.
