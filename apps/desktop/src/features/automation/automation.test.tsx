import { cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderWithProviders } from "../../test/render";
import AutomationPage from "./AutomationPage";
import BuilderPage from "./BuilderPage";
import GeneratePage from "./GeneratePage";
import { RunDetail } from "./RunsPage";
import SchedulesPage from "./SchedulesPage";
import VersionsPage from "./VersionsPage";
import { Navigate, Route, Routes } from "react-router";

const api = vi.hoisted(() => vi.fn());
vi.mock("../../lib/api-client", async (orig) => ({
  ...(await orig<typeof import("../../lib/api-client")>()),
  api,
}));
beforeEach(() => {
  api.mockReset();
});
afterEach(cleanup);
const workflow = {
  id: "wf1",
  name: "Review",
  description: "",
  trigger: { type: "manual" },
  version: 1,
  is_enabled: true,
  max_concurrency: 1,
  max_risk_tier: "high",
  dag: { schema_version: "1.0", nodes: [{ id: "wait", type: "delay", seconds: 5 }], edges: [] },
};
const run = {
  id: "r1",
  workflow_id: "wf1",
  workflow_name: "Review",
  version_number: 1,
  started_at: "2026-12-16T12:34:56Z",
  duration_ms: 250,
  steps: [
    {
      id: "s1",
      step_id: "wait",
      attempt: 2,
      status: "failed",
      input: {},
      output: "<img src=x>",
      duration_ms: 200,
      started_at: "2026-12-16T12:34:56Z",
    },
  ],
  status: "failed",
  input: {},
  trigger_source: "manual",
};
const click = (name: string | RegExp) => fireEvent.click(screen.getByRole("button", { name }));
const change = (label: string | RegExp, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } });

