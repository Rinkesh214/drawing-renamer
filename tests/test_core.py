import pytest

from drawing_renamer.cli import main
from drawing_renamer.core import (
    PlanError, apply, plan_from_map, plan_from_pattern, read_map, sanitize, validate,
)


def touch(folder, *names):
    for n in names:
        (folder / n).write_text("x")


def test_sanitize_replaces_bad_chars():
    assert sanitize('P&ID: 01/02?.pdf') == "P&ID_ 01_02_.pdf"


def test_sanitize_rejects_empty():
    with pytest.raises(PlanError):
        sanitize("  ..")


def test_read_map_with_header_and_blank_lines(tmp_path):
    f = tmp_path / "m.csv"
    f.write_text("old,new\na,b\n\nc,d\n")
    assert read_map(f) == {"a": "b", "c": "d"}


def test_read_map_duplicate_old(tmp_path):
    f = tmp_path / "m.csv"
    f.write_text("a,b\na,c\n")
    with pytest.raises(PlanError):
        read_map(f)


def test_plan_from_map_keeps_extension(tmp_path):
    touch(tmp_path, "scan001.pdf")
    plan = plan_from_map(tmp_path, {"scan001": "PID-100"})
    assert plan[0].dst.name == "PID-100.pdf"


def test_plan_from_map_missing_file(tmp_path):
    with pytest.raises(PlanError):
        plan_from_map(tmp_path, {"nope": "x"})


def test_pattern_with_groups_and_counter(tmp_path):
    touch(tmp_path, "ISO_101_A.pdf", "ISO_102_B.pdf", "other.pdf")
    plan = plan_from_pattern(tmp_path, r"ISO_(\d+)_(\w)", "LINE-{1}-Rev{2}-{n:02d}")
    assert [r.dst.name for r in plan] == ["LINE-101-RevA-01.pdf", "LINE-102-RevB-02.pdf"]


def test_pattern_unknown_field(tmp_path):
    touch(tmp_path, "a1.pdf")
    with pytest.raises(PlanError):
        plan_from_pattern(tmp_path, r"a(\d)", "{9}")


def test_validate_detects_duplicate_targets(tmp_path):
    touch(tmp_path, "a.pdf", "b.pdf")
    plan = plan_from_map(tmp_path, {"a": "same", "b": "SAME"})
    with pytest.raises(PlanError):
        validate(plan)


def test_validate_detects_existing_target(tmp_path):
    touch(tmp_path, "a.pdf", "keep.pdf")
    plan = plan_from_map(tmp_path, {"a": "keep"})
    with pytest.raises(PlanError):
        validate(plan)


def test_dry_run_changes_nothing(tmp_path):
    touch(tmp_path, "a.pdf")
    plan = plan_from_map(tmp_path, {"a": "b"})
    assert apply(plan, dry_run=True) == 1
    assert (tmp_path / "a.pdf").exists() and not (tmp_path / "b.pdf").exists()


def test_apply_swaps_safely(tmp_path):
    (tmp_path / "a.pdf").write_text("A")
    (tmp_path / "b.pdf").write_text("B")
    plan = plan_from_map(tmp_path, {"a": "b", "b": "a"})
    apply(plan, dry_run=False)
    assert (tmp_path / "a.pdf").read_text() == "B"
    assert (tmp_path / "b.pdf").read_text() == "A"


def test_cli_dry_run_then_apply(tmp_path, capsys):
    touch(tmp_path, "scan1.pdf")
    csv_file = tmp_path / "map.csv"
    csv_file.write_text("old,new\nscan1,DWG-001\n")
    assert main([str(tmp_path), "--map", str(csv_file)]) == 0
    assert (tmp_path / "scan1.pdf").exists()
    assert "dry run" in capsys.readouterr().out
    assert main([str(tmp_path), "--map", str(csv_file), "--apply"]) == 0
    assert (tmp_path / "DWG-001.pdf").exists()


def test_cli_errors(tmp_path, capsys):
    assert main([str(tmp_path / "missing"), "--pattern", "x", "--template", "y"]) == 2
    assert main([str(tmp_path), "--pattern", "x"]) == 2
    assert main([str(tmp_path), "--map", str(tmp_path / "none.csv")]) == 1
