"""Data models for parsed log entries and aggregated reports."""

from dataclasses import dataclass, field
from typing import Dict


@dataclass(frozen=True)
class LogEntry:
    timestamp: str
    level: str
    method: str
    path: str
    status: int
    latency_ms: float


@dataclass
class LogReport:
    total_requests: int = 0
    error_requests: int = 0
    error_rate_pct: float = 0.0
    avg_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0
    status_counts: Dict[str, int] = field(default_factory=dict)
    top_endpoints: Dict[str, int] = field(default_factory=dict)
