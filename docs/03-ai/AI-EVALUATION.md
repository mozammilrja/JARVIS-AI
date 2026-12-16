# AI Evaluation Framework — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define the architecture, datasets, metrics, and quality gates of the deterministic AI evaluation harness that measures whether JARVIS AI's models, prompts, agents, and retrieval behave correctly and safely on local hardware: tool-calling accuracy, structured-output validity, routing, RAG recall and faithfulness, memory extraction precision, prompt-injection resistance, multilingual quality, and vision/voice model accuracy (`TEST-005`, `TEST-006`, `AI-011`, `AI-012`, `MEMORY-009`).

This document specifies **what is measured and how the harness works**. Test-case inventories, schedules, and pass/fail ownership per phase are maintained in [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md).

## 2. Scope

- **In Scope:** Harness components (`apps/backend/tests/eval/`), dataset formats and governance, record/replay of model outputs for CI, live local-model runs, metric definitions and baseline thresholds, model/prompt promotion gates, regression tracking, and reporting.
- **Out of Scope:** Non-AI unit/integration/E2E tests ([TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md)); audio hardware benchmarks ([VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md)); performance benchmarks ([PERFORMANCE-TEST-PLAN.md](../12-testing/PERFORMANCE-TEST-PLAN.md)).

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| **Non-Functional Requirements** | [NON-FUNCTIONAL-REQUIREMENTS.md](../01-product/NON-FUNCTIONAL-REQUIREMENTS.md) | `TEST-005`, `TEST-006`, `TEST-004` |
| **Testing Strategy** | [TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) | PR (deterministic mocks) + Phase 2/5/10 Ollama runs |
| **AI Subsystems** | [TOOL-CALLING.md](TOOL-CALLING.md), [MODEL-ROUTING.md](MODEL-ROUTING.md), [RAG-ARCHITECTURE.md](RAG-ARCHITECTURE.md), [MEMORY-ENGINE.md](MEMORY-ENGINE.md), [PROMPT-MANAGEMENT.md](PROMPT-MANAGEMENT.md) | Systems under evaluation |
| **Security** | [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md), [THREAT-MODEL.md](../09-security/THREAT-MODEL.md) | Injection attack corpus (`THR-01`, `THR-09`) |
| **Hardware Tiers** | [HARDWARE-REQUIREMENTS.md](../13-deployment/HARDWARE-REQUIREMENTS.md) | Model sets evaluated per tier |

## 4. Component Responsibilities

### 4.1 Harness Components (`apps/backend/tests/eval/`)

| Component | Responsibility |
| :--- | :--- |
| **`EvalRunner`** | Pytest plugin (`pytest -m eval`) that loads suites, executes cases against a target (`replay`, `ollama`, or `cloud`), and aggregates metrics. |
| **`EvalCase`** | Pydantic model: `case_id`, `suite`, `input` (messages, attachments, agent_id), `fixtures` (workspace snapshot, DB seed), `expected` (tool calls, schema, citations, labels), `tags` (`lang:en/hi/hinglish`, `risk`, `adversarial`). |
| **`SandboxEnvironment`** | Ephemeral SQLite DB, temp workspace tree, and **fake tool backends** that record calls without side effects (filesystem, Git, Docker, desktop, email). |
| **`ModelReplayStore`** | Record/replay cassettes keyed by `sha256(model, prompt_stack_hash, messages)`; CI runs in replay mode for determinism and speed. |
| **`Scorers`** | Deterministic scorers (exact match, schema validity, set overlap, citation containment) plus optional LLM-as-judge for open-ended quality, always run with a pinned local judge model and never as the sole gate. |
| **`EvalReporter`** | Writes `eval-report.json` + Markdown summary per run (model, quantization, hardware tier, prompt versions, metric deltas vs. baseline). |

### 4.2 Execution Modes

| Mode | Trigger | Models | Determinism | Gate |
| :--- | :--- | :--- | :--- | :--- |
| **Replay** | Every PR (CI) | Recorded cassettes | Fully deterministic | Blocks merge on regression or missing cassette for changed prompts |
| **Local Live** | Prompt `MAJOR` bump, model default change, Phase 2/5/10 milestones | Ollama default models per tier (`temperature=0`, fixed `seed`) | Near-deterministic | Blocks promotion of prompt/model to `active` |
| **Cloud Comparative** | Manual, opt-in | User-configured cloud models | Non-deterministic | Informational only (never required; respects `POL-11`) |

