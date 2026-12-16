import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderWithProviders } from "../../test/render";
import McpPage from "./McpPage";
import { Plugins } from "./Plugins";

const api = vi.hoisted(() => vi.fn());
vi.mock("../../lib/api-client", async (orig) => ({
  ...(await orig<typeof import("../../lib/api-client")>()),
  api,
}));
beforeEach(() => {
  api.mockReset();
});
afterEach(cleanup);
const key = "1".repeat(32);
const hash = "2".repeat(64);
const inspection = {
  ok: true,
  key: "demo.plugin",
  name: "Local test",
  version: "1.0.0",
  publisher: "Developer",
  publisher_fingerprint: key,
  trusted_publisher: true,
  signature_valid: true,
  files_ok: true,
  compatible: true,
  runtime: "python3",
  errors: [],
  manifest_sha256: hash,
  permissions: ["network"],
  tools: [{ name: "sample", risk_tier: "high" }],
};
const registry = { plugins: [], trusted_publishers: [key] };
const click = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));
const inspect = async () => {
  fireEvent.change(await screen.findByLabelText("Plugin directory"), {
    target: { value: "/approved/plugin" },
  });
  click("Inspect");
  await screen.findByText(hash);
};

describe("Local plugins", () => {
  it("uses the reviewed manifest digest only after explicit installation approval", async () => {
    api.mockImplementation(async (path: string) =>
      path === "/mcp/servers" ? { servers: [] } : path === "/plugins" ? registry : inspection,
    );
    renderWithProviders(<McpPage />);
    fireEvent.click(screen.getByRole("tab", { name: "Plugins" }));
    await inspect();
    click("Review installation…");
    expect(api).not.toHaveBeenCalledWith("/plugins/install", expect.anything());
    expect(within(screen.getByRole("alertdialog")).getByText(/Network access/)).toBeInTheDocument();
    click("Approve & install");
    await waitFor(() =>
      expect(api).toHaveBeenCalledWith("/plugins/install", {
        method: "POST",
        json: { path: "/approved/plugin", confirm: true, manifest_sha256: hash },
      }),
    );
    expect(api).not.toHaveBeenCalledWith(expect.stringContaining("/enable"), expect.anything());
  });
  it("prevents installation without trusted verification and invalidates stale path review", async () => {
    api.mockImplementation(async (path: string) =>
      path === "/plugins" ? registry : { ...inspection, signature_valid: false, errors: ["bad signature"] },
    );
    renderWithProviders(<Plugins />);
    await inspect();
    expect(screen.getByRole("button", { name: "Review installation…" })).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Plugin directory"), { target: { value: "/approved/other" } });
    expect(screen.queryByText(hash)).toBeNull();
    expect(api).not.toHaveBeenCalledWith("/plugins/publishers", expect.anything());
  });
  it("requires separate trust and enable decisions", async () => {
    const plugin = {
      ...inspection,
      id: "p",
      declared_tools: inspection.tools,
      tools: [],
      requested_permissions: ["network"],
      granted_permissions: [],
      running: false,
      is_enabled: false,
    };
    api.mockResolvedValue({ plugins: [plugin], trusted_publishers: [] });
    const { unmount } = renderWithProviders(<Plugins />);
    expect(await screen.findByRole("button", { name: "Enable…" })).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Publisher fingerprint"), { target: { value: key } });
    click("Review trust…");
    await screen.findByRole("alertdialog");
    expect(api).toHaveBeenCalledTimes(1);
    click("Trust publisher");
    await waitFor(() =>
      expect(api).toHaveBeenCalledWith("/plugins/publishers", {
        method: "PUT",
        json: { fingerprints: [key] },
      }),
    );
    unmount();
    api.mockResolvedValue({ ...registry, plugins: [plugin] });
    renderWithProviders(<Plugins />);
    fireEvent.click(await screen.findByRole("button", { name: "Enable…" }));
    expect(api).not.toHaveBeenCalledWith("/plugins/p/enable", expect.anything());
    click("Launch & enable");
    await waitFor(() =>
      expect(api).toHaveBeenCalledWith("/plugins/p/enable", { method: "POST", json: { confirm: true } }),
    );
  });
});
