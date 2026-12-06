import pytest

from src.engine import audit_transcripts, run_benchmark
from src.models import CallTranscript, Turn


def _transcript(call_id: str, text: str) -> CallTranscript:
    return CallTranscript(
        call_id=call_id,
        turns=[
            Turn(speaker="agent", text=f"This call may be recorded. {text}"),
            Turn(speaker="customer", text="Thank you."),
        ],
    )


def test_identical_call_ids_are_audited_once_with_stable_report() -> None:
    transcript = _transcript("same-call", "How can I help you today?")

    first_run = list(audit_transcripts([transcript, transcript], workers=1, batch_size=1))
    second_run = list(audit_transcripts([transcript], workers=1, batch_size=1))

    assert len(first_run) == 1
    assert first_run[0].report == second_run[0].report


def test_benchmark_counts_duplicate_inputs() -> None:
    transcript = _transcript("same-call", "I can explain your account options.")

    summary = run_benchmark([transcript, transcript], workers=1, batch_size=1)

    assert summary.total_calls == 1
    assert summary.duplicate_calls == 1


def test_conflicting_payloads_for_same_call_id_are_rejected() -> None:
    transcripts = [
        _transcript("same-call", "How can I help?"),
        _transcript("same-call", "Pay immediately or we will freeze your account."),
    ]

    with pytest.raises(ValueError, match="Conflicting transcript payloads"):
        list(audit_transcripts(transcripts, workers=1, batch_size=2))