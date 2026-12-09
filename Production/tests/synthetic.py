"""Synthetic landmark geometry and independent forward point generation."""

import numpy as np
from scipy.optimize import brentq

from moss.geometry import Frame, validate_k

NATIVE = Frame(4056, 3040)
POINTS_PER_LINE = 61
TRAIN = ("T", "L", "R")
HELD = ("H1", "H2")
ENDPOINTS = {
    "T": ((450, 435), (3550, 470)),
    "L": ((540, 730), (585, 2370)),
    "R": ((3465, 690), (3500, 2360)),
    "H1": ((820, 1200), (3080, 2020)),
    "H2": ((920, 2430), (2950, 1730)),
    "radial": ((1060, 1036), (2995, 2003)),
    "innerT": ((1660, 1320), (2350, 1300)),
    "innerL": ((1730, 1330), (1740, 1740)),
    "innerR": ((2240, 1350), (2295, 1720)),
}
CONFIGURATIONS = {
    "TLR": TRAIN, "TL": TRAIN[:2], "LR": TRAIN[1:], "T": ("T",), "L": ("L",),
    "radial": ("radial",), "short": ("shortT", "shortL", "shortR"),
    "inner": ("innerT", "innerL", "innerR"),
}


def landmarks():
    lines = {name: np.linspace(*endpoints, POINTS_PER_LINE)
             for name, endpoints in ENDPOINTS.items()}
    for name in TRAIN:
        a, b = lines[name][[0, -1]]
        direction = b - a
        midpoint = (a + b) / 2
        lines[f"short{name}"] = np.linspace(midpoint - direction / 12,
                                          midpoint + direction / 12, POINTS_PER_LINE)
    return lines


def numerical_forward(points, k):
    """Solve the cross-multiplied scalar quadratic by Brent on the physical disk."""
    validate_k(k)
    points = np.asarray(points, dtype=float)
    ideal = np.linalg.norm(points, axis=-1)
    distorted = np.empty_like(ideal)
    for index, r in np.ndenumerate(ideal):
        distorted[index] = brentq(lambda d: d - r*(1 + k*d*d), 0, 1, xtol=5e-15)
    factors = np.divide(distorted, ideal, out=np.ones_like(ideal), where=ideal != 0)
    return points * factors[..., None]


def generate(ideal, coefficient, true_frame=NATIVE, *, polynomial=False):
    observed = {}
    for name, pixels in ideal.items():
        u = true_frame.normalize(pixels)
        if polynomial:
            # On r <= 1 both tangential and radial factors must remain positive.
            if coefficient <= -1/3 or np.any(np.linalg.norm(u, axis=-1) > 1):
                raise ValueError("Polynomial generator outside its certified domain")
            d = u * (1 + coefficient * np.sum(u*u, axis=-1, keepdims=True))
        else:
            d = numerical_forward(u, coefficient)
        observed[name] = true_frame.pixels(d)
        if not np.all(NATIVE.contains(observed[name])):
            raise ValueError(f"Generated landmark {name} crosses a frame boundary")
    return observed
