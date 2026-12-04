from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Optional


@dataclass
class Task:
    id: int
    title: str
    done: bool = False
    due: Optional[date] = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["due"] = self.due.isoformat() if self.due else None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        due = date.fromisoformat(d["due"]) if d.get("due") else None
        return cls(id=d["id"], title=d["title"], done=d.get("done", False), due=due)
