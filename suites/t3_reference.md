### FILE: todo/models.py
```python
from dataclasses import dataclass, field, asdict
from datetime import date
from typing import List, Optional


@dataclass
class Task:
    id: int
    title: str
    done: bool = False
    due: Optional[date] = None
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["due"] = self.due.isoformat() if self.due else None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        due = date.fromisoformat(d["due"]) if d.get("due") else None
        return cls(id=d["id"], title=d["title"], done=d.get("done", False), due=due, tags=list(d.get("tags", [])))
```

### FILE: todo/storage.py
```python
import json
from pathlib import Path
from typing import List

from .models import Task


class Storage:
    """Stores tasks in a JSON file: {"next_id": int, "tasks": [...]}."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def _load_raw(self) -> dict:
        if not self.path.exists():
            return {"next_id": 1, "tasks": []}
        return json.loads(self.path.read_text())

    def _save_raw(self, raw: dict) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(raw, indent=2))
        tmp.replace(self.path)

    def all(self) -> List[Task]:
        return [Task.from_dict(d) for d in self._load_raw()["tasks"]]

    def add(self, title: str, due=None, tags=None) -> Task:
        raw = self._load_raw()
        task = Task(id=raw["next_id"], title=title, due=due, tags=list(dict.fromkeys(tags or [])))
        raw["next_id"] += 1
        raw["tasks"].append(task.to_dict())
        self._save_raw(raw)
        return task

    def update(self, task: Task) -> None:
        raw = self._load_raw()
        for i, d in enumerate(raw["tasks"]):
            if d["id"] == task.id:
                raw["tasks"][i] = task.to_dict()
                self._save_raw(raw)
                return
        raise KeyError(task.id)

    def get(self, task_id: int) -> Task:
        for t in self.all():
            if t.id == task_id:
                return t
        raise KeyError(task_id)

    def remove(self, task_id: int) -> None:
        raw = self._load_raw()
        n = len(raw["tasks"])
        raw["tasks"] = [d for d in raw["tasks"] if d["id"] != task_id]
        if len(raw["tasks"]) == n:
            raise KeyError(task_id)
        self._save_raw(raw)
```

### FILE: todo/cli.py
```python
import argparse
import csv
import sys
from datetime import date
from pathlib import Path

from .storage import Storage


def format_task(t) -> str:
    mark = "x" if t.done else " "
    due = f" (due {t.due.isoformat()})" if t.due else ""
    tags = "".join(f" #{x}" for x in t.tags)
    return f"[{mark}] {t.id}: {t.title}{due}{tags}"


def build_parser():
    p = argparse.ArgumentParser(prog="todo")
    p.add_argument("--db", default="todo.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("title"); a.add_argument("--due", type=date.fromisoformat)
    a.add_argument("--tag", action="append", default=[])
    l = sub.add_parser("list"); l.add_argument("--tag"); l.add_argument("--status", choices=["open","done","all"], default="all")
    l.add_argument("--sort", choices=["id","due"], default="id")
    d = sub.add_parser("done"); d.add_argument("id", type=int)
    r = sub.add_parser("remove"); r.add_argument("id", type=int)
    e = sub.add_parser("export"); e.add_argument("--csv", required=True)
    return p


def main(argv=None, out=sys.stdout) -> int:
    args = build_parser().parse_args(argv)
    store = Storage(Path(args.db))
    if args.cmd == "add":
        t = store.add(args.title, due=args.due, tags=args.tag); print(f"added {t.id}", file=out)
    elif args.cmd == "list":
        ts = store.all()
        if args.tag: ts = [t for t in ts if args.tag in t.tags]
        if args.status != "all": ts = [t for t in ts if t.done == (args.status == "done")]
        ts.sort(key=lambda t: t.id)
        if args.sort == "due": ts.sort(key=lambda t: (t.due is None, t.due or date.min, t.id))
        for t in ts: print(format_task(t), file=out)
    elif args.cmd == "done":
        try: t = store.get(args.id)
        except KeyError:
            print(f"no task {args.id}", file=sys.stderr); return 1
        t.done = True; store.update(t); print(f"completed {t.id}", file=out)
    elif args.cmd == "remove":
        try: store.remove(args.id)
        except KeyError:
            print(f"no task {args.id}", file=sys.stderr); return 1
        print(f"removed {args.id}", file=out)
    elif args.cmd == "export":
        ts = sorted(store.all(), key=lambda t: t.id)
        with open(args.csv, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["id","title","done","due","tags"])
            for t in ts: w.writerow([t.id, t.title, "true" if t.done else "false", t.due.isoformat() if t.due else "", ";".join(t.tags)])
        print(f"exported {len(ts)} tasks", file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```