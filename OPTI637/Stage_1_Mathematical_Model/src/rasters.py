"""Bilinear backward sampling with explicit footprint validity."""

import numpy as np

from .geometry import distort_with_mask, undistort


def bilinear(source, pixels, valid):
    h, w = source.shape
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


def remap(source, frame, k, *, correct):
    """Use D to correct an image and U to simulate a distorted image."""
    if source.shape != (frame.height, frame.width):
        raise ValueError("The source and output must have the same fixed shape")
    output = np.empty(source.shape, dtype=np.float32)
    mask = np.empty(source.shape, dtype=bool)
    for start in range(0, frame.height, 128):
        stop = min(start + 128, frame.height)
        x, y = np.meshgrid(np.arange(frame.width), np.arange(start, stop))
        normalized = frame.normalize(np.stack([x, y], axis=-1))
        if correct:
            mapped, valid = distort_with_mask(normalized, k)
        else:
            mapped = undistort(normalized, k)
            valid = np.ones(x.shape, dtype=bool)
        pixels = frame.pixels(mapped)
        # Snap exact pixel centers lost to roundoff (critical for identity and masks).
        rounded = np.rint(pixels)
        pixels = np.where(np.abs(pixels - rounded) <= 8*np.spacing(max(source.shape)),
                          rounded, pixels)
        output[start:stop], mask[start:stop] = bilinear(source, pixels,
                                                        valid & frame.contains(pixels))
    return output, mask
