export type PipelineNodeId =
  | "planner"
  | "architect"
  | "coder"
  | "security_qa"
  | "approval_gate";

export type NodeStatus =
  | "pending"
  | "running"
  | "completed"
  | "awaiting_approval"
  | "rejected";

export interface DemoPipelineNode {
  id: PipelineNodeId;
  order: number;
  title: string;
  role: string;
  summary: string;
  simulatedModel: string;
  estimatedTokens: number;
  estimatedLatencyMs: number;
  guardrails: ReadonlyArray<string>;
  artifactPreview: string;
}

export const DEMO_PIPELINE_NODES: ReadonlyArray<DemoPipelineNode> = [
  {
    id: "planner",
    order: 1,
    title: "Planner",
    role: "Scope & Acceptance Criteria",
    summary: "Breaks down a user request into scoped tasks with explicit rollback criteria.",
    simulatedModel: "demo/deterministic-v1",
    estimatedTokens: 210,
    estimatedLatencyMs: 140,
    guardrails: [
      "No repository write permissions",
      "Output constrained to structured task checklist",
      "Explicit scope boundary enforced",
    ],
    artifactPreview: [
      "TASK: Add read-only provider connectivity probe endpoint",
      "ACCEPTANCE:",
      "- Reject non-loopback local URLs (SSRF policy)",
      "- Return redacted latency and status without API keys",
      "- Add unit tests using httpx.MockTransport",
    ].join("\n"),
  },
  {
    id: "architect",
    order: 2,
    title: "Architect",
    role: "Boundaries & ADR Check",
    summary: "Validates modular monolith boundaries, schema impact, and egress rules.",
    simulatedModel: "demo/deterministic-v1",
    estimatedTokens: 320,
    estimatedLatencyMs: 190,
    guardrails: [
      "ADR-0001 modular monolith invariant verified",
      "ADR-0006 ProviderAdapter protocol required",
      "Cloud egress disabled by default",
    ],
    artifactPreview: [
      "MODULE: apps/api/src/agentforge_api/modules/providers/",
      "SCHEMA IMPACT: None (uses existing providers table)",
      "POLICY: Allowlist env var lookup + fail-closed egress check",
    ].join("\n"),
  },
  {
    id: "coder",
    order: 3,
    title: "Coder",
    role: "Proposed Patch (Read-Only Demo)",
    summary: "Generates a minimal typed patch preview without touching local disk or Git.",
    simulatedModel: "demo/deterministic-v1",
    estimatedTokens: 480,
    estimatedLatencyMs: 260,
    guardrails: [
      "Simulated preview only (no disk writes)",
      "shell:exec locked by default",
      "Bounded max_tokens and timeout enforced",
    ],
    artifactPreview: [
      "diff --git a/providers/adapter.py b/providers/adapter.py",
      "+ async def check_connection(self, timeout_seconds: float) -> ProviderHealth:",
      "+     validate_target_url(self.base_url, allow_remote=self.allow_remote)",
      "+     return ProviderHealth(status='ok', is_demo=self.is_demo)",
    ].join("\n"),
  },
  {
    id: "security_qa",
    order: 4,
    title: "Security & QA",
    role: "STRIDE & Test Gate",
    summary: "Runs deterministic policy checks for secrets, SSRF risks, and test coverage.",
    simulatedModel: "demo/deterministic-v1",
    estimatedTokens: 290,
    estimatedLatencyMs: 180,
    guardrails: [
      "Secret redaction verified on synthetic payloads",
      "Metadata IP 169.254.169.254 blocked in target spec",
      "Minimum test coverage target: >= 85% branch",
    ],
    artifactPreview: [
      "[DEMO CHECK] Secret patterns: 0 leaks detected",
      "[DEMO CHECK] SSRF guardrail: required before live HTTP call",
      "[DEMO CHECK] Lint / typecheck / pytest: simulated PASS",
    ].join("\n"),
  },
  {
    id: "approval_gate",
    order: 5,
    title: "Approval Gate",
    role: "Human-in-the-Loop Decision",
    summary: "Pauses before any high-risk write, push, or release until the owner decides.",
    simulatedModel: "human/owner-gate",
    estimatedTokens: 0,
    estimatedLatencyMs: 0,
    guardrails: [
      "Zero autonomous git push, merge, or file deletion",
      "Decision recorded in redacted audit preview",
      "Demo simulation only — no DB mutation in Mission 008",
    ],
    artifactPreview: [
      "ACTION PENDING (SIMULATION): Approve proposed provider probe patch",
      "RISK LEVEL: Low (read-only probe + mocked tests)",
      "ROLLBACK: Revert PR commit; no database migration involved",
    ].join("\n"),
  },
];

export interface MilestoneItem {
  id: string;
  label: string;
  status: "done" | "active" | "next";
}

export const ROADMAP_SNAPSHOT: ReadonlyArray<MilestoneItem> = [
  { id: "001-003", label: "Env, Signing & Repo", status: "done" },
  { id: "004", label: "FastAPI Core", status: "done" },
  { id: "005", label: "MySQL 8.4 & Alembic", status: "done" },
  { id: "006", label: "C4, ERD & STRIDE", status: "done" },
  { id: "007", label: "Web Shell & CI", status: "done" },
  { id: "008", label: "Command Center", status: "done" },
  { id: "009", label: "Model Gateway", status: "done" },
  { id: "010", label: "Agent Studio", status: "done" },
  { id: "011", label: "v0.1.0 Genesis", status: "done" },
  { id: "012", label: "v0.2.0 Foundation", status: "done" },
  { id: "013", label: "Workflows & Approvals", status: "done" },
  { id: "014", label: "Audit Logs Explorer", status: "done" },
  { id: "015", label: "Cloud-First (ADR-0007)", status: "done" },
  { id: "016", label: "Cloud Gateway Trio", status: "done" },
  { id: "017", label: "Cloud Budgets & Routing", status: "done" },
  { id: "018", label: "Auth/RBAC & Sessions", status: "done" },
  { id: "019", label: "Gateway Budget UI", status: "done" },
  { id: "020", label: "Workflow Studio", status: "done" },
  { id: "021", label: "VPS Hardening & CLI", status: "done" },
  { id: "022", label: "Docker & age Verify", status: "done" },
  { id: "023", label: "Release v0.2.0", status: "done" },
  { id: "024", label: "v0.2.0 Showcase", status: "done" },
  { id: "025", label: "VPS Pre-Rollout Gate", status: "done" },
  { id: "026", label: "Agent Teams", status: "done" },
  { id: "027", label: "Release v0.3.0", status: "done" },
  { id: "031", label: "Release v0.4.0", status: "done" },
  { id: "034", label: "Release v0.5.0", status: "active" },
];
