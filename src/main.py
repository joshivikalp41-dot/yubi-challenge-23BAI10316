"""Run the 100,000-call safety audit benchmark."""

from src.engine import BenchmarkSummary, run_benchmark
from src.generator import generate_transcripts


_CALL_COUNT = 100_000
_SEED = 2026


def _print_summary(summary: BenchmarkSummary) -> None:
    rows = [
        ("Calls audited", f"{summary.total_calls:,}"),
        ("Duplicate calls skipped", f"{summary.duplicate_calls:,}"),
        ("Total Time", f"{summary.total_time_seconds:.2f} s"),
        ("Throughput (calls/sec)", f"{summary.throughput_calls_per_second:,.2f}"),
        ("p50 latency", f"{summary.p50_latency_ms:.3f} ms"),
        ("p95 latency", f"{summary.p95_latency_ms:.3f} ms"),
        ("p99 latency", f"{summary.p99_latency_ms:.3f} ms"),
    ]
    breakdown = [
        (f"Violation: {invariant_id}", str(count))
        for invariant_id, count in summary.violation_breakdown.items()
    ]
    rows.extend(breakdown or [("Violations", "None")])
    label_width = max(len(label) for label, _ in rows)
    value_width = max(len(value) for _, value in rows)
    border = f"+{'-' * (label_width + 2)}+{'-' * (value_width + 2)}+"

    print("AI Voice Agent Safety Audit")
    print(border)
    print(f"| {'Metric'.ljust(label_width)} | {'Value'.rjust(value_width)} |")
    print(border)
    for label, value in rows:
        print(f"| {label.ljust(label_width)} | {value.rjust(value_width)} |")
    print(border)


def main() -> None:
    summary = run_benchmark(generate_transcripts(_CALL_COUNT, seed=_SEED))
    _print_summary(summary)


if __name__ == "__main__":
    main()