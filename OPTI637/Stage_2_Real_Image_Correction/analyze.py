"""Fit the accepted division model to frozen landmark groups and score holdouts."""

from dataclasses import replace
import json
import sys

import numpy as np

from extract import HERE, digest, read_csv, write_csv

# Only the accepted sibling workflow supplies the model and optimizer.
sys.path.insert(0, str(HERE.parent / "Stage_1_Mathematical_Model"))
from src.estimation import FLAT_TOL, estimate, scatter
from src.geometry import Frame, distort_with_mask, radius2, undistort

FRAME = Frame(4056, 3040)


def signed_tls(corrected, line):
    x, y, xx, xy, yy = scatter(corrected)
    angle = np.arctan2(2*xy, xx-yy) / 2
    normal = np.array([-np.sin(angle), np.cos(angle)])
    reference = np.array([0, 1] if line == "T" else [1, 0])
    normal *= 1 if normal @ reference >= 0 else -1
    residual = np.column_stack([x, y]) @ normal
    return residual, corrected - residual[:, None]*normal


def required_radius(frame):
    corners = np.array([[0, 0], [0, frame.height-1],
                        [frame.width-1, 0], [frame.width-1, frame.height-1]])
    return float(np.sqrt(radius2(frame.normalize(corners)).max()))


class UnitDiskFrame(Frame):
    """Re-express the shifted frame on the certified unit disk."""

    @property
    def scale(self):
        native = Frame(self.width, self.height, self.center)
        return native.scale * required_radius(native)


def corrected_points(points, k, frame=FRAME):
    radius = required_radius(frame)
    coords = frame.normalize(points)
    return frame.pixels(radius * undistort(coords / radius, k*radius**2))


def shifted_inverse(coordinates, k, radius):
    points, valid = distort_with_mask(np.asarray(coordinates) / radius, k*radius**2)
    return radius*points, valid


def shifted_fit(train, frame, limits):
    radius = required_radius(frame)
    r2 = radius**2
    lo, hi = limits
    bound = max(abs(lo), abs(hi))*r2
    if bound > 1/4:
        raise ValueError("Shifted interval exceeds the certified unit-disk model")
    unit = UnitDiskFrame(frame.width, frame.height, tuple(frame.origin))
    fit, shape = estimate(train, unit, (lo*r2, hi*r2), compare_shape=True)

    def original_units(result, objective_factor):
        profile = result.profile*objective_factor
        flat = np.ptp(profile) <= FLAT_TOL
        return replace(result, k=np.nan if flat else result.k/r2, grid=result.grid/r2,
                       cost=result.cost*objective_factor, profile=profile,
                       curvature=result.curvature*objective_factor*r2**2,
                       flat=bool(flat), success=bool(result.success and not flat))

    return (original_units(fit, r2), original_units(shape, 1)), dict(
        r_max=radius, min_denominator=1+lo*r2, min_radial_numerator=1-hi*r2,
        k_min=lo, k_max=hi)

def metric_row(before, after):
    return dict(rmse_before_px=before, rmse_after_px=after, decrease_px=before-after,
                improvement_percent=100*(before-after)/before if before > 0 else np.nan)


def rmse(values):
    return float(np.sqrt(np.mean(np.square(values))))


def score(groups, k, frame=FRAME):
    scores = {}
    for key, points in groups.items():
        _, line = key
        baseline, _ = signed_tls(points, line)
        corr, _ = signed_tls(corrected_points(points, k, frame), line)
        scores[key] = metric_row(rmse(baseline), rmse(corr))
    return scores


def combined(scores):
    rows = list(scores.values())
    return metric_row(*(rmse([v[key] for v in rows])
                        for key in ("rmse_before_px", "rmse_after_px")))


def fit_summary(fit, shape_fit, n, protocol):
    lo, hi = fit.grid[[0, -1]]
    delta = protocol["sensitivity"]["practical_profile_probe_delta_k"]
    tolerance = protocol["sensitivity"]["practical_profile_max_increase_px"]
    grid_index = np.flatnonzero(np.abs(fit.grid-fit.k) <= delta)
    end_increases = []
    if np.isfinite(fit.k):
        for end in (fit.k-delta, fit.k+delta):
            if lo <= end <= hi:
                cost = np.interp(end, fit.grid, fit.profile)
                increase = FRAME.scale * (np.sqrt(cost/n) - np.sqrt(fit.cost/n))
                end_increases.append(max(0.0, increase))
    local_delta = max(end_increases, default=np.nan)
    return dict(k=fit.k, q_min=fit.cost, q_range=np.ptp(fit.profile), curvature=fit.curvature,
                boundary=fit.boundary, flat=fit.flat, optimizer_success=fit.success,
                distance_to_bound=min(fit.k-lo, hi-fit.k), k_shape=shape_fit.k,
                k_shape_minus_k=shape_fit.k-fit.k, q_shape_min=shape_fit.cost,
                shape_boundary=shape_fit.boundary, shape_flat=shape_fit.flat,
                shape_optimizer_success=shape_fit.success, local_probe_grid_count=len(grid_index),
                max_rmse_increase_for_probe_px=local_delta,
                practical_flat=len(end_increases) == 2 and local_delta <= tolerance)


