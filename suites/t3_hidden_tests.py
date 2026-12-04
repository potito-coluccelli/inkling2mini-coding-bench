import csv
import io
import json
from datetime import date

from todo.cli import main
from todo.storage import Storage


def run(db, *argv):
    out = io.StringIO()
    rc = main(["--db", str(db), *argv], out=out)
    return rc, out.getvalue()


def lines(db, *argv):
    return run(db, "list", *argv)[1].splitlines()


def setup(db):
    run(db, "add", "write report", "--due", "2025-05-10", "--tag", "work")
    run(db, "add", "groceries", "--tag", "home", "--tag", "errand", "--tag", "home")
    run(db, "add", "call mom")
    run(db, "add", "pay tax", "--due", "2025-04-01", "--tag", "home")
    run(db, "done", "2")


def test_tags_display(tmp_path):
    db = tmp_path / "t.json"; setup(db)
    assert lines(db) == [
        "[ ] 1: write report (due 2025-05-10) #work",
        "[x] 2: groceries #home #errand",
        "[ ] 3: call mom",
        "[ ] 4: pay tax (due 2025-04-01) #home",
    ]


def test_filter_tag(tmp_path):
    db = tmp_path / "t.json"; setup(db)
    assert [l.split(":")[0] for l in lines(db, "--tag", "home")] == ["[x] 2", "[ ] 4"]
    assert lines(db, "--tag", "nope") == []


def test_filter_status(tmp_path):
    db = tmp_path / "t.json"; setup(db)
    assert len(lines(db, "--status", "open")) == 3
    assert lines(db, "--status", "done") == ["[x] 2: groceries #home #errand"]
    assert len(lines(db, "--status", "all")) == 4
    assert lines(db, "--status", "open", "--tag", "home") == ["[ ] 4: pay tax (due 2025-04-01) #home"]


def test_sort_due(tmp_path):
    db = tmp_path / "t.json"; setup(db)
    run(db, "add", "same day", "--due", "2025-04-01")
    ids = [l.split(":")[0][4:] for l in lines(db, "--sort", "due")]
    assert ids == ["4", "5", "1", "2", "3"]
    assert [l.split(":")[0][4:] for l in lines(db, "--sort", "id")] == ["1", "2", "3", "4", "5"]


def test_remove(tmp_path, capsys):
    db = tmp_path / "t.json"; setup(db)
    assert run(db, "remove", "3") == (0, "removed 3\n")
    assert [l.split(":")[0][4:] for l in lines(db)] == ["1", "2", "4"]
    assert run(db, "remove", "3")[0] == 1
    assert "no task 3" in capsys.readouterr().err
    assert run(db, "add", "new") == (0, "added 5\n")


def test_export_csv(tmp_path):
    db = tmp_path / "t.json"; setup(db)
    run(db, "add", 'quote "this", ok')
    dest = tmp_path / "out.csv"
    assert run(db, "export", "--csv", str(dest)) == (0, "exported 5 tasks\n")
    rows = list(csv.reader(dest.open(newline="")))
    assert rows[0] == ["id", "title", "done", "due", "tags"]
    assert rows[1] == ["1", "write report", "false", "2025-05-10", "work"]
    assert rows[2] == ["2", "groceries", "true", "", "home;errand"]
    assert rows[3] == ["3", "call mom", "false", "", ""]
    assert rows[5] == ["5", 'quote "this", ok', "false", "", ""]


def test_old_file_with_new_features(tmp_path):
    db = tmp_path / "old.json"
    db.write_text(json.dumps({"next_id": 3, "tasks": [
        {"id": 1, "title": "legacy", "done": False, "due": None},
        {"id": 2, "title": "legacy2", "done": True, "due": "2020-01-01"}]}))
    assert lines(db, "--tag", "x") == []
    assert lines(db, "--status", "done") == ["[x] 2: legacy2 (due 2020-01-01)"]
    assert run(db, "add", "n", "--tag", "t") == (0, "added 3\n")
    assert Storage(db).get(3).tags == ["t"]
    assert Storage(db).get(1).tags == []
