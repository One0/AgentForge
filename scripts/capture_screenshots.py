#!/usr/bin/env python3
"""Capture Retina (2x) screenshots of AgentForge v0.5.0 and update README.md Preview."""

from __future__ import annotations

import argparse
import re
import struct
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_WEB_URL = "http://127.0.0.1:3000"
DEFAULT_API_URL = "http://127.0.0.1:8000"
DEFAULT_OUT_DIR = ROOT / "docs" / "assets"
DEFAULT_README = ROOT / "README.md"

VIEWPORT_WIDTH = 1440
VIEWPORT_HEIGHT = 900
DEVICE_SCALE_FACTOR = 2

PREVIEW_START_MARKER = "## Preview"
PREVIEW_END_MARKER = "\n---\n\n## Why AgentForge"


@dataclass(frozen=True)
class ShotSpec:
    filename: str
    route: str
    theme: str
    wait_text: str
    action: str | None = None
    label: str = ""


SHOTS: tuple[ShotSpec, ...] = (
    ShotSpec(
        filename="command-center-dark.png",
        route="/",
        theme="dark",
        wait_text="Command Center",
        label="Command Center (/) — Dark",
    ),
    ShotSpec(
        filename="command-center-light.png",
        route="/",
        theme="light",
        wait_text="Command Center",
        label="Command Center (/) — Light",
    ),
    ShotSpec(
        filename="command-palette-dark.png",
        route="/",
        theme="dark",
        wait_text="Command Center",
        action="open_palette",
        label="Command Palette (⌘K)",
    ),
    ShotSpec(
        filename="model-gateway-dark.png",
        route="/models",
        theme="dark",
        wait_text="Daily Cloud Budget",
        action="generate_demo",
        label="Model Gateway (/models)",
    ),
    ShotSpec(
        filename="agent-studio-dark.png",
        route="/agents",
        theme="dark",
        wait_text="Agent Studio",
        label="Agent Studio (/agents)",
    ),
    ShotSpec(
        filename="agent-teams-dark.png",
        route="/teams",
        theme="dark",
        wait_text="Recent Team Run Metadata",
        action="add_member_preview",
        label="Agent Teams (/teams) — Dark",
    ),
    ShotSpec(
        filename="agent-teams-light.png",
        route="/teams",
        theme="light",
        wait_text="Recent Team Run Metadata",
        action="add_member_preview",
        label="Agent Teams (/teams) — Light",
    ),
    ShotSpec(
        filename="agent-teams-run-dark.png",
        route="/teams",
        theme="dark",
        wait_text="Recent Team Run Metadata",
        action="run_team",
        label="Agent Teams (/teams) — Sequential Run",
    ),
    ShotSpec(
        filename="workflow-studio-dark.png",
        route="/workflows",
        theme="dark",
        wait_text="Approvals History",
        label="Workflow Studio (/workflows)",
    ),
    ShotSpec(
        filename="github-center-dark.png",
        route="/github",
        theme="dark",
        wait_text="DEMO SNAPSHOT",
        label="GitHub Center (/github) — Dark",
    ),
    ShotSpec(
        filename="github-center-light.png",
        route="/github",
        theme="light",
        wait_text="DEMO SNAPSHOT",
        label="GitHub Center (/github) — Light",
    ),
    ShotSpec(
        filename="security-center-dark.png",
        route="/security",
        theme="dark",
        wait_text="Runtime Posture Checks",
        label="Security Center (/security) — Dark",
    ),
    ShotSpec(
        filename="security-center-light.png",
        route="/security",
        theme="light",
        wait_text="Runtime Posture Checks",
        label="Security Center (/security) — Light",
    ),
    ShotSpec(
        filename="developer-journey-dark.png",
        route="/journey",
        theme="dark",
        wait_text="Mission Timeline",
        label="Developer Journey (/journey) — Dark",
    ),
    ShotSpec(
        filename="developer-journey-light.png",
        route="/journey",
        theme="light",
        wait_text="Mission Timeline",
        label="Developer Journey (/journey) — Light",
    ),
    ShotSpec(
        filename="settings-panel-dark.png",
        route="/settings",
        theme="dark",
        wait_text="Local Workspace Preferences",
        label="Settings (/settings) — Dark",
    ),
    ShotSpec(
        filename="settings-panel-light.png",
        route="/settings",
        theme="light",
        wait_text="Local Workspace Preferences",
        label="Settings (/settings) — Light",
    ),
    ShotSpec(
        filename="audit-explorer-dark.png",
        route="/audit",
        theme="dark",
        wait_text="Audit",
        label="Audit Logs Explorer (/audit)",
    ),
    ShotSpec(
        filename="login-session-dark.png",
        route="/login",
        theme="dark",
        wait_text="Sign in",
        label="Access & RBAC Session (/login)",
    ),
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Capture AgentForge Retina screenshots and refresh the README.md showcase.",
    )
    parser.add_argument("--web-url", default=DEFAULT_WEB_URL, help=f"Web base URL (default: {DEFAULT_WEB_URL})")
    parser.add_argument("--api-url", default=DEFAULT_API_URL, help=f"API base URL (default: {DEFAULT_API_URL})")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR, help="Output directory for PNG screenshots")
    parser.add_argument("--readme", type=Path, default=DEFAULT_README, help="Path to README.md")
    parser.add_argument("--update-readme", action="store_true", help="Rewrite the Preview showcase section in README.md")
    parser.add_argument("--readme-only", action="store_true", help="Update README.md using existing docs/assets PNGs only")
    parser.add_argument("--full-page", action="store_true", help="Capture full scrollable page instead of 1440x900 viewport")
    parser.add_argument("--skip-api-check", action="store_true", help="Skip /health/ready pre-flight check")
    parser.add_argument(
        "--browser-channel",
        default=None,
        help="Optional Playwright browser channel (e.g., chrome) instead of bundled Chromium",
    )
    return parser.parse_args(argv)


