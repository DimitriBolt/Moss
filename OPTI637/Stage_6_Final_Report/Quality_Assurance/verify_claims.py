"""Write the claim map and verify rounded numbers against full-precision outputs."""

import csv
from decimal import Decimal
import gzip
from pathlib import Path

HERE = Path(__file__).resolve().parent
OPTI = HERE.parents[1]
STAGE1 = "Stage_1_Mathematical_Model"
STAGE2 = "Stage_2_Real_Image_Correction"
SOURCE_COMMITS = {
    STAGE1: "56ef3dc8c6ea28c0d560d9b2bdd5996ea978491a",
    STAGE2: "84cdb0660d0cde098e8eccb51ed7d00e110c5d65",
}


def read(stage, file):
    path = OPTI / stage / "results" / file
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def number(row, column):
    return Decimal(row[column])


def select(rows, **criteria):
    return [row for row in rows if all(row[key] == value for key, value in criteria.items())]


def padded(value, places):
    return format(value, f".{places}f")


def percent(before, after):
    return Decimal(100) * (1 - after / before)


def endpoints(rows, column):
    values = [number(row, column) for row in rows]
    return min(values), max(values)


def verify_claims():
    claims = []

    def claim(stage, name, value, units, file, columns, rows, derivation, use):
        claims.append((f"C{len(claims)+1:02d}", name, value, units, stage, SOURCE_COMMITS[stage],
                       "; ".join(f"OPTI637/{stage}/results/{name}" for name in file.split("; ")),
                       columns, rows, derivation, use))

    image_file = "image_metrics.csv"
    image = select(read(STAGE1, image_file), case="native")
    before, after, oracle = [select(image, state=state)[0]
                             for state in ("distorted", "estimated", "oracle")]
    vals = [number(row, "intensity_rmse_common") for row in (before, after, oracle)]
    assert [padded(value, 5) for value in vals] == ["0.14521", "0.01654", "0.01455"]
    assert padded(percent(*vals[:2]), 1) == "88.6"
    claim(STAGE1, "Native synthetic intensity RMSE", " -> ".join(map(str, vals)),
          "normalized intensity", image_file, "intensity_rmse_common",
          "case=native; state=distorted/estimated/oracle", "Direct values on the same mask",
          "Abstract, 4.1, slide 6")
    claim(STAGE1, "Native synthetic intensity improvement", percent(*vals[:2]),
          "percent", image_file, "intensity_rmse_common", "case=native; distorted/estimated",
          "100*(1-estimated/distorted)", "4.1, slide 6")
    assert padded(number(after, "k_hat"), 5) == "-0.10054"
    assert padded(100 * number(after, "common_fraction"), 2) == "88.59"
    claim(STAGE1, "Synthetic raster and common valid mask",
          " x ".join((after["width"], after["height"])) + "; "
          + str(100 * number(after, "common_fraction")) + "%; k="
          + after["k_true"] + " -> " + after["k_hat"] + "; sigma=" + after["sigma_px_native"],
          "px; percent; dimensionless; px", image_file,
          "width,height,common_fraction,k_true,k_hat,sigma_px_native",
          "case=native; state=estimated", "100*common_fraction; direct dimensions and coefficients",
          "4.1, slide 6")

    mc_file = "monte_carlo_summary.csv"
    mc = select(read(STAGE1, mc_file), experiment="B", configuration="TLR")
    noisy = [row for row in mc if number(row, "sigma_px") > 0]
    assert sum(int(row["trials"]) for row in noisy) == 2800
    assert sum(int(row["boundary"]) for row in noisy) == 0
    claim(STAGE1, "Noisy three-line trials and boundary estimates", "2800 / 0", "trials",
          mc_file, "trials,boundary", "experiment=B; configuration=TLR; sigma_px>0",
          "Sum each column", "4.1")
    case = select(mc, k_true="-0.1", sigma_px="5")[0]
    pos = select(mc, k_true="0", sigma_px="5")[0]
    columns = "held_out_before_coord_rmse_px_median", "held_out_estimated_coord_rmse_px_q50"
    actual = [number(case, col) for col in columns]
    assert [padded(value, 2) for value in actual] == ["14.88", "7.27"]
    assert pos["held_out_coord_worse_than_identity"] == "70" and pos["trials"] == "100"
    claim(STAGE1, "Noisy synthetic held-out coordinate error and identity control",
          f"{actual[0]} -> {actual[1]}; 70 of 100 worse at k=0", "px; trials",
          mc_file, ",".join((*columns, "held_out_coord_worse_than_identity", "trials")),
          "B/TLR; sigma_px=5; k_true=-0.1 and 0", "Direct stored medians and count", "Appendix C")
    pts_file = "point_trials.csv.gz"
    trials = read(STAGE1, pts_file)
    noiseless = select(trials, experiment="A")
    assert len(noiseless) == 7
    largest = max(number(row, "abs_delta_k") for row in noiseless)
    assert format(largest, ".2e") == "2.78e-17"
    claim(STAGE1, "Noiseless maximum coefficient error", largest, "dimensionless", pts_file,
          "abs_delta_k", "experiment=A", "Maximum of seven cases", "Appendix C")
    center_file = "sensitivity.csv"
    center = next(row for row in read(STAGE1, center_file)
                  if number(row, "k_true") == Decimal("0.1") and row["center_axis"] == "x"
                  and number(row, "center_percent") == 5)
    columns = "held_out_estimated_line_rmse_px", "held_out_estimated_coord_rmse_px"
    vals = [number(center, col) for col in columns]
    assert [padded(value, 2) for value in vals] == ["0.44", "6.97"]
    claim(STAGE1, "Synthetic shifted-center straightness and coordinate errors",
          " / ".join(map(str, vals)), "px", center_file, ",".join(columns),
          center["case_id"], "Direct values; true k=0.1 and x offset of 5%", "Appendix C, oral Q&A")

    lines_file = "line_metrics.csv"
    fits_file = "fit_summary.csv"
    lines, fits = read(STAGE2, lines_file), read(STAGE2, fits_file)
    pooled = select(lines, fit_id="all-dates", role="train", line_id="aggregate", image_id="all")[0]
    coeff = select(fits, fit_id="all-dates")[0]
    assert (pooled["n_points"], coeff["n_train"], padded(number(coeff, "k"), 6)) == (
        "1483", "12", "-0.163743")
    claim(STAGE2, "Pooled sample count, group count and coefficient",
          "; ".join([pooled["n_points"], coeff["n_train"], coeff["k"]]),
          "points; groups; dimensionless", f"{lines_file}; {fits_file}",
          "n_points;n_train,k", "R4/all-dates/train/all/aggregate; R4/all-dates",
          "Direct values", "4.2–4.3, slides 7–9")
    image_ids = select(read(STAGE2, "input_verification.csv"), status="verified")
    assert len(image_ids) == 4 and all(
        (r["width"], r["height"]) == ("4056", "3040") for r in image_ids)
    dates = [row["exif_datetime_original"][:10].replace(":", "-") for row in image_ids]
    assert dates == ["2022-11-03", "2023-04-10", "2023-08-05", "2024-01-01"]
    claim(STAGE2, "Verified dimensions and capture dates", f"4056 x 3040; {', '.join(dates)}",
          "px; dates", "input_verification.csv", "width,height,exif_datetime_original",
          "P01–P04", "EXIF calendar date and stored raster dimensions", "4.2, 4.5 and slide 7")
    cols = "rmse_before_px", "rmse_after_px"
    b, a = [number(pooled, col) for col in cols]
    reduction = percent(b, a)
    assert [padded(b, 3), padded(a, 3), padded(reduction, 1)] == ["17.673", "3.217", "81.8"]
    claim(STAGE2, "Pooled straightness RMSE and reduction", f"{b} -> {a}; {reduction}",
          "px; percent", lines_file, ",".join(cols), "R4/all-dates/train/all/aggregate",
          "Equal-group RMS; 100*(1-after/before)", "Abstract, 4.3, Conclusions, slides 8–9")
    expected = [
        ("-0.163272", "18.081", "3.160", "82.52"),
        ("-0.164227", "17.500", "3.395", "80.60"),
        ("-0.163572", "17.548", "3.076", "82.47"),
        ("-0.163895", "17.556", "3.237", "81.56"),
    ]
    for image_id, displayed in zip(("P01", "P02", "P03", "P04"), expected, strict=True):
        fold = f"hold-{image_id}"
        score = select(lines, fit_id=fold, role="held_out", line_id="aggregate")[0]
        k = number(select(fits, fit_id=fold)[0], "k")
        b, a = [number(score, col) for col in cols]
        g = percent(b, a)
        assert tuple(padded(value, n) for value, n in zip((k, b, a, g), (6, 3, 3, 2))) == displayed
        claim(STAGE2, f"Held-out {image_id} coefficient and straightness", f"{k}; {b} -> {a}; {g}",
              "dimensionless; px; percent", f"{lines_file}; {fits_file}",
              "rmse_before_px,rmse_after_px;k", f"R4/{fold}/held_out/all/aggregate; R4/{fold}",
              "100*(1-after/before); coefficient from three other dates", "Abstract, 4.5, slide 8")

    r3 = [row for row in select(lines, experiment="R3", role="held_out")
          if row["line_id"] != "aggregate"]
    for rows, file, count, display, label in (
        (r3, lines_file, 12, ("46.11", "87.02"), "Held-out line reduction"),
        (read(STAGE2, "center_date_holdouts.csv"), "center_date_holdouts.csv", 36,
         ("78.61", "84.09"), "Held-out date reduction across centers"),
    ):
        gains = [percent(*(number(row, col) for col in cols)) for row in rows]
        assert len(rows) == count and tuple(padded(g, 2) for g in (min(gains), max(gains))) == display
        claim(STAGE2, label, f"{len(rows)} improved; {min(gains)} -> {max(gains)}",
              "folds; percent", file, ",".join(cols), "R3 held_out / all center-date rows",
              "Count positive gains and take extrema of 100*(1-after/before)", "4.5")

    per_edge = [row for row in select(lines, experiment="R2") if row["line_id"] != "aggregate"]
    for ids, display in (({"L"}, ("4.49", "5.01")), ({"T", "R"}, ("1.92", "2.22"))):
        low, high = endpoints([r for r in per_edge if r["line_id"] in ids], "rmse_after_px")
        assert (padded(low, 2), padded(high, 2)) == display
        claim(STAGE2, "Individual-fit residual range " + "/".join(sorted(ids)), f"{low} -> {high}",
              "px", lines_file, "rmse_after_px", "experiment=R2; selected line_ids",
              "Minimum and maximum", "4.4, slide 9")
    individual = select(fits, experiment="R2")
    assert sum(row["practical_flat"] == "True" for row in individual) == 3
    assert coeff["practical_flat"] == "True"
    assert padded(number(coeff, "max_rmse_increase_for_probe_px"), 3) == "0.240"
    claim(STAGE2, "Practical profile flatness", "3 of 4 individual fits; pooled increase "
          + coeff["max_rmse_increase_for_probe_px"], "fits; px", fits_file,
          "practical_flat,max_rmse_increase_for_probe_px", "R2; R4/all-dates",
          "Count flags at the defined probe; pooled maximum of both probes", "4.4")
    raster = read(STAGE2, "raster_metrics.csv")
    low, high = endpoints(raster, "source_grid_centers_inside_fraction")
    assert [padded(100 * v, 2) for v in (low, high)] == ["82.80", "83.03"]
    assert all(number(r, "corrected_valid_fraction") == number(r, "pooled_valid_fraction") == 1
               for r in raster)
    claim(STAGE2, "Valid output and retained source centers", f"100%; {100*low} -> {100*high}",
          "percent", "raster_metrics.csv",
          "corrected_valid_fraction,pooled_valid_fraction,source_grid_centers_inside_fraction",
          "P01–P04", "Percent of respective grid; extrema for individual fits", "4.4, slide 8")
    visibility = read(STAGE2, "landmark_visibility.csv")
    right_losses = [
        100 * number(r, "corrected_outside_output") / number(r, "points")
        for r in select(visibility, line_id="R")
    ]
    assert all(r["corrected_outside_output"] == r["points"]
               for r in select(visibility, line_id="L"))
    assert [padded(v, 0) for v in (min(right_losses), max(right_losses))] == ["49", "100"]
    claim(STAGE2, "Mapped side landmarks beyond the fixed canvas",
          f"Left all; right {min(right_losses)} -> {max(right_losses)}", "percent",
          "landmark_visibility.csv", "points,corrected_outside_output", "P01–P04; L/R",
          "100 * outside/points within each group", "4.4")
    sens = select(read(STAGE2, "sensitivity.csv"), fit_id="all-dates", status="fit_ok")
    for kind, display in (("center", ("-0.168041", "-0.159440")),
                          ("point_subset", ("-0.165176", "-0.162867"))):
        rows = select(sens, kind=kind)
        low, high = endpoints(rows, "k")
        assert [padded(low, 6), padded(high, 6)] == list(display)
        claim(STAGE2, f"Pooled {kind} sensitivity", f"{low} -> {high}", "dimensionless",
              "sensitivity.csv", "k", f"all-dates; kind={kind}; status=fit_ok",
              "Coefficient extrema of applicable variants", "Appendix C")
    radii = select(sens, kind="center")
    rmax = max(number(r, "r_max") for r in radii)
    limit = 1 / (4 * rmax**2)
    assert (padded(rmax, 6), padded(limit, 6)) == ("1.025800", "0.237583")
    claim(STAGE2, "Shared shifted-center domain bound", f"{rmax}; {limit}", "dimensionless",
          "sensitivity.csv", "r_max,k_max", "all-dates; kind=center",
          "Take largest corner radius and derive 1/(4*R_max^2)", "Appendix A")
    return claims


if __name__ == "__main__":
    rows = verify_claims()
    with (HERE / "Claim_Traceability.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("claim_id", "claim", "value", "units", "source_stage", "source_commit_sha",
                         "table", "columns", "row_selector", "calculation", "report_or_slide"))
        writer.writerows(rows)
    print(f"Verified {len(rows)} quantitative claims against reference records")
