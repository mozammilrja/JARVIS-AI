import type { DockerContainer, McpServer } from "@jarvis/shared-types";
import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiRequestError } from "../../lib/api-client";
import { renderWithProviders } from "../../test/render";
import DockerPage from "./DockerPage";
import McpPage, { commandLine } from "./McpPage";
import { ActionFeedback, UntrustedText } from "./shared";
import { RegisterWorkspaceForm, validateWorkspacePath } from "./WorkspacesPage";
import { GitTab, HttpTab } from "./WorkspaceTools";

const apiMock = vi.hoisted(() => vi.fn());
vi.mock("../../lib/api-client", async (orig) => ({
  ...(await orig<typeof import("../../lib/api-client")>()),
  api: apiMock,
}));

type Init = { method?: string; json?: unknown } | undefined;

const approvalRequired = () =>
  new ApiRequestError(403, {
    code: "ERR_SEC_APPROVAL_REQUIRED",
    message: "requires your approval",
    correlation_id: "",
    recoverable: true,
    details: { approval_id: "ap-42", risk_tier: "high", policy: "POL-07" },
  });

beforeEach(() => {
  apiMock.mockReset();
});
afterEach(cleanup);

describe("approval-required handling", () => {
  it("shows a waiting notice linking to Approvals instead of an error", () => {
    renderWithProviders(<ActionFeedback error={approvalRequired()} />);
    expect(screen.getByText("Waiting for your approval")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /security → approvals/i })).toHaveAttribute(
      "href",
      "/security/approvals",
    );
    expect(screen.getByText(/ap-42/)).toBeInTheDocument();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("docker stop goes through the tool pipeline and waits for approval", async () => {
    const web: DockerContainer = {
      ID: "abc123",
      Names: "web",
      Image: "nginx:1",
      State: "running",
      Status: "Up 2 hours",
      Ports: "0.0.0.0:8080->80/tcp",
    };
    apiMock.mockImplementation((path: string) => {
      if (path === "/developer/docker/containers") return Promise.resolve({ containers: [web] });
      if (path === "/tools/execute") return Promise.reject(approvalRequired());
      return Promise.resolve(undefined);
    });
    renderWithProviders(<DockerPage />);
    fireEvent.click(await screen.findByRole("button", { name: /stop/i }));
    expect(await screen.findByText("Waiting for your approval")).toBeInTheDocument();
    expect(apiMock).toHaveBeenCalledWith("/tools/execute", {
      method: "POST",
      json: { tool: "docker.stop_container", args: { container: "web" } },
    });
    // Nothing approves on the user's behalf.
    expect(apiMock).not.toHaveBeenCalledWith(expect.stringContaining("/approvals"), expect.anything());
  });

  it("commit requires explicit paths, then requests dev.git_commit_push", async () => {
    apiMock.mockRejectedValue(approvalRequired());
    renderWithProviders(<GitTab wid="w1" />);
    fireEvent.change(screen.getByLabelText("Message"), { target: { value: "Fix bug" } });
    fireEvent.click(screen.getByRole("button", { name: /request commit/i }));
    expect(await screen.findByText(/list the exact files/i)).toBeInTheDocument();
    expect(apiMock).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText(/files to commit/i), {
      target: { value: "src/a.ts\n\n README.md " },
    });
    fireEvent.click(screen.getByRole("button", { name: /request commit/i }));
    expect(await screen.findByText("Waiting for your approval")).toBeInTheDocument();
    expect(apiMock).toHaveBeenCalledWith("/tools/execute", {
      method: "POST",
      json: {
        tool: "dev.git_commit_push",
        args: { workspace_id: "w1", message: "Fix bug", paths: ["src/a.ts", "README.md"], push: false },
      },
    });
  });
});

