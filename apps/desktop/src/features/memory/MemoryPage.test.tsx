import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { Memory, MemorySearchResult } from "@jarvis/shared-types";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiRequestError } from "../../lib/api-client";
import { KnowledgeResults } from "./KnowledgePage";
import MemoryPage from "./MemoryPage";

const apiMock = vi.hoisted(() => vi.fn());
vi.mock("../../lib/api-client", async (orig) => ({
  ...(await orig<typeof import("../../lib/api-client")>()),
  api: apiMock,
}));

const base: Memory = {
  id: "m-1",
  memory_type: "semantic",
  content: "User prefers dark roast coffee",
  summary: null,
  source_conversation_id: null,
  workspace_id: null,
  confidence: 0.8,
  importance: 6,
  is_pinned: false,
  expires_at: null,
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
  status: "active",
};
const proposal: Memory = { ...base, id: "p-1", content: "User lives in Lisbon", status: "proposed" };

type Init = { method?: string; json?: unknown } | undefined;
type Handler = (path: string, init: Init) => unknown;

function route(overrides: Handler = () => undefined) {
  apiMock.mockImplementation((path: string, init: Init) => {
    let hit: unknown;
    try {
      hit = overrides(path, init);
    } catch (e) {
      return Promise.reject(e);
    }
    if (hit !== undefined) return Promise.resolve(hit);
    const method = init?.method ?? "GET";
    if (method === "GET" && path.startsWith("/memories?"))
      return Promise.resolve({ memories: path.includes("status=proposed") ? [proposal] : [base] });
    if (method === "GET" && path === "/settings") return Promise.resolve({ "memory.auto_extract": false });
    return Promise.resolve(undefined);
  });
}

function renderPage(ui: ReactNode = <MemoryPage />) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  apiMock.mockReset();
});
afterEach(cleanup);

describe("Memory purge (POL-14 critical confirmation)", () => {
  it("only enables purge after typing PURGE exactly, then calls the purge endpoint", async () => {
    route((path) => (path === "/memories/purge" ? { purged: 3 } : undefined));
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: /purge all memories/i }));
    const dialog = screen.getByRole("alertdialog");
    const confirm = within(dialog).getByRole("button", { name: "Purge everything" });
    const input = within(dialog).getByLabelText(/type purge to confirm/i);
    expect(confirm).toBeDisabled();

    fireEvent.change(input, { target: { value: "purge" } });
    expect(confirm).toBeDisabled();
    fireEvent.submit(input.closest("form")!);
    expect(apiMock).not.toHaveBeenCalledWith("/memories/purge", expect.anything());

    fireEvent.change(input, { target: { value: "PURGE" } });
    expect(confirm).toBeEnabled();
    fireEvent.click(confirm);
    await waitFor(() =>
      expect(apiMock).toHaveBeenCalledWith("/memories/purge", { method: "POST", json: { confirm: "PURGE" } }),
    );
    expect(await screen.findByText("Purged 3 memories.")).toBeInTheDocument();
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });

  it("cancel closes the dialog without purging", async () => {
    route();
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: /purge all memories/i }));
    fireEvent.click(within(screen.getByRole("alertdialog")).getByRole("button", { name: "Cancel" }));
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(apiMock).not.toHaveBeenCalledWith("/memories/purge", expect.anything());
  });
});

describe("Memory proposals", () => {
  async function openProposals() {
    renderPage();
    fireEvent.click(await screen.findByRole("tab", { name: "Proposals" }));
    return screen.findByText("User lives in Lisbon");
  }

  it("Accept PATCHes status=active", async () => {
    route();
    await openProposals();
    fireEvent.click(screen.getByRole("button", { name: /accept/i }));
    await waitFor(() =>
      expect(apiMock).toHaveBeenCalledWith("/memories/p-1", { method: "PATCH", json: { status: "active" } }),
    );
  });

  it("Reject DELETEs the proposal", async () => {
    route();
    await openProposals();
    fireEvent.click(screen.getByRole("button", { name: /reject/i }));
    await waitFor(() => expect(apiMock).toHaveBeenCalledWith("/memories/p-1", { method: "DELETE" }));
  });
});

describe("Memory create", () => {
  it("explains a SEC-014 secret refusal inline", async () => {
    route((path, init) => {
      if (path === "/memories" && init?.method === "POST")
        throw new ApiRequestError(403, {
          code: "ERR_SEC_POLICY_DENIED",
          message: "denied",
          correlation_id: "",
          recoverable: false,
          details: { policy: "SEC-014", kinds: ["api_key"] },
        });
      return undefined;
    });
    renderPage();
    fireEvent.change(await screen.findByLabelText("Content"), { target: { value: "sk-live-123" } });
    fireEvent.click(screen.getByRole("button", { name: "Save memory" }));
    expect(await screen.findByText(/looks like sensitive data \(api_key\)/)).toBeInTheDocument();
  });
});

describe("Search results", () => {
  it("renders match badges as text for each retrieval leg", async () => {
    const hit: MemorySearchResult = { ...base, score: 0.03252, matched_by: ["fts", "vector"] };
    route((path) => (path === "/memories/search" ? { results: [hit] } : undefined));
    renderPage();
    fireEvent.change(await screen.findByLabelText("Search memories"), { target: { value: "coffee" } });
    fireEvent.click(screen.getByRole("button", { name: /^search$/i }));
    const results = await screen.findByRole("list", { name: "Search results" });
    expect(within(results).getByText("Keyword (FTS)")).toBeInTheDocument();
    expect(within(results).getByText("Semantic (vector)")).toBeInTheDocument();
    expect(within(results).getByText("score 0.0325")).toBeInTheDocument();
    expect(apiMock).toHaveBeenCalledWith("/memories/search", {
      method: "POST",
      json: { query: "coffee", include_proposed: false, k: 10 },
    });
  });

  it("renders knowledge chunks as plain text with their citation", () => {
    renderPage(
      <KnowledgeResults
        results={[
          {
            chunk_id: "c1",
            chunk_index: 2,
            content: "<img src=x onerror=alert(1)> notes",
            document_id: "d1",
            title: "notes.md",
            source_path: "/home/u/notes.md",
            doc_type: "markdown",
            score: 0.016,
            matched_by: ["vector"],
            citation: "/home/u/notes.md#chunk-2",
          },
        ]}
      />,
    );
    expect(screen.getByText("<img src=x onerror=alert(1)> notes")).toBeInTheDocument();
    expect(document.querySelector("img")).toBeNull();
    expect(screen.getByText("Source: /home/u/notes.md#chunk-2")).toBeInTheDocument();
    expect(screen.getByText("Semantic (vector)")).toBeInTheDocument();
    expect(screen.queryByText("Keyword (FTS)")).not.toBeInTheDocument();
  });
});
