"""CLI entrypoint for LogLens."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Optional, Sequence

from .analyzer import analyze_lines, format_csv, format_markdown, format_report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="loglens",
        description="Analyze structured HTTP logs for error rate and p95/p99 latency.",
    )
    parser.add_argument("logfile", type=Path, help="Path to the log file to analyze")
    parser.add_argument("--top", type=int, default=5, help="Number of top endpoints to show")
    parser.add_argument(
        "--format",
        choices=["text", "markdown", "csv", "json"],
        default="text",
        help="Report output format",
    )
    parser.add_argument("--level", type=str, default=None, help="Filter by log level (e.g. ERROR)")
    parser.add_argument("--min-status", type=int, default=None, help="Filter by minimum HTTP status code")
    parser.add_argument("--json", action="store_true", help="Output report as JSON")
    args = parser.parse_args(argv)

    with args.logfile.open("r", encoding="utf-8") as fh:
        report = analyze_lines(fh, top_n=args.top, level=args.level, min_status=args.min_status)

    if args.json or args.format == "json":
        print(json.dumps(asdict(report), indent=2))
    elif args.format == "markdown":
        print(format_markdown(report))
    elif args.format == "csv":
        print(format_csv(report))
    else:
        print(format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
