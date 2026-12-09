"""Inspect stored pixels and a small allowlist of capture tags."""
from datetime import datetime
import re
from pathlib import Path
import warnings
from PIL import Image, UnidentifiedImageError

TAGS = {271: "make", 272: "model", 274: "orientation", 306: "datetime",
        36867: "original", 36868: "digitized", 36880: "offset",
        36881: "offset_original", 36882: "offset_digitized", 37386: "focal_length",
        40961: "color_space", 42035: "lens_make", 42036: "lens_model"}
EXTENSIONS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG"}


def inspect(stream, name, config):
    ext = Path(name).suffix.lower()
    result = dict(extension=ext, decoded=False, exif_state="unread", exif={})
    issues = []
    try:
        stream.seek(0)
        header = stream.read(26)
        stream.seek(0)
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(stream) as im:
                result.update(format=im.format, width=im.width, height=im.height,
                              mode=im.mode, channels=len(im.getbands()))
                if im.format not in config.formats or im.width * im.height > config.max_pixels:
                    return result, "unsupported", ["format_or_pixel_limit"]
                result["bits_per_sample"] = header[24] if im.format == "PNG" else getattr(im, "bits", None)
                im.verify()
            stream.seek(0)
            with Image.open(stream) as im:
                im.load()
                result["decoded"] = True
                try:
                    exif = im.getexif()
                    values = dict(exif)
                    values.update(exif.get_ifd(34665))
                    result["exif_state"] = "present" if exif else "absent"
                    result["exif"] = {key: v if isinstance(v, (str, int)) else str(v)
                                      for tag, key in TAGS.items() if (v := values.get(tag)) is not None}
                except (OSError, ValueError, TypeError, SyntaxError, KeyError):
                    result["exif_state"] = "invalid"
                    issues.append("invalid_exif")
    except UnidentifiedImageError:
        return result, "corrupt" if ext in EXTENSIONS else "unsupported", ["unidentified_format"]
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        return result, "unsupported", ["pixel_limit"]
    except (OSError, SyntaxError, ValueError, EOFError):
        return result, "corrupt", ["decode_failed"]
    if EXTENSIONS.get(ext) != result["format"]:
        issues.append("extension_format_mismatch")
    return result, None, issues


NAME = re.compile(r"(RGB|IR)-([A-Za-z0-9]+)-PICAM-(\d+)-(\d{4}-\d{2}-\d{2})-(\d{6})(.*)", re.I)


def identify(name, meta, failure, issues, config):
    path = Path(name)
    dirs = [d for d in path.parts[:-1] if d in config.derivatives]
    dates = [d for d in path.parts[:-1] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d)]
    record = dict(slope=None, camera=None, modality=None, product="unknown",
                  folder_dates=dates, date=None, filename_time=None)
    match = NAME.fullmatch(path.stem)
    if match:
        modality, slope, camera, day, clock, suffix = match.groups()
        record.update(modality=modality.upper(), slope=slope if slope in config.slopes else None,
                      camera=camera if camera in config.cameras else None)
        try:
            stamp = datetime.strptime(day + clock, "%Y-%m-%d%H%M%S")
            record.update(date=day, filename_time=stamp.isoformat())
        except ValueError:
            issues.append("invalid_filename_time")
        if len(dirs) == 1:
            end, product = config.derivatives[dirs[0]]
            if suffix == end and meta.get("format") == "PNG":
                record["product"] = product
        elif not dirs and not suffix and meta.get("format") == "JPEG":
            record["product"] = "original"
    if not all(record[k] for k in ("camera", "slope", "modality")) or record["product"] == "unknown":
        issues.append("unrecognized_name_or_product")
    observed = set(dates)
    if record["date"]:
        observed.add(record["date"])
    for field in ("original", "digitized", "datetime"):
        value = meta["exif"].get(field)
        if value:
            try:
                observed.add(datetime.strptime(value, "%Y:%m:%d %H:%M:%S").date().isoformat())
            except (ValueError, TypeError):
                issues.append("invalid_exif_time")
    if len(observed) > 1:
        issues.append("conflicting_dates")
    record["status"] = failure or ("needs_review" if issues else
                                   "original" if record["product"] == "original" else "derived")
    record["reasons"] = issues
    return record