def check_url(url: str, timeout: float = 4.0) -> tuple[bool, str]:
    req = urllib.request.Request(url, headers={"Accept": "text/html,application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return (200 <= resp.status < 400), f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        return False, f"HTTP {exc.code}"
    except urllib.error.URLError as exc:
        return False, str(exc.reason)


def read_png_dimensions(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a valid PNG file")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def parse_luminance(color_str: str) -> float | None:
    match = re.match(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", color_str.strip())
    if not match:
        return None
    r, g, b = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0


def current_theme_is_dark(page: Any) -> bool:
    bg: str = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
    lum = parse_luminance(bg)
    if lum is not None:
        return lum < 0.5
    return bool(
        page.evaluate(
            "() => document.documentElement.classList.contains('dark') || "
            "document.documentElement.dataset.theme === 'dark'"
        )
    )


def ensure_theme(page: Any, target_theme: str) -> None:
    want_dark = target_theme == "dark"
    if current_theme_is_dark(page) == want_dark:
        return

    toggle_locator = page.locator("button").filter(
        has_text=re.compile(r"dark|light|theme|polarity", re.IGNORECASE),
    )
    aria_toggle = page.locator(
        'button[aria-label*="dark" i], button[aria-label*="light" i], '
        'button[aria-label*="theme" i], button[title*="theme" i], '
        'button[aria-label*="polarity" i]'
    )

    for locator in (aria_toggle, toggle_locator):
        count = locator.count()
        for idx in range(count):
            btn = locator.nth(idx)
            if not btn.is_visible():
                continue
            btn.click(timeout=3000)
            page.wait_for_timeout(350)
            if current_theme_is_dark(page) == want_dark:
                return

    print(f"WARNING: could not verify theme switch to '{target_theme}' on {page.url}", file=sys.stderr)


def run_shot_action(page: Any, action: str | None) -> None:
    if action is None:
        return

    if action == "open_palette":
        page.locator("body").click(position={"x": 20, "y": 20})
        page.wait_for_timeout(150)
        page.keyboard.press("Meta+k")
        try:
            page.locator('[role="dialog"]').first.wait_for(state="visible", timeout=1500)
            page.wait_for_timeout(250)
            return
        except Exception:
            pass

        page.keyboard.press("Control+k")
        try:
            page.locator('[role="dialog"]').first.wait_for(state="visible", timeout=1500)
            page.wait_for_timeout(250)
            return
        except Exception:
            pass

        palette_btn = page.get_by_role("button", name=re.compile(r"command|palette|search|⌘k", re.IGNORECASE))
        if palette_btn.count() > 0:
            palette_btn.first.click(timeout=3000)
            page.locator('[role="dialog"]').first.wait_for(state="visible", timeout=2500)
            page.wait_for_timeout(250)
            return

        print("WARNING: Command Palette dialog did not open", file=sys.stderr)
        return

    if action == "generate_demo":
        try:
            page.get_by_text("Demo Mode (Offline)").first.wait_for(state="visible", timeout=6000)
        except Exception:
            print("WARNING: Demo Mode card not visible yet on /models", file=sys.stderr)

        gen_btn = page.get_by_role("button", name=re.compile(r"^Generate$", re.IGNORECASE))
        if gen_btn.count() > 0 and gen_btn.first.is_enabled():
            gen_btn.first.click(timeout=4000)
            try:
                page.get_by_text("DEMO OUTPUT").first.wait_for(state="visible", timeout=10000)
            except Exception:
                print("WARNING: DEMO OUTPUT did not appear after clicking Generate", file=sys.stderr)
        page.wait_for_timeout(350)
        return

    if action == "add_member_preview":
        add_btn = page.get_by_role("button", name=re.compile(r"Add Member", re.IGNORECASE))
        try:
            add_btn.first.wait_for(state="visible", timeout=4000)
            if add_btn.first.is_enabled():
                add_btn.first.click(timeout=2000)
                page.wait_for_timeout(250)
        except Exception:
            print("WARNING: Add Member button not ready for /teams preview", file=sys.stderr)
        return

    if action == "run_team":
        prompt_box = page.get_by_placeholder(re.compile(r"Review the proposed session cookie", re.IGNORECASE))
        run_btn = page.get_by_role("button", name=re.compile(r"^Run Team$", re.IGNORECASE))
        try:
            prompt_box.first.wait_for(state="visible", timeout=5000)
            prompt_box.first.fill(
                "Review the proposed session cookie hardening changes and return a sequential release verdict."
            )
            run_btn.first.click(timeout=4000)
            page.get_by_text("DEMO OUTPUT").first.wait_for(state="visible", timeout=15000)
            page.locator('section[aria-label="Run selected team"]').first.evaluate(
                "(el) => el.scrollIntoView({ behavior: 'instant', block: 'start' })"
            )
            page.wait_for_timeout(350)
        except Exception as exc:
            print(f"WARNING: sequential team run preview did not complete ({exc})", file=sys.stderr)


def wait_for_page_settle(page: Any, wait_text: str) -> None:
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:
        pass
    try:
        page.get_by_text(re.compile(re.escape(wait_text), re.IGNORECASE)).first.wait_for(
            state="visible",
            timeout=6000,
        )
    except Exception:
        print(f"WARNING: expected text '{wait_text}' not confirmed on {page.url}", file=sys.stderr)
    page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
    page.wait_for_timeout(450)


def capture_all(args: argparse.Namespace) -> list[Path]:
    web_url = args.web_url.rstrip("/")
    api_url = args.api_url.rstrip("/")
    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    web_ok, web_detail = check_url(f"{web_url}/")
    if not web_ok:
        raise SystemExit(
            f"ERROR: Web server not reachable at {web_url}/ ({web_detail}). "
            "Start it with 'make web-dev' first."
        )
    if not args.skip_api_check:
        api_ok, api_detail = check_url(f"{api_url}/health/ready")
        if not api_ok:
            raise SystemExit(
                f"ERROR: API readiness failed at {api_url}/health/ready ({api_detail}). "
                "Start MySQL & FastAPI ('make compose-up && make api-dev') or pass --skip-api-check."
            )

    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise SystemExit(
            "ERROR: Playwright is not installed in this Python environment.\n"
            "Run:\n"
            "  uv run --no-project --with playwright playwright install chromium\n"
            "  uv run --no-project --with playwright python scripts/capture_screenshots.py --update-readme"
        ) from exc

    saved_paths: list[Path] = []
    started = time.monotonic()

    with sync_playwright() as p:
        launch_kwargs: dict[str, Any] = {"headless": True}
        if args.browser_channel:
            launch_kwargs["channel"] = args.browser_channel
        try:
            browser = p.chromium.launch(**launch_kwargs)
        except Exception as exc:
            raise SystemExit(
                f"ERROR: Could not launch Chromium ({exc}).\n"
                "Install it once with:\n"
                "  uv run --no-project --with playwright playwright install chromium"
            ) from exc

        try:
            for spec in SHOTS:
                context = browser.new_context(
                    viewport={"width": VIEWPORT_WIDTH, "height": VIEWPORT_HEIGHT},
                    device_scale_factor=DEVICE_SCALE_FACTOR,
                    color_scheme=spec.theme,
                    reduced_motion="reduce",
                )
                page = context.new_page()
                url = f"{web_url}{spec.route}"
                page.goto(url, wait_until="domcontentloaded", timeout=20000)
                wait_for_page_settle(page, spec.wait_text)
                ensure_theme(page, spec.theme)
                run_shot_action(page, spec.action)

                dest = out_dir / spec.filename
                tmp_dest = out_dir / f".{spec.filename}.tmp.png"
                page.screenshot(path=str(tmp_dest), full_page=args.full_page, animations="disabled")
                tmp_dest.replace(dest)

                width, height = read_png_dimensions(dest)
                size_kb = dest.stat().st_size / 1024.0
                print(f"CAPTURED: {dest.relative_to(ROOT)} ({width}x{height}, {size_kb:.1f} KiB) — {spec.label}")
                saved_paths.append(dest)
                context.close()
        finally:
            browser.close()

    elapsed = time.monotonic() - started
    print(f"PASS: captured {len(saved_paths)} screenshots in {elapsed:.1f}s")
    return saved_paths


def build_preview_markdown(out_dir: Path) -> str:
    def has_asset(name: str) -> bool:
        return (out_dir / name).is_file()

    lines: list[str] = [
        "## Preview",
        "",
        "| Active Routes | Alembic Migrations | Backend Tests (Branch Cov.) | Frontend Tests | Supply Chain |",
        "| :---: | :---: | :---: | :---: | :---: |",
        "| **`11`** (`/`, `/models`, `/agents`, `/workflows`, `/teams`, `/github`, `/security`, `/journey`, `/audit`, `/login`, `/settings`) | **`5`** (`0001`–`0005`, MySQL `8.4`) | **`135` unit (`89.95%`) + `7` MySQL (`78.87%`)** | **`63` (`27` Vitest suites)** | **ED25519 + `@sha256:` + `gitleaks` + SHA-pinned CI** |",
        "",
        "### Command Center (`/`) — Adaptive Dark & Light (`DESIGN V2`)",
        "",
    ]

    if has_asset("command-center-dark.png") and has_asset("command-center-light.png"):
        lines.extend(
            [
                "<picture>",
                '  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/command-center-dark.png" />',
                '  <source media="(prefers-color-scheme: light)" srcset="docs/assets/command-center-light.png" />',
                '  <img alt="AgentForge Command Center showing 5-node Demo pipeline, LiveWorkflowsPanel, Approval Gate Inspector, and live diagnostics" src="docs/assets/command-center-dark.png" width="100%" />',
                "</picture>",
                "",
            ]
        )

    if has_asset("agent-teams-dark.png") and has_asset("agent-teams-light.png"):
        lines.extend(
            [
                "### Agent Teams (`/teams`) — Multi-Agent Orchestration (`sequential` & `supervisor`)",
                "",
                "<picture>",
                '  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/agent-teams-dark.png" />',
                '  <source media="(prefers-color-scheme: light)" srcset="docs/assets/agent-teams-light.png" />',
                '  <img alt="Agent Teams workspace with saved sequential squad, theme-aware team builder, and inherited least-privilege policy" src="docs/assets/agent-teams-dark.png" width="100%" />',
                "</picture>",
                "",
            ]
        )

    if has_asset("github-center-dark.png") and has_asset("github-center-light.png"):
        lines.extend(
            [
                "### Engineering — GitHub Center (`/github`, Read-Only)",
                "",
                "<picture>",
                '  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/github-center-dark.png" />',
                '  <source media="(prefers-color-scheme: light)" srcset="docs/assets/github-center-light.png" />',
                '  <img alt="Read-only GitHub Center showing DEMO SNAPSHOT, pull requests, releases, CI runs, and locked write scopes" src="docs/assets/github-center-dark.png" width="100%" />',
                "</picture>",
                "",
            ]
        )

    if has_asset("security-center-dark.png") and has_asset("security-center-light.png"):
        lines.extend(
            [
                "### Engineering — Security Center (`/security`, Zero-Egress)",
                "",
                "<picture>",
                '  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/security-center-dark.png" />',
                '  <source media="(prefers-color-scheme: light)" srcset="docs/assets/security-center-light.png" />',
                '  <img alt="Security Center showing posture checks, least-privilege matrices, redacted MySQL telemetry, and in-memory Outbound Secret Guard Tester" src="docs/assets/security-center-dark.png" width="100%" />',
                "</picture>",
                "",
            ]
        )

    if has_asset("developer-journey-dark.png") and has_asset("developer-journey-light.png"):
        lines.extend(
            [
                "### Growth — Developer Journey (`/journey`) — New in `v0.5.0`",
                "",
                "<picture>",
                '  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/developer-journey-dark.png" />',
                '  <source media="(prefers-color-scheme: light)" srcset="docs/assets/developer-journey-light.png" />',
                '  <img alt="Developer Journey showing Level 20 progress, verified XP, Audit Note, mission timeline, releases, and internal badges" src="docs/assets/developer-journey-dark.png" width="100%" />',
                "</picture>",
                "",
            ]
        )

    if has_asset("settings-panel-dark.png") and has_asset("settings-panel-light.png"):
        lines.extend(
            [
                "### Growth — Settings (`/settings`, Local Prefs & Read-Only Runtime) — New in `v0.5.0`",
                "",
                "<picture>",
                '  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/settings-panel-dark.png" />',
                '  <source media="(prefers-color-scheme: light)" srcset="docs/assets/settings-panel-light.png" />',
                '  <img alt="Settings workspace showing browser-local preferences, reset control, boolean-only runtime diagnostics, and read-only .env boundary" src="docs/assets/settings-panel-dark.png" width="100%" />',
                "</picture>",
                "",
            ]
        )

    lines.extend(
        [
            "### Core Workspaces",
            "",
            "| Model Gateway (`/models`) — Budgets & Routing | Workflow Studio (`/workflows`) — DAG & Approvals |",
            "| :---: | :---: |",
            "| ![Model Gateway showing live Daily Cloud Budget card, provider list, and DEMO OUTPUT telemetry](docs/assets/model-gateway-dark.png) | ![Workflow Studio showing DAG templates, run controls, and Approvals History](docs/assets/workflow-studio-dark.png) |",
            "",
            "| Agent Studio (`/agents`) — Least-Privilege Scopes | Audit Explorer (`/audit`) — Redacted Observability |",
            "| :---: | :---: |",
            "| ![Agent Studio showing persistent agents, budgets, and locked shell:exec policy](docs/assets/agent-studio-dark.png) | ![Audit Logs Explorer showing read-only filtered events and redacted payloads](docs/assets/audit-explorer-dark.png) |",
            "",
        ]
    )

    extras: list[str] = []
    if has_asset("agent-teams-run-dark.png"):
        extras.append(
            "#### Agent Teams Sequential Run (`/teams`)\n\n"
            "![Agent Teams sequential run output showing DEMO OUTPUT badge and per-turn metadata](docs/assets/agent-teams-run-dark.png)"
        )
    if has_asset("login-session-dark.png"):
        extras.append(
            "#### Access & RBAC Session (`/login`)\n\n"
            "![AgentForge Sign In and RBAC session status page](docs/assets/login-session-dark.png)"
        )
    if has_asset("command-palette-dark.png"):
        extras.append(
            "#### Command Palette (`⌘K`)\n\n"
            "![AgentForge Command Palette indexing all 11 active routes](docs/assets/command-palette-dark.png)"
        )
    if extras:
        lines.extend(
            [
                "<details>",
                "<summary><strong>More views: <code>/teams</code> Sequential Run Output, <code>/login</code> RBAC Session &amp; Command Palette (<code>⌘K</code>)</strong></summary>",
                "",
                "\n\n".join(extras),
                "",
                "</details>",
                "",
            ]
        )

    lines.append(
        "> **Try the local-first stack in ~2 minutes:** follow the [Quickstart](#quickstart) below — zero paid API keys required (`DemoAdapter` + Docker MySQL `8.4`). Fresh screenshots are generated reproducibly with `scripts/capture_screenshots.py`."
    )
    return "\n".join(lines) + "\n"


def update_readme_file(readme_path: Path, out_dir: Path) -> None:
    required = [
        "command-center-dark.png",
        "command-center-light.png",
        "agent-teams-dark.png",
        "agent-teams-light.png",
        "model-gateway-dark.png",
        "agent-studio-dark.png",
        "workflow-studio-dark.png",
        "github-center-dark.png",
        "github-center-light.png",
        "security-center-dark.png",
        "security-center-light.png",
        "developer-journey-dark.png",
        "developer-journey-light.png",
        "settings-panel-dark.png",
        "settings-panel-light.png",
        "audit-explorer-dark.png",
    ]
    missing = [name for name in required if not (out_dir / name).is_file()]
    if missing:
        raise SystemExit(f"ERROR: cannot update README.md; missing required screenshots in {out_dir}: {missing}")

    content = readme_path.read_text(encoding="utf-8")
    start_idx = content.find(PREVIEW_START_MARKER)
    end_idx = content.find(PREVIEW_END_MARKER)
    if start_idx == -1 or end_idx == -1 or end_idx <= start_idx:
        raise SystemExit(
            f"ERROR: could not find '{PREVIEW_START_MARKER}' ... '## Why AgentForge' anchors in {readme_path}"
        )

    preview_block = build_preview_markdown(out_dir)
    updated = content[:start_idx] + preview_block + content[end_idx:]
    readme_path.write_text(updated, encoding="utf-8")
    print(f"UPDATED: {readme_path.relative_to(ROOT)} (Preview showcase refreshed)")

    for banner_name in ("agentforge-banner-dark.svg", "agentforge-banner-light.svg"):
        banner_path = out_dir / banner_name
        if banner_path.is_file():
            svg_text = banner_path.read_text(encoding="utf-8", errors="ignore")
            if "Local-first" in svg_text or "v0.1.0" in svg_text or "v0.2.0" in svg_text:
                print(
                    f"NOTE: {banner_path.relative_to(ROOT)} contains legacy version text; review manually."
                )


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.readme_only:
        capture_all(args)
    if args.update_readme or args.readme_only:
        update_readme_file(args.readme, args.out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
