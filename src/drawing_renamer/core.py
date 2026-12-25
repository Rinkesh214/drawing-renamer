"""Core logic: build a rename plan, validate it, apply it."""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

# Characters not allowed in Windows file names (the common lowest denominator).
_BAD_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class PlanError(Exception):
    """Raised when a rename plan is unsafe."""


@dataclass(frozen=True)
class Rename:
    src: Path
    dst: Path


def sanitize(name: str) -> str:
    """Replace characters that are invalid in file names and trim spaces/dots."""
    cleaned = _BAD_CHARS.sub("_", name).strip().rstrip(".")
    if not cleaned:
        raise PlanError("empty file name after sanitising")
    return cleaned


def read_map(csv_path: Path) -> Dict[str, str]:
    """Read a CSV with two columns: old name, new name. A header row is optional.

    A header row is detected when the first cell is 'old', 'old_name' or 'from'
    (case-insensitive).
    """
    mapping: Dict[str, str] = {}
    with open(csv_path, newline="", encoding="utf-8-sig") as fh:
        for i, row in enumerate(csv.reader(fh)):
            if not row or all(not c.strip() for c in row):
                continue
            if len(row) < 2:
                raise PlanError(f"{csv_path}:{i + 1}: expected 2 columns, got {len(row)}")
            old, new = row[0].strip(), row[1].strip()
            if i == 0 and old.lower() in {"old", "old_name", "from"}:
                continue
            if old in mapping:
                raise PlanError(f"{csv_path}:{i + 1}: duplicate old name {old!r}")
            mapping[old] = new
    return mapping


def _with_ext(new: str, src: Path) -> str:
    """Keep the original extension if the new name has none."""
    return new if Path(new).suffix else new + src.suffix


def plan_from_map(folder: Path, mapping: Dict[str, str]) -> List[Rename]:
    """Plan renames from an explicit old->new map. Names match with or without extension."""
    files = {p.name: p for p in folder.iterdir() if p.is_file()}
    by_stem = {p.stem: p for p in files.values()}
    plan: List[Rename] = []
    for old, new in mapping.items():
        src = files.get(old) or by_stem.get(old)
        if src is None:
            raise PlanError(f"file not found in {folder}: {old!r}")
        plan.append(Rename(src, folder / sanitize(_with_ext(new, src))))
    return plan


def plan_from_pattern(
    folder: Path,
    pattern: str,
    template: str,
    glob: str = "*.pdf",
    start: int = 1,
) -> List[Rename]:
    """Plan renames using a regex ``pattern`` applied to each file stem.

    ``template`` can use regex groups ({1}, {2}, or {name} for named groups)
    and ``{n}`` / ``{n:03d}`` for a running counter. Files that do not match
    the pattern are skipped.
    """
    rx = re.compile(pattern)
    plan: List[Rename] = []
    n = start
    for src in sorted(folder.glob(glob)):
        if not src.is_file():
            continue
        m = rx.search(src.stem)
        if not m:
            continue
        positional = ("",) + tuple(g or "" for g in m.groups())  # so {1} is group 1
        named = {k: v or "" for k, v in m.groupdict().items()}
        try:
            new = template.format(*positional, n=n, **named)
        except (KeyError, IndexError) as exc:
            raise PlanError(f"template refers to unknown field {exc}") from exc
        plan.append(Rename(src, folder / sanitize(_with_ext(new, src))))
        n += 1
    return plan


def validate(plan: List[Rename]) -> None:
    """Refuse plans that would overwrite or collide."""
    seen: Dict[Path, Path] = {}
    sources = {r.src for r in plan}
    for r in plan:
        key = Path(str(r.dst).lower())  # case-insensitive filesystems
        if key in seen:
            raise PlanError(f"two files would become {r.dst.name!r}: {seen[key].name!r} and {r.src.name!r}")
        seen[key] = r.src
        if r.dst.exists() and r.dst not in sources and r.dst != r.src:
            raise PlanError(f"target already exists: {r.dst.name!r}")


def write_undo_csv(plan: List[Rename], path: Path) -> int:
    """Write a map CSV (new name, old name) that reverses the plan via --map."""
    todo = [r for r in plan if r.src != r.dst]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["old", "new"])
        for r in todo:
            w.writerow([r.dst.name, r.src.name])
    return len(todo)


def write_plan_csv(plan: List[Rename], path: Path) -> int:
    """Write the planned renames (old name, new name) to a CSV for review or records."""
    todo = [r for r in plan if r.src != r.dst]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["old", "new"])
        for r in todo:
            w.writerow([r.src.name, r.dst.name])
    return len(todo)


def apply(plan: List[Rename], dry_run: bool = True, log: Optional[List[str]] = None) -> int:
    """Apply the plan. Uses temp names so swaps (a->b, b->a) are safe. Returns count renamed."""
    validate(plan)
    todo = [r for r in plan if r.src != r.dst]
    if log is not None:
        log.extend(f"{r.src.name} -> {r.dst.name}" for r in todo)
    if dry_run:
        return len(todo)
    temps = []
    for i, r in enumerate(todo):
        tmp = r.src.with_name(f".drawing-renamer-{i}.tmp")
        r.src.rename(tmp)
        temps.append((tmp, r.dst))
    for tmp, dst in temps:
        tmp.rename(dst)
    return len(todo)

def unmapped_files(folder: Path, plan: List[Rename], glob: Optional[str] = None) -> List[Path]:
    """Files in the folder that the plan does not rename.

    With glob, only files matching that pattern are considered (pattern mode).
    Otherwise every file in the folder is considered (map mode).
    """
    planned = {r.src for r in plan}
    if glob is None:
        candidates = [p for p in folder.iterdir() if p.is_file()]
    else:
        candidates = [p for p in folder.glob(glob) if p.is_file()]
    return sorted((p for p in candidates if p not in planned), key=lambda p: p.name.lower())

