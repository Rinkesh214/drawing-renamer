"""Command line interface."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .core import PlanError, apply, plan_from_map, plan_from_pattern, read_map, unmapped_files, validate, write_plan_csv, write_undo_csv


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="drawing-renamer",
        description="Bulk-rename drawing files from a CSV map or a regex pattern. Dry-run by default.",
    )
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("folder", type=Path, help="folder containing the files")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--map", type=Path, metavar="CSV", help="CSV with columns: old name, new name")
    src.add_argument("--pattern", metavar="REGEX", help="regex applied to each file name (without extension)")
    p.add_argument("--template", help="new name for --pattern, e.g. 'PID-{1}_Rev{2}' or 'LINE-{n:03d}'")
    p.add_argument("--glob", default="*.pdf", help="files to consider with --pattern (default: *.pdf)")
    p.add_argument("--start", type=int, default=1, help="first value of {n} (default: 1)")
    p.add_argument("--apply", action="store_true", help="really rename (default is a dry run)")
    p.add_argument("--undo-csv", type=Path, metavar="CSV", help="with --apply, write a map CSV that reverses the renames")
    p.add_argument("--plan-csv", type=Path, metavar="CSV", help="save the planned renames (old, new) to a CSV, in a dry run or with --apply")
    p.add_argument("--unmapped", action="store_true", help="also list files in the folder that the plan does not rename")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.folder.is_dir():
        print(f"error: not a folder: {args.folder}", file=sys.stderr)
        return 2
    try:
        if args.map:
            plan = plan_from_map(args.folder, read_map(args.map))
        else:
            if not args.template:
                print("error: --pattern needs --template", file=sys.stderr)
                return 2
            plan = plan_from_pattern(args.folder, args.pattern, args.template, args.glob, args.start)
        if args.plan_csv:
            validate(plan)
            write_plan_csv(plan, args.plan_csv)
        log: List[str] = []
        if args.undo_csv and args.apply:
            write_undo_csv(plan, args.undo_csv)
        count = apply(plan, dry_run=not args.apply, log=log)
    except (PlanError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    for line in log:
        print(line)
    verb = "renamed" if args.apply else "would rename (dry run, use --apply)"
    print(f"{count} file(s) {verb}")
    if args.unmapped:
        glob = None if args.map else args.glob
        leftover = unmapped_files(args.folder, plan, glob)
        skip = set()
        for extra in (args.map, args.plan_csv, args.undo_csv):
            if extra is not None:
                skip.add(extra.resolve())
        leftover = [p for p in leftover if p.resolve() not in skip]
        if leftover:
            print(f"{len(leftover)} file(s) not in the plan:")
            for p in leftover:
                print(f"  {p.name}")
        else:
            print("0 file(s) not in the plan")
    return 0


if __name__ == "__main__":
    sys.exit(main())
