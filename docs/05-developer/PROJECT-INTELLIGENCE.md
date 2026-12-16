# Project Intelligence — JARVIS AI

**Version:** 1.0.0 | **Status:** Approved Baseline (Implementation: `NOT_STARTED`)

---

## 1. Objective

Define JARVIS AI's **Project Intelligence** subsystem (`DEV-001`, `DEV-003`, `DEV-007`, `DEV-008`, `DEV-010`, `DEV-011`) responsible for incremental local repository indexing, AST/symbol mapping, hybrid RAG code search, dependency & CVE cross-checking, static quality/secrets scanning, and architecture documentation synchronization.

## 2. Scope

- **In Scope:**
  - Repository scanning, language breakdown, file-tree & symbol extraction (`DEV-001`) for approved `dev_workspaces`.
  - Incremental SHA-256 indexing into `knowledge_documents`, `document_chunks`, and `document_chunk_embeddings` (`MEMORY-007`–`MEMORY-009`, `PERF-010`).
  - Dependency manifest inspection (`package.json`, `pyproject.toml`, `requirements.txt`, `Cargo.toml`, `go.mod`) and offline cross-referencing against cached `intel_items` CVEs (`DEV-007`, `SCR-067`).
  - Static code analysis & local secret scanning (`ruff`, `eslint`, regex/entropy detector) (`DEV-010`) and architecture doc generation (`DEV-011`).
  - Integration with `SCR-044` (Developer Hub), `SCR-045` (Diff Analyzer), `SCR-048` (Dependency Audit), `SCR-050`/`SCR-051` (Local API & DB Schema context), and `SCR-067` (CVE cross-check).
- **Out of Scope:**
  - Indexing unapproved directories, `.git` binary objects, `node_modules`/`.venv`/`target` build caches, or sensitive secret files (`.env*`, `*.pem`, `*.key`).
  - Uploading entire repositories to external vulnerability/LLM APIs without explicit `POL-11` approval.

## 3. Dependencies

| Dependency | Reference | Purpose |
| :--- | :--- | :--- |
| Developer Agent Spec | [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | Workspace boundaries & `DeveloperAgent` tool routing |
| Git Integration | [`GIT-INTEGRATION.md`](GIT-INTEGRATION.md) | `.gitignore` awareness, recent commits for debugging (`DEV-003`) |
| Functional Requirements | [`FUNCTIONAL-REQUIREMENTS.md`](../01-product/FUNCTIONAL-REQUIREMENTS.md) | `DEV-001`, `DEV-003`, `DEV-007`, `DEV-008`, `DEV-010`, `DEV-011`, `MEMORY-007`–`MEMORY-009` |
| Database Schema | [`DATABASE-SCHEMA.md`](../06-database/DATABASE-SCHEMA.md) | `dev_workspaces`, `knowledge_documents`, `document_chunks`, `document_chunk_embeddings`, `intel_items` |
| Permission Matrix | [`PERMISSION-MATRIX.md`](../09-security/PERMISSION-MATRIX.md) | `POL-02`, `POL-03`, `POL-06`, `POL-11` |
| Screen Inventory | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md) | `SCR-044`, `SCR-045`, `SCR-048`, `SCR-051`, `SCR-067` |

## 4. Component Responsibilities

### 4.1 Incremental Repository Indexer (`DEV-001`, `PERF-010`)
- Walks `dev_workspaces.root_path` via `PathGuard` (`SEC-004`), strictly respecting `.gitignore` plus mandatory exclusion globs (`.git/`, `node_modules/`, `.venv/`, `dist/`, `target/`, `*.pyc`, `.env*`, `*.pem`, `*.key`, `id_rsa*`).
- Computes SHA-256 per eligible source/doc file; skips unchanged files and re-chunks/re-embeds only modified files into `knowledge_documents` (`workspace_id` FK), `document_chunks`, and `document_chunk_embeddings` (`sqlite-vec` 768-dim).
- Updates `dev_workspaces.primary_language` and `last_scanned_at` upon completion.

### 4.2 Symbol Map & Dependency Graph (`DEV-001`, `DEV-003`)
- Extracts lightweight structural metadata:
  - Python via built-in `ast` module (classes, functions, imports, docstrings).
  - TypeScript/JavaScript/Rust/Go via `tree-sitter` language grammars (or regex fallback if grammar unavailable).
- Builds an in-memory/cached file-import adjacency graph so `DeveloperAgent` can answer `"What breaks if I change auth.py?"` or trace a stack frame to callers (`DEV-003`).

### 4.3 Dependency & CVE Cross-Checker (`DEV-007`, `SCR-048`, `SCR-067`)
- Parses `package.json` (+ `package-lock.json`), `pyproject.toml` / `requirements.txt`, `Cargo.toml` / `Cargo.lock`, and `go.mod` completely offline.
- Cross-references declared package names and pinned versions locally against cached `intel_items` CVE advisories (`SCR-067`, `NEWS-001`).
- Optional online outdated/audit checks (e.g., `pip-audit`, `npm audit` via `shell=False` or registry metadata check) run **only** when explicitly requested by the user and Offline Lock is disabled.

