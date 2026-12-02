"""Build report figures from the frozen Stage 1 and Stage 2 results."""

import argparse
import csv
import hashlib
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
OPTI = HERE.parents[1]
STAGE1 = OPTI / "Stage_1_Mathematical_Model"
STAGE2 = OPTI / "Stage_2_Real_Image_Correction"
STAGE6 = HERE.parent
sys.path.insert(0, str(STAGE1))
from src.geometry import Frame, distort, undistort

INK = "#192f40"
TEAL = "#00777a"
SLATE = "#718798"
ORANGE = "#f4a340"
SKY = "#49ddf2"
WIDTH, HEIGHT = 4056, 3040


def read_table(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def figure(path, **options):
    plt.savefig(path, bbox_inches="tight", pad_inches=0.06, **options)
    plt.close()


def radial(path):
    _, axes = plt.subplots(1, 2, figsize=(7, 2.38), layout="constrained")
    p = np.linspace(-0.69, 0.69, 161)
    edge = np.column_stack((p, np.full_like(p, 0.49)))
    radial_line = np.column_stack((p, -p / 3))
    for ax, mapping, label in ((axes[0], lambda x: x, "Ideal perspective image"),
                               (axes[1], lambda x: distort(x, -1 / 5), "Distorted image")):
        ax.plot(*mapping(edge).T, color=TEAL, lw=2.8)
        ax.plot(*mapping(radial_line).T, color=SLATE, ls="--", lw=1.5)
        ax.scatter(0, 0, s=12, color=INK, zorder=5)
        ax.set(xlim=(-0.83, 0.83), ylim=(-0.52, 0.65), aspect="equal",
               xticks=[], yticks=[], title=label)
        for spine in ax.spines.values():
            spine.set_color("#bac8ce")
    axes[0].text(-0.72, 0.56, "Off-center line", color=TEAL, size=9)
    axes[0].text(0.14, -0.31, "Through center", color=INK, size=8)
    ideal = edge[133]
    distorted = distort(ideal, -1 / 5)
    axes[1].plot([0, ideal[0]], [0, ideal[1]], color="#aec0c8", lw=1, zorder=0)
    axes[1].annotate("", xy=distorted, xytext=ideal,
                     arrowprops={"arrowstyle": "->", "color": TEAL, "lw": 1.6})
    axes[1].scatter(*ideal, s=18, facecolors="white", edgecolors=TEAL, zorder=5)
    axes[1].scatter(*distorted, s=12, color=TEAL, zorder=5)
    axes[1].text(0.56, 0.52, r"$D_k$", color=TEAL)
    figure(path)


def synthetic(path):
    _, axes = plt.subplots(1, 3, figsize=(7, 2.02), layout="constrained")
    rasters = STAGE1 / "results" / "rasters"
    panels = [("original", "Ground truth"), ("distorted", "Distorted"), ("estimated", "Corrected")]
    for ax, (state, title) in zip(axes, panels, strict=True):
        pixels = np.asarray(Image.open(rasters / f"native_{state}.png").resize(
            (1014, 760), Image.Resampling.NEAREST))
        foreground = np.repeat(pixels[..., None], 3, axis=2)
        foreground[pixels == 0] = (93, 103, 112)
        ax.imshow(foreground, interpolation="nearest")
        ax.set_title(title, size=11, pad=5)
        ax.axis("off")
    figure(path, dpi=235)


def holdouts(path, rows):
    _, ax = plt.subplots(figsize=(6.4, 2.26), layout="constrained")
    x = np.arange(len(rows))
    before = [float(row["rmse_before_px"]) for row in rows]
    after = [float(row["rmse_after_px"]) for row in rows]
    for y, offset, color, label in ((before, -0.18, SLATE, "Original coordinates"),
                                    (after, 0.18, TEAL, "Held-out correction")):
        bars = ax.bar(x + offset, y, width=0.33, color=color, label=label)
        ax.bar_label(bars, fmt="%.2f", fontsize=8, padding=2, color=INK)
    ax.set(xticks=x, xticklabels=[row["fit_id"][-3:] for row in rows],
           ylabel="Straightness RMSE (px)", ylim=(0, 22), yticks=[0, 5, 10, 15, 20])
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e2e8ec", lw=0.65)
    ax.set_axisbelow(True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.19), ncol=2, frameon=False, fontsize=9)
    figure(path)


