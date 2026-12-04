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
        tags: List[str] = []
        seen = set()
        for tag in d.get("tags") or []:
            if tag not in seen:
                seen.add(tag)
                tags.append(tag)
        return cls(id=d["id"], title=d["title"], done=d.get("done", False), due=due, tags=tags)
