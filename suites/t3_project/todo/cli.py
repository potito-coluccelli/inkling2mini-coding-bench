import argparse
import sys
from datetime import date
from pathlib import Path

from .storage import Storage


def format_task(t) -> str:
    mark = "x" if t.done else " "
    due = f" (due {t.due.isoformat()})" if t.due else ""
    return f"[{mark}] {t.id}: {t.title}{due}"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="todo")
    p.add_argument("--db", default="todo.json")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add")
    a.add_argument("title")
    a.add_argument("--due", type=date.fromisoformat)

    sub.add_parser("list")

    d = sub.add_parser("done")
    d.add_argument("id", type=int)
    return p


def main(argv=None, out=sys.stdout) -> int:
    args = build_parser().parse_args(argv)
    store = Storage(Path(args.db))
    if args.cmd == "add":
        t = store.add(args.title, due=args.due)
        print(f"added {t.id}", file=out)
    elif args.cmd == "list":
        for t in store.all():
            print(format_task(t), file=out)
    elif args.cmd == "done":
        try:
            t = store.get(args.id)
        except KeyError:
            print(f"no task {args.id}", file=sys.stderr)
            return 1
        t.done = True
        store.update(t)
        print(f"completed {t.id}", file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
