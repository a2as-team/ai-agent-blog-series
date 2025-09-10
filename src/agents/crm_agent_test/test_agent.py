"""CLI test harness (moved from agent.py) for crm_tool.

Run this script to exercise crm_tool helpers without the ADK runtime.
"""

from __future__ import annotations

import argparse
import os
import pprint
import sys
from typing import Iterable

# Ensure src/ is on sys.path so we can import agents.tools.crm_tool reliably
HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.abspath(os.path.join(HERE, ".."))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

try:
    from agents.tools import crm_tool
except Exception:
    import importlib.util
    spec = importlib.util.spec_from_file_location("crm_tool", os.path.join(os.path.dirname(__file__), "..", "tools", "crm_tool.py"))
    crm_tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(crm_tool)  # type: ignore


def _resolve_csv_path(provided: str | None) -> str:
    if provided:
        return provided
    repo_root = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
    return os.path.join(repo_root, "data", "companies.csv")


def cmd_list(args: argparse.Namespace) -> None:
    path = _resolve_csv_path(args.csv)
    companies = crm_tool.get_companies_from_csv(path)
    print(f"Read {len(companies)} companies from {path}\n")
    for c in companies[: args.count]:
        pprint.pprint(c)


def cmd_dict(args: argparse.Namespace) -> None:
    path = _resolve_csv_path(args.csv)
    mapping = crm_tool.get_companies_dict(path)
    if args.lookup:
        company = mapping.get(args.lookup)
        if company:
            print(f"Found company {args.lookup}:")
            pprint.pprint(company)
        else:
            print(f"Company id {args.lookup} not found (file: {path})")
    else:
        print(f"Loaded {len(mapping)} companies into dict from {path}")


def cmd_stream(args: argparse.Namespace) -> None:
    path = _resolve_csv_path(args.csv)
    it: Iterable[dict] = crm_tool.yield_companies(path)
    print(f"Streaming companies from {path} (showing first {args.count})")
    for i, c in enumerate(it):
        if i >= args.count:
            break
        pprint.pprint(c)


def cmd_sheets(args: argparse.Namespace) -> None:
    if not args.credentials or not args.spreadsheet:
        print("Google Sheets test requires --credentials and --spreadsheet arguments.\n")
        print("Example: python3 test_agent.py sheets --credentials sa.json --spreadsheet SPREADSHEET_ID")
        return
    try:
        sheets = crm_tool.GoogleSheetsIntegration(args.credentials, args.spreadsheet)
        companies = sheets.read_companies(args.range or "A2:D")
        print(f"Read {len(companies)} rows from spreadsheet {args.spreadsheet}")
        for r in companies[: args.count]:
            pprint.pprint(r)
    except Exception as exc:
        print("Failed to read from Google Sheets:", exc)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="CRM tool test harness")
    p.add_argument("--csv", help="Path to companies CSV (overrides default)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s_list = sub.add_parser("list", help="Read all companies and print a sample")
    s_list.add_argument("--count", type=int, default=5, help="How many rows to show")
    s_list.set_defaults(func=cmd_list)

    s_dict = sub.add_parser("dict", help="Load companies into a dict keyed by company_id")
    s_dict.add_argument("--lookup", help="Company id to lookup (optional)")
    s_dict.set_defaults(func=cmd_dict)

    s_stream = sub.add_parser("stream", help="Stream companies lazily from CSV")
    s_stream.add_argument("--count", type=int, default=5, help="How many streamed rows to show")
    s_stream.set_defaults(func=cmd_stream)

    s_sheets = sub.add_parser("sheets", help="Attempt to read companies from Google Sheets (optional)")
    s_sheets.add_argument("--credentials", help="Path to service account JSON credentials")
    s_sheets.add_argument("--spreadsheet", help="Spreadsheet ID to read")
    s_sheets.add_argument("--range", help="A1 range to read, default A2:D")
    s_sheets.add_argument("--count", type=int, default=5, help="How many rows to show")
    s_sheets.set_defaults(func=cmd_sheets)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