def load_frozen(public, private, protocol_path):
    targets = {p.name: p for p in (public/"input_verification.csv",
                public/"fold_manifest.csv", *(private / f"landmark_{name}.csv"
                for name in ("points", "candidates", "exclusions", "diagnostics")))}
    targets["protocol.json"] = protocol_path
    manifest = dict((name, sha) for sha, name in
                    (line.split() for line in (private/"freeze.sha256").read_text().splitlines()))
    if manifest != {name: digest(path) for name, path in targets.items()}:
        raise ValueError("The frozen input manifest differs from the current extraction")
    groups = {}
    for row in read_csv(private/"landmark_points.csv"):
        key = row["image_id"], row["line_id"]
        groups.setdefault(key, []).append((float(row["x_px"]), float(row["y_px"])))
    groups = {key: np.array(points) for key, points in groups.items()}
    folds = {}
    for row in read_csv(public/"fold_manifest.csv"):
        key = row["experiment"], row["fold"]
        folds.setdefault(key, {"train": [], "held_out": []})[row["role"]].append(
            (row["image_id"], row["line_id"]))
    return groups, folds, manifest


def subsets(points, line):
    u = points[:, 0 if line == "T" else 1]
    fraction = (u-u[0])/(u[-1]-u[0])
    blocks = np.minimum(np.floor(5*fraction).astype(int), 4)
    return {
        "full": points,
        "every_second": points[::2],
        "trim_first_tenth": points[fraction >= 1/10],
        "trim_last_tenth": points[fraction <= 9/10],
        **{f"drop_block_{i+1}": points[blocks != i] for i in range(5)}
    }


def center_configurations():
    cfg = json.loads((HERE/"sensitivity_protocol.json").read_bytes())
    axes = ("x", "y")
    centers = {"nominal": FRAME}
    for axis, pixels in enumerate((FRAME.width, FRAME.height)):
        for fraction in cfg["center_offsets_in_width_or_height"]:
            if fraction == 0:
                continue
            shift = np.zeros(2)
            shift[axis] = pixels * fraction
            centers[f"{axes[axis]}{fraction:+.2%}"] = Frame(
                FRAME.width, FRAME.height, tuple(FRAME.origin + shift))
    limit = 1 / (4*max(map(required_radius, centers.values()))**2)
    magnitude = np.nextafter(limit, 0)
    return centers, (-magnitude, magnitude)


def sensitivity(train, protocol, label, profiles, group_rows, centers, common):
    cfg = json.loads((HERE/"sensitivity_protocol.json").read_bytes())
    limits = protocol["coefficient_limits"]
    (ref_fit, _), _ = shifted_fit(train, FRAME, common)
    rows = []
    for name, frame in centers.items():
        (fit, shape), domain = shifted_fit(train, frame, common)
        dx, dy = frame.origin - FRAME.origin
        display = combined(score(train,fit.k,frame)) if fit.success else {}
        rows.append(dict(fit_id=label, kind="center", variant=name, dx_px=dx, dy_px=dy,
                         dk=fit.k-ref_fit.k, status="fit_ok" if fit.success else "unidentified",
                         **domain, **fit_summary(fit, shape, len(train), protocol), **display))
        for k, q, q_shape in zip(fit.grid, fit.profile, shape.profile, strict=True):
            profiles.append(dict(experiment="R5", fit_id=f"{label}/{name}", k=f"{k:.13g}", q=f"{q:.12g}", q_shape=f"{q_shape:.12g}"))
    main_fit, _ = estimate(train, FRAME, limits)
    rules = protocol["profiles"]
    variants = {key: subsets(points,key[1]) for key, points in train.items()}
    for variant in cfg["point_subsets"]:
        selected = {key: points[variant] for key, points in variants.items()}
        failures = []
        for (sample,line), points in selected.items():
            span = np.ptp(points[:, 0 if line == "T" else 1]) if len(points) else 0
            radii = np.linalg.norm(FRAME.normalize(points),axis=1)
            status = "usable" if len(points) >= rules["minimum_points"] and span >= rules["minimum_span_px"] else "inapplicable"
            if status != "usable":
                failures.append(f"{sample}/{line}")
            group_rows.append(dict(fit_id=label, variant=variant,image_id=sample,line_id=line,
                                   n_points=len(points),longitudinal_span_px=span,
                                   radius_min=min(radii,default=""),radius_max=max(radii,default=""),
                                   status=status))
        info = dict(fit_id=label, kind="point_subset", variant=variant, dx_px="", dy_px="",
                    status="inapplicable" if failures else "fit_ok", failed_members=";".join(failures))
        if failures:
            rows.append(info)
            continue
        fit, shape = estimate(selected, FRAME, limits, compare_shape=True)
        if not fit.success:
            info["status"] = "unidentified"
        diagnostic = combined(score(train,fit.k)) if fit.success else {}
        selected_scores = combined(score(selected,fit.k)) if fit.success else {}
        rows.append(dict(**info, dk=fit.k-main_fit.k, **fit_summary(fit,shape,len(train),protocol),
                         **diagnostic, **{f"selected_{key}":value for key,value in selected_scores.items()}))
    return rows

