"""Build the reproducibility archive and, on request, its local data companion."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
STAGE6 = HERE.parent
OPTI = STAGE6.parent
STAGE1 = OPTI / "Stage_1_Mathematical_Model"
STAGE2 = OPTI / "Stage_2_Real_Image_Correction"
CATALOG = OPTI / "Stage_0_Data_Audit" / "candidate_test_set.csv"
LOCAL = STAGE6 / "University_Local"


def add_files(zip_file, paths):
    for path in sorted(paths):
        if path.is_file() and "__pycache__" not in path.parts:
            zip_file.write(path, path.relative_to(OPTI))


def data_catalog():
    with CATALOG.open(newline="", encoding="utf-8") as stream:
        return [row for row in csv.DictReader(stream) if row["sample_id"] in {"P01", "P02", "P03", "P04"}]


def reproducibility(destination, catalog):
    retained_names = ("sample_id", "slope_id", "camera_id", "capture_datetime", "modality",
                      "original_path", "image_width", "image_height", "sha256")
    cleaned = io.StringIO(newline="")
    writer = csv.DictWriter(cleaned, retained_names)
    writer.writeheader()
    for row in catalog:
        record = {key: row[key] for key in retained_names}
        path = Path(record["original_path"])
        record["original_path"] = str(Path("source_data") / path.parent.name / path.name)
        writer.writerow(record)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED, compresslevel=4) as archive:
        archive.write(HERE / "README.md", "README.md")
        archive.writestr("Stage_0_Data_Audit/candidate_test_set.csv", cleaned.getvalue())
        add_files(archive, (
            STAGE1 / "README.md", STAGE1 / "requirements.txt", STAGE1 / "report_en.md",
            *STAGE1.glob("src/*.py"), *STAGE1.glob("experiments/*.py"), *STAGE1.glob("tests/*.py"),
            *STAGE1.glob("results/*.csv*"), *STAGE1.glob("results/rasters/native_*.png"),
            STAGE2 / "README.md", STAGE2 / "requirements.txt", STAGE2 / "report_en.md",
            STAGE2 / "sensitivity_protocol.json", *STAGE2.glob("*.py"),
            *STAGE2.glob("results/*.csv*"), STAGE2 / "results" / "protocol.sha256",
            HERE / "make_figures.py", *STAGE6.glob("Quality_Assurance/*.py"),
            STAGE6 / "Quality_Assurance" / "Claim_Traceability.csv",
        ))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def restricted(destination, source_root, catalog):
    entries = {}
    for row in catalog:
        original_path = Path(row["original_path"])
        rel = Path(original_path.parent.name) / original_path.name
        original = source_root / rel
        if digest(original) != row["sha256"]:
            raise ValueError(f"Checksum mismatch for {row['sample_id']}")
        entries[Path("source_data") / rel] = original
    private = STAGE2 / "review_private"
    for src in sorted(private.glob("*")) + sorted((private / "diagnostics").glob("*")):
        if src.is_file() and src.name != "artifact_manifest.csv":
            entries[src.relative_to(OPTI)] = src
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED, compresslevel=4) as archive:
        for member, source in sorted(entries.items()):
            archive.write(source, member)
        manifest = "".join(f"{digest(path)}  {name.as_posix()}\n" for name, path in sorted(entries.items()))
        archive.writestr("MANIFEST.sha256", manifest)
        archive.writestr("README.txt",
                         "Biosphere 2 LEO, four audited PiCam 27 source JPEGs and the frozen\n"
                         "Stage 2 extraction inputs, points, and diagnostics. Restricted access.\n"
                         "Extract beside Supplementary_Materials.zip as described in its README.\n"
                         "MANIFEST.sha256 covers all source and diagnostic payload files.\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--photo-root", type=Path, help="Authorized parent directory of the audited dates")
    args = parser.parse_args()
    LOCAL.mkdir(mode=0o700, exist_ok=True)
    catalog = data_catalog()
    reproducibility(LOCAL / "Supplementary_Materials.zip", catalog)
    if args.photo_root:
        restricted(LOCAL / "Restricted_Stage2_Data_And_Review.zip", args.photo_root, catalog)


if __name__ == "__main__":
    main()
