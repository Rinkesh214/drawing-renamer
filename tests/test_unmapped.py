from drawing_renamer.cli import main


def test_unmapped_lists_files_missing_from_map(tmp_path, capsys):
    (tmp_path / "scan1.pdf").write_text("1")
    (tmp_path / "scan2.pdf").write_text("2")
    (tmp_path / "notes.txt").write_text("n")
    m = tmp_path / "map.csv"
    m.write_text("old,new\nscan1,PID-1\n")
    assert main([str(tmp_path), "--map", str(m), "--unmapped"]) == 0
    out = capsys.readouterr().out
    assert "2 file(s) not in the plan:" in out
    leftover = out.split("not in the plan:")[1]
    assert "  notes.txt" in leftover
    assert "  scan2.pdf" in leftover
    assert "  scan1.pdf" not in leftover


def test_unmapped_pattern_respects_glob(tmp_path, capsys):
    (tmp_path / "ISO_101_A.pdf").write_text("x")
    (tmp_path / "other.pdf").write_text("y")
    (tmp_path / "sheet.dwg").write_text("z")
    args = ["--pattern", r"ISO_(\d+)_(\w)", "--template", "LINE-{1}-Rev{2}", "--unmapped"]
    assert main([str(tmp_path), *args]) == 0
    out = capsys.readouterr().out
    leftover = out.split("not in the plan:")[1]
    assert "other.pdf" in leftover
    assert "sheet.dwg" not in leftover
    assert "ISO_101_A.pdf" not in leftover


def test_unmapped_none_left(tmp_path, capsys):
    (tmp_path / "scan1.pdf").write_text("1")
    m = tmp_path / "map.csv"
    m.write_text("scan1,PID-1\n")
    assert main([str(tmp_path), "--map", str(m), "--unmapped"]) == 0
    assert "0 file(s) not in the plan" in capsys.readouterr().out
