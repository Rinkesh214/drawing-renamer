import csv

from drawing_renamer.cli import main


def rows(path):
    with open(path, newline="") as fh:
        return list(csv.reader(fh))


def test_plan_csv_written_on_dry_run(tmp_path):
    (tmp_path / "scan1.pdf").write_text("1")
    (tmp_path / "scan2.pdf").write_text("2")
    m = tmp_path / "map.csv"
    m.write_text("old,new\nscan1,B-1\nscan2,B-2\n")
    out = tmp_path / "plan.csv"
    assert main([str(tmp_path), "--map", str(m), "--plan-csv", str(out)]) == 0
    assert rows(out) == [["old", "new"], ["scan1.pdf", "B-1.pdf"], ["scan2.pdf", "B-2.pdf"]]
    assert (tmp_path / "scan1.pdf").exists()  # dry run renamed nothing


def test_plan_csv_not_written_when_plan_rejected(tmp_path):
    (tmp_path / "a.pdf").write_text("1")
    (tmp_path / "b.pdf").write_text("2")
    m = tmp_path / "map.csv"
    m.write_text("a,same\nb,same\n")
    out = tmp_path / "plan.csv"
    assert main([str(tmp_path), "--map", str(m), "--plan-csv", str(out)]) == 1
    assert not out.exists()


def test_plan_csv_can_be_reused_as_map(tmp_path):
    work = tmp_path / "drw"
    work.mkdir()
    (work / "ISO_101_A.pdf").write_text("x")
    out = tmp_path / "plan.csv"
    args = ["--pattern", r"ISO_(\d+)_(\w)", "--template", "LINE-{1}-Rev{2}"]
    assert main([str(work), *args, "--plan-csv", str(out)]) == 0
    assert main([str(work), "--map", str(out), "--apply"]) == 0
    assert (work / "LINE-101-RevA.pdf").read_text() == "x"
