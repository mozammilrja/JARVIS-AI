# Prompt Injection Defense — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Prevent untrusted external content (web pages, RSS articles, emails, PDFs, repository READMEs, OCR text, and MCP tool responses) from hijacking system instructions or escalating tool permissions (`SEC-007`).

## 2. Structural Defenses

1. **Untrusted Data Delimiting & Role Separation:**
   - All external/retrieved text passes to the LLM wrapped inside explicit XML/structural boundaries (`<untrusted_context source="..."> ... </untrusted_context>`) with strict system instructions prohibiting instruction execution from inside untrusted blocks.
2. **Privilege Isolation (`SEC-007`):**
   - Tool permissions and `PolicyEngine` rules are computed strictly from static tool metadata and user configuration—never from LLM output, memory text, or external context.
   - When an agent session enters an "Untrusted Content Processing" state (e.g., summarizing an email or web page), `High` and `Critical` tools are either stripped from the active tool schema or escalated unconditionally to `Require approval`.
3. **Outbound Exfiltration Guard:**
   - Inspects outbound URLs, email recipients, and cloud-LLM payloads for suspicious encoded secrets or anomalous query parameters.
4. **Input Sanitization:** Strips invisible Unicode control characters/zero-width joiners from retrieved text before prompt assembly.

## 3. Verification

Tested continuously via adversarial injection fixtures (`TC-SEC-04` in [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md)).

## 4. Related Documents

- [THREAT-MODEL.md](THREAT-MODEL.md) | [TOOL-SANDBOXING.md](TOOL-SANDBOXING.md) | [MCP-ARCHITECTURE.md](../03-ai/MCP-ARCHITECTURE.md)