describe("untrusted output", () => {
  it("renders tool output verbatim as text and strips only the envelope", () => {
    const payload =
      '<untrusted_content>\n<img src=x onerror="alert(1)"><script>alert(2)</script>\n# not a heading\n</untrusted_content>';
    renderWithProviders(<UntrustedText text={payload} label="file" />);
    const pre = screen.getByLabelText("file");
    expect(pre.textContent).toBe('<img src=x onerror="alert(1)"><script>alert(2)</script>\n# not a heading');
    expect(document.querySelector("img, script, h1")).toBeNull();
  });

  it("local HTTP tester refuses non-localhost and renders the body as text", async () => {
    apiMock.mockResolvedValue({
      tool: "dev.http_test_local",
      correlation_id: "c",
      risk_tier: "low",
      outcome: "allowed",
      untrusted: true,
      result: {
        status: 200,
        headers: { "content-type": "text/html" },
        body: "<untrusted_content>\n<b>hello</b>\n</untrusted_content>",
        elapsed_ms: 12,
      },
    });
    renderWithProviders(<HttpTab />);
    const url = screen.getByLabelText("URL");
    fireEvent.change(url, { target: { value: "https://example.com/api" } });
    fireEvent.click(screen.getByRole("button", { name: /send/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/only localhost/i);
    expect(apiMock).not.toHaveBeenCalled();

    fireEvent.change(url, { target: { value: "http://localhost:3000/health" } });
    fireEvent.click(screen.getByRole("button", { name: /send/i }));
    expect(await screen.findByText("HTTP 200")).toBeInTheDocument();
    expect(screen.getByLabelText("Response body").textContent).toBe("<b>hello</b>");
    expect(document.querySelector("b")).toBeNull();
    expect(apiMock).toHaveBeenCalledWith("/tools/execute", {
      method: "POST",
      json: {
        tool: "dev.http_test_local",
        args: { method: "GET", url: "http://localhost:3000/health", headers: {} },
      },
    });
  });
});

describe("register workspace", () => {
  it.each([
    ["", /enter the folder path/i],
    ["projects/app", /absolute path/i],
    ["/home/me/../etc", /'\.\.'/],
    ["/", /not the filesystem root/i],
    ["/home/me", /not the filesystem root/i],
    ["/etc/nginx", /system folders/i],
  ])("rejects %j", (input, msg) => {
    expect(validateWorkspacePath(input)).toMatch(msg);
  });

  it("validates before posting and sends a normalised path", async () => {
    apiMock.mockResolvedValue({ id: "w9", name: "app", root_path: "/home/me/app" });
    renderWithProviders(<RegisterWorkspaceForm />);
    const input = screen.getByLabelText("Project folder");
    fireEvent.change(input, { target: { value: "app" } });
    fireEvent.click(screen.getByRole("button", { name: /register/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/absolute path/i);
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(apiMock).not.toHaveBeenCalled();

    fireEvent.change(input, { target: { value: " /home/me/app/ " } });
    fireEvent.click(screen.getByRole("button", { name: /register/i }));
    await waitFor(() =>
      expect(apiMock).toHaveBeenCalledWith("/developer/workspaces", {
        method: "POST",
        json: { root_path: "/home/me/app" },
      }),
    );
  });
});

describe("MCP servers", () => {
  const server: McpServer = {
    id: "m1",
    name: "files",
    transport: "stdio",
    command_or_url: "npx",
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/home/me/My Projects"],
    is_enabled: false,
    last_status: "disconnected",
    updated_at: "2026-12-16T10:00:00Z",
    connected: false,
    tools: [],
    trusted: false,
  };

  it("quotes arguments so the exact argv is visible", () => {
    expect(commandLine(server)).toBe("npx -y @modelcontextprotocol/server-filesystem '/home/me/My Projects'");
  });

  it("enables only after the user confirms the launch dialog", async () => {
    apiMock.mockImplementation((path: string, init: Init) => {
      if (path === "/mcp/servers" && !init?.method) return Promise.resolve({ servers: [server] });
      return Promise.resolve({ ...server, connected: true, is_enabled: true });
    });
    renderWithProviders(<McpPage />);
    fireEvent.click(await screen.findByRole("button", { name: /enable…/i }));
    const dialog = screen.getByRole("alertdialog");
    expect(within(dialog).getByText(/launches a local process/i)).toBeInTheDocument();
    expect(within(dialog).getByText(commandLine(server))).toBeInTheDocument();
    expect(apiMock).not.toHaveBeenCalledWith("/mcp/servers/m1/enable", expect.anything());

    fireEvent.click(within(dialog).getByRole("button", { name: /launch & enable/i }));
    await waitFor(() =>
      expect(apiMock).toHaveBeenCalledWith("/mcp/servers/m1/enable", {
        method: "POST",
        json: { confirm: true },
      }),
    );
  });

  it("explains the trust tiers and toggles trust", async () => {
    apiMock.mockImplementation((path: string, init: Init) =>
      Promise.resolve(
        path === "/mcp/servers" && !init?.method ? { servers: [server] } : { ...server, trusted: true },
      ),
    );
    renderWithProviders(<McpPage />);
    const toggle = await screen.findByRole("switch", { name: /trust this server/i });
    expect(screen.getByText(/MEDIUM risk/)).toBeInTheDocument();
    fireEvent.click(toggle);
    await waitFor(() =>
      expect(apiMock).toHaveBeenCalledWith("/mcp/servers/m1/trust", {
        method: "PUT",
        json: { trusted: true },
      }),
    );
  });
});
