from drawing_renamer.cli import main


def test_undo_csv_restores_names(tmp_path):
    work = tmp_path / "drw"
    work.mkdir()
    (work / "scan1.pdf").write_text("1")
    (work / "scan2.pdf").write_text("2")
    m = tmp_path / "map.csv"
    m.write_text("old,new\nscan1,A-1\nscan2,A-2\n")
    undo = tmp_path / "undo.csv"
    assert main([str(work), "--map", str(m), "--apply", "--undo-csv", str(undo)]) == 0
    assert (work / "A-1.pdf").read_text() == "1"
    assert main([str(work), "--map", str(undo), "--apply"]) == 0
    assert (work / "scan1.pdf").read_text() == "1"
    assert (work / "scan2.pdf").read_text() == "2"


def test_undo_csv_not_written_on_dry_run(tmp_path):
    (tmp_path / "a.pdf").write_text("x")
    undo = tmp_path / "undo.csv"
    assert main([str(tmp_path), "--pattern", "a", "--template", "b", "--undo-csv", str(undo)]) == 0
    assert not undo.exists()
