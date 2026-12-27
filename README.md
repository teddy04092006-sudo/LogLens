# LogLens

Zero-dependency Python CLI & library for structured HTTP log parsing, error-rate calculation, and p95/p99 latency analysis.

## Features

- Supports both **JSON** and **key=value** structured log lines
- Computes **avg / p95 / p99 latency**, **5xx/error rate**, **status code buckets**, and **top endpoints**
- Pure Python standard library (`dataclasses`, `argparse`, `json`, `unittest`) with GitHub Actions CI

## Architecture

```mermaid
flowchart LR
  Log[Log File: JSON / Key-Value] --> Parser[parse_log_line]
  Parser --> Agg[analyze_lines]
  Agg --> Report[LogReport: P95/P99 & Error Rate]
  Report --> CLI[Text or JSON Output]
```

## Usage & Tests

```bash
python -m loglens.cli samples/app.log
python -m loglens.cli samples/app.log --json
python -m unittest discover -s tests -v
```
