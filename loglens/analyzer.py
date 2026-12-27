"""Structured log parser and percentile latency analyzer."""

import json
import math
import re
from collections import Counter
from typing import Iterable, List, Optional

from .models import LogEntry, LogReport

_KEYVAL_RE = re.compile(
    r"^(?P<timestamp>\S+)\s+"
    r"(?P<level>DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL)\s+"
    r"(?P<method>GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+"
    r"(?P<path>\S+)\s+"
    r"status=(?P<status>\d{3})\s+"
    r"latency=(?P<latency>\d+(?:\.\d+)?)ms$"
)


def parse_log_line(line: str) -> Optional[LogEntry]:
    """Parse either a JSON log line or a structured key=value log line."""
    text = line.strip()
    if not text:
        return None

    if text.startswith("{"):
        try:
            payload = json.loads(text)
            return LogEntry(
                timestamp=str(payload["timestamp"]),
                level=str(payload["level"]).upper(),
                method=str(payload["method"]).upper(),
                path=str(payload["path"]),
                status=int(payload["status"]),
                latency_ms=float(payload["latency_ms"]),
            )
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            return None

    match = _KEYVAL_RE.match(text)
    if not match:
        return None

    return LogEntry(
        timestamp=match.group("timestamp"),
        level=match.group("level").upper(),
        method=match.group("method").upper(),
        path=match.group("path"),
        status=int(match.group("status")),
        latency_ms=float(match.group("latency")),
    )


def percentile(values: List[float], pct: float) -> float:
    """Compute the nearest-rank percentile for a non-empty sorted/unsorted list."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil((pct / 100.0) * len(ordered)))
    return round(ordered[rank - 1], 2)


def analyze_lines(
    lines: Iterable[str],
    top_n: int = 5,
    level: Optional[str] = None,
    min_status: Optional[int] = None,
) -> LogReport:
    """Aggregate request counts, error rate, and latency percentiles from log lines."""
    latencies: List[float] = []
    status_counts: Counter[str] = Counter()
    endpoints: Counter[str] = Counter()
    errors = 0
    target_level = level.upper() if level else None

    for line in lines:
        entry = parse_log_line(line)
        if entry is None:
            continue
        if target_level and entry.level != target_level:
            continue
        if min_status is not None and entry.status < min_status:
            continue
        latencies.append(entry.latency_ms)
        status_bucket = f"{entry.status // 100}xx"
        status_counts[status_bucket] += 1
        endpoints[f"{entry.method} {entry.path}"] += 1
        if entry.status >= 500 or entry.level in {"ERROR", "CRITICAL"}:
            errors += 1

    total = len(latencies)
    if total == 0:
        return LogReport()

    return LogReport(
        total_requests=total,
        error_requests=errors,
        error_rate_pct=round((errors / total) * 100.0, 2),
        avg_latency_ms=round(sum(latencies) / total, 2),
        p95_latency_ms=percentile(latencies, 95),
        p99_latency_ms=percentile(latencies, 99),
        status_counts=dict(sorted(status_counts.items())),
        top_endpoints=dict(endpoints.most_common(top_n)),
    )


def format_report(report: LogReport) -> str:
    """Render a human-readable summary report."""
    lines = [
        "=== LogLens Report ===",
        f"Total Requests : {report.total_requests}",
        f"Error Requests : {report.error_requests} ({report.error_rate_pct}%)",
        f"Avg Latency    : {report.avg_latency_ms} ms",
        f"P95 Latency    : {report.p95_latency_ms} ms",
        f"P99 Latency    : {report.p99_latency_ms} ms",
        f"Status Buckets : {report.status_counts}",
        f"Top Endpoints  : {report.top_endpoints}",
    ]
    return "\n".join(lines)


def format_markdown(report: LogReport) -> str:
    """Render a Markdown table summary suitable for GitHub issues or PRs."""
    rows = [
        "| Metric | Value |",
        "| --- | --- |",
        f"| Total Requests | {report.total_requests} |",
        f"| Error Requests | {report.error_requests} ({report.error_rate_pct}%) |",
        f"| Avg Latency | {report.avg_latency_ms} ms |",
        f"| P95 Latency | {report.p95_latency_ms} ms |",
        f"| P99 Latency | {report.p99_latency_ms} ms |",
    ]
    return "\n".join(rows)


def format_csv(report: LogReport) -> str:
    """Render summary metrics as CSV for spreadsheet import."""
    return "\n".join(
        [
            "total_requests,error_requests,error_rate_pct,avg_latency_ms,p95_latency_ms,p99_latency_ms",
            (
                f"{report.total_requests},{report.error_requests},{report.error_rate_pct},"
                f"{report.avg_latency_ms},{report.p95_latency_ms},{report.p99_latency_ms}"
            ),
        ]
    )
