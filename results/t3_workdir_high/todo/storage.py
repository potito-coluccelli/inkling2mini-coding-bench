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
        # normalize tags: insertion order, duplicates removed
        seen = set()
        unique_tags = []
        for tag in tags or []:
            if tag not in seen:
                seen.add(tag)
                unique_tags.append(tag)
        task = Task(id=raw["next_id"], title=title, due=due, tags=unique_tags)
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
        remaining = [d for d in raw["tasks"] if d["id"] != task_id]
        if len(remaining) == len(raw["tasks"]):
            raise KeyError(task_id)
        raw["tasks"] = remaining
        # next_id is intentionally left unchanged: ids are never reused
        self._save_raw(raw)
