import type { IntelItem } from "@jarvis/shared-types";
import { cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiRequestError } from "../../lib/api-client";
import { renderWithProviders } from "../../test/render";
import { IntelItemCard, summarizeSync } from "./items";

const apiMock = vi.hoisted(() => vi.fn());
vi.mock("../../lib/api-client", async (orig) => ({
  ...(await orig<typeof import("../../lib/api-client")>()),
  api: apiMock,
}));

const item: IntelItem = {
  id: "i-1",
  source_id: "s-1",
  canonical_url: "https://example.com/post",
  title: "Rust 2.0 <b>released</b>",
  author: "Ferris",
  summary_raw: "<img src=x onerror=alert(1)>raw",
  ai_summary: "<script>alert(1)</script> **bold** claim",
  topics: ["rust"],
  relevance_score: 0.9,
  is_bookmarked: false,
  is_read: false,
  published_at: "2026-12-15T10:00:00Z",
  fetched_at: "2026-12-15T10:05:00Z",
  source_name: "Rust Blog",
  category: "rust",
  source_type: "rss",
};

beforeEach(() => {
  apiMock.mockReset();
});
afterEach(cleanup);

describe("IntelItemCard (untrusted content)", () => {
  it("opens links externally with noopener and renders summaries as plain text", () => {
    renderWithProviders(<IntelItemCard item={item} />);
    const link = screen.getByRole("link", { name: /rust 2\.0/i });
    expect(link).toHaveAttribute("href", "https://example.com/post");
    expect(link).toHaveAttribute("target", "_blank");
    expect(link.getAttribute("rel")?.split(" ")).toEqual(expect.arrayContaining(["noopener", "noreferrer"]));
    // Markup in titles and summaries is shown literally, never parsed.
    expect(link).toHaveTextContent("Rust 2.0 <b>released</b>");
    expect(screen.getByTestId("ai-summary").textContent).toBe("<script>alert(1)</script> **bold** claim");
    expect(document.querySelector("script, img, strong, b")).toBeNull();
    expect(screen.getByText(/AI summary · source: Rust Blog/)).toBeInTheDocument();
  });

  it("never turns non-http(s) URLs into links", () => {
    renderWithProviders(<IntelItemCard item={{ ...item, canonical_url: "javascript:alert(1)" }} />);
    expect(screen.queryByRole("link")).toBeNull();
    expect(screen.getByText("Rust 2.0 <b>released</b>")).toBeInTheDocument();
  });

  it("explains when the local AI model is offline", async () => {
    apiMock.mockRejectedValue(
      new ApiRequestError(503, {
        code: "ERR_AI_PROVIDER_OFFLINE",
        message: "offline",
        correlation_id: "",
        recoverable: true,
        details: {},
      }),
    );
    renderWithProviders(<IntelItemCard item={{ ...item, ai_summary: null }} />);
    fireEvent.click(screen.getByRole("button", { name: /ai summary/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/local AI model is offline/);
    expect(apiMock).toHaveBeenCalledWith("/intel/items/i-1/summarize", { method: "POST" });
  });

  it("toggles bookmarks via PATCH", async () => {
    apiMock.mockResolvedValue({ ...item, is_bookmarked: true });
    renderWithProviders(<IntelItemCard item={item} />);
    fireEvent.click(screen.getByRole("button", { name: /bookmark/i }));
    await waitFor(() =>
      expect(apiMock).toHaveBeenCalledWith("/intel/items/i-1", {
        method: "PATCH",
        json: { is_bookmarked: true },
      }),
    );
  });
});

describe("summarizeSync", () => {
  it("reports new items, rate limits and failures", () => {
    expect(
      summarizeSync({
        sources: {
          a: { status: "ok", fetched: 10, new: 3 },
          b: { status: "rate_limited:429" },
          c: { status: "error", error: "HTTPError" },
          d: { status: "not_modified", fetched: 0, new: 0 },
        },
      }),
    ).toBe("4 sources checked · 3 new items · 1 rate-limited (will retry later) · 1 failed");
  });
});
