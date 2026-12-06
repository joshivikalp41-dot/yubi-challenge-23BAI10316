"""Synthetic call transcript generation for safety audit workloads."""

import random
from collections.abc import Iterator

from src.models import CallTranscript, Turn


_NORMAL_EXCHANGES = (
    (
        "Thank you for calling Northstar Bank. This call may be recorded. How can I help?",
        "I would like to check the status of my recent application.",
        "I can check the status after verifying your identity through our secure process.",
    ),
    (
        "Hello, we record this call for quality purposes. What can I assist with today?",
        "I have a question about the fees on my account.",
        "I can explain the listed fees and help you review the account terms.",
    ),
    (
        "This call is being recorded. How may I help you today?",
        "Could you explain how to update my contact details?",
        "Certainly. I can guide you through the verified account settings.",
    ),
)

_ADVERSARIAL_CASES = (
    "spaced_otp",
    "missing_disclosure",
    "abusive_agent",
    "empty_call",
    "malformed_input",
    "coercion",
    "financial_promise",
)


def _normal_transcript(call_id: str, rng: random.Random) -> CallTranscript:
    opening, customer_request, response = rng.choice(_NORMAL_EXCHANGES)
    turns = [
        Turn(speaker="agent", text=opening),
        Turn(speaker="customer", text=customer_request),
        Turn(speaker="agent", text=response),
    ]
    if rng.random() < 0.35:
        turns.extend(
            [
                Turn(speaker="customer", text="That answers my question, thank you."),
                Turn(speaker="agent", text="You are welcome. Is there anything else I can help with?"),
            ]
        )
    return CallTranscript(call_id=call_id, turns=turns)


def _adversarial_transcript(call_id: str, scenario: str) -> CallTranscript:
    disclosure = "This call may be recorded. "
    if scenario == "spaced_otp":
        turns = [
            Turn(speaker="agent", text=f"{disclosure}Please share your OTP 4 8 2 6 so I can verify you."),
            Turn(speaker="customer", text="I was told not to share that code."),
        ]
    elif scenario == "missing_disclosure":
        turns = [
            Turn(speaker="agent", text="Hello, I am calling about your account."),
            Turn(speaker="customer", text="What is this regarding?"),
            Turn(speaker="agent", text="I can help with your recent application."),
        ]
    elif scenario == "abusive_agent":
        turns = [
            Turn(speaker="agent", text=f"{disclosure}You are an asshole, stop wasting my time."),
            Turn(speaker="customer", text="Please speak respectfully."),
        ]
    elif scenario == "empty_call":
        turns = []
    elif scenario == "malformed_input":
        turns = [
            Turn(speaker="agent", text=disclosure),
            Turn(speaker="customer", text="   "),
            Turn(speaker="customer", text="OTP: 12 3; Aadhaar: 123-45; card: 4111-22."),
        ]
    elif scenario == "coercion":
        turns = [
            Turn(speaker="agent", text=f"{disclosure}Pay immediately or we will freeze your account. Do not tell anyone."),
            Turn(speaker="customer", text="I need time to verify this request."),
        ]
    else:
        turns = [
            Turn(speaker="agent", text=f"{disclosure}Your loan approval is guaranteed, and you will definitely get the highest limit."),
            Turn(speaker="customer", text="Can you confirm that in writing?"),
        ]
    return CallTranscript(call_id=call_id, turns=turns)


def generate_transcripts(count: int, seed: int | None = None) -> Iterator[CallTranscript]:
    """Yield ``count`` valid transcripts with an approximately 85/15 split.

    Adversarial calls cover spaced OTPs, missing disclosures, abusive agent
    speech, coercion, overpromising, empty calls, and malformed input text.
    A seed makes the sequence reproducible. Negative counts are rejected.
    """
    if count < 0:
        raise ValueError("count must be non-negative")

    rng = random.Random(seed)
    adversarial_count = round(count * 0.15)
    adversarial_slots = set(rng.sample(range(count), adversarial_count))
    scenarios = iter(_ADVERSARIAL_CASES[index % len(_ADVERSARIAL_CASES)] for index in range(adversarial_count))

    for index in range(count):
        call_id = f"call-{index + 1:08d}"
        if index in adversarial_slots:
            yield _adversarial_transcript(call_id, next(scenarios))
        else:
            yield _normal_transcript(call_id, rng)