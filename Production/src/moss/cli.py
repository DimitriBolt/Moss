"""Command line for a single configured source at a time."""
import argparse
from contextlib import closing
from datetime import date
import json
import sqlite3
import sys

from .catalog import check_scope, connect, inventory, records, summary
from .config import load_config
from .sources.local import LocalSource


def main(argv=None):
    parser = argparse.ArgumentParser(prog="moss")
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("inventory")
    scan.add_argument("--dry-run", action="store_true")
    scan.add_argument("--verify-all", action="store_true", help="rehash all bytes (also the default)")
    catalog = commands.add_parser("catalog").add_subparsers(dest="action", required=True)
    report = catalog.add_parser("summary")
    rows = catalog.add_parser("list")
    for key in ("slope", "camera", "date", "date-from", "date-to", "modality", "product", "status", "freshness"):
        rows.add_argument("--" + key)
    box = commands.add_parser("box").add_subparsers(dest="action", required=True)
    probe = box.add_parser("probe")
    manifest = box.add_parser("manifest")
    authorize = box.add_parser("authorize")
    refresh = box.add_parser("refresh")
    for cmd in (scan, report, rows, probe, manifest, authorize, refresh):
        cmd.add_argument("--config", required=True)
        cmd.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2
    try:
        code = 0
        if args.command == "box" and args.action in ("authorize", "refresh"):
            from .sources.box import client_for

            if not config.box:
                raise ValueError("Box configuration required")
            result = client_for(config, oauth_action=args.action)
        elif args.command == "box" or (args.command == "inventory" and config.box):
            from .sources.box import BoxSource
            source = BoxSource(config)
            if args.command == "box":
                result = source.probe() if args.action == "probe" else source.manifest()
                code = int(result.get("state") == "partial")
            else:
                result = source.plan()
                code = int(bool(result["reasons"]))
                if not args.dry_run:
                    print(json.dumps({"plan": result}), file=sys.stderr, flush=True)
                    with closing(connect(config)) as db:
                        result = inventory(db, source)
                        code = int(bool(result["problems"] or result["state"] != "complete"))
                        result["summary"] = summary(db, config.source_id)
        elif args.command == "inventory":
            with closing(connect(config, memory=args.dry_run)) as db:
                result = inventory(db, LocalSource(config))
                code = int(bool(result["problems"] or result["state"] != "complete"))
                result["summary"] = summary(db, config.source_id)
        else:
            with closing(connect(config, readonly=True)) as db:
                # Use one snapshot for scope validation and the report.
                db.execute("BEGIN")
                check_scope(db, config)
                if args.action == "summary":
                    result = summary(db, config.source_id)
                else:
                    filters = {key: value for key, value in vars(args).items()
                               if key not in ("action", "command", "config", "json")}
                    for key in ("date", "date_from", "date_to"):
                        if filters[key]:
                            date.fromisoformat(filters[key])
                    result = list(records(db, config.source_id, filters))
        print(json.dumps(result, indent=None if args.json else 2, ensure_ascii=False))
        return code
    except (sqlite3.Error, OSError, ValueError) as exc:
        print(f"Inventory error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