def footprint(path, k):
    _, ax = plt.subplots(figsize=(7, 2.15), layout="constrained")
    frame = Frame(WIDTH, HEIGHT)
    first = np.column_stack((np.linspace(0, WIDTH - 1, 181), np.zeros(181)))
    second = np.column_stack((np.full(181, WIDTH - 1), np.linspace(0, HEIGHT - 1, 181)))
    third = np.column_stack((np.linspace(WIDTH - 1, 0, 181), np.full(181, HEIGHT - 1)))
    final = np.column_stack((np.zeros(181), np.linspace(HEIGHT - 1, 0, 181)))
    perimeter = np.vstack((first, second, third, final))
    outer = frame.pixels(undistort(frame.normalize(perimeter), k))
    ax.fill(*outer.T, color="#d6eeeb", label="Mapped source footprint")
    ax.fill(*perimeter.T, facecolor="white", edgecolor=INK, lw=1.2, label="Fixed output rectangle")
    ax.set_aspect("equal")
    ax.invert_yaxis()
    ax.legend(loc="center left", bbox_to_anchor=(1.03, 0.5), frameon=False, fontsize=10)
    ax.axis("off")
    figure(path)


def real_panels(directory, source_root, k):
    catalog = read_table(OPTI / "Stage_0_Data_Audit" / "candidate_test_set.csv")
    entry = next(row for row in catalog if row["sample_id"] == "P04")
    original = Path(entry["original_path"])
    source = source_root / original.parent.name / original.name
    with source.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != entry["sha256"]:
            raise ValueError("P04 input does not match the audited photograph")
    private = STAGE2 / "review_private"
    corrected = private / "rgb" / "P04_pooled.png"
    with Image.open(source) as photo:
        photo.resize((2028, 1520), Image.Resampling.LANCZOS).save(
            directory / "leo_context.jpg", quality=94)
    files = [source, corrected]
    titles = ["Original", "Pooled correction"]
    _, axes = plt.subplots(1, 2, figsize=(7, 2.61), layout="constrained")
    for ax, file, title in zip(axes, files, titles, strict=True):
        with Image.open(file) as photo:
            ax.imshow(photo.resize((1014, 760), Image.Resampling.LANCZOS))
        ax.set_title(title, size=10)
        ax.axis("off")
    figure(directory / "real_pair.jpg", dpi=275, pil_kwargs={"quality": 93})

    points = np.array([(float(row["x_px"]), float(row["y_px"]))
                       for row in read_table(private / "landmark_points.csv")
                       if row["image_id"] == "P04" and row["line_id"] == "T"])
    frame = Frame(WIDTH, HEIGHT)
    mapped = frame.pixels(undistort(frame.normalize(points), k))
    _, axes = plt.subplots(2, 1, figsize=(7, 1.65), layout="constrained")
    x0, x1 = 430, 3626
    for ax, file, p, title in zip(axes, files, [points, mapped], titles, strict=True):
        mean = p.mean(axis=0)
        _, _, vectors = np.linalg.svd(p - mean, full_matrices=False)
        along = vectors[0]
        fit = mean + ((p - mean) @ along)[:, None] * along
        y0 = max(0, int(np.median(p[:, 1])) - 105)
        y1 = y0 + 285
        with Image.open(file) as photo:
            strip = photo.crop((x0, y0, x1, y1))
            ax.imshow(strip, extent=(x0 - 0.5, x1 - 0.5, y1 - 0.5, y0 - 0.5),
                      interpolation="bilinear", aspect="equal")
        ax.plot(*fit[[fit[:, 0].argmin(), fit[:, 0].argmax()]].T, color=ORANGE, lw=1.2)
        ax.scatter(*p.T, s=2.7, color=SKY, edgecolor=INK, linewidth=0.15)
        ax.text(x0 + 42, y0 + 54, title, fontsize=9, color="white", va="center",
                bbox={"facecolor": INK, "edgecolor": "none", "pad": 2.3, "alpha": 0.91})
        ax.set(xlim=(x0 - 0.5, x1 - 0.5), ylim=(y1 - 0.5, y0 - 0.5))
        ax.axis("off")
    figure(directory / "real_detail.jpg", dpi=320, pil_kwargs={"quality": 94})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--photo-root", type=Path, help="Authorized parent of dated JPEG folders")
    args = parser.parse_args()
    plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": INK,
                         "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                         "pdf.fonttype": 42})
    main_figures = STAGE6 / "Final_Report" / "figures"
    main_figures.mkdir(parents=True, exist_ok=True)
    fits = read_table(STAGE2 / "results" / "fit_summary.csv")
    k = float(next(row["k"] for row in fits if row["fit_id"] == "all-dates"))
    rows = read_table(STAGE2 / "results" / "line_metrics.csv")
    held = [row for row in rows if row["fit_id"].startswith("hold-P")
            and row["role"] == "held_out" and row["line_id"] == "aggregate"]
    if len(held) != 4:
        raise ValueError("Expected exactly four held-out-date aggregate scores")
    radial(main_figures / "radial.pdf")
    synthetic(main_figures / "synthetic.pdf")
    holdouts(main_figures / "heldout.pdf", held)
    footprint(main_figures / "native_footprint.pdf", k)
    if args.photo_root:
        photo_figures = STAGE6 / "University_Local" / "figures"
        photo_figures.mkdir(mode=0o700, parents=True, exist_ok=True)
        real_panels(photo_figures, args.photo_root, k)


if __name__ == "__main__":
    main()
