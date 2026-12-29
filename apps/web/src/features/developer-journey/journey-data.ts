export type JourneyEra = "v0.1.0" | "v0.2.0" | "v0.3.0" | "v0.4.0" | "v0.5.0";

export type AchievementCategory =
  | "Foundation"
  | "Security"
  | "Orchestration"
  | "Engineering"
  | "Ops"
  | "Release";

export interface JourneyMissionEntry {
  readonly id: string;
  readonly title: string;
  readonly era: JourneyEra;
  readonly rewardXp: number;
  readonly verifiedXp: number;
  readonly status: "PASS" | "IN PROGRESS";
  readonly reference: string;
}

export interface JourneyReleaseEntry {
  readonly tag: JourneyEra;
  readonly date: string;
  readonly commit: string;
  readonly title: string;
  readonly highlights: ReadonlyArray<string>;
  readonly url: string;
}

export interface JourneyAchievementEntry {
  readonly title: string;
  readonly missionRef: string;
  readonly category: AchievementCategory;
  readonly era: JourneyEra;
}

export interface DeveloperJourneySnapshot {
  readonly level: number;
  readonly rank: string;
  readonly verifiedXp: number;
  readonly currentVersion: string;
  readonly activeHorizon: string;
  readonly sourceDoc: string;
  readonly repoUrl: string;
}

export const DEVELOPER_JOURNEY_SNAPSHOT: DeveloperJourneySnapshot = {
  level: 20,
  rank: "Engineering Release Captain",
  verifiedXp: 6700,
  currentVersion: "0.5.0",
  activeHorizon: "v0.6.0-dev",
  sourceDoc: "docs/missions/PROGRESS.md",
  repoUrl: "https://github.com/One0/AgentForge",
};

export const JOURNEY_ERAS: ReadonlyArray<JourneyEra> = ["v0.1.0", "v0.2.0", "v0.3.0", "v0.4.0", "v0.5.0"];

export const JOURNEY_ACHIEVEMENT_CATEGORIES: ReadonlyArray<AchievementCategory> = [
  "Foundation",
  "Security",
  "Orchestration",
  "Engineering",
  "Ops",
  "Release",
];

export const JOURNEY_MISSIONS: ReadonlyArray<JourneyMissionEntry> = [
  {
    id: "001–011",
    title: "Genesis v0.1.0 Foundation, DB, Architecture, Web, Gateway, Agent Studio & Tag",
    era: "v0.1.0",
    rewardXp: 1325,
    verifiedXp: 1325,
    status: "PASS",
    reference: "tag v0.1.0 (c28ffe8)",
  },
  {
    id: "009.1",
    title: "Hotfix: Dev Loopback CORS & nvidia/nemotron-3-nano-4b",
    era: "v0.1.0",
    rewardXp: 0,
    verifiedXp: 0,
    status: "PASS",
    reference: "hotfix",
  },
  {
    id: "012–020",
    title: "v0.2.0 Features (MySQL tests, Workflows, Audit, Cloud Trio, Budgets, Auth/RBAC, UI)",
    era: "v0.2.0",
    rewardXp: 2050,
    verifiedXp: 2050,
    status: "PASS",
    reference: "Alembic 0003–0004",
  },
  {
    id: "021–024",
    title: "VPS Blueprint (#22), Docker & age (#23), v0.2.0 Release (#24), Showcase (#25)",
    era: "v0.2.0",
    rewardXp: 800,
    verifiedXp: 800,
    status: "PASS",
    reference: "tag v0.2.0 (4c8d4fb)",
  },
  {
    id: "025",
    title: "VPS Pre-Rollout Verification Gate",
    era: "v0.3.0",
    rewardXp: 250,
    verifiedXp: 250,
    status: "PASS",
    reference: "PR #26 (6e9bafa)",
  },
  {
    id: "026",
    title: "Agent Teams (0005, sequential/supervisor, RBAC, /teams, CI parity)",
    era: "v0.3.0",
    rewardXp: 300,
    verifiedXp: 300,
    status: "PASS",
    reference: "PR #27 (02ad18c)",
  },
  {
    id: "027",
    title: "Release v0.3.0 Prep, Signed Tag & Close-Out",
    era: "v0.3.0",
    rewardXp: 250,
    verifiedXp: 250,
    status: "PASS",
    reference: "PR #28 (67bfd36), PR #29 (a9692a6)",
  },
  {
    id: "028",
    title: "Engineering: GitHub Center (/github, strictly read-only)",
    era: "v0.4.0",
    rewardXp: 300,
    verifiedXp: 300,
    status: "PASS",
    reference: "PR #30 (527b2e1)",
  },
  {
    id: "029",
    title: "Engineering: Security Center (/security, posture & secret guard tester)",
    era: "v0.4.0",
    rewardXp: 250,
    verifiedXp: 250,
    status: "PASS",
    reference: "PR #31 (9aac7e0)",
  },
  {
    id: "030",
    title: "Security Isolation: Split AGENTFORGE_ALLOW_GITHUB_EGRESS",
    era: "v0.4.0",
    rewardXp: 200,
    verifiedXp: 200,
    status: "PASS",
    reference: "PR #32 (ad031da)",
  },
  {
    id: "031",
    title: "Release AgentForge v0.4.0 (manifests, docs, Retina showcase & signed tag)",
    era: "v0.4.0",
    rewardXp: 250,
    verifiedXp: 250,
    status: "PASS",
    reference: "PR #33 (c2e3346), PR #34 (f97825a)",
  },
  {
    id: "032",
    title: "Growth: Developer Journey (/journey, parity test & XP sync)",
    era: "v0.5.0",
    rewardXp: 250,
    verifiedXp: 250,
    status: "PASS",
    reference: "PR #35 (bc84129)",
  },
  {
    id: "033",
    title: "Growth: Settings (/settings, local preferences & read-only diagnostics)",
    era: "v0.5.0",
    rewardXp: 250,
    verifiedXp: 250,
    status: "PASS",
    reference: "PR #36 (4ec1a30)",
  },
];

