# ADR-001: Local-First Architecture, Transport & Streaming Protocols

**Version:** 1.0.0 | **Status:** Accepted | **Date:** 2026-12-16

---

## 1. Context

JARVIS AI is a personal desktop assistant handling private files, codebases, screen captures, and microphone audio on Ubuntu 24.04 LTS. We must decide:
1. Local-first execution vs. cloud-centric SaaS architecture.
2. REST (`/api/v1/*`) vs. Tauri-only IPC for frontend-backend communication.
3. WebSocket vs. Server-Sent Events (SSE) for real-time streaming.

## 2. Alternatives Considered

### Local-First vs Cloud-Hosted Backend
- **Cloud-Hosted SaaS:** Centralizes state and AI orchestration remotely. Rejected: fails offline requirement (`AI-015`), leaks local files/audio, violates zero-infrastructure mandate.
- **Local-First Desktop Core:** All state, memory, voice, and core LLM orchestration run on `127.0.0.1` with optional outbound cloud calls.

### REST + Tauri IPC vs Tauri-Only IPC
- **Tauri IPC Only:** Requires serializing every domain endpoint through Rust even though AI orchestration lives in Python. Adds duplicate boilerplate.
- **Hybrid (Local REST + Tauri Native IPC):** FastAPI exposes versioned OpenAPI REST endpoints on `127.0.0.1` for domain logic; Tauri IPC handles native desktop primitives (tray, global hotkeys, keyring, window overlay).

### WebSocket vs SSE
- **SSE (Server-Sent Events):** Unidirectional server-to-client text stream. Requires separate HTTP calls for barge-in cancellation, binary audio chunks, and bidirectional approval responses.
- **WebSocket:** Full-duplex binary + JSON messaging over a single authenticated local connection.

## 3. Selected Approach

Adopt a **Local-First Architecture** using **Local Authenticated REST (`/api/v1/*`)** for request/response + **WebSocket (`/ws/v1/events`)** for duplex streaming/events, paired with **Tauri Native IPC** strictly for OS-native shell operations.

## 4. Rationale

- Local-first guarantees offline reliability (`AI-015`, `VOICE-014`) and user data sovereignty (`SEC-014`).
- OpenAPI 3.1 REST enables TanStack Query caching, automated TypeScript type generation, and standalone `HTTPX` backend testing without launching Tauri.
- WebSockets natively support token streaming, real-time system telemetry, binary/PCM waveform frames, and sub-50 ms barge-in interrupts (`VOICE-008`).

## 5. Trade-offs & Risks

- **Trade-off:** Requires spawning and authenticating a local FastAPI sidecar process alongside Tauri, plus WebKitGTK localhost CORS/token setup.
- **Risk:** Local port conflicts or orphaned Python backend processes on crash.
- **Mitigation:** Dynamic port allocation (or ephemeral port handshake via Tauri stdout/IPC), per-boot 256-bit bearer token, and parent-PID watchdog shutdown.

## 6. Future Migration Strategy

The `127.0.0.1` REST + WebSocket contract allows future headless CLI clients, VS Code/IDE extensions, or remote LAN companion clients (if ever enabled with mTLS) without rewriting core services.

## 7. Related Documents

- [SYSTEM-ARCHITECTURE.md](../02-architecture/SYSTEM-ARCHITECTURE.md) | [API-ARCHITECTURE.md](../07-api/API-ARCHITECTURE.md) | [WEBSOCKET-SPECIFICATION.md](../07-api/WEBSOCKET-SPECIFICATION.md)
