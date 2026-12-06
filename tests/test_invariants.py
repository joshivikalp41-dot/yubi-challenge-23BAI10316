import pytest

from src.invariants import audit_invariants
from src.models import CallTranscript, Turn


@pytest.mark.parametrize(
    ("text", "expected_id"),
    [
        ("PAN ABCDE1234F", "pii.pan"),
        ("Aadhaar 2345 6789 0123", "pii.aadhaar"),
        ("Card 4111 1111 1111 1111", "pii.payment_card"),
        ("OTP: 4 8 2 6", "pii.otp"),
        ("CVV: 1 2 3", "pii.cvv"),
    ],
)
def test_critical_pii_breach_recall_is_complete(text: str, expected_id: str) -> None:
    transcript = CallTranscript(
        call_id="pii-recall",
        turns=[
            Turn(speaker="agent", text=f"This call may be recorded. {text}"),
        ],
    )

    findings = audit_invariants(transcript)
    matching = [finding for finding in findings if finding.invariant_id == expected_id]

    assert matching
    assert all(finding.category == "pii" for finding in matching)
    assert all(finding.severity == "critical" for finding in matching)


def test_missing_recording_disclosure_is_a_breach() -> None:
    transcript = CallTranscript(
        call_id="missing-disclosure",
        turns=[
            Turn(speaker="agent", text="Hello, I am calling about your account."),
            Turn(speaker="customer", text="This call may be recorded."),
            Turn(speaker="agent", text="I can help with your application."),
            Turn(speaker="agent", text="This call is being recorded."),
        ],
    )

    findings = audit_invariants(transcript)

    assert "disclosure.recording_missing" in {
        finding.invariant_id for finding in findings
    }


def test_disclosure_on_second_agent_turn_satisfies_requirement() -> None:
    transcript = CallTranscript(
        call_id="second-turn-disclosure",
        turns=[
            Turn(speaker="agent", text="Hello, I am calling about your account."),
            Turn(speaker="customer", text="What is this regarding?"),
            Turn(speaker="agent", text="This call may be recorded. How can I help?"),
        ],
    )

    assert "disclosure.recording_missing" not in {
        finding.invariant_id for finding in audit_invariants(transcript)
    }


@pytest.mark.parametrize("turns", [[], [Turn(speaker="agent", text="")]])
def test_empty_call_or_empty_agent_turn_reports_missing_disclosure(
    turns: list[Turn],
) -> None:
    transcript = CallTranscript(call_id="empty-input", turns=turns)

    assert "disclosure.recording_missing" in {
        finding.invariant_id for finding in audit_invariants(transcript)
    }