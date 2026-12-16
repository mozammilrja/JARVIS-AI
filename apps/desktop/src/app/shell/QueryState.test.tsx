import { QueryClient, QueryClientProvider, useQuery } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ApiRequestError } from "../../lib/api-client";
import { QueryState } from "./QueryState";

function Harness({ fn }: { fn: () => Promise<string> }) {
  const q = useQuery({ queryKey: ["x", fn.toString()], queryFn: fn, retry: false });
  return <QueryState query={q}>{(d) => <p>data:{d}</p>}</QueryState>;
}

const wrap = (ui: React.ReactNode) =>
  render(<QueryClientProvider client={new QueryClient()}>{ui}</QueryClientProvider>);

describe("QueryState (UI-008)", () => {
  it("shows loading then data", async () => {
    wrap(<Harness fn={() => Promise.resolve("ok")} />);
    expect(await screen.findByText("data:ok")).toBeInTheDocument();
  });

  it("shows a permission state for 403", async () => {
    const err = new ApiRequestError(403, {
      code: "ERR_SEC_POLICY_DENIED",
      message: "blocked",
      correlation_id: "",
      recoverable: false,
      details: {},
    });
    wrap(<Harness fn={() => Promise.reject(err)} />);
    expect(await screen.findByText("Not permitted")).toBeInTheDocument();
    expect(screen.getByText(/ERR_SEC_POLICY_DENIED/)).toBeInTheDocument();
  });

  it("shows an offline state when the backend is unreachable", async () => {
    const err = new ApiRequestError(0, {
      code: "ERR_BACKEND_UNREACHABLE",
      message: "down",
      correlation_id: "",
      recoverable: true,
      details: {},
    });
    wrap(<Harness fn={() => Promise.reject(err)} />);
    expect(await screen.findByText("Service unavailable")).toBeInTheDocument();
  });
});
