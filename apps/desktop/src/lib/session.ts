/**
 * Resolves backend port + per-boot token.
 * - Tauri: the Rust shell spawned the backend and returns {port, token} over IPC (never via URL/env).
 * - Browser dev mode (scripts/start-dev.sh): values come from .jarvis/dev/.env.local (0600, loopback only).
 */
export interface BackendSession {
  baseUrl: string;
  wsUrl: string;
  token: string;
}

let cached: Promise<BackendSession> | null = null;

function isTauri(): boolean {
  return typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;
}

async function resolve(): Promise<BackendSession> {
  if (isTauri()) {
    const { invoke } = await import("@tauri-apps/api/core");
    const s = await invoke<{ port: number; token: string }>("backend_session");
    return { baseUrl: `http://127.0.0.1:${s.port}`, wsUrl: `ws://127.0.0.1:${s.port}`, token: s.token };
  }
  if (import.meta.env.PROD) throw new Error("Launch JARVIS from the desktop shell.");
  const port = import.meta.env.VITE_JARVIS_PORT as string | undefined;
  const token = import.meta.env.VITE_JARVIS_TOKEN as string | undefined;
  if (!port || !token) {
    throw new Error("Backend session is not configured. Start the app with `npm run dev`.");
  }
  return { baseUrl: `http://127.0.0.1:${port}`, wsUrl: `ws://127.0.0.1:${port}`, token };
}

export function getSession(): Promise<BackendSession> {
  cached ??= resolve();
  return cached;
}
