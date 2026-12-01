"""Reproduce Experiments A–F without any external data."""

import argparse
import csv
import gzip
import io
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image

from src.estimation import estimate
from src.geometry import Frame, undistort
from src.metrics import diagnostics
from src.rasters import remap
from src.synthetic import CONFIGURATIONS, ENDPOINTS, HELD, NATIVE, TRAIN, generate, landmarks, numerical_forward
from .figures import make_figures

SEED = 6372026
REPLICATES = 100
COEFFICIENTS = (-1/5, -1/10, -1/20, 0, 1/20, 1/10, 1/5)
NOISE = (0, 1/2, 1, 2, 5)


def write_csv(path, rows):
    fields = list(dict.fromkeys(key for row in rows for key in row))
    if path.suffix == ".gz":
        # A fixed timestamp and an empty embedded filename make the output repeatable.
        with path.open("wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as zipped:
                with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as stream:
                    write_rows(stream, fields, rows)
    else:
        with path.open("w", encoding="utf-8", newline="") as stream:
            write_rows(stream, fields, rows)


def write_rows(stream, fields, rows):
    writer = csv.DictWriter(stream, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def run_trials():
    rng = np.random.default_rng(SEED)
    ideal = landmarks()
    trials, lines, profiles = [], [], []

    def trial(experiment, train, obs, sigma, replicate, label, oracle=None,
              coefficient=None, keep_profile=False, **settings):
        case_id = f"{experiment}-{len(trials)+1:04d}"
        kept = train + HELD
        noisy = {name: obs[name] + (rng.normal(0, sigma, obs[name].shape) if sigma else 0)
                 for name in kept}
        fit, shape = estimate({name: noisy[name] for name in train}, NATIVE,
                              compare_shape=keep_profile)
        summary, per_line = diagnostics(noisy, ideal, train, HELD, NATIVE, fit, oracle)
        delta = fit.k-coefficient if coefficient is not None and np.isfinite(fit.k) else None
        row = {
            "case_id": case_id, "experiment": experiment, "case": label, "replicate": replicate,
            "sigma_px": sigma, "k_true": coefficient, "k_hat": fit.k, "delta_k": delta,
            "abs_delta_k": abs(delta) if delta is not None else None,
            "relative_k_error": abs(delta/coefficient) if coefficient and delta is not None else None,
            "optimizer_success": fit.success, "boundary": fit.boundary, "flat": fit.flat,
            "profile_min": fit.cost, "profile_span": np.ptp(fit.profile),
            "q_curvature": fit.curvature, "shape_k_hat": shape.k if shape else None,
            "shape_minus_main": shape.k - fit.k if shape else None,
            "distorted_training_r_span": np.ptp(np.concatenate([
                np.linalg.norm(NATIVE.normalize(noisy[name]), axis=-1) for name in train])),
            **settings, **summary,
        }
        trials.append(row)
        lines.extend({"case_id": case_id, **line} for line in per_line)
        if keep_profile:
            profiles.extend({"case_id": case_id, "k": k, "q": q, "q_shape": q_shape}
                            for k, q, q_shape in zip(fit.grid, fit.profile, shape.profile, strict=True))
        return row

    for k in COEFFICIENTS:
        obs = generate(ideal, k)
        oracle = NATIVE, k
        trial("A", TRAIN, obs, 0, 0, f"k={k:+g}", oracle, k, True)
        for sigma in NOISE[1:]:
            for i in range(1, REPLICATES + 1):
                trial("B", TRAIN, obs, sigma, i, f"k={k:+g}", oracle, k,
                      keep_profile=(sigma == 5 and i == 1))

    for k in (-1/10, 1/10):
        obs = generate(ideal, k)
        for (name, train), sigma in product(CONFIGURATIONS.items(), (0, 1, 5)):
            for i in range(1 if sigma == 0 else 30):
                trial("C", train, obs, sigma, i, f"{name},k={k:+g}", (NATIVE, k), k,
                      keep_profile=(i == 0 and (sigma == 0 or sigma == 5)), configuration=name)

    for k in (-1/10, 1/10):
        for axis, percent in [("none", 0), *product(("x", "y"), (1, 2, 5))]:
            center = NATIVE.origin.copy()
            if axis != "none":
                index = 0 if axis == "x" else 1
                center[index] += percent/100 * (NATIVE.width, NATIVE.height)[index]
            true_frame = Frame(NATIVE.width, NATIVE.height, tuple(center))
            obs = generate(ideal, k, true_frame)
            trial("D", TRAIN, obs, 0, 0, f"{axis}{percent},k={k:+g}", (true_frame, k), k, True,
                  center_axis=axis, center_percent=percent,
                  center_dx_px=center[0]-NATIVE.origin[0], center_dy_px=center[1]-NATIVE.origin[1])

    residual_fields = []
    r_ref = 3/4
    for k in (-3/20, -1/20, 1/20, 3/20):

        matched_radius = numerical_forward([[r_ref, 0]], k)[0, 0]
        a = (matched_radius/r_ref-1)/r_ref**2
        obs = generate(ideal, a, polynomial=True)
        row = trial("E", TRAIN, obs, 0, 0, f"matched-k={k:+g}", keep_profile=True,
                    polynomial_a=a, reference_ideal_radius=r_ref, reference_division_k=k,
                    reference_displacement_px=(matched_radius-r_ref)*NATIVE.scale)

        for name in TRAIN + HELD:
            corrected = NATIVE.pixels(undistort(NATIVE.normalize(obs[name]), row["k_hat"]))
            errors = corrected - ideal[name]
            for xy, error in zip(ideal[name], errors, strict=True):
                residual_fields.append({
                    "case_id": row["case_id"], "line": name, "x_true_px": xy[0],
                    "y_true_px": xy[1], "dx_px": error[0], "dy_px": error[1],
                })
    return trials, lines, profiles, residual_fields


def aggregate_trials(trials):
    rows = []
    for experiment in ("B", "C"):
        cases = sorted({(x["k_true"], x.get("configuration", "TLR"), x["sigma_px"])
                        for x in trials if x["experiment"] == experiment})
        for k, config, sigma in cases:
            batch = [x for x in trials if x["experiment"] == experiment
                     and (x["k_true"], x.get("configuration", "TLR"), x["sigma_px"])
                     == (k, config, sigma)]
            # B uses A's same noiseless controls for its sigma=0 reference.
            rows.append(summarize(experiment, config, k, sigma, batch))
        if experiment == "B":
            for row in trials:
                if row["experiment"] == "A":
                    rows.append(summarize("B", "TLR", row["k_true"], 0, [row]))
    return rows


def summarize(experiment, config, k, sigma, batch):
    estimates = np.array([x["k_hat"] for x in batch])
    usable = np.isfinite(estimates)
    out = {
        "experiment": experiment, "configuration": config, "k_true": k, "sigma_px": sigma,
        "trials": len(batch), "finite_estimates": int(usable.sum()),
        "failures": sum(not x["optimizer_success"] for x in batch),
        "flat": sum(x["flat"] for x in batch), "boundary": sum(x["boundary"] for x in batch),
    }
    if np.any(usable):
        estimates = estimates[usable]
        errors = estimates-k
        out.update(bias=np.mean(errors),
                   sd=np.std(estimates, ddof=1) if len(estimates) > 1 else np.nan,
                   rmse=np.sqrt(np.mean(errors**2)),
                   q05=np.percentile(estimates, 5), q50=np.percentile(estimates, 50),
                   q95=np.percentile(estimates, 95))
    for group in ("training", "held_out"):
        for quantity in ("coord_rmse_px", "line_rmse_px"):
            before = [x[f"{group}_before_{quantity}"] for x in batch]
            after = [x[f"{group}_estimated_{quantity}"] for x in batch
                     if f"{group}_estimated_{quantity}" in x]
            out[f"{group}_before_{quantity}_median"] = np.median(before)
            if after:
                for q in (5, 50, 95):
                    out[f"{group}_estimated_{quantity}_q{q:02d}"] = np.percentile(after, q)
        out[f"{group}_coord_worse_than_identity"] = sum(
            x.get(f"{group}_estimated_coord_rmse_px", -np.inf) > x[f"{group}_before_coord_rmse_px"]
            for x in batch
        )
    return out


def phantom(frame):
    """Native landmark segments, a regular grid, and fine stripe/texture patches."""
    x, y = np.meshgrid(np.linspace(0, NATIVE.width-1, frame.width, dtype=np.float32),
                       np.linspace(0, NATIVE.height-1, frame.height, dtype=np.float32),
                       sparse=True)
    image = np.full((frame.height, frame.width), 1/8, dtype=np.float32)
    grid = ((np.abs((x+160) % 320-160) < 4) | (np.abs((y+160) % 320-160) < 4))
    image[grid] = 3/8
    striped = (x > 1000) & (x < 1740) & (y > 1600) & (y < 2120)
    image[striped] = np.broadcast_to(np.where(x % 22 < 11, 1/4, 3/4), image.shape)[striped]
    textured = (x > 2430) & (x < 3020) & (y > 880) & (y < 1370)
    image[textured] = (1/2 + np.sin(x/9)*np.cos(y/16)/4)[textured]
    for name in TRAIN + HELD:
        (ax, ay), (bx, by) = ENDPOINTS[name]
        dx, dy = bx-ax, by-ay
        along = ((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy)
        distance = abs((x-ax)*dy-(y-ay)*dx)/np.hypot(dx, dy)
        image[(along >= 0) & (along <= 1) & (distance < 7)] = 1 if name in TRAIN else 3/4
    return image


def save_rasters(out, case, arrays, common):
    for name, data in arrays.items():
        # Intensity zero is reserved for missing data in the published 8-bit previews.
        png = np.where(np.isfinite(data), 1 + np.rint(254*np.nan_to_num(data)), 0).astype(np.uint8)
        Image.fromarray(png).save(out / f"{case}_{name}.png", optimize=True)
    Image.fromarray(np.uint8(common)*255).save(out / f"{case}_common_mask.png", optimize=True)
    for name, data in arrays.items():
        if name != "original":
            Image.fromarray(np.uint8(np.isfinite(data))*255).save(
                out / f"{case}_{name}_mask.png", optimize=True)


def run_rasters(out):
    rng = np.random.default_rng(SEED + 1)
    ideal = {name: xy for name, xy in landmarks().items() if name in TRAIN + HELD}
    rows, previews = [], {}
    for case, frame, k in (
        ("barrel", Frame(1014, 760), -1/10), ("pincushion", Frame(1014, 760), 1/10),
        ("native", NATIVE, -1/10),
    ):
        obs = generate(ideal, k)
        obs = {name: px + rng.normal(0, 1, px.shape) for name, px in obs.items()}
        fit, _ = estimate({name: obs[name] for name in TRAIN}, NATIVE)
        geo, _ = diagnostics(obs, ideal, TRAIN, HELD, NATIVE, fit, (NATIVE, k))
        original = phantom(frame)
        distorted, dm = remap(original, frame, k, correct=False)
        estimated, em = remap(distorted, frame, fit.k, correct=True)
        oracle, om = remap(distorted, frame, k, correct=True)
        common = dm & em & om
        arrays = {"original": original, "distorted": distorted, "estimated": estimated, "oracle": oracle}
        save_rasters(out, case, arrays, common)
        for state, mask in (("distorted", dm), ("estimated", em), ("oracle", om)):
            error = arrays[state][common] - original[common]
            rows.append({
                "case": case, "state": state, "width": frame.width, "height": frame.height,
                "k_true": k, "k_hat": fit.k, "delta_k": fit.k-k, "sigma_px_native": 1,
                "boundary": fit.boundary, "optimizer_success": fit.success,
                "valid_pixels": np.count_nonzero(mask), "valid_fraction": mask.mean(),
                "lost_fraction": 1-mask.mean(), "common_pixels": np.count_nonzero(common),
                "common_fraction": common.mean(), "intensity_rmse_common": np.sqrt(np.mean(error**2)),
                **geo,
            })
        if frame != NATIVE:
            previews[case] = (k, fit.k, arrays)
    return rows, previews


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    results = args.output / "results"
    rasters = results / "rasters"
    figures = args.output / "figures"
    for path in (results, rasters, figures):
        path.mkdir(parents=True, exist_ok=True)
    trials, lines, profiles, residuals = run_trials()
    aggregates = aggregate_trials(trials)
    write_csv(results / "point_trials.csv.gz", trials)
    write_csv(results / "line_metrics.csv.gz", lines)
    write_csv(results / "objective_profiles.csv.gz", profiles)
    write_csv(results / "monte_carlo_summary.csv", aggregates)
    write_csv(results / "sensitivity.csv", [row for row in trials if row["experiment"] == "D"])
    write_csv(results / "model_mismatch.csv", [row for row in trials if row["experiment"] == "E"])
    write_csv(results / "mismatch_vector_field.csv", residuals)
    raster_rows, previews = run_rasters(rasters)
    write_csv(results / "image_metrics.csv", raster_rows)
    make_figures(figures, trials, aggregates, profiles, residuals, previews, REPLICATES)
    print(f"Wrote {len(trials)} point trials, {len(lines)} line records, "
          f"{len(profiles)} profile samples and {len(raster_rows)} raster metrics to {args.output}")


if __name__ == "__main__":
    main()