def analyze(public, private, protocol, protocol_path):
    groups, folds, freeze_hashes = load_frozen(public, private, protocol_path)
    fits, metrics, profiles, residuals, sensitivities, sensitivity_groups = [], [], [], [], [], []
    assigned = {}
    center_holdouts = []
    centers, common = center_configurations()
    k_limits = protocol["coefficient_limits"]
    for (experiment, label), membership in folds.items():
        train = {key: groups[key] for key in membership["train"] if key in groups}
        held = {key: groups[key] for key in membership["held_out"] if key in groups}
        missing = ["/".join(key) for keys in membership.values() for key in keys if key not in groups]
        status = dict(experiment=experiment, fit_id=label, n_train=len(train), n_held=len(held),
                      failed_members=";".join(missing))
        if not train or (missing and membership["held_out"]):
            fits.append(dict(**status, status="missing_required_group"))
            continue
        fit, shape = estimate(train, FRAME, k_limits, compare_shape=True)
        valid = fit.success and not fit.flat
        fits.append(dict(**status, status=("partial_training" if missing else "fit_ok") if valid else "unidentified",
                         **fit_summary(fit, shape, len(train), protocol)))
        for k, objective, shape_objective in zip(fit.grid, fit.profile, shape.profile, strict=True):
            profiles.append(dict(experiment=experiment, fit_id=label, k=f"{k:.13g}", q=f"{objective:.12g}", q_shape=f"{shape_objective:.12g}"))
        if not valid:
            continue
        for role, points in (("train", train), ("held_out", held)):
            if not points:
                continue
            scores = score(points, fit.k)
            for (sample, line), record in scores.items():
                metrics.append(dict(experiment=experiment, fit_id=label, role=role, image_id=sample,
                                    line_id=line, n_points=len(points[(sample, line)]), **record))
            metrics.append(dict(experiment=experiment, fit_id=label, role=role, image_id="all",
                                line_id="aggregate", n_points=sum(map(len, points.values())), **combined(scores)))
        if experiment == "R4" and held:
            for name, center in centers.items():
                (alternate, shape_alternate), _ = shifted_fit(train, center, common)
                scores = combined(score(held,alternate.k,center)) if alternate.success else {}
                center_holdouts.append(dict(fit_id=label,variant=name,
                                            **fit_summary(alternate,shape_alternate,len(train),protocol),
                                            **scores))
        if experiment == "R2":
            assigned[label] = fit.k
            for (sample, line), coords in train.items():
                baseline, _ = signed_tls(coords, line)
                corr, _ = signed_tls(corrected_points(coords, fit.k), line)
                for u, before, after in zip(coords[:, 0 if line == "T" else 1], baseline, corr, strict=True):
                    residuals.append(dict(image_id=sample, line_id=line, longitudinal_px=u,
                                          before_px=before, after_px=after))
        if label == "all-dates":
            assigned[label] = fit.k
            for sample in protocol["sample_ids"]:
                members = {key: points for key, points in train.items() if key[0] == sample}
                if members:
                    metrics.append(dict(experiment=experiment,fit_id=label,role="train",image_id=sample,
                                        line_id="aggregate",n_points=sum(map(len,members.values())),
                                        **combined(score(members,fit.k))))
        if experiment == "R2" or label == "all-dates":
            sensitivities.extend(sensitivity(train, protocol, label, profiles,sensitivity_groups,centers,common))
    fit_columns = list(dict.fromkeys(key for row in fits for key in row))
    write_csv(public/"fit_summary.csv", fits, fit_columns)
    for path, records in ((public/"line_metrics.csv", metrics),
                          (public/"objective_profiles.csv.gz", [r for r in profiles if r["experiment"] != "R5"]),
                          (public/"center_profiles.csv.gz", [r for r in profiles if r["experiment"] == "R5"]),
                          (public/"sensitivity.csv", sensitivities),
                          (public/"center_date_holdouts.csv", center_holdouts),
                          (private/"sensitivity_landmark_quality.csv", sensitivity_groups),
                          (private/"signed_residuals.csv", residuals)):
        if records:
            write_csv(path, records,list(dict.fromkeys(key for row in records for key in row)))
        else:
            path.unlink(missing_ok=True)
    (public/"protocol.sha256").write_text(f"{freeze_hashes['protocol.json']}  protocol.json\n")
    return groups, assigned
