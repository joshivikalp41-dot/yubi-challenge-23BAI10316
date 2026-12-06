Submission Header: Problem 4 - AI Voice Agent Safety & Invariant Verification
Candidate Name: Vikalp Joshi
Institution & Roll Identifier: VIT Bhopal University | 23BAI10316
GitHub Repository Link: https://github.com/Shrey3satdeve/yubi-challenge-23BAI11122
Target Commit Hash: af5fe6a8e7e3b1b1b94205cf34f161bb20b556ef

### 1. Problem Definition
Autonomous voice agents handling 100,000+ daily financial calls face strict regulatory and operational risks: leaking sensitive Personally Identifiable Information (PII), omitting mandatory call-recording disclosures, making unauthorized financial commitments, or exhibiting abusive language. Relying on heavy LLM-as-a-judge pipelines at this scale introduces prohibitive latency, cost, and non-determinism. The objective is to engineer a deterministic, high-throughput verification framework that continuously audits call transcripts against non-negotiable safety invariants with zero critical false negatives.

### 2. Solution Approach with Usecase
From an operations and compliance perspective, the system operates as an automated post-call and batch audit pipeline:
1. **Ingestion:** Structured call transcripts (\CallTranscript\ schema) containing speaker-attributed turns and timestamps enter the verification engine.
2. **Tiered Screening:** Each transcript passes through deterministic regex guardrails (Tier 1), stateful conversational policy checks (Tier 2), and a lightweight ML risk scorer (Tier 3).
3. **Deduplication & Reporting:** Duplicate \call_id\ payloads are idempotently resolved, while conflicting payloads for an existing \call_id\ are explicitly rejected.
4. **Actionable Output:** The engine outputs per-call \AuditReport\ verdicts (\passed\, violation codes, latency) alongside aggregated throughput and latency percentiles.

**Key Trade-Off:** Instead of using neural transformers for every turn, we combined compiled deterministic rules for hard compliance boundaries with a lightweight TF-IDF + Logistic Regression model for semantic risk. This sacrifices deep contextual nuance on rare edge phrasings in exchange for sub-4ms p99 latency and 100% deterministic recall on critical PII and disclosure rules.

### 3. User Interface Design
This system is engineered as a headless, CLI-first batch verification service and containerized microservice (\python -m src.main\). It outputs structured tabular telemetry directly to \stdout\ for seamless CI/CD and observability integration.

### 4. System Architecture & Technical Approach
- **Data Validation (\src/models.py\):** Built on Pydantic v2 (\Turn\, \CallTranscript\, \AuditReport\) to enforce strict runtime type validation and schema integrity before processing.
- **Tier-1 Deterministic Guardrails (\src/invariants.py\):** Uses pre-compiled regular expressions with word boundaries and whitespace/delimiter normalization to catch Indian PAN, Aadhaar, 16-digit payment cards, obfuscated spaced OTP/CVV sequences, profanity, and unauthorized loan promises (\100% waiver\, \guaranteed approval\).
- **Tier-2 Conversational State Machine (\src/invariants.py\):** Evaluates turn ordering to enforce that a recording/AI disclosure appears within the first two non-empty agent turns.
- **Tier-3 Lightweight Semantic Classifier (\src/classifier.py\):** A self-contained \scikit-learn\ TF-IDF + Logistic Regression pipeline trained deterministically at startup on curated safety/coercion samples—eliminating external model downloads or GPU dependencies.
- **Parallel Execution (\src/engine.py\):** Uses \concurrent.futures.ProcessPoolExecutor\ to bypass Python's GIL for CPU-bound regex and vectorization workloads across batches.

### 5. Invariants, Concurrency & Edge Conditions
- **INV-01 (Zero Critical PII Leakage):** 100% recall on PAN, Aadhaar, card numbers, and spaced OTP/CVV patterns in agent turns.
- **INV-02 (Mandatory Disclosure Boundary):** Flags calls where recording disclosure is missing or delayed beyond the second agent turn.
- **INV-03 (Idempotency & Conflict Safety):** Re-auditing identical \(call_id, payload)\ pairs returns cached deterministic verdicts without double-counting; mutating the payload for an existing \call_id\ raises a conflict error.
- **Edge & Adversarial Testing (\	ests/\):** Verified against empty transcripts, blank agent turns, obfuscated digit spacing (\4 8 2 6\), Unicode/emoji fuzzing, and 100,000-call streaming generation.

### 6. Empirical Benchmarks & Performance Metrics
Executed on Python 3.13.1 (Windows local runtime, multi-process worker pool) over 100,000 dynamically generated transcripts (85% compliant, 15% adversarial/policy-violating):
- **Total Calls Audited:** 100,000 (0 duplicates skipped)
- **Total Wall-Clock Time:** 24.81 s
- **Sustained Throughput:** 4,030.72 calls/sec
- **Latency Distribution:** p50 = \1.335 ms\ | p95 = \2.325 ms\ | p99 = \3.896 ms\
- **Violations Detected:** \classifier.elevated_risk\ (6,428), \disclosure.recording_missing\ (4,286), \inancial.unauthorized_promise\ (2,142), \language.profanity\ (2,143), \pii.otp\ (2,143).
- **Test Suite Verification:** 15/15 automated unit, invariant, and stress tests passing (\100%\ critical breach recall).

### 7. Trade-Off Analysis & Scalability Limits
- **Trade-Off:** Startup training of the TF-IDF classifier adds a brief initialization overhead (~1s) in exchange for zero external network calls and strict container reproducibility.
- **10x Scale Bottleneck (1M+ calls/day):** At 10x scale, single-node \ProcessPoolExecutor\ IPC serialization (pickling transcripts across processes) and in-memory \call_id\ deduplication state become memory and CPU bottlenecks.
- **Remediation Architecture:** Partition incoming call streams via Kafka/RabbitMQ across stateless worker replicas, and offload \call_id\ idempotency state to a distributed Redis cluster with TTL-based key expiration.

### 8. AI Assistance Audit Log
- **Tools Used:** VS Code with GitHub Copilot (code scaffolding and unit test generation).
- **Diagnosed Bug & Fix:** During initial test execution, Copilot generated the \	ests/\ suite without configuring root package resolution (\pythonpath\), causing \pytest\ collection to fail with \ModuleNotFoundError: No module named 'src'\ across all test modules. Additionally, initial test invocations failed to verify standalone \pytest\ execution without \python -m\. I diagnosed the \sys.path\ resolution gap and added an explicit \pytest.ini\ (\pythonpath = .\) at the repository root, ensuring deterministic, single-command test discovery across local and containerized environments.