export const JOURNEY_RELEASES: ReadonlyArray<JourneyReleaseEntry> = [
  {
    tag: "v0.4.0",
    date: "2026-12-28",
    commit: "c2e3346",
    title: "Engineering Workspace, Egress Isolation & Retina Showcase",
    highlights: [
      "Read-only GitHub Center (/github) with offline DEMO SNAPSHOT and opt-in api.github.com live mode",
      "Zero-egress Security Center (/security) with posture checks, redacted MySQL 8.4 telemetry, and in-memory secret guard tester",
      "Independent AGENTFORGE_ALLOW_GITHUB_EGRESS isolated from cloud LLM egress",
      "15 Retina screenshots (2880x1800) + 2 SVG hero banners across all 9 active routes",
    ],
    url: "https://github.com/One0/AgentForge/releases/tag/v0.4.0",
  },
  {
    tag: "v0.3.0",
    date: "2026-12-26",
    commit: "67bfd36",
    title: "Agent Teams, @sha256: Pinning & VPS Pre-Rollout Gate",
    highlights: [
      "Multi-agent teams (Alembic 0005) supporting sequential and supervisor orchestration modes",
      "Multi-arch @sha256: base image digest pinning across Dockerfiles and compose.prod.yaml",
      "Hardened HTTP smoke and scratch age restore drill across 11 MySQL 8.4 tables",
      "Refreshed v0.3.0 showcase scripts and theme-aware team builder UI",
    ],
    url: "https://github.com/One0/AgentForge/releases/tag/v0.3.0",
  },
  {
    tag: "v0.2.0",
    date: "2026-12-26",
    commit: "4c8d4fb",
    title: "Cloud-First, Auth/RBAC, Workflows & VPS Blueprint",
    highlights: [
      "MySQL 8.4 integration suite and automated release checks (scripts/verify_release.py)",
      "Workflow Studio (0003) with Kahn DAG validation and atomic approval gates",
      "Cloud-First AI trio (OpenAI, Anthropic, Gemini) with outbound secret guard and UTC budgets",
      "scrypt Auth/RBAC cookie sessions (0004), Audit Explorer (/audit), and VPS blueprint (T-14)",
    ],
    url: "https://github.com/One0/AgentForge/releases/tag/v0.2.0",
  },
  {
    tag: "v0.1.0",
    date: "2026-12-25",
    commit: "c28ffe8",
    title: "Genesis",
    highlights: [
      "Modular monolith FastAPI backend and MySQL 8.4 schema (0001–0002)",
      "Model Gateway with SSRF validation, local LM Studio support, and default-deny egress",
      "Agent Studio CRUD with least-privilege permissions and bounded dry-run previews",
      "DESIGN V2 web shell, SHA-pinned CI workflow, and ED25519 SSH-signed commits/tag",
    ],
    url: "https://github.com/One0/AgentForge/releases/tag/v0.1.0",
  },
];

