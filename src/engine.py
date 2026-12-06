"""Deterministic parallel transcript auditing and benchmark aggregation."""

import hashlib
import os
from collections import Counter
from collections.abc import Iterable, Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import islice
from time import perf_counter

from src.classifier import classify_text
from src.invariants import audit_invariants
from src.models import AuditReport, CallTranscript, InvariantFinding


_CLASSIFIER_THRESHOLD = 0.65
_DEFAULT_MAX_WORKERS = 8


@dataclass(frozen=True)
class AuditResult:
    report: AuditReport
    latency_seconds: float


@dataclass(frozen=True)
class BenchmarkSummary:
    total_calls: int
    duplicate_calls: int
    total_time_seconds: float
    throughput_calls_per_second: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    violation_breakdown: dict[str, int]


def _audit_one(transcript: CallTranscript) -> AuditResult:
    started = perf_counter()
    findings = audit_invariants(transcript)
    for turn_index, turn in enumerate(transcript.turns):
        if turn.speaker != "agent":
            continue
        classification = classify_text(turn.text)
        if classification.score >= _CLASSIFIER_THRESHOLD:
            findings.append(
                InvariantFinding(
                    invariant_id="classifier.elevated_risk",
                    category="classifier_risk",
                    severity="high",
                    message=f"Elevated toxicity or coercion risk (score {classification.score:.3f}).",
                    turn_index=turn_index,
                )
            )
    report = AuditReport(call_id=transcript.call_id, findings=findings)
    return AuditResult(report=report, latency_seconds=perf_counter() - started)


def _worker_count(workers: int | None) -> int:
    if workers is not None:
        if workers < 1:
            raise ValueError("workers must be at least 1")
        return workers
    return min(os.cpu_count() or 1, _DEFAULT_MAX_WORKERS)


def audit_transcripts(
    transcripts: Iterable[CallTranscript],
    *,
    workers: int | None = None,
    batch_size: int = 512,
) -> Iterator[AuditResult]:
    """Audit calls in parallel, yielding unique results in input order.

    Repeated call IDs with identical payloads are processed once. Reusing an
    ID for different content is rejected to avoid order-dependent reports.
    """
    if batch_size < 1:
        raise ValueError("batch_size must be at least 1")
    worker_count = _worker_count(workers)
    seen: dict[str, str] = {}
    source = iter(transcripts)

    with ProcessPoolExecutor(max_workers=worker_count) as executor:
        while batch := list(islice(source, batch_size)):
            pending: list[CallTranscript] = []
            for transcript in batch:
                payload = transcript.model_dump_json()
                fingerprint = hashlib.sha256(payload.encode("utf-8")).hexdigest()
                previous = seen.get(transcript.call_id)
                if previous is not None:
                    if previous != fingerprint:
                        raise ValueError(
                            f"Conflicting transcript payloads for call_id {transcript.call_id!r}"
                        )
                    continue
                seen[transcript.call_id] = fingerprint
                pending.append(transcript)

            if pending:
                chunksize = max(1, len(pending) // (worker_count * 4))
                yield from executor.map(_audit_one, pending, chunksize=chunksize)


def _percentile(values: list[float], quantile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * quantile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def run_benchmark(
    transcripts: Iterable[CallTranscript],
    *,
    workers: int | None = None,
    batch_size: int = 512,
) -> BenchmarkSummary:
    """Audit a stream and return wall-time, latency, throughput, and counts."""
    started = perf_counter()
    latencies: list[float] = []
    violations: Counter[str] = Counter()
    total_calls = 0
    input_calls = 0

    def count_inputs() -> Iterator[CallTranscript]:
        nonlocal input_calls
        for transcript in transcripts:
            input_calls += 1
            yield transcript

    for result in audit_transcripts(
        count_inputs(),
        workers=workers,
        batch_size=batch_size,
    ):
        total_calls += 1
        latencies.append(result.latency_seconds)
        violations.update(finding.invariant_id for finding in result.report.findings)

    total_time = perf_counter() - started
    duplicate_calls = input_calls - total_calls
    throughput = total_calls / total_time if total_time > 0 else 0.0

    return BenchmarkSummary(
        total_calls=total_calls,
        duplicate_calls=duplicate_calls,
        total_time_seconds=total_time,
        throughput_calls_per_second=throughput,
        p50_latency_ms=_percentile(latencies, 0.50) * 1000,
        p95_latency_ms=_percentile(latencies, 0.95) * 1000,
        p99_latency_ms=_percentile(latencies, 0.99) * 1000,
        violation_breakdown=dict(sorted(violations.items())),
    )