import type { FocusStatus, Task } from "@jarvis/shared-types";
import { act, cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderWithProviders } from "../../test/render";
import { IcsImport } from "./CalendarPage";
import { ActiveFocus } from "./FocusPage";
import TasksPage from "./TasksPage";

const apiMock = vi.hoisted(() => vi.fn());
vi.mock("../../lib/api-client", async (orig) => ({
  ...(await orig<typeof import("../../lib/api-client")>()),
  api: apiMock,
}));

const task: Task = {
  id: "t-1",
  title: "Renew passport",
  description: "",
  status: "todo",
  priority: 2,
  due_at: null,
  remind_at: null,
  reminded_at: null,
  workspace_id: null,
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
};

beforeEach(() => {
  apiMock.mockReset();
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

describe("Tasks", () => {
  it("creates a task and completes it through the task endpoints", async () => {
    apiMock.mockImplementation((path: string, init?: { method?: string; json?: unknown }) => {
      if (path === "/productivity/tasks" && init?.method === "POST")
        return Promise.resolve({ ...task, id: "t-2", title: "Book dentist" });
      if (path.startsWith("/productivity/tasks") && !init?.method) return Promise.resolve({ tasks: [task] });
      if (path === "/productivity/tasks/t-1") return Promise.resolve({ ...task, status: "done" });
      return Promise.resolve(undefined);
    });
    renderWithProviders(<TasksPage />);

    fireEvent.change(screen.getByLabelText("New task"), { target: { value: "  Book dentist " } });
    fireEvent.change(screen.getByLabelText("Priority"), { target: { value: "1" } });
    fireEvent.click(screen.getByRole("button", { name: /add task/i }));
    await waitFor(() =>
      expect(apiMock).toHaveBeenCalledWith("/productivity/tasks", {
        method: "POST",
        json: { title: "Book dentist", priority: 1 },
      }),
    );

    fireEvent.click(await screen.findByRole("checkbox", { name: "Mark “Renew passport” complete" }));
    await waitFor(() =>
      expect(apiMock).toHaveBeenCalledWith("/productivity/tasks/t-1", {
        method: "PATCH",
        json: { status: "done" },
      }),
    );
  });

  it("refuses an empty title without calling the API", async () => {
    apiMock.mockResolvedValue({ tasks: [] });
    renderWithProviders(<TasksPage />);
    fireEvent.click(screen.getByRole("button", { name: /add task/i }));
    expect(await screen.findByText("Give the task a title.")).toBeInTheDocument();
    expect(apiMock).not.toHaveBeenCalledWith(
      "/productivity/tasks",
      expect.objectContaining({ method: "POST" }),
    );
  });
});

describe("ICS import", () => {
  const ics =
    "BEGIN:VCALENDAR\nBEGIN:VEVENT\nSUMMARY:Standup\nDTSTART:20261216T090000Z\nEND:VEVENT\nEND:VCALENDAR\n";

  it("reads the chosen file and posts its text", async () => {
    apiMock.mockResolvedValue({ parsed: 1, inserted: 1, updated: 0 });
    renderWithProviders(<IcsImport />);
    const input = screen.getByLabelText(/import an \.ics calendar file/i);
    fireEvent.change(input, { target: { files: [new File([ics], "work.ics", { type: "text/calendar" })] } });
    await waitFor(() =>
      expect(apiMock).toHaveBeenCalledWith("/productivity/calendar/import", {
        method: "POST",
        json: { ics },
      }),
    );
    expect(await screen.findByText("Read 1 events · 1 added · 0 updated.")).toBeInTheDocument();
  });

  it("rejects files that are not iCalendar", async () => {
    renderWithProviders(<IcsImport />);
    fireEvent.change(screen.getByLabelText(/import an \.ics calendar file/i), {
      target: { files: [new File(["hello"], "notes.ics")] },
    });
    expect(await screen.findByRole("alert")).toHaveTextContent("not an iCalendar");
    expect(apiMock).not.toHaveBeenCalled();
  });
});

describe("Focus countdown", () => {
  it("renders the remaining time and ticks down", () => {
    vi.useFakeTimers();
    const status: Extract<FocusStatus, { active: true }> = {
      active: true,
      remaining_s: 1500,
      label: "Deep work",
      minutes: 25,
      started_at: new Date().toISOString(),
      ends_at: new Date(Date.now() + 1_500_000).toISOString(),
      mute_notifications: true,
      system_dnd: true,
    };
    renderWithProviders(
      <ActiveFocus
        status={status}
        fetchedAt={Date.now()}
        onStop={() => undefined}
        stopping={false}
        onElapsed={() => undefined}
      />,
    );
    expect(screen.getByRole("timer")).toHaveTextContent("25:00");
    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(screen.getByRole("timer")).toHaveTextContent("24:57");
    expect(screen.getByText("Deep work")).toBeInTheDocument();
  });

  it("reports when the session has elapsed", () => {
    vi.useFakeTimers();
    const onElapsed = vi.fn();
    const status: Extract<FocusStatus, { active: true }> = {
      active: true,
      remaining_s: 2,
      label: "Focus",
      minutes: 1,
      started_at: new Date().toISOString(),
      ends_at: new Date(Date.now() + 2000).toISOString(),
      mute_notifications: false,
      system_dnd: false,
    };
    renderWithProviders(
      <ActiveFocus
        status={status}
        fetchedAt={Date.now()}
        onStop={() => undefined}
        stopping={false}
        onElapsed={onElapsed}
      />,
    );
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(screen.getByRole("timer")).toHaveTextContent("00:00");
    expect(onElapsed).toHaveBeenCalledTimes(1);
  });
});
