from drawing_renamer.cli import main


def test_missing_folder_exits_2(tmp_path):
    assert main([str(tmp_path / "nope"), "--pattern", "x", "--template", "y"]) == 2


def test_pattern_without_template_exits_2(tmp_path):
    assert main([str(tmp_path), "--pattern", "x"]) == 2


def test_dry_run_exits_0_and_keeps_files(tmp_path):
    (tmp_path / "a.pdf").write_text("x")
    assert main([str(tmp_path), "--pattern", "a", "--template", "b"]) == 0
    assert (tmp_path / "a.pdf").exists()


def test_bad_map_exits_1(tmp_path):
    assert main([str(tmp_path), "--map", str(tmp_path / "missing.csv")]) == 1
