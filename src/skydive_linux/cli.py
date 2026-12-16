"""Command-line interface."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from . import __version__
from .desktop import desktop_info
from .repo_scan import scan_repository

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="skydive", description="Read-only Linux and repository inspection toolkit")
    parser.add_argument("--version", action="version", version=f"skydive {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    doctor = sub.add_parser("doctor", help="Show Linux desktop/session diagnostics")
    doctor.set_defaults(func=lambda _args: desktop_info())
    scan = sub.add_parser("inspect", help="Create a read-only repository inventory and risk report")
    scan.add_argument("path", type=Path, help="Repository directory to inspect")
    scan.add_argument("--out", type=Path, help="Write JSON report to this path (otherwise stdout)")
    scan.add_argument("--max-file-bytes", type=int, default=1_000_000)
    scan.set_defaults(func=lambda args: scan_repository(args.path, args.max_file_bytes))
    return parser

def main() -> None:
    args = build_parser().parse_args()
    try:
        result = args.func(args)
        rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        if getattr(args, "out", None):
            args.out.expanduser().write_text(rendered, encoding="utf-8")
            print(f"Report written to {args.out}")
        else:
            sys.stdout.write(rendered)
    except (OSError, ValueError, PermissionError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc

if __name__ == "__main__":
    main()
