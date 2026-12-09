"""Evaluate a fixed estimate against independent ideal coordinates."""

import numpy as np

from moss.estimation import tls_variance
from moss.geometry import eigenvalue_bounds, undistort


def aggregate(lines):
    return {
        "line_rmse_px": np.sqrt(np.mean([row["line_rmse_px"]**2 for row in lines])),
        "coord_rmse_px": np.sqrt(np.average([row["coord_rmse_px"]**2 for row in lines],
                                            weights=[row["points"] for row in lines])),
        "coord_max_px": max(row["coord_max_px"] for row in lines),
    }


def diagnostics(observed, ideal, train, held, frame, fit, oracle=None):
    rows = []
    summary = eigenvalue_bounds(fit.k) if np.isfinite(fit.k) else {}
    for group, names in (("training", train), ("held_out", held)):
        for state in ("before", "estimated", "oracle"):
            if state == "estimated" and not np.isfinite(fit.k):
                continue
            if state == "oracle" and oracle is None:
                continue
            batch = []
            for name in names:
                pixels = observed[name]
                if state == "estimated":
                    pixels = frame.pixels(undistort(frame.normalize(pixels), fit.k))
                if state == "oracle":
                    true_frame, k = oracle
                    pixels = true_frame.pixels(undistort(true_frame.normalize(pixels), k))
                errors = np.linalg.norm(pixels - ideal[name], axis=-1)
                batch.append({
                    "group": group, "state": state, "line": name, "points": len(pixels),
                    "line_rmse_px": np.sqrt(tls_variance(frame.normalize(pixels))) * frame.scale,
                    "coord_rmse_px": np.sqrt(np.mean(errors**2)),
                    "coord_max_px": np.max(errors),
                })
            rows.extend(batch)
            for key, value in aggregate(batch).items():
                summary[f"{group}_{state}_{key}"] = value
    return summary, rows
