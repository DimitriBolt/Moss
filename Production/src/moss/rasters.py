"""Bilinear backward sampling with explicit footprint validity."""

from dataclasses import dataclass
from numbers import Integral

import numpy as np

from .geometry import Frame, ROUND_OFF, coordinates, distort_with_mask, radius2, undistort


def bilinear(source, pixels, valid):
    """Sample scalar values at (x,y); invalid nonzero-weight taps return NaN."""
    source = np.asarray(source)
    if source.ndim != 2 or source.dtype.kind not in "fiu" or not all(source.shape):
        raise ValueError("Expected a nonempty real scalar raster")
    pixels = coordinates(pixels)
    valid = np.asarray(valid)
    if valid.dtype != bool or valid.shape != pixels.shape[:-1]:
        raise ValueError("Expected a boolean validity flag per point")
    h, w = source.shape
    tol = ROUND_OFF * max(h, w)
    valid = valid & np.all((pixels >= -tol) & (pixels <= np.array([w-1,h-1]) + tol), axis=-1)
    x, y = np.moveaxis(pixels, -1, 0)
    x = np.clip(x, 0, w-1)
    y = np.clip(y, 0, h-1)
    left, top = x.astype(int), y.astype(int)
    right, bottom = np.minimum(left + 1, w-1), np.minimum(top + 1, h-1)
    dx, dy = x-left, y-top
    values = np.zeros(x.shape)
    valid = valid.copy()
    for row, col, weight in (
        (top, left, (1-dx)*(1-dy)), (top, right, dx*(1-dy)),
        (bottom, left, (1-dx)*dy), (bottom, right, dx*dy),
    ):
        sample = source[row, col]
        finite = np.isfinite(sample)
        valid &= finite | (weight == 0)
        values += weight * np.where(finite, sample, 0)
    return np.where(valid, values, np.nan), valid


@dataclass(frozen=True)
class Grid:
    """Ideal pixel centers: origin + (column,row)*step in source pixel units."""
    width: int
    height: int
    origin: tuple[float, float] = (0, 0)
    step: tuple[float, float] = (1, 1)

    def __post_init__(self):
        if not all(isinstance(n, Integral) and n > 0 for n in (self.width, self.height)):
            raise ValueError("Grid dimensions must be positive integers")
        for pair in (self.origin, self.step):
            if coordinates(pair).shape != (2,):
                raise ValueError("Grid origin and step each need two coordinates")
        if np.any(np.asarray(self.step) <= 0):
            raise ValueError("Expected positive pixel spacing")


def sampling_map(frame: Frame, grid: Grid, k: float, start: int, stop: int, *, correct=True):
    """Return source (x,y) pixel centers and footprint validity for output rows [start,stop)."""
    if not all(isinstance(i, Integral) and not isinstance(i, bool) for i in (start, stop)):
        raise ValueError("Output row indices must be integers")
    if not 0 <= start < stop <= grid.height:
        raise ValueError("Invalid output row interval")
    x, y = np.meshgrid(np.arange(grid.width), np.arange(start, stop))
    points = frame.normalize(grid.origin + np.stack((x, y), axis=-1) * grid.step)
    if correct:
        mapped, valid = distort_with_mask(points, k)
    else:
        valid = radius2(points) <= 1 + ROUND_OFF
        mapped = undistort(np.where(valid[..., None], points, 0), k)
    pixels = frame.pixels(mapped)
    rounded = np.rint(pixels)
    pixels = np.where(abs(pixels-rounded) <= 8*np.spacing(max(frame.width, frame.height)),
                      rounded, pixels)
    return pixels, valid & frame.contains(pixels)


def remap(source, frame: Frame, k: float, *, correct=True, grid=None, stripe_rows=128):
    """Correct or simulate a scalar raster or RGB8; return output and boolean validity."""
    source = np.asarray(source)
    rgb = source.ndim == 3 and source.shape[-1] == 3 and source.dtype == np.uint8
    if not rgb and not (source.ndim == 2 and source.dtype.kind in "fiu"):
        raise ValueError("Expected a real scalar raster or RGB8")
    if source.shape[:2] != (frame.height, frame.width):
        raise ValueError("Source dimensions differ from frame")
    if source.dtype.kind == "f" and source.dtype.itemsize > np.dtype(np.float32).itemsize:
        limit = np.finfo(np.float32).max
        if np.any(np.isfinite(source) & (np.abs(source) > limit)):
            raise ValueError("Finite scalar samples must lie within the float32 range")
    if not isinstance(stripe_rows, Integral) or stripe_rows < 1:
        raise ValueError("stripe_rows must be a positive integer")
    if grid is None:
        grid = Grid(frame.width, frame.height)
    shape = (grid.height, grid.width)
    output = np.empty((*shape, 3), np.uint8) if rgb else np.empty(shape, np.float32)
    mask = np.empty(shape, bool)
    for start in range(0, grid.height, stripe_rows):
        stop = min(start + stripe_rows, grid.height)
        pixels, footprint = sampling_map(frame, grid, k, start, stop, correct=correct)
        if rgb:
            for channel in range(3):
                values, _ = bilinear(source[..., channel], pixels, footprint)
                output[start:stop, :, channel] = np.rint(np.where(footprint, values, 0))
            mask[start:stop] = footprint
        else:
            output[start:stop], mask[start:stop] = bilinear(source, pixels, footprint)
    return output, mask
