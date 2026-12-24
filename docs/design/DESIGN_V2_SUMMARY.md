# AgentForge — DESIGN V2 (Accepted)

- **Status:** Accepted (`ACCEPT DESIGN` on 2026-12-24)
- **Target Release:** `v0.1.0 — Genesis`
- **Reference Prototype:** Interactive `agentforge-design-v2.html` generated in design phase (optionally archived here later).

## Visual Tokens
- **Theme:** Dark mode default (`#0A0D12` midnight canvas, `#11161F` elevated surface, `#1F2937` borders); Light mode supported.
- **Accents:** Electric Blue (`#3B82F6`), Cyan (`#06B6D4`).
- **Semantic Status:** Emerald (PASS/Active), Amber (Awaiting Approval/Warning), Rose (Error/Locked/High Risk).
- **Typography:** `Inter` (UI) and `JetBrains Mono` (logs, diffs, tokens, versions).
- **Accessibility:** WCAG 2.2 AA contrast target, keyboard navigation (`Tab`, `Esc`, `⌘K`), `prefers-reduced-motion` support.

## Shell Layout
- Top Navigation Bar: brand mark, project switcher, runtime mode badge (`DEMO` / `LOCAL` / `CLOUD`), Command Palette trigger (`⌘K`), notifications, theme & reduced-motion toggles.
- Collapsible Left Sidebar: Command Center, Model Gateway, Agent Studio (v0.1 active) + roadmap placeholders (`v0.2` / `v0.3`).
- Main Workspace + Right Context Inspector (used for Human Approval Gate, step details, and report preview).
- Bottom Status Bar: app version, Git branch, API health status, Developer Level & XP.

## Core Views (`v0.1.0`)
1. **Command Center:** Clear `DEMO MODE` banner, 4 KPI cards, 5-node animated Demo Workflow Pipeline with Human Approval Gate, filterable Live Activity Feed, Providers/Security summary, Inspect Report (copy Markdown / download JSON).
2. **Model Gateway:** Cloud Egress policy toggle (off by default), Provider Adapter cards (`Demo`, `LM Studio`, opt-in cloud), comparison matrix.
3. **Agent Studio:** Starter templates, editable prompts, hard token/time/cost limits, locked `shell:exec` permission badge, simulated dry runs.
