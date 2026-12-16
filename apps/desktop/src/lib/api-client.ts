import type { ApiError } from "@jarvis/shared-types";
import { getSession } from "./session";

export class ApiRequestError extends Error {
  constructor(
    public readonly status: number,
    public readonly body: ApiError,
  ) {
    super(body.message);
  }
  get code(): string {
    return this.body.code;
  }
}

export async function api<T>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const session = await getSession();
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${session.token}`);
  let body = init.body;
  if (init.json !== undefined) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify(init.json);
  }
  let res: Response;
  try {
    res = await fetch(`${session.baseUrl}/api/v1${path}`, { ...init, headers, body });
  } catch {
    throw new ApiRequestError(0, {
      code: "ERR_BACKEND_UNREACHABLE",
      message: "The JARVIS backend is not reachable.",
      correlation_id: "",
      recoverable: true,
      details: {},
    });
  }
  if (res.status === 204) return undefined as T;
  const data: unknown = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = data as Partial<ApiError>;
    throw new ApiRequestError(res.status, {
      code: err.code ?? `HTTP_${res.status}`,
      message: err.message ?? res.statusText,
      correlation_id: err.correlation_id ?? "",
      recoverable: err.recoverable ?? false,
      details: err.details ?? {},
    });
  }
  return data as T;
}
