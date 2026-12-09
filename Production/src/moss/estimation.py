"""Equal-landmark TLS and a bounded scalar profile search."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize_scalar

from .geometry import LIMITS, radius2, undistort, validate_k

GRID_SIZE = 1001
FLAT_TOL = 1e-25


def scatter(points):
    """Centered point arrays and the axis components of their scatter matrices."""
    centered = points - points.mean(axis=-2, keepdims=True)
    x, y = np.moveaxis(centered, -1, 0)
    return x, y, np.mean(x*x, axis=-1), np.mean(x*y, axis=-1), np.mean(y*y, axis=-1)


def tls_variance(points, shape=False):
    x, y, xx, xy, yy = scatter(points)
    theta = np.arctan2(2 * xy, xx - yy) / 2
    residual = -np.sin(theta)[..., None] * x + np.cos(theta)[..., None] * y
    # Evaluate the residual directly to avoid cancellation in near-exact fits.
    value = np.mean(residual**2, axis=-1)
    return value / (xx + yy) if shape else value


@dataclass
class Fit:
    k: float
    cost: float
    success: bool
    boundary: bool
    flat: bool
    curvature: float
    grid: np.ndarray
    profile: np.ndarray


def minimize_profile(cost, grid, profile):
    if np.ptp(profile) <= FLAT_TOL:
        return Fit(np.nan, np.min(profile), False, False, True, 0.0, grid, profile)
    candidates = [(profile[0], grid[0], True), (profile[-1], grid[-1], True)]
    local = ((profile[1:-1] <= profile[:-2]) & (profile[1:-1] <= profile[2:])
             & ((profile[1:-1] < profile[:-2]) | (profile[1:-1] < profile[2:])))
    indices = list(np.flatnonzero(local) + 1)
    if profile[0] <= profile[1]:
        indices.append(0)
    if profile[-1] <= profile[-2]:
        indices.append(len(grid) - 1)
    for i in indices:
        left, right = grid[max(i-1, 0)], grid[min(i+1, len(grid)-1)]
        refined = minimize_scalar(cost, method="bounded", bounds=(left, right),
                                  options={"xatol": 1e-13})
        candidates.extend([(profile[i], grid[i], refined.success),
                           (refined.fun, refined.x, refined.success)])
    value, k, success = min(candidates, key=lambda item: item[0])
    boundary = k == grid[0] or k == grid[-1]
    step = min(grid[1] - grid[0], k - grid[0], grid[-1] - k)
    curvature = (cost(k-step) - 2*value + cost(k+step)) / step**2 if step > 1e-8 else np.nan
    return Fit(k, value, bool(success), bool(boundary), False, curvature, grid, profile)


def estimate(observations_px, frame, limits=LIMITS, *, compare_shape=False):
    """Fit from pixel points grouped by landmark. Each group may have its own size."""
    lo, hi = limits
    validate_k(lo)
    validate_k(hi)
    if lo >= hi or not observations_px:
        raise ValueError("Expected a nonempty landmark mapping and an increasing interval")
    grid = np.linspace(lo, hi, GRID_SIZE)
    points = [frame.normalize(line) for line in observations_px.values()]
    for pixels, line in zip(observations_px.values(), points, strict=True):
        if line.ndim != 2 or len(line) < 3 or len(np.unique(line, axis=0)) < 3:
            raise ValueError("Each landmark needs at least three distinct points")
        if not np.all(frame.contains(np.asarray(pixels))):
            raise ValueError("Observations must lie within the frame")
        undistort(line, 0)
    squared = [radius2(line) for line in points]

    def evaluate(k, shape):
        k = np.asarray(k)
        return sum(tls_variance(line / (1 + k[..., None, None] * r2[:, None]), shape)
                   for line, r2 in zip(points, squared, strict=True))

    fit = minimize_profile(lambda k: evaluate(k, False), grid, evaluate(grid, False))
    shape_fit = None
    if compare_shape:
        shape_fit = minimize_profile(lambda k: evaluate(k, True), grid, evaluate(grid, True))
    return fit, shape_fit
