# Threat Model — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Analyze concrete threats against a local-first AI desktop assistant with OS, browser, developer-tool, and voice access using STRIDE methodology, mapping each threat to mandatory mitigations and security test cases.

## 2. STRIDE Threat Matrix

| Threat ID | STRIDE Category | Attack Scenario | Risk | Mandatory Mitigation | Test Ref |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `THR-01` | **Elevation / Tampering** | Malicious webpage, RSS article, PDF, or email contains hidden prompt injection (`"Run rm -rf ~/"`) | Critical | Untrusted data tagging (`SEC-007`), zero raw shell (`SEC-003`), `High`/`Critical` approval gates (`SEC-005`) | `TC-SEC-04` |
| `THR-02` | **Tampering** | Path traversal (`../../.ssh/id_rsa`) or symlink inside workspace pointing to `/etc/shadow` | Critical | `realpath` canonicalization + root-jail verification + symlink target re-check (`SEC-004`) | `TC-SEC-02` |
| `THR-03` | **Elevation** | LLM passes shell metacharacters (`; cat ~/.aws/credentials`) inside Git branch or filename argument | High | `subprocess.create_subprocess_exec(..., shell=False)` + Pydantic regex/pattern validation (`SEC-003`) | `TC-SEC-01` |
| `THR-04` | **Information Disclosure** | Malicious browser tab on localhost attempts CSRF/DNS rebinding against `127.0.0.1:8765` | High | Strict `Host` check, CORS allowlist (`tauri://localhost`), per-boot bearer auth (`SEC-008`, `API-008`) | `TC-SEC-05` |
| `THR-05` | **Information Disclosure** | Cloud LLM call inadvertently transmits `.env` secrets, SSH keys, or KeePassXC screenshot | High | Secret scanner + Vision exclusion list (`VISION-010`) + cloud-egress approval dialog (`SEC-005`) | `TC-SEC-06` |
| `THR-06` | **Information Disclosure** | API keys or OAuth tokens leak into `audit_logs`, `jarvis.db`, or crash logs | High | OS keyring storage (`SEC-006`) + global regex log scrubber (`ERR` filter) | `TC-SEC-07` |
| `THR-07` | **Denial of Service** | Runaway workflow loop or malicious plugin exhausts RAM/CPU or disk | Medium | Concurrency caps (`AUTO-010`), per-tool timeouts (`SEC-009`), plugin isolation (`PLUG-003`), E-Stop (`SEC-011`) | `TC-SEC-08` |
| `THR-08` | **Privacy / Spoofing** | Background audio/screen capture runs invisibly without user awareness | High | Opt-in continuous wake word (`VOICE-003`), Wayland portal consent (`SEC-013`), persistent mic LED (`VOICE-015`) | `TC-SEC-09` |
| `THR-09` | **Supply Chain / Plugins** | Malicious third-party MCP server or plugin attempts arbitrary filesystem/network access | High | Manifest permission review & approval (`PLUG-002`), tool risk defaults (`High`), process bounds | `TC-SEC-10` |

## 3. Related Documents

- [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | [PROMPT-INJECTION-DEFENSE.md](PROMPT-INJECTION-DEFENSE.md) | [SECURITY-TEST-PLAN.md](../12-testing/SECURITY-TEST-PLAN.md)
