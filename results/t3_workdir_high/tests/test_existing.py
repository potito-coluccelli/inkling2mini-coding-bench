import io
import json
from datetime import date

from todo.cli import main
from todo.storage import Storage


def run(db, *argv):
    out = io.StringIO()
    rc = main(["--db", str(db), *argv], out=out)
    return rc, out.getvalue()


def test_add_and_list(tmp_path):
    db = tmp_path / "t.json"
    assert run(db, "add", "buy milk") == (0, "added 1\n")
    assert run(db, "add", "pay rent", "--due", "2025-03-01") == (0, "added 2\n")
    rc, out = run(db, "list")
    assert out == "[ ] 1: buy milk\n[ ] 2: pay rent (due 2025-03-01)\n"


def test_done(tmp_path):
    db = tmp_path / "t.json"
    run(db, "add", "a")
    assert run(db, "done", "1") == (0, "completed 1\n")
    assert run(db, "list")[1] == "[x] 1: a\n"
    assert run(db, "done", "9")[0] == 1


def test_storage_roundtrip(tmp_path):
    s = Storage(tmp_path / "s.json")
    t = s.add("x", due=date(2024, 5, 6))
    assert s.get(t.id).due == date(2024, 5, 6)
    raw = json.loads((tmp_path / "s.json").read_text())
    assert raw["next_id"] == 2


def test_old_file_format_still_loads(tmp_path):
    # files written by older versions have no extra fields
    db = tmp_path / "old.json"
    db.write_text(json.dumps({"next_id": 2, "tasks": [{"id": 1, "title": "legacy", "done": False, "due": None}]}))
    assert run(db, "list")[1] == "[ ] 1: legacy\n"
