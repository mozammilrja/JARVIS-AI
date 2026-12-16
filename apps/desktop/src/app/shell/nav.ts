import {
  Activity,
  AppWindow,
  BookOpen,
  Bot,
  Brain,
  Cpu,
  Gauge,
  History,
  LayoutDashboard,
  ListChecks,
  OctagonX,
  ScrollText,
  Settings,
  ShieldCheck,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  screen: string;
  section: string;
}

/** Only implemented screens are listed — no placeholder routes (UI-008). */
export const NAV: NavItem[] = [
  { to: "/", label: "Command Center", icon: LayoutDashboard, screen: "SCR-007", section: "Home" },
  { to: "/chat", label: "Chat", icon: Bot, screen: "SCR-011", section: "AI" },
  { to: "/chat/usage", label: "Usage & Models", icon: Gauge, screen: "SCR-017", section: "AI" },
  { to: "/system", label: "Telemetry", icon: Activity, screen: "SCR-053", section: "System" },
  { to: "/system/processes", label: "Processes", icon: Cpu, screen: "SCR-054", section: "System" },
  { to: "/system/history", label: "History & Alerts", icon: History, screen: "SCR-057", section: "System" },
  { to: "/memory", label: "Memories", icon: Brain, screen: "SCR-059", section: "Memory" },
  {
    to: "/memory/knowledge",
    label: "Knowledge Base",
    icon: BookOpen,
    screen: "SCR-061",
    section: "Memory",
  },
  { to: "/security", label: "Security Posture", icon: ShieldCheck, screen: "SCR-077", section: "Security" },
  { to: "/security/approvals", label: "Approvals", icon: ListChecks, screen: "SCR-078", section: "Security" },
  { to: "/security/audit", label: "Audit Log", icon: ScrollText, screen: "SCR-079", section: "Security" },
  {
    to: "/security/sandbox",
    label: "Apps & Folders",
    icon: AppWindow,
    screen: "SCR-080",
    section: "Security",
  },
  {
    to: "/security/emergency-stop",
    label: "Emergency Stop",
    icon: OctagonX,
    screen: "SCR-081",
    section: "Security",
  },
  { to: "/settings", label: "Settings", icon: Settings, screen: "SCR-082", section: "Settings" },
];
