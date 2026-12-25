# drawing-renamer

Bulk-rename drawing files (PDFs by default) from a CSV map or a regex pattern.
Built for engineering offices where scanned or exported drawings arrive as
`scan001.pdf`, `scan002.pdf` ... and must be renamed to the document numbers.

- **Dry run by default.** Nothing is renamed until you pass `--apply`.
- **Safe.** Refuses to overwrite files, detects two files getting the same name
  (case-insensitive, like Windows), and handles swaps (`a -> b`, `b -> a`).
- **Windows-safe names.** Characters such as `: / ? *` are replaced with `_`.
- **No dependencies.** Python 3.9+ standard library only.

## Install

```bash
pip install .
```

## Usage

### 1. From a CSV map

`map.csv` (header row optional):

```csv
old,new
scan001,PID-1001-Rev0
scan002,PID-1002-Rev0
```

```bash
drawing-renamer ./drawings --map map.csv           # preview
drawing-renamer ./drawings --map map.csv --apply   # rename
```

Names can be given with or without extension; the original extension is kept
when the new name has none.

### 2. From a pattern

```bash
# ISO_101_A.pdf -> LINE-101-RevA-01.pdf
drawing-renamer ./drawings --pattern 'ISO_(\d+)_(\w)' --template 'LINE-{1}-Rev{2}-{n:02d}'
```

- `{1}`, `{2}` ... are regex groups; `{name}` works for named groups.
- `{n}` is a running counter (`--start` sets the first value, `{n:03d}` pads).
- `--glob '*.dwg'` changes which files are considered (default `*.pdf`).
- Files that do not match the pattern are left alone.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success (including a dry run) |
| 1 | The plan was rejected (collision, overwrite, bad map) or a file error occurred |
| 2 | Bad usage: folder missing, or `--pattern` without `--template` |

## Development

```bash
pip install -e . pytest
pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under the [MIT License](LICENSE).

## Undoing a rename

Add `--undo-csv undo.csv` together with `--apply` to save a map that reverses the renames. Run `drawing-renamer ./drawings --map undo.csv --apply` to go back.

## Saving the plan

Add `--plan-csv plan.csv` to save the planned renames (old name, new name) to a CSV, during a dry run or with `--apply`. The saved file can be checked or shared first, and later used as the map with `--map plan.csv`. Nothing is written if the plan is rejected.

## Files not in the plan

Add `--unmapped` to list files in the folder that the plan does not rename. With `--map`, every file in the folder is checked. With `--pattern`, only files matching `--glob` are checked (default `*.pdf`). The map, plan, and undo CSV files are left out of that list when they sit in the same folder. This is a listing only; it does not change the exit code or rename anything extra.

