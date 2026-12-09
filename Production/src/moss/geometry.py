"""Division model in isotropic coordinates, with the distorted domain r <= 1."""

from dataclasses import dataclass
from math import hypot
from numbers import Integral, Real

import numpy as np

LIMITS = (-1 / 4, 1 / 4)
ROUND_OFF = 64 * np.finfo(float).eps


@dataclass(frozen=True)
class Frame:
    width: int
    height: int
    center: tuple[float, float] | None = None

    def __post_init__(self):
        if not all(isinstance(n, Integral) for n in (self.width, self.height)):
            raise ValueError("Frame dimensions must be integers")
        if self.width < 2 or self.height < 2:
            raise ValueError("A frame needs at least two pixels along each axis")
        if self.center is not None and (
            np.shape(self.center) != (2,) or not np.all(np.isfinite(self.center))
        ):
            raise ValueError("Center must have two finite pixel coordinates")

    @property
    def origin(self):
        if self.center is not None:
            return np.asarray(self.center, dtype=float)
        return np.array([(self.width - 1) / 2, (self.height - 1) / 2])

    @property
    def scale(self):
        return hypot(self.width - 1, self.height - 1) / 2

    def normalize(self, pixels):
        return (coordinates(pixels) - self.origin) / self.scale

    def pixels(self, normalized):
        return self.origin + self.scale * coordinates(normalized)

    def contains(self, pixels):
        pixels = coordinates(pixels)
        last = np.array([self.width - 1, self.height - 1])
        tolerance = ROUND_OFF * max(self.width, self.height)
        return np.all((pixels >= -tolerance) & (pixels <= last + tolerance), axis=-1)


def coordinates(points):
    if np.asarray(points).dtype.kind not in "fiu":
        raise ValueError("Expected real coordinates")
    points = np.asarray(points, dtype=float)
    if points.shape[-1:] != (2,) or not np.all(np.isfinite(points)):
        raise ValueError("Expected finite points with final axis of size two")
    return points


def validate_k(k):
    if not isinstance(k, Real) or isinstance(k, bool) or not LIMITS[0] <= k <= LIMITS[1]:
        raise ValueError("Coefficient outside the certified interval")


def radius2(points):
    return np.sum(points * points, axis=-1)


def undistort(points, k):
    """U: measured distorted coordinates -> ideal coordinates."""
    validate_k(k)
    points = coordinates(points)
    squared = radius2(points)
    if np.any(squared > 1 + ROUND_OFF):
        raise ValueError("Distorted coordinates outside the unit disk")
    return points / (1 + k * squared)[..., None]


def distort_with_mask(points, k):
    """D on the image of the unit disk, with a validity mask for raster use."""
    validate_k(k)
    points = coordinates(points)
    squared = radius2(points)
    discriminant = 1 - 4 * k * squared
    valid = (discriminant >= 0) & (squared <= (1 / (1 + k))**2 + ROUND_OFF)
    factor = 2 / (1 + np.sqrt(np.where(valid, discriminant, 0)))
    mapped = points * factor[..., None]
    valid &= radius2(mapped) <= 1 + ROUND_OFF
    return mapped, valid


def distort(points, k):
    """D: ideal coordinates -> distorted coordinates on the physical branch."""
    mapped, valid = distort_with_mask(points, k)
    if not np.all(valid):
        raise ValueError("Ideal coordinates outside the image of the unit disk")
    return mapped


def jacobian(points, k):
    points = coordinates(points)
    undistort(points, k)  # Check the same domain as U.
    denominator = (1 + k * radius2(points))[..., None, None]
    outer = points[..., :, None] * points[..., None, :]
    return np.eye(2) / denominator - 2 * k * outer / denominator**2


def radial_derivative(radius, k):
    validate_k(k)
    radius = np.asarray(radius)
    if radius.dtype.kind not in "fiu" or not np.all((radius >= 0) & (radius <= np.sqrt(1 + ROUND_OFF))):
        raise ValueError("Radius outside the certified disk")
    t = k * radius.astype(float)**2
    return (1 - t) / (1 + t)**2


def eigenvalue_bounds(k):
    """Exact extrema on the certified unit disk, including its center."""
    validate_k(k)
    tangent = 1 / (1 + k)
    radial = radial_derivative(1, k)
    return {
        "tangent_min": min(1, tangent), "tangent_max": max(1, tangent),
        "radial_min": min(1, radial), "radial_max": max(1, radial),
        "scale_min": min(1, tangent, radial), "scale_max": max(1, tangent, radial),
    }


def local_scales(points, k):
    """Tangential and radial stretches of U, dimensionless, in that order."""
    points = coordinates(points)
    undistort(points, k)
    r2 = radius2(points)
    return 1 / (1 + k*r2), radial_derivative(np.sqrt(r2), k)
