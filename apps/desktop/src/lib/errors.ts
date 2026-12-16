import { ApiRequestError } from "./api-client";

/** Human-readable error text; SEC-014 secret refusals get a specific explanation. */
export function errorText(e: unknown): string {
  if (e instanceof ApiRequestError) {
    if (e.code === "ERR_SEC_POLICY_DENIED" && e.body.details.policy === "SEC-014") {
      const kinds = Array.isArray(e.body.details.kinds) ? e.body.details.kinds.map(String) : [];
      return `Not saved: this looks like sensitive data${
        kinds.length ? ` (${kinds.join(", ")})` : ""
      }. JARVIS never stores secrets or payment data in memory (SEC-014) — keep them in the OS keyring.`;
    }
    if (e.code === "ERR_SEC_APPROVAL_REQUIRED")
      return "Waiting for your approval — review it in Security → Approvals.";
    if (e.code === "ERR_AI_PROVIDER_OFFLINE")
      return "The local AI model is offline — start Ollama (or pull a model) and try again.";
    if (e.code === "ERR_BACKEND_UNREACHABLE") return "The JARVIS backend is not reachable.";
    return `${e.code}: ${e.message}`;
  }
  return String(e);
}

/** Approval id when a tool call paused for human approval (403 ERR_SEC_APPROVAL_REQUIRED). */
export function approvalIdOf(e: unknown): string | null {
  if (e instanceof ApiRequestError && e.code === "ERR_SEC_APPROVAL_REQUIRED") {
    const id = e.body.details.approval_id;
    return typeof id === "string" ? id : "";
  }
  return null;
}
