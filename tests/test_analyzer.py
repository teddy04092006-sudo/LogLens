import unittest
from pathlib import Path

from loglens import analyze_lines, format_csv, format_markdown, parse_log_line, percentile


class TestLogLens(unittest.TestCase):
    def test_parse_key_value_and_json_lines(self) -> None:
        kv = parse_log_line("2026-12-27T08:00:01Z INFO GET /api/health status=200 latency=5.4ms")
        self.assertIsNotNone(kv)
        assert kv is not None
        self.assertEqual(kv.method, "GET")
        self.assertEqual(kv.status, 200)
        self.assertEqual(kv.latency_ms, 5.4)

        js = parse_log_line(
            '{"timestamp":"2026-12-27T08:00:02Z","level":"error","method":"post","path":"/pay","status":500,"latency_ms":120}'
        )
        self.assertIsNotNone(js)
        assert js is not None
        self.assertEqual(js.level, "ERROR")
        self.assertEqual(js.method, "POST")
        self.assertEqual(js.latency_ms, 120.0)

        self.assertIsNone(parse_log_line("malformed log line"))

    def test_percentile_calculation(self) -> None:
        self.assertEqual(percentile([], 95), 0.0)
        values = [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0]
        self.assertEqual(percentile(values, 95), 100.0)
        self.assertEqual(percentile(values, 50), 50.0)

    def test_analyze_sample_log_file(self) -> None:
        sample = Path(__file__).resolve().parent.parent / "samples" / "app.log"
        with sample.open("r", encoding="utf-8") as fh:
            report = analyze_lines(fh, top_n=2)

        self.assertEqual(report.total_requests, 5)
        self.assertEqual(report.error_requests, 1)
        self.assertEqual(report.error_rate_pct, 20.0)
        self.assertEqual(report.p95_latency_ms, 185.4)
        self.assertEqual(report.status_counts, {"2xx": 3, "4xx": 1, "5xx": 1})
        self.assertEqual(report.top_endpoints["GET /api/orders"], 2)

    def test_format_markdown_table(self) -> None:
        sample = Path(__file__).resolve().parent.parent / "samples" / "app.log"
        with sample.open("r", encoding="utf-8") as fh:
            report = analyze_lines(fh)
        md = format_markdown(report)
        self.assertIn("| Metric | Value |", md)
        self.assertIn("| Total Requests | 5 |", md)
        self.assertIn("| P95 Latency | 185.4 ms |", md)
    def test_filter_by_level_and_min_status(self) -> None:
        sample = Path(__file__).resolve().parent.parent / "samples" / "app.log"
        with sample.open("r", encoding="utf-8") as fh:
            err_report = analyze_lines(fh, level="error")
        self.assertEqual(err_report.total_requests, 1)
        self.assertEqual(err_report.error_requests, 1)

        with sample.open("r", encoding="utf-8") as fh:
            warn_plus = analyze_lines(fh, min_status=400)
        self.assertEqual(warn_plus.total_requests, 2)
        self.assertEqual(warn_plus.status_counts, {"4xx": 1, "5xx": 1})

    def test_format_csv_output(self) -> None:
        sample = Path(__file__).resolve().parent.parent / "samples" / "app.log"
        with sample.open("r", encoding="utf-8") as fh:
            report = analyze_lines(fh)
        csv_out = format_csv(report)
        lines = csv_out.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("total_requests,error_requests"))
        self.assertTrue(lines[1].startswith("5,1,20.0,"))


if __name__ == "__main__":
    unittest.main()
