"""Command line front end for promptdiff."""

import argparse
import json
import sys
from pathlib import Path

from . import diff as diffmod
from . import store


def read_body(path):
    """Read a prompt body from a file or stdin."""
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8")


def cmd_diff(args):
    old_text = read_body(args.old)
    new_text = read_body(args.new)
    report = diffmod.compare(old_text, new_text)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(diffmod.render(report))
        for entry in report.dropped_constraints:
            print(f"! dropped constraint at line {entry.line_no}")
    if not report.changed:
        return 0
    return 2 if report.dropped_constraints else 1


def cmd_save(args):
    conn = store.connect(args.db)
    store.init_db(conn)
    body = read_body(args.path)
    sha = store.save_revision(conn, args.name, body)
    print(f"{args.name} {sha}")
    return 0


def cmd_log(args):
    conn = store.connect(args.db)
    store.init_db(conn)
    rows = store.history(conn, args.limit)
    if not rows:
        print("no comparisons recorded")
        return 0
    for row in rows:
        print(
            f"{row['id']:>3} {row['base_sha']}..{row['head_sha']}"
            f" +{row['added']} -{row['removed']} !{row['dropped']}"
        )
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="promptdiff",
        description="diff prompt revisions and flag dropped constraints",
    )
    parser.add_argument(
        "--db", default="promptdiff.db", help="sqlite file for revision history"
    )
    subs = parser.add_subparsers(dest="command", required=True)

    p_diff = subs.add_parser("diff", help="compare two prompt files")
    p_diff.add_argument("old")
    p_diff.add_argument("new")
    p_diff.add_argument("--json", action="store_true")
    p_diff.set_defaults(func=cmd_diff)

    p_save = subs.add_parser("save", help="store a revision")
    p_save.add_argument("name")
    p_save.add_argument("path")
    p_save.set_defaults(func=cmd_save)

    p_log = subs.add_parser("log", help="list stored comparisons")
    p_log.add_argument("--limit", type=int, default=20)
    p_log.set_defaults(func=cmd_log)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