export const JOURNEY_ACHIEVEMENTS: ReadonlyArray<JourneyAchievementEntry> = [
  { title: "First Signed Commit", missionRef: "002", category: "Security", era: "v0.1.0" },
  { title: "Repository Launched", missionRef: "003", category: "Foundation", era: "v0.1.0" },
  { title: "First Green CI", missionRef: "004", category: "Ops", era: "v0.1.0" },
  { title: "Database Keeper", missionRef: "005", category: "Foundation", era: "v0.1.0" },
  { title: "Blueprint Architect", missionRef: "006", category: "Foundation", era: "v0.1.0" },
  { title: "Forge Builder", missionRef: "007", category: "Foundation", era: "v0.1.0" },
  { title: "Command Center Forger", missionRef: "008", category: "Foundation", era: "v0.1.0" },
  { title: "Gateway Guardian", missionRef: "009/009.1", category: "Security", era: "v0.1.0" },
  { title: "Agent Architect", missionRef: "010", category: "Orchestration", era: "v0.1.0" },
  { title: "Genesis Release Master", missionRef: "011", category: "Release", era: "v0.1.0" },
  { title: "Debt Clearer", missionRef: "012", category: "Foundation", era: "v0.2.0" },
  { title: "Gatekeeper of Persistence", missionRef: "013", category: "Ops", era: "v0.2.0" },
  { title: "Audit Trail Sentinel", missionRef: "014", category: "Security", era: "v0.2.0" },
  { title: "Cloud-First Architect", missionRef: "015", category: "Foundation", era: "v0.2.0" },
  { title: "Cloud Gateway Engineer", missionRef: "016", category: "Engineering", era: "v0.2.0" },
  { title: "Budget & Routing Strategist", missionRef: "017", category: "Engineering", era: "v0.2.0" },
  { title: "Access Control Guardian", missionRef: "018", category: "Security", era: "v0.2.0" },
  { title: "Telemetry Operator", missionRef: "019", category: "Engineering", era: "v0.2.0" },
  { title: "Workflow Orchestrator", missionRef: "020", category: "Orchestration", era: "v0.2.0" },
  { title: "Fortress Blueprint Architect", missionRef: "021", category: "Ops", era: "v0.2.0" },
  { title: "Release Sentinel", missionRef: "022", category: "Ops", era: "v0.2.0" },
  { title: "v0.2.0 Release Captain", missionRef: "023", category: "Release", era: "v0.2.0" },
  { title: "Showcase Curator", missionRef: "024", category: "Engineering", era: "v0.2.0" },
  { title: "VPS Gatekeeper", missionRef: "025", category: "Ops", era: "v0.3.0" },
  { title: "Squad Commander", missionRef: "026", category: "Orchestration", era: "v0.3.0" },
  { title: "v0.3.0 Release Captain", missionRef: "027", category: "Release", era: "v0.3.0" },
  { title: "Repo Watchkeeper", missionRef: "028", category: "Engineering", era: "v0.4.0" },
  { title: "Posture Sentinel", missionRef: "029", category: "Security", era: "v0.4.0" },
  { title: "Egress Separator", missionRef: "030", category: "Security", era: "v0.4.0" },
  { title: "v0.4.0 Release Captain", missionRef: "031", category: "Release", era: "v0.4.0" },
  { title: "Pathfinder Chronicler", missionRef: "032", category: "Engineering", era: "v0.5.0" },
  { title: "Workspace Customizer", missionRef: "033", category: "Engineering", era: "v0.5.0" },
];
