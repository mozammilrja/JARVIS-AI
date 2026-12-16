import { lazy } from "react";
import { createHashRouter } from "react-router";
import { Layout } from "./shell/Layout";
import { RouteError } from "./shell/RouteError";

// Lazy route modules keep the initial bundle to shell + active view (PERF-007).
const Setup = lazy(() => import("../features/onboarding/Setup"));
const VisionPage = lazy(() => import("../features/vision/VisionPage"));
const VoicePage = lazy(() => import("../features/voice/VoicePage"));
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
const BriefingPage = lazy(() => import("../features/dashboard/BriefingPage"));
const CalendarPage = lazy(() => import("../features/productivity/CalendarPage"));
const TasksPage = lazy(() => import("../features/productivity/TasksPage"));
const NotesPage = lazy(() => import("../features/productivity/NotesPage"));
const DocumentsPage = lazy(() => import("../features/productivity/DocumentsPage"));
const FocusPage = lazy(() => import("../features/productivity/FocusPage"));
const IntelFeedPage = lazy(() => import("../features/intel/FeedPage"));
const IntelTrendingPage = lazy(() => import("../features/intel/TrendingPage"));
const IntelSecurityPage = lazy(() => import("../features/intel/SecurityPage"));
const IntelSourcesPage = lazy(() => import("../features/intel/SourcesPage"));
const IntelTopicsPage = lazy(() => import("../features/intel/TopicsPage"));
const IntelBookmarksPage = lazy(() => import("../features/intel/BookmarksPage"));
const AutomationPage = lazy(() => import("../features/automation/AutomationPage"));
const BuilderPage = lazy(() => import("../features/automation/BuilderPage"));
const GeneratePage = lazy(() => import("../features/automation/GeneratePage"));
const SchedulesPage = lazy(() => import("../features/automation/SchedulesPage"));
const RunsPage = lazy(() => import("../features/automation/RunsPage"));
const RecoveryPage = lazy(() => import("../features/automation/RecoveryPage"));
const VersionsPage = lazy(() => import("../features/automation/VersionsPage"));
const WorkspacesPage = lazy(() => import("../features/developer/WorkspacesPage"));
const WorkspacePage = lazy(() => import("../features/developer/WorkspacePage"));
const DockerPage = lazy(() => import("../features/developer/DockerPage"));
const AdaptersPage = lazy(() => import("../features/developer/AdaptersPage"));
const McpPage = lazy(() => import("../features/developer/McpPage"));
const SettingsPage = lazy(() => import("../features/settings/SettingsPage"));

// Hash routing works under Tauri's custom protocol without server rewrites.
export const router = createHashRouter([
  {
    element: <Layout />,
    errorElement: <RouteError />,
    children: [
      { path: "/", element: <CommandCenter /> },
      { path: "/onboarding/:step?", element: <Setup /> },
      { path: "/voice/:tab?", element: <VoicePage /> },
      { path: "/vision/:tab?", element: <VisionPage /> },
      { path: "/dashboard/briefing", element: <BriefingPage /> },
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
      { path: "/productivity/calendar", element: <CalendarPage /> },
      { path: "/productivity/tasks", element: <TasksPage /> },
      { path: "/productivity/notes", element: <NotesPage /> },
      { path: "/productivity/documents", element: <DocumentsPage /> },
      { path: "/productivity/focus", element: <FocusPage /> },
      { path: "/intelligence", element: <IntelFeedPage /> },
      { path: "/intelligence/trending", element: <IntelTrendingPage /> },
      { path: "/intelligence/security", element: <IntelSecurityPage /> },
      { path: "/intelligence/sources", element: <IntelSourcesPage /> },
      { path: "/intelligence/topics", element: <IntelTopicsPage /> },
      { path: "/intelligence/bookmarks", element: <IntelBookmarksPage /> },
      { path: "/automation", element: <AutomationPage /> },
      { path: "/automation/builder/:workflowId?", element: <BuilderPage /> },
      { path: "/automation/create-nl", element: <GeneratePage /> },
      { path: "/automation/triggers", element: <SchedulesPage /> },
      { path: "/automation/runs", element: <RunsPage /> },
      { path: "/automation/recovery/:runId", element: <RecoveryPage /> },
      { path: "/automation/versions/:workflowId", element: <VersionsPage /> },
      { path: "/developer", element: <WorkspacesPage /> },
      { path: "/developer/workspaces/:workspaceId/:tab?", element: <WorkspacePage /> },
      { path: "/developer/docker", element: <DockerPage /> },
      { path: "/developer/adapters", element: <AdaptersPage /> },
      { path: "/settings", element: <SettingsPage /> },
      { path: "/settings/plugins", element: <McpPage /> },
      { path: "*", element: <RouteError notFound /> },
    ],
  },
]);