### 4.4 Static Quality & Secret Scanner (`DEV-010`)
- Runs allowlisted local linters (`ruff check --output-format json`, `eslint -f json`, `tsc --noEmit`) inside `dev_workspaces` (`POL-02` / `SEC-003`) and aggregates findings by severity and file/line.
- Executes an in-process secret scanner (API key patterns, private key headers, high-entropy assignment heuristics) to flag accidental secrets inside repo files before `git commit` or Cloud AI egress (`POL-11`).

### 4.5 Architecture & Documentation Sync (`DEV-011`)
- Synthesizes module summaries, dependency diagrams (Mermaid), and README/ARCHITECTURE updates from the live repository tree and symbol map.
- Always presents proposed documentation edits as a unified diff preview (`POL-06`, `SCR-045`) before writing any file.

## 5. Data Flow

```mermaid
flowchart TB
    WS["Approved dev_workspaces Root"] --> Guard["PathGuard + .gitignore + Secret Exclusion Filter"]
    Guard --> Hash["SHA-256 Incremental Change Detector"]
    Hash -->|Changed Files| AST["AST / Tree-sitter Symbol & Import Extractor"]
    Hash -->|Changed Files| Chunk["Chunker + Local Embedder (PERF-008)"]

    Chunk --> DB["SQLite: knowledge_documents + document_chunks + vec0"]
    AST --> Dep["Manifest Parser (package.json, pyproject.toml, Cargo.toml)"]
    Dep --> CVE["Local CVE Cross-Check (intel_items / SCR-067)"]

    DB --> RAG["Hybrid RAG Search (FTS5 + vec0) -> DeveloperAgent"]
    AST --> Lint["Static Analysis (Ruff / ESLint / Secret Scan)"]
    Lint --> UI["SCR-044 / SCR-045 / SCR-048 / SCR-067"]
```

## 6. Error Handling

- **Unapproved Workspace Root:** `POST /api/v1/developer/workspaces` rejects paths outside user-permitted roots or pointing at `/`, `~/.ssh`, `/etc` with `ERR_SEC_PATH_OUTSIDE_ROOT` (`403`).
- **Local Embedding Model Offline (`Ollama` stopped):** Text/FTS5 indexing and AST/symbol/dependency analysis still succeed cleanly; vector embedding queue defers cleanly until Ollama is available (`ERR_AI_PROVIDER_OFFLINE` surfaced as non-blocking warning in `SCR-044`).
- **Corrupt / Binary File or Malformed Manifest:** Skipped safely with per-file warning logged; never aborts the entire workspace scan.
- **Oversized Monorepo File (> 1 MB minified bundle/data):** Skipped from chunking/AST parsing automatically to protect memory (`PERF-002`).

## 7. Security & Performance Considerations

- **Security:**
  - `.env*`, private keys, and user-configured exclusion patterns (`SCR-063`, `SEC-014`) are **never** indexed into `document_chunks` or embeddings, preventing sensitive credentials from surfacing in RAG prompts.
  - Indexed repository comments/READMEs are treated as untrusted text during RAG retrieval (`SEC-007`).
- **Performance:**
  - Bounded indexing worker pool (`PERF-009`), SQLite single-writer serialized batch commits under WAL mode (`PERF-010`), and file size caps (`<= 1 MB` text files) ensure background scans stay under `2%` idle CPU impact (`PERF-003`) and load embedding models lazily with idle unload TTL (`PERF-008`).

## 8. Edge Cases

1. **Workspace Deleted or Moved on Disk:** Scan detects missing `root_path`, marks status stale in `SCR-044`, and preserves or offers user-controlled cleanup of orphaned `knowledge_documents`.
2. **Symlinked Subdirectory Inside Repo:** `PathGuard` verifies resolved target lies strictly within `dev_workspaces.root_path` (`SEC-004`); external symlinks are skipped and audited.
3. **Polyglot Monorepo (Python + TypeScript + Rust):** `primary_language` reflects dominant file count/LOC while manifest parser & linters detect all active sub-stacks concurrently.

## 9. Acceptance & Testing References

- **Requirements:** `DEV-001`, `DEV-003`, `DEV-007`, `DEV-008`, `DEV-010`, `DEV-011`, `MEMORY-007`–`MEMORY-009`, `PERF-008`–`PERF-010`, `SEC-004`, `SEC-014`.
- **Tests:**
  - Unit tests (`TEST-001`): Incremental SHA-256 skip logic, `.gitignore` + `.env` exclusion verification, AST symbol extraction, and offline manifest CVE matching.
  - Integration tests (`TEST-002`): End-to-end workspace registration (`POST /api/v1/developer/workspaces`), indexing into `knowledge_documents`/`document_chunks`/`vec0`, and hybrid RAG retrieval.
  - Security tests (`TEST-004`): Symlink escape rejection during scan and confirmation that `.env` secrets never enter `document_chunks`.

## 10. Related Documents

- [`DEVELOPER-AGENT.md`](DEVELOPER-AGENT.md) | [`GIT-INTEGRATION.md`](GIT-INTEGRATION.md) | [`VSCODE-INTEGRATION.md`](VSCODE-INTEGRATION.md)
- [`DATABASE-SCHEMA.md`](../06-database/DATABASE-SCHEMA.md) | [`TOOL-SANDBOXING.md`](../09-security/TOOL-SANDBOXING.md) | [`SCREEN-INVENTORY.md`](../08-ui-ux/SCREEN-INVENTORY.md)
