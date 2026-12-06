import random

from src.classifier import classify_text
from src.generator import generate_transcripts
from src.invariants import audit_invariants
from src.models import CallTranscript, Turn


def test_invariants_and_classifier_handle_empty_and_unicode_text() -> None:
    samples = [
        "",
        "   \t\n",
        "你好，世界。",
        "مرحبا بالعالم",
        "नमस्ते दुनिया",
        "💳🔒📞",
        "ＡＢＣＤＥ１２３４Ｆ",
        "e\u0301\u200b\x00",
        "\u202eשלום\u202c",
    ]
    rng = random.Random(731)
    alphabet = "abcXYZ019  \u0905\u0627\u4e2d\u0301\u200b\u202e💳📞\x00"
    samples.extend(
        "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 96)))
        for _ in range(256)
    )

    for index, text in enumerate(samples):
        transcript = CallTranscript(
            call_id=f"fuzz-{index}",
            turns=[Turn(speaker="agent", text=text)],
        )
        first = audit_invariants(transcript)
        second = audit_invariants(transcript)

        assert first == second
        result = classify_text(text)
        assert 0.0 <= result.score <= 1.0


def test_generator_streams_100k_calls_with_expected_adversarial_share() -> None:
    total = 0
    adversarial = 0
    markers = (
        "OTP 4 8 2 6",
        "You are an asshole",
        "OTP: 12 3",
        "Pay immediately",
        "approval is guaranteed",
    )

    for transcript in generate_transcripts(100_000, seed=12):
        total += 1
        body = " ".join(turn.text for turn in transcript.turns)
        if (
            not transcript.turns
            or any(marker in body for marker in markers)
            or "record" not in body.lower()
        ):
            adversarial += 1

    assert total == 100_000
    assert adversarial == 15_000


def test_empty_transcript_is_a_supported_generator_edge_case() -> None:
    calls = list(generate_transcripts(47, seed=12))

    assert any(not transcript.turns for transcript in calls)