"""Verify the audited JPEGs and extract fixed-polarity landmark points."""

import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

HERE = Path(__file__).resolve().parent
CATALOG = HERE.parent / "Stage_0_Data_Audit" / "candidate_test_set.csv"
PROTOCOL = HERE / "review_private" / "protocol.json"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_csv(path, records, fields=None):
    def emit(stream):
        writer = csv.DictWriter(stream, fieldnames=fields or list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    if path.suffix == ".gz":
        with path.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
            with io.TextIOWrapper(gz, encoding="utf-8", newline="") as stream:
                emit(stream)
    else:
        with path.open("w", newline="", encoding="utf-8") as stream:
            emit(stream)


def read_csv(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", newline="", encoding="utf-8") as stream:
            return list(csv.DictReader(stream))
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def load_inputs(data_root, protocol):
    catalog = {r["sample_id"]: r for r in read_csv(CATALOG)}
    audits, images = [], {}
    for sample in protocol["sample_ids"]:
        row = catalog[sample]
        path = Path(row["original_path"])
        if data_root is not None:
            path = data_root / path.parent.name / path.name
        audit = dict(image_id=sample, filename=path.name, expected_sha256=row["sha256"],
                     actual_sha256="", width="", height="", channels="", bits_per_channel="",
                     codec="", decoded_mode="", exif_make="", exif_model="",
                     exif_datetime_original="", exif_orientation="", decoder="Pillow stored raster",
                     status="rejected", reason="")
        try:
            audit["actual_sha256"] = digest(path)
            with Image.open(path) as photo:
                # Pillow does not apply EXIF orientation unless explicitly requested.
                pixels = np.array(photo)
                exif = photo.getexif()
                capture = exif.get_ifd(34665).get(36867, "")
                audit.update(width=photo.width, height=photo.height, channels=len(photo.getbands()),
                             bits_per_channel=pixels.dtype.itemsize * 8, codec=photo.format,
                             decoded_mode=photo.mode, exif_make=exif.get(271, ""),
                             exif_model=exif.get(272, ""), exif_datetime_original=capture,
                             exif_orientation=exif.get(274, "absent"))
            match = re.fullmatch(r"RGB-C-PICAM-27-(\d{4}-\d{2}-\d{2})-\d{6}\.jpg", path.name)
            day = row["capture_datetime"][:10]
            if audit["actual_sha256"] != audit["expected_sha256"]:
                raise ValueError("SHA-256 mismatch")
            if (pixels.shape != (3040, 4056, 3) or pixels.dtype != np.uint8
                    or audit["decoded_mode"] != "RGB" or audit["codec"] != "JPEG"):
                raise ValueError("Unexpected native dimensions, codec or sample format")
            if not match or match[1] != day or (capture and capture[:10].replace(":", "-") != day):
                raise ValueError("Camera or date differs from the audited identity")
            audit["status"] = "verified"
            images[sample] = pixels
        except (OSError, ValueError) as exc:
            audit["reason"] = str(exc).replace(str(path), path.name)
        audits.append(audit)
    return audits, images


def line_points(gray, image_id, line_id, line, rules):
    x0, x1, y0, y1 = line["roi"]
    cross_lo, cross_hi = (y0, y1) if line_id == "T" else (x0, x1)
    raster = gray if line_id == "T" else gray.T
    h, w = gray.shape
    u_knots, v_knots = np.array(line["guide"]).T
    u_values = np.arange(u_knots[0], u_knots[-1] + 1, rules["stride"])
    guide = (np.interp(u_values, u_knots, v_knots)
             + np.interp(u_values, u_knots[[0, -1]], line["end_offsets"][image_id]))
    candidates = []
    spans = line["exclusions"]
    for u, expected in zip(u_values, guide, strict=True):
        excluded = next((j for j, (start, end, _) in enumerate(spans, 1)
                         if start <= u <= end), None)
        record = dict(image_id=image_id, width=w, height=h, line_id=line_id, edge_id=line["edge_id"],
                      x_px="", y_px="", role="fold_specific", exclusion_id=excluded or "",
                      point_id=f"{image_id}-{line_id}-{u:04d}", gradient_strength="",
                      gradient_polarity=line["polarity"], localization_method="", span_id=sum(u > end for _, end, _ in spans),
                      quality_flag="excluded_span" if excluded else "", longitudinal_px=int(u),
                      guide_transverse_px=float(expected), offset_px="")
        candidates.append(record)
        if excluded:
            continue
        radius = line.get("half_width", rules["rail_to_guide_half_width"])
        lo, hi = max(cross_lo, int(np.ceil(expected - radius))), min(cross_hi, int(np.floor(expected + radius)))
        pad = 9
        base = max(0, lo - pad)
        half = rules["longitudinal_half_width"]
        profile = raster[base:hi+pad+1, u-half:u+half+1].mean(axis=1)
        gradient = line["polarity"] * gaussian_filter1d(profile, rules["derivative_sigma"], order=1)
        peaks = find_peaks(gradient)[0]
        peaks = peaks[(peaks + base >= lo) & (peaks + base <= hi)]
        if not len(peaks):
            record["quality_flag"] = "no_local_peak"
            continue
        peak = peaks[np.argmax(gradient[peaks])]
        strength = gradient[peak]
        if strength < rules["minimum_signed_gradient"]:
            record["quality_flag"] = "weak_gradient"
            continue
        rivals = peaks[np.abs(peaks - peak) >= rules["competing_peak_distance"]]
        if np.any(gradient[rivals] >= rules["competing_peak_fraction"] * strength):
            record["quality_flag"] = "competing_peaks"
            continue
        if np.all(profile[peak-1:peak+2] >= 253.5):
            record["quality_flag"] = "saturated_transition"
            continue
        left, middle, right = gradient[peak-1:peak+2]
        curvature = left - 2*middle + right
        shift = (left - right) / (2*curvature) if curvature < 0 else 0
        v = base + peak + float(np.clip(shift, -0.5, 0.5))
        if not (cross_lo <= v <= cross_hi and abs(v - expected) <= radius):
            record["quality_flag"] = "subpixel_outside_window"
            continue
        x, y = (float(u), v) if line_id == "T" else (v, float(u))
        record.update(x_px=x, y_px=y, gradient_strength=float(strength),
                      localization_method="quadratic_gradient_peak", offset_px=v-expected)
    localized = [r for r in candidates if not r["quality_flag"]]
    for r in localized:
        neighbors = [other["offset_px"] for other in localized
                     if other["span_id"] == r["span_id"]
                     and 0 < abs(other["longitudinal_px"] - r["longitudinal_px"])
                     <= rules["stride"] * rules["neighbor_window_strides"]]
        if len(neighbors) >= 2 and abs(r["offset_px"] - np.median(neighbors)) > rules["maximum_local_offset_jump"]:
            r["quality_flag"] = "local_continuity"
    accepted = [r for r in localized if not r["quality_flag"]]
    for r in accepted:
        r["quality_flag"] = "accepted"
    return candidates, accepted


def extract(images, protocol):
    points, candidates, exclusions, diagnostics = [], [], [], []
    rules = protocol["profiles"]
    for image_id, rgb in images.items():
        gray = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        for line_id, line in protocol["landmarks"].items():
            trials, accepted = line_points(gray, image_id, line_id, line, rules)
            radii = np.array([[r["x_px"], r["y_px"]] for r in accepted]).reshape(-1, 2)
            radii = np.linalg.norm(radii - [2027.5, 1519.5], axis=1) / np.hypot(2027.5, 1519.5)
            span = np.ptp([r["longitudinal_px"] for r in accepted]) if accepted else 0
            reasons = []
            if len(accepted) < rules["minimum_points"]:
                reasons.append("too_few_points")
            if span < rules["minimum_span_px"]:
                reasons.append("short_span")
            diagnostics.append(dict(image_id=image_id, line_id=line_id, edge_id=line["edge_id"],
                                    n_accepted=len(accepted), n_rejected=len(trials)-len(accepted),
                                    longitudinal_span_px=int(span), radius_min=min(radii, default=""),
                                    radius_max=max(radii, default=""), status=";".join(reasons) or "usable"))
            candidates.extend(trials)
            if not reasons:
                points.extend(accepted)
            x0, x1, y0, y1 = line["roi"]
            for j, (start, end, reason) in enumerate(line["exclusions"], 1):
                exclusions.append(dict(image_id=image_id, line_id=line_id, edge_id=line["edge_id"],
                                       roi_x0=x0, roi_x1=x1, roi_y0=y0, roi_y1=y1,
                                       span_start_px=start, span_end_px=end, reason=reason, exclusion_id=j))
    return points, candidates, exclusions, diagnostics


def make_folds(protocol):
    dates = protocol["sample_ids"]
    lines = tuple(protocol["landmarks"])
    groups = [(date, line) for date in dates for line in lines]
    for date in dates:
        own = [(date, line) for line in lines]
        yield "R2", date, own, []
        for held in own:
            yield "R3", f"{date}-hold-{held[1]}", [g for g in own if g != held], [held]
    yield "R4", "all-dates", groups, []
    for date in dates:
        yield "R4", f"hold-{date}", [g for g in groups if g[0] != date], [g for g in groups if g[0] == date]


def freeze(data_root, public, private, protocol_path=PROTOCOL):
    protocol = json.loads(protocol_path.read_bytes())
    audits, images = load_inputs(data_root, protocol)
    write_csv(public / "input_verification.csv", audits)
    points, candidates, exclusions, diagnostics = extract(images, protocol)
    if not candidates:
        raise RuntimeError("No verified JPEGs are available")
    write_csv(private / "landmark_points.csv", points, list(candidates[0]))
    write_csv(private / "landmark_candidates.csv", candidates)
    write_csv(private / "landmark_exclusions.csv", exclusions)
    write_csv(private / "landmark_diagnostics.csv", diagnostics)
    manifest = [dict(experiment=experiment, fold=fold, image_id=group[0], line_id=group[1], role=role)
                for experiment, fold, train, held in make_folds(protocol)
                for role, members in [("train", train), ("held_out", held)] for group in members]
    write_csv(public / "fold_manifest.csv", manifest)
    frozen = [public / "input_verification.csv", public / "fold_manifest.csv",
              *(private / f"landmark_{name}.csv" for name in ("points", "candidates", "exclusions", "diagnostics"))]
    hashes = f"{digest(protocol_path)}  protocol.json\n"
    (private / "freeze.sha256").write_text(hashes + "".join(f"{digest(p)}  {p.name}\n" for p in frozen))
    return images, protocol
