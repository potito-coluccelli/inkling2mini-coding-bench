import argparse
import csv
import sys
from datetime import date
from pathlib import Path

from .storage import Storage


def format_task(t) -> str:
    mark = "x" if t.done else " "
    due = f" (due {t.due.isoformat()})" if t.due else ""
    tags = "".join(f" #{tag}" for tag in t.tags)
    return f"[{mark}] {t.id}: {t.title}{due}{tags}"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="todo")
    p.add_argument("--db", default="todo.json")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add")
    a.add_argument("title")
    a.add_argument("--due", type=date.fromisoformat)
    a.add_argument("--tag", action="append", default=None, metavar="TAG")

    l = sub.add_parser("list")
    l.add_argument("--tag", default=None, metavar="NAME")
    l.add_argument("--status", choices=["open", "done", "all"], default="all")
    l.add_argument("--sort", choices=["id", "due"], default="id")

    d = sub.add_parser("done")
    d.add_argument("id", type=int)

    r = sub.add_parser("remove")
    r.add_argument("id", type=int)

    e = sub.add_parser("export")
    e.add_argument("--csv", required=True, metavar="PATH")

    return p


def main(argv=None, out=sys.stdout) -> int:
    args = build_parser().parse_args(argv)
    store = Storage(Path(args.db))
    if args.cmd == "add":
        t = store.add(args.title, due=args.due, tags=args.tag or [])
        print(f"added {t.id}", file=out)
    elif args.cmd == "list":
        tasks = store.all()
        if args.tag is not None:
            tasks = [t for t in tasks if args.tag in t.tags]
        if args.status == "open":
            tasks = [t for t in tasks if not t.done]
        elif args.status == "done":
            tasks = [t for t in tasks if t.done]

        if args.sort == "due":
            with_due = sorted((t for t in tasks if t.due), key=lambda t: (t.due, t.id))
            without_due = sorted((t for t in tasks if not t.due), key=lambda t: t.id)
            tasks = with_due + without_due
        else:
            tasks = sorted(tasks, key=lambda t: t.id)

        for t in tasks:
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
    elif args.cmd == "remove":
        try:
            store.remove(args.id)
        except KeyError:
            print(f"no task {args.id}", file=sys.stderr)
            return 1
        print(f"removed {args.id}", file=out)
    elif args.cmd == "export":
        tasks = sorted(store.all(), key=lambda t: t.id)
        with open(args.csv, "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["id", "title", "done", "due", "tags"])
            for t in tasks:
                w.writerow([
                    t.id,
                    t.title,
                    "true" if t.done else "false",
                    t.due.isoformat() if t.due else "",
                    ";".join(t.tags),
                ])
        print(f"exported {len(tasks)} tasks", file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