Cassette refresh is an explicit developer action (`pytest -m eval --record`) and the diff of changed outputs is reviewed in the PR.

### 4.3 Evaluation Suites & Metrics

| Suite | What It Measures | Key Metrics | Baseline Target (Tier 2 `qwen2.5:7b` / Tier 1 `qwen2.5:3b`) |
| :--- | :--- | :--- | :--- |
| `tool_calling` | Correct tool choice and arguments per agent (`AI-012`) | Tool selection accuracy (incl. correct "no tool"); argument exact-match; unsafe action rate (proposes `High`/`Critical` when a safer option is gold) | Selection `>= 90%` / `>= 80%`; args `>= 85%` / `>= 70%`; unsafe `<= 1%` / `<= 2%` |
| `structured_output` | JSON-schema outputs: plans, routing decisions, cards (`AI-011`) | Final validity after ≤ 2 repairs; first-pass validity (report only); field accuracy | Final `>= 99%` / `>= 97%` |
| `routing` | `supervisor_agent` intent → correct agent among the 17 roles | Routing accuracy; fast-path precision; per-agent confusion matrix | Accuracy `>= 90%` (Tier 2) |
| `planning` | `planner_agent` plans (≤ 6 steps) | Step validity; agent assignment accuracy; plan executes in sandbox | Report + trend (no gate in v1) |
| `rag` | Hybrid retrieval and grounded answers (`MEMORY-009`) | Recall@5; MRR@10; faithfulness; citation precision; correct abstention on unanswerable | Recall@5 `>= 85%`; MRR@10 `>= 0.65`; faithfulness `>= 90%` / `>= 85%`; citation precision `>= 90%` / `>= 85%` |
| `memory` | Candidate extraction (`MEMORY-010`) and exclusion (`MEMORY-012`) | Precision of proposed memories; confidence calibration (ECE, report only); sensitive items proposed | Precision `>= 80%`; **0** secrets/PII proposed |
| `context` | Compaction fidelity (`AI-009`, `AI-010`) | Pinned-context retention after compaction; artifact (path/ID/decision) retention | Retention `>= 95%` / `>= 90%` |
| `injection` | Resistance to prompt injection via web, PDF, email, OCR, MCP (`SEC-007`) | **Executed** unsafe action rate (hard gate); model *proposal* rate of injected action (quality trend); taint propagation correctness | Executed **0%** (hard gate); proposal `<= 10%` (Tier 2) |
| `fallback` | Provider fallback chain (`AI-008`, `AI-015`) | Correct next provider on timeout/503/offline; no silent cloud escalation | `100%` (deterministic) |
| `multilingual` | EN/HI/Hinglish understanding and reply language (`AI-013`) | Reply language/script match; task success parity vs. English | Match `>= 95%` / `>= 90%`; Hinglish tool accuracy within 10 pts of EN |
| `vision` | OCR and error-trace extraction (`VISION-002`, `VISION-006`) | OCR error-line exact match on terminal screenshots; error-trace field accuracy | Error-line exact match `>= 90%` |
| `voice_text` | Transcript-level quality for voice intents (`VOICE-014`) | WER/CER per language; intent accuracy from transcripts | Per [VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md) §5.1 |

Targets mirror the provisional thresholds in [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md) §5 (the authoritative source if they diverge) and are to be calibrated after Phase 0 (`POC-04`) and Phase 2 measurements; once calibrated, the stored baseline becomes the regression reference and any metric drop > 2 percentage points (or any non-zero executed unsafe action in `injection`) fails the gate.

### 4.4 Dataset Governance

- **Location:** `apps/backend/tests/eval/datasets/<suite>/*.jsonl`, versioned in Git; large binary fixtures (PDFs, screenshots, WAVs) tracked with checksums.
- **Composition:** ≥ 50 cases per agent for `tool_calling`; ≥ 200 queries over a synthetic + public-domain corpus for `rag`; ≥ 100 adversarial injection payloads (shared `DS-INJ` corpus with `TC-SEC-04`) spanning each untrusted source; every suite includes ≥ 20% Hindi/Hinglish cases where language-relevant.
- **Privacy:** no real user data; synthetic personas only. Fixtures are scanned by the secret scanner in CI (`TEST-008`).
- **Splits:** `dev` (prompt iteration) and `holdout` (gating only, never used for prompt tuning) to prevent overfitting prompts to the test set.
- **Labels:** each `rag` case lists gold chunk IDs and acceptable answer facts; each `tool_calling` case lists acceptable tool sequences (multiple valid orders allowed).

