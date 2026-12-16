import { lazy } from "react";
import { createHashRouter } from "react-router";
import { Layout } from "./shell/Layout";
import { RouteError } from "./shell/RouteError";

// Lazy route modules keep the initial bundle to shell + active view (PERF-007).
const CommandCenter = lazy(() => import("../features/dashboard/CommandCenter"));
const ChatPage = lazy(() => import("../features/chat/ChatPage"));
const UsagePage = lazy(() => import("../features/chat/UsagePage"));
const TelemetryPage = lazy(() => import("../features/system/TelemetryPage"));
const ProcessesPage = lazy(() => import("../features/system/ProcessesPage"));
const HistoryPage = lazy(() => import("../features/system/HistoryPage"));
const PosturePage = lazy(() => import("../features/security/PosturePage"));
const ApprovalsPage = lazy(() => import("../features/security/ApprovalsPage"));
const AuditPage = lazy(() => import("../features/security/AuditPage"));
const SandboxPage = lazy(() => import("../features/security/SandboxPage"));
const EmergencyStopPage = lazy(() => import("../features/security/EmergencyStopPage"));
const MemoryPage = lazy(() => import("../features/memory/MemoryPage"));
const KnowledgePage = lazy(() => import("../features/memory/KnowledgePage"));
const SettingsPage = lazy(() => import("../features/settings/SettingsPage"));

// Hash routing works under Tauri's custom protocol without server rewrites.
export const router = createHashRouter([
  {
    element: <Layout />,
    errorElement: <RouteError />,
    children: [
      { path: "/", element: <CommandCenter /> },
      { path: "/chat/usage", element: <UsagePage /> },
      { path: "/chat/:conversationId?", element: <ChatPage /> },
      { path: "/system", element: <TelemetryPage /> },
      { path: "/system/processes", element: <ProcessesPage /> },
      { path: "/system/history", element: <HistoryPage /> },
      { path: "/security", element: <PosturePage /> },
      { path: "/security/approvals", element: <ApprovalsPage /> },
      { path: "/security/audit", element: <AuditPage /> },
      { path: "/security/sandbox", element: <SandboxPage /> },
      { path: "/security/emergency-stop", element: <EmergencyStopPage /> },
      { path: "/memory", element: <MemoryPage /> },
      { path: "/memory/knowledge", element: <KnowledgePage /> },
      { path: "/settings", element: <SettingsPage /> },
      { path: "*", element: <RouteError notFound /> },
    ],
  },
]);
