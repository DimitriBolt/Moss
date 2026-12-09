"""Validated inventory scope. Relative filesystem paths start at the TOML file."""
from dataclasses import dataclass
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class Config:
    source_id: str
    root: Path
    catalog: Path
    slopes: tuple
    cameras: tuple
    formats: tuple
    derivatives: dict
    page_size: int
    max_pixels: int
    include: tuple
    box: dict | None = None


def strings(value):
    if not isinstance(value, list) or not value or not all(
        isinstance(item, str) and item.strip() for item in value
    ) or len(set(value)) != len(value):
        raise ValueError("expected distinct nonempty strings")
    return tuple(value)


def load_config(path):
    path = Path(path)
    with path.open("rb") as stream:
        data = tomllib.load(stream)
    if "box" in data:
        b = data["box"]
        keys = {"folder_id", "max_files", "max_bytes", "timeout_ms"}
        allowed = (keys | {"token_env"}, keys | {"oauth_dir"})
        if not isinstance(b, dict) or b.keys() - {"shared_link_file"} not in allowed:
            raise ValueError("invalid Box settings")
        if not isinstance(b["folder_id"], str) or not b["folder_id"].isascii() or not b["folder_id"].isdigit() or b["folder_id"] == "0":
            raise ValueError("expected a non-root Box folder ID")
        if "oauth_dir" in b:
            if not isinstance(b["oauth_dir"], str) or not b["oauth_dir"].strip():
                raise ValueError("invalid Box OAuth directory")
            oauth_dir = path.parent / b["oauth_dir"]
            if oauth_dir.name in ("", ".", ".."):
                raise ValueError("invalid Box OAuth directory")
            b["oauth_dir"] = oauth_dir.parent.resolve() / oauth_dir.name
        elif not isinstance(b["token_env"], str) or not b["token_env"].startswith("MOSS_BOX_") or not b["token_env"].isidentifier():
            raise ValueError("expected a protected MOSS_BOX_ environment reference")
        if "shared_link_file" in b:
            if not isinstance(b["shared_link_file"], str) or not b["shared_link_file"].strip():
                raise ValueError("invalid Box shared link file")
            link_file = path.parent / b["shared_link_file"]
            b["shared_link_file"] = link_file.parent.resolve() / link_file.name
        for key, limit in (("max_files", 20), ("max_bytes", 512 * 1024**2), ("timeout_ms", 120000)):
            if type(b[key]) is not int or not 1 <= b[key] <= limit:
                raise ValueError("invalid Box pilot limit")
    required = {"root", "source_id", "catalog", "slopes", "cameras", "derivatives"}
    if not required <= data.keys() <= set(Config.__annotations__):
        raise ValueError("missing or unknown configuration key")
    for key in ("root", "catalog", "source_id"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise ValueError(f"invalid {key}")
    if (path.parent / data["catalog"]).is_symlink():
        raise ValueError("catalog cannot be a symbolic link")
    for key in ("root", "catalog"):
        data[key] = (path.parent / data[key]).resolve()
    root, catalog = data["root"], data["catalog"]
    if not root.is_dir() or (not data.get("box") and catalog.is_relative_to(root)) or not catalog.parent.is_dir():
        raise ValueError("check archive and external catalog directories")
    for key in ("slopes", "cameras"):
        data[key] = strings(data[key])
    data["formats"] = strings(data.get("formats", ["JPEG", "PNG"]))
    if not set(data["formats"]) <= {"JPEG", "PNG"}:
        raise ValueError("supported formats are JPEG and PNG")
    rules = data["derivatives"]
    if not isinstance(rules, dict):
        raise ValueError("invalid derivatives table")
    for directory, rule in rules.items():
        if not directory or "/" in directory or not isinstance(rule, list) or len(rule) != 2 or not all(
            isinstance(s, str) and s for s in rule
        ) or rule[1] in {"original", "unknown"}:
            raise ValueError("invalid derivative directory, suffix or product")
    for key, default in (("page_size", 128), ("max_pixels", 50_000_000)):
        data.setdefault(key, default)
        if type(data[key]) is not int or data[key] <= 0:
            raise ValueError(f"invalid {key}")
    data["include"] = strings(data["include"]) if "include" in data else ()
    for name in data["include"]:
        if Path(name).is_absolute() or ".." in Path(name).parts or str(Path(name)) != name or name == ".":
            raise ValueError("include requires canonical relative filenames")
    if data.get("box") and (data["page_size"] > 1000 or any(not n.isascii() or not n.isdigit() for n in data["include"])):
        raise ValueError("Box requires numeric file IDs and page size <= 1000")
    return Config(**data)
