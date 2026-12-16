import { QueryClient } from "@tanstack/react-query";
import { ApiRequestError } from "./api-client";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      retry: (count, err) =>
        !(err instanceof ApiRequestError && err.status >= 400 && err.status < 500) && count < 2,
      refetchOnWindowFocus: false,
    },
  },
});

export const keys = {
  ready: ["ready"] as const,
  conversations: (q?: string) => ["conversations", q ?? ""] as const,
  conversation: (id: string) => ["conversation", id] as const,
  approvals: (status?: string) => ["approvals", status ?? "all"] as const,
  audit: ["audit"] as const,
  auditVerify: ["audit", "verify"] as const,
  metrics: (history: number) => ["metrics", history] as const,
  processes: (sort: string) => ["processes", sort] as const,
  alerts: ["alerts"] as const,
  apps: ["apps"] as const,
  tools: ["tools"] as const,
  models: ["models"] as const,
  usage: ["usage"] as const,
  settings: ["settings"] as const,
  roots: ["fs-roots"] as const,
  memories: (type: string, status: string) => ["memories", type, status] as const,
  knowledgeDocs: ["knowledge", "documents"] as const,
  knowledgeJob: (id: string) => ["knowledge", "job", id] as const,
  tasks: (status: string) => ["tasks", status] as const,
  notes: (q: string) => ["notes", q] as const,
  calendar: (start: string, end: string) => ["calendar", start, end] as const,
  focus: ["focus"] as const,
  intelSources: ["intel", "sources"] as const,
  intelItems: (params: string) => ["intel", "items", params] as const,
  briefings: ["intel", "briefings"] as const,
  devWorkspaces: ["developer", "workspaces"] as const,
  devScan: (id: string) => ["developer", "scan", id] as const,
  devRunners: (id: string) => ["developer", "runners", id] as const,
  dockerContainers: ["developer", "docker"] as const,
  dockerLogs: (c: string) => ["developer", "docker", "logs", c] as const,
  adapters: ["developer", "adapters"] as const,
  mcpServers: ["mcp", "servers"] as const,
};