describe("Workflow authoring", () => {
  it("connects steps, blocks cycles, revalidates edits and saves disabled", async () => {
    api.mockResolvedValue({ valid: true, errors: [], max_risk_tier: "high" });
    renderWithProviders(<BuilderPage />);
    change("Workflow name", "Review");
    click("Delay");
    click("Condition");
    change("Expression", "input.amount > 2");
    change("Connect to", "step1");
    click("Connect");
    change("Condition step2 to step1", "not output.result");
    click("step1 · Delay");
    change("Connect to", "step2");
    click("Connect");
    expect(screen.getByRole("alert")).toHaveTextContent("cycle");
    click("Validate workflow");
    await screen.findByRole("button", { name: "Save disabled" });
    change("Delay (s)", "15");
    click("Validate workflow");
    fireEvent.click(await screen.findByRole("button", { name: "Save disabled" }));
    await waitFor(() =>
      expect(api).toHaveBeenCalledWith("/workflows", {
        method: "POST",
        json: expect.objectContaining({
          is_enabled: false,
          name: "Review",
          dag: expect.objectContaining({
            nodes: [
              expect.objectContaining({ seconds: 15 }),
              expect.objectContaining({ expression: "input.amount > 2" }),
            ],
            edges: [{ from: "step2", to: "step1", condition: "not output.result" }],
          }),
        }),
      }),
    );
  });
  it("keeps malformed arguments blocked when switching steps", async () => {
    api.mockResolvedValue({ tools: [] });
    renderWithProviders(<BuilderPage />);
    click("Parallel");
    change("Arguments (JSON)", "[");
    click("Approval");
    expect(screen.getByRole("alert")).toHaveTextContent("step1_a");
    expect(screen.getByRole("button", { name: "Validate workflow" })).toBeDisabled();
    expect(api).not.toHaveBeenCalledWith("/workflows/validate", expect.anything());
    await screen.findByRole("button", { name: "Remove step" });
  });
  it("keeps invalid generated definitions out of the builder", async () => {
    api.mockResolvedValue({
      valid: false,
      errors: [{ loc: ["dag"], msg: "bad edges" }],
      dag: { nodes: "invalid" },
      name: "Invalid",
    });
    renderWithProviders(<GeneratePage />);
    click("Try morning briefing");
    click("Generate draft");
    expect(await screen.findByRole("alert")).toHaveTextContent("bad edges");
    expect(screen.queryByRole("button", { name: "Open in builder" })).toBeNull();
    expect(api).toHaveBeenCalledTimes(1);
  });
  it("carries a reviewed draft into the builder without persisting it", async () => {
    api.mockResolvedValue({ ...workflow, valid: true, errors: [] });
    renderWithProviders(
      <Routes>
        <Route path="/" element={<GeneratePage />} />
        <Route path="/automation/builder" element={<BuilderPage />} />
      </Routes>,
    );
    click("Try morning briefing");
    click("Generate draft");
    fireEvent.click(await screen.findByRole("button", { name: "Open in builder" }));
    expect(await screen.findByLabelText("Workflow name")).toHaveValue("Review");
    expect(api).toHaveBeenCalledTimes(1);
  });
});
describe("Workflow management", () => {
  it("reuses a manual run key if the request failed", async () => {
    api.mockImplementation(async (path: string) => {
      if (path === "/workflows") return { workflows: [workflow] };
      if (path === "/workflows/templates") return { templates: [] };
      throw new Error("Unreachable");
    });
    renderWithProviders(<AutomationPage />);
    fireEvent.click(await screen.findByRole("button", { name: "Run now…" }));
    click("Start run");
    await screen.findByRole("alert");
    click("Start run");
    await waitFor(() => expect(api.mock.calls.filter((c) => c[0] === "/workflows/wf1/runs")).toHaveLength(2));
    const keys = api.mock.calls
      .filter((c) => c[0] === "/workflows/wf1/runs")
      .map((c) => c[1].json.idempotency_key);
    expect(keys[0]).toMatch(/^[0-9a-f-]{36}$/);
    expect(keys[0]).toEqual(keys[1]);
  });
  it("shows escaped step output and requires explicit confirmation before resume", async () => {
    api.mockImplementation(async (path: string) => (path.endsWith("/versions/1") ? workflow : run));
    renderWithProviders(<RunDetail id="r1" recovery />);
    expect((await screen.findByLabelText("wait trace")).textContent).toContain("<img src=x>");
    expect(document.querySelector("img")).toBeNull();
    click("Resume from checkpoint…");
    const modal = screen.getByRole("alertdialog");
    expect(api).not.toHaveBeenCalledWith("/workflows/runs/r1/resume", expect.anything());
    fireEvent.click(within(modal).getByRole("button", { name: "Resume run" }));
    await waitFor(() => expect(api).toHaveBeenCalledWith("/workflows/runs/r1/resume", { method: "POST" }));
  });
  it("only renders the approval for the matching run and step", async () => {
    const approval = {
      id: "a",
      correlation_id: "r1",
      tool_name: "workflow.approval",
      risk_tier: "high",
      action_summary: "Correct",
      args: {},
    };
    api.mockImplementation(async (path: string) =>
      path.includes("approvals")
        ? { approvals: [approval, { ...approval, id: "b", action_summary: "Wrong" }] }
        : {
            ...run,
            status: "awaiting_approval",
            steps: [{ ...run.steps[0], status: "awaiting_approval", output: { approval_id: "a" } }],
          },
    );
    renderWithProviders(<RunDetail id="r1" />);
    expect(await screen.findByText("Correct")).toBeInTheDocument();
    expect(screen.queryByText("Wrong")).toBeNull();
    expect(api.mock.calls.every((c) => c.length === 1)).toBe(true);
  });
  it("edits system cron schedules with a readable preview", async () => {
    api.mockImplementation(async (path: string) =>
      path === "/workflows"
        ? { workflows: [] }
        : { jobs: [{ id: "j", job_type: "backup", cron_expression: "0 8 * * 1-5", timezone: "local" }] },
    );
    renderWithProviders(<SchedulesPage />);
    await screen.findByText("Weekdays at 08:00");
    change("Schedule", "15 9 * * *");
    expect(screen.getByText("Daily at 09:15")).toBeInTheDocument();
    click("Save schedule");
    await waitFor(() =>
      expect(api).toHaveBeenCalledWith("/automation/jobs/j", {
        method: "PATCH",
        json: { timezone: "local", cron_expression: "15 9 * * *" },
      }),
    );
  });
  it("compares immutable versions and asks before restoring", async () => {
    api.mockImplementation(async (path: string) =>
      path.endsWith("versions")
        ? { versions: [{ ...workflow, version: 2 }, workflow] }
        : path.includes("diff")
          ? {
              nodes_added: ["ship"],
              nodes_removed: [],
              nodes_changed: [],
              edges_added: [],
              edges_removed: [],
              trigger_changed: false,
            }
          : { ...workflow, version: 3 },
    );
    renderWithProviders(
      <Routes>
        <Route path="/" element={<Navigate to="/wf1" />} />
        <Route path="/:workflowId" element={<VersionsPage />} />
      </Routes>,
    );
    await screen.findByText(/Steps ship/);
    click("Restore v1…");
    expect(api.mock.calls.every((c) => c.length === 1)).toBe(true);
    click("Restore as new version");
    await screen.findByText("Saved v3");
    expect(api).toHaveBeenCalledWith("/workflows/wf1/rollback", { method: "POST", json: { version: 1 } });
  });
});