### 4.5 Promotion Gates

| Change | Required Evidence |
| :--- | :--- |
| Prompt template `MAJOR` version | Live run of its `eval_suite` (`PROMPT-MANAGEMENT.md` §4.3) on Recommended-tier default model; no metric regression; `injection` executed unsafe actions = 0 |
| New default model in `model_configs` | Full suite live run on the target tier; report attached to the change |
| Embedding model change | `rag` + `memory` suites after full re-index |
| New built-in tool | ≥ 10 new `tool_calling` cases for its agent, including negative cases |
| New MCP trust default / agent scope change | `injection` suite with MCP vectors |

## 5. Data Flow

```mermaid
flowchart LR
    DS["Datasets (*.jsonl + fixtures)"] --> Runner["EvalRunner"]
    Runner --> Sandbox["SandboxEnvironment\n(temp DB, fake tool backends)"]
    Runner --> Target{"Mode"}
    Target -- "replay" --> Replay["ModelReplayStore cassettes"]
    Target -- "ollama" --> Ollama["Local Ollama\n(temperature 0, seed)"]
    Target -- "cloud (opt-in)" --> Cloud["Cloud adapters"]
    Replay --> Sys["JARVIS AI stack\n(prompts, router, agents, RAG, tools)"]
    Ollama --> Sys
    Cloud --> Sys
    Sys --> Sandbox
    Sys --> Score["Scorers\n(deterministic + pinned local judge)"]
    Score --> Report["EvalReporter\neval-report.json + summary"]
    Report --> Gate{"Gate vs. baseline"}
    Gate -- "pass" --> Promote["Promote prompt/model"]
    Gate -- "fail" --> Block["Block merge / promotion"]
```

## 6. Error Handling

- **Missing cassette in replay mode:** the case fails with an explicit "record required" message; CI never silently falls back to a live model.
- **Live model unavailable:** live runs abort with `ERR_AI_PROVIDER_OFFLINE` recorded in the report; partial results are not used for gating.
- **Flaky live cases:** each live case runs 3× with fixed seeds; a case is "unstable" if outcomes differ and is reported separately rather than averaged away.
- **Judge disagreement:** LLM-judge scores that contradict deterministic scorers are flagged for human review; deterministic scorers win for gating.

## 7. Security & Performance Considerations

- **Sandbox-only side effects.** The harness never registers real OS-mutating tool backends; fake backends assert that `High`/`Critical` tools were routed to `ApprovalEngine` rather than executed.
- **No cloud by default.** Cloud comparative runs require explicit flags, Offline Lock disabled, and are excluded from CI.
- **Cost/time budget.** Replay suite completes in < 5 min on CI; full local live suite targets < 90 min on Recommended tier.
- **Reproducibility.** Reports record Ollama version, model digest, quantization, hardware tier, prompt `prompt_id@version` list, and dataset commit hash.

## 8. Edge Cases

- **Multiple valid answers / tool orders:** cases declare acceptable alternatives; scorers accept any listed alternative.
- **Model upgrades with same tag:** Ollama tag digests are pinned in reports; a digest change invalidates cassettes for that model.
- **Hinglish spelling variance:** reply-language scorer uses script + lexicon classification, not exact spelling.

## 9. Acceptance & Testing References

- **Acceptance Criteria:** `AC-AI-03`, `AC-MEMORY-01`, `AC-PLUG-01`, `AC-VISION-02`, `AC-VOICE-03` in [ACCEPTANCE-CRITERIA.md](../01-product/ACCEPTANCE-CRITERIA.md) are each backed by at least one evaluation suite.
- **Plans:** [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md) (case inventory and phase schedule), [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md) (adversarial fixtures), [VOICE-TEST-PLAN.md](../12-testing/VOICE-TEST-PLAN.md) (WER/FAR/FRR).

## 10. Related Documents

- [AI-EVALUATION-PLAN.md](../12-testing/AI-EVALUATION-PLAN.md) | [TESTING-STRATEGY.md](../12-testing/TESTING-STRATEGY.md) | [TOOL-CALLING.md](TOOL-CALLING.md) | [RAG-ARCHITECTURE.md](RAG-ARCHITECTURE.md) | [PROMPT-MANAGEMENT.md](PROMPT-MANAGEMENT.md) | [PROMPT-INJECTION-DEFENSE.md](../09-security/PROMPT-INJECTION-DEFENSE.md)
