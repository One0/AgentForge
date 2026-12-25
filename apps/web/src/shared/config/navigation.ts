import type { LucideIcon } from "lucide-react";
import {
  Bot,
  Cpu,
  GitBranch,
  LayoutDashboard,
  Lock,
  ScrollText,
  Settings,
  ShieldCheck,
  Trophy,
  Users,
  Workflow,
} from "lucide-react";

export type NavItemStatus = "active" | "planned";

export interface NavItem {
  id: string;
  label: string;
  href: string;
  section: "Core" | "Orchestration" | "Engineering" | "Growth";
  versionTag?: string;
  status: NavItemStatus;
  icon: LucideIcon;
}

export const NAV_SECTIONS: ReadonlyArray<NavItem["section"]> = [
  "Core",
  "Orchestration",
  "Engineering",
  "Growth",
];

export const NAV_ITEMS: ReadonlyArray<NavItem> = [
  {
    id: "command-center",
    label: "Command Center",
    href: "/",
    section: "Core",
    status: "active",
    icon: LayoutDashboard,
  },
  {
    id: "model-gateway",
    label: "Model Gateway",
    href: "/models",
    section: "Core",
    status: "active",
    icon: Cpu,
  },
  {
    id: "agent-studio",
    label: "Agent Studio",
    href: "/agents",
    section: "Core",
    status: "active",
    icon: Bot,
  },
  {
    id: "audit-logs",
    label: "Audit Logs",
    href: "/audit",
    section: "Core",
    status: "active",
    icon: ScrollText,
  },
  {
    id: "agent-teams",
    label: "Agent Teams",
    href: "/teams",
    section: "Orchestration",
    versionTag: "v0.2",
    status: "planned",
    icon: Users,
  },
  {
    id: "workflow-studio",
    label: "Workflow Studio",
    href: "/workflows",
    section: "Orchestration",
    versionTag: "v0.2",
    status: "planned",
    icon: Workflow,
  },
  {
    id: "github-center",
    label: "GitHub Center",
    href: "/github",
    section: "Engineering",
    versionTag: "v0.3",
    status: "planned",
    icon: GitBranch,
  },
  {
    id: "security-center",
    label: "Security Center",
    href: "/security",
    section: "Engineering",
    versionTag: "v0.3",
    status: "planned",
    icon: ShieldCheck,
  },
  {
    id: "developer-journey",
    label: "Developer Journey",
    href: "/journey",
    section: "Growth",
    versionTag: "v0.5",
    status: "planned",
    icon: Trophy,
  },
  {
    id: "auth-access",
    label: "Access & Session",
    href: "/login",
    section: "Growth",
    status: "active",
    icon: Lock,
  },
  {
    id: "settings",
    label: "Settings",
    href: "/settings",
    section: "Growth",
    versionTag: "v0.1+",
    status: "planned",
    icon: Settings,
  },
];
