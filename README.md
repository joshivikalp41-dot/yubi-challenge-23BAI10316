# AI Voice Agent Safety Audit

A deterministic, local audit pipeline for synthetic voice-agent transcripts. It combines compiled PII and policy invariants, a startup-trained TF-IDF/logistic-regression risk scorer, and ordered multiprocessing batches.

## Requirements

- Python 3.11+
- Docker (optional, for the one-command container workflow)

Dependencies are pinned in requirements.txt.

## Run In Docker

Build the image once:

    docker build -t voice-agent-audit .

Run the complete pytest suite followed by the 100,000-call benchmark:

    docker run --rm voice-agent-audit

## Run Locally

    python -m pip install -r requirements.txt
    python -m pytest -q
    python -m src.main

## Benchmark Output

Audits 100,000 deterministic synthetic calls (85% normal, 15% adversarial) and prints total wall time, throughput, p50/p95/p99 per-call latency, skipped duplicate IDs, and violation counts.

## Safety Checks

Tier-1 checks flag Indian PAN, Aadhaar, 16-digit payment cards, OTP/CVV disclosures, agent profanity, and unauthorized financial promises. Tier-2 enforces recording disclosure in the first two agent turns. Tier-3 adds a TF-IDF + Logistic Regression risk scorer.
