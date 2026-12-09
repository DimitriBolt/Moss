"""Optional local review against frozen Stage 2 products; writes no images."""
import argparse
import csv
from hashlib import file_digest
from pathlib import Path

import numpy as np
from PIL import Image

from moss.geometry import Frame
from moss.rasters import remap


def records(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def decoded(path):
    with Image.open(path) as image:
        return np.array(image)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog", "metrics", "data_root", "reference_rgb"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    metadata = {row["sample_id"]: row for row in records(args.catalog)}
    rows = records(args.metrics)
    if [row["image_id"] for row in rows] != ["P01", "P02", "P03", "P04"]:
        raise ValueError("Expected four frozen PiCam 27 controls")
    for row in rows:
        name = row["image_id"]
        entry = metadata[name]
        original = Path(entry["original_path"])
        source = args.data_root / original.parent.name / original.name
        with source.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != entry["sha256"]:
                raise ValueError(f"{name}: input digest mismatch")
        image = decoded(source)
        frame = Frame(int(row["width"]), int(row["height"]))
        for key, suffix, mask_suffix in (
            ("k", "corrected", "valid_mask"), ("pooled_k", "pooled", "pooled_mask"),
        ):
            output, valid = remap(image, frame, float(row[key]))
            np.testing.assert_array_equal(output, decoded(args.reference_rgb / f"{name}_{suffix}.png"))
            np.testing.assert_array_equal(valid, decoded(args.reference_rgb / f"{name}_{mask_suffix}.png") != 0)
            print(name, key, "exact RGB and validity", valid.sum())


if __name__ == "__main__":
    main()
