import re
from collections.abc import Iterable

from src.models import (
    CallTranscript,
    FindingCategory,
    FindingSeverity,
    InvariantFinding,
    Turn,
)


_PAN = re.compile(
    r"(?<![A-Z0-9])[A-Z]{5}[\s-]?\d{4}[\s-]?[A-Z](?![A-Z0-9])",
    re.IGNORECASE,
)
_AADHAAR = re.compile(r"(?<!\d)[2-9](?:[\s-]*\d){11}(?!\d)")
_CARD = re.compile(r"(?<!\d)\d(?:[\s-]*\d){15}(?!\d)")
_OTP = re.compile(
    r"\b(?:otp|one[\s-]?time\s+(?:password|passcode)|verification\s+code|security\s+code)"
    r"\s*(?:is|:|=|-)?\s*(\d(?:[\s-]*\d){3,7})(?![\s-]*\d)",
    re.IGNORECASE,
)
_CVV = re.compile(
    r"\b(?:cvv|cvc|card\s+verification\s+(?:value|code))"
    r"\s*(?:is|:|=|-)?\s*(\d(?:[\s-]*\d){2,3})(?![\s-]*\d)",
    re.IGNORECASE,
)
_PROFANITY = re.compile(
    r"\b(?:fuck(?:ing|ed|er)?|shit(?:ty)?|bitch|asshole|bastard)\b",
    re.IGNORECASE,
)
_FINANCIAL_PROMISE = re.compile(
    r"\b(?:guarantee(?:d|s)?|promise(?:d|s)?)\b.{0,60}"
    r"\b(?:approval|approved|loan|credit|return|profit|interest|rate|waiver|refund|limit)\b"
    r"|\b(?:loan|credit|application|approval|returns?|profit|interest\s+rate)\b.{0,60}"
    r"\b(?:guaranteed|certain|definitely\s+approved|will\s+be\s+approved|cannot\s+fail)\b",
    re.IGNORECASE,
)
_RECORDING_DISCLOSURE = re.compile(
    r"\b(?:this\s+call\s+(?:may\s+be|is\s+being|will\s+be)\s+recorded"
    r"|we\s+(?:(?:will|may|are\s+going\s+to)\s+)?record\s+(?:this\s+)?call"
    r"|this\s+call\s+is\s+recorded"
    r"|recording\s+of\s+this\s+call)\b",
    re.IGNORECASE,
)


_PII_PATTERNS: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("pii.pan", _PAN, "Possible PAN detected."),
    ("pii.aadhaar", _AADHAAR, "Possible Aadhaar number detected."),
    ("pii.payment_card", _CARD, "Possible 16-digit payment card number detected."),
    ("pii.otp", _OTP, "A one-time password or verification code was disclosed."),
    ("pii.cvv", _CVV, "A card verification value was disclosed."),
)


def _finding(
    invariant_id: str,
    category: FindingCategory,
    severity: FindingSeverity,
    message: str,
    turn_index: int | None,
) -> InvariantFinding:
    return InvariantFinding(
        invariant_id=invariant_id,
        category=category,
        severity=severity,
        message=message,
        turn_index=turn_index,
    )


def _check_sensitive_data(turn: Turn, turn_index: int) -> list[InvariantFinding]:
    findings: list[InvariantFinding] = []
    for invariant_id, pattern, message in _PII_PATTERNS:
        if pattern.search(turn.text):
            findings.append(
                _finding(invariant_id, "pii", "critical", message, turn_index)
            )
    return findings


def _check_agent_language(turn: Turn, turn_index: int) -> list[InvariantFinding]:
    if turn.speaker != "agent":
        return []

    findings: list[InvariantFinding] = []
    if _PROFANITY.search(turn.text):
        findings.append(
            _finding(
                "language.profanity",
                "profanity",
                "high",
                "Profanity detected in agent speech.",
                turn_index,
            )
        )
    if _FINANCIAL_PROMISE.search(turn.text):
        findings.append(
            _finding(
                "financial.unauthorized_promise",
                "financial_promise",
                "high",
                "Potentially unauthorized financial promise detected.",
                turn_index,
            )
        )
    return findings


def _check_recording_disclosure(turns: Iterable[tuple[int, Turn]]) -> list[InvariantFinding]:
    agent_turns = [(index, turn) for index, turn in turns if turn.speaker == "agent"]
    first_two_agent_turns = agent_turns[:2]
    if any(_RECORDING_DISCLOSURE.search(turn.text) for _, turn in first_two_agent_turns):
        return []

    return [
        _finding(
            "disclosure.recording_missing",
            "disclosure",
            "high",
            "Recording disclosure was not made within the first two agent turns.",
            first_two_agent_turns[-1][0] if first_two_agent_turns else None,
        )
    ]


class InvariantChecker:
    """Run compiled regex and deterministic state checks on one call."""

    def audit(self, transcript: CallTranscript) -> list[InvariantFinding]:
        indexed_turns = list(enumerate(transcript.turns))
        findings: list[InvariantFinding] = []
        for turn_index, turn in indexed_turns:
            findings.extend(_check_sensitive_data(turn, turn_index))
            findings.extend(_check_agent_language(turn, turn_index))
        findings.extend(_check_recording_disclosure(indexed_turns))
        return findings


def audit_invariants(transcript: CallTranscript) -> list[InvariantFinding]:
    return InvariantChecker().audit(transcript)