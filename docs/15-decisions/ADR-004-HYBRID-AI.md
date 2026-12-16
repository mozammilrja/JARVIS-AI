# ADR-004: Hybrid Local-First AI with Consent-Gated Cloud Adapters

**Version:** 1.0.0 | **Status:** Accepted | **Date:** 2026-12-16

---

## 1. Context

JARVIS AI must deliver intelligent chat, tool calling, code assistance, and vision understanding on personal developer hardware while remaining offline-capable (`AI-015`) and privacy-preserving (`SEC-005`, `SEC-014`).

## 2. Alternatives Considered

- **100% Cloud AI (OpenAI/Anthropic/Gemini only):** High reasoning quality, but fails completely offline, incurs ongoing API fees, and ships private code/screenshots to external servers.
- **100% Local AI Only:** Maximum privacy, but constrained laptops (8–16 GB RAM, CPU/small GPU) struggle with massive repository refactors or ultra-long-context synthesis.
- **Hybrid Local-First with Consent-Gated Cloud Adapters:** Default all inference, embeddings, STT, TTS, and routine vision to local models (Ollama + Faster Whisper + Piper/Kokoro), while exposing optional OpenAI, Anthropic, and Gemini adapters behind `ModelRouter` and `ApprovalEngine`.

## 3. Selected Approach

Select **Hybrid Local-First AI** via a unified `LLMProviderAdapter` abstraction with local Ollama as the default primary provider and explicit consent gating before any local sensitive context leaves the device.

## 4. Rationale

- Satisfies offline-first core functionality (`AI-015`) and zero mandatory cloud infrastructure.
- Allows dynamic model routing (`MODEL-ROUTING.md`): fast local 3B–7B models for classification/voice commands; larger local 14B–32B or user-approved cloud models for deep coding/architecture tasks.
- Automatic fallback (`AI-008`) switches gracefully from cloud -> local (when offline/rate-limited) or primary local -> lighter local quantized model.

## 5. Trade-offs & Risks

- **Trade-off:** Local smaller models (3B–7B) have lower structured tool-calling reliability than frontier cloud models.
- **Mitigation:** Strict Pydantic tool-call validation + automatic JSON repair/retry loop (max 2 retries) + deterministic `VerificationAgent` checks + curated prompt templates per model family (Qwen2.5, Llama 3.1/3.2).

## 6. Future Migration Strategy

`LLMProviderAdapter` isolates provider SDK differences; new local runtimes (`llama.cpp` server, `vLLM`, `LM Studio`) or cloud providers require only a new adapter class without modifying agent logic.

## 7. Related Documents

- [LLM-PROVIDER-ARCHITECTURE.md](../03-ai/LLM-PROVIDER-ARCHITECTURE.md) | [MODEL-ROUTING.md](../03-ai/MODEL-ROUTING.md) | [DATA-PRIVACY.md](../09-security/DATA-PRIVACY.md)
