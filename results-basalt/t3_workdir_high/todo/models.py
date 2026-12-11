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

    def __post_init__(self):
        # Normalize tags: drop empties, remove duplicates keeping insertion order.
        seen = set()
        tags: List[str] = []
        for tag in self.tags or []:
            if not tag:
                continue
            if tag in seen:
                continue
            seen.add(tag)
            tags.append(tag)
        self.tags = tags

    def to_dict(self) -> dict:
        d = asdict(self)
        d["due"] = self.due.isoformat() if self.due else None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Task":
        due = date.fromisoformat(d["due"]) if d.get("due") else None
        tags = d.get("tags") or []
        if isinstance(tags, str):
            tags = [tags]
        return cls(
            id=d["id"],
            title=d["title"],
            done=d.get("done", False),
            due=due,
            tags=list(tags),
        )
