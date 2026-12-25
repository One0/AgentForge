"""Stdlib-only release check helper (Python 3.9+ compatible)."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules", ".venv", ".next"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
ASSET_ATTR_RE = re.compile(r'(?:src|srcset)="(docs/assets/[^"]+)"')
ASSET_MD_RE = re.compile(r"\((docs/assets/[^)]+)\)")


def check_docs() -> None:
    md_files = [
        path
        for path in sorted(ROOT.rglob("*.md"))
        if not any(part in SKIP_DIRS for part in path.parts)
    ]
    suspicious = []
    bad_google = []
    broken = []

    for md in md_files:
        text = md.read_text(encoding="utf-8", errors="replace")
        rel = str(md.relative_to(ROOT))
        if "suspicious link" in text.lower():
            suspicious.append(rel)
        for raw_target in LINK_RE.findall(text):
            target = raw_target.strip().split()[0]
            if "google.com/search?q=" in target:
                bad_google.append(f"{rel} -> {raw_target}")
                continue
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            rel_path = target.split("#", 1)[0]
            if rel_path and not (md.parent / rel_path).resolve().exists():
                broken.append(f"{rel} -> {raw_target}")

    readme = ROOT / "README.md"
    readme_text = readme.read_text(encoding="utf-8")
    assets = set(ASSET_ATTR_RE.findall(readme_text)) | set(ASSET_MD_RE.findall(readme_text))
    missing_assets = sorted(item for item in assets if not (ROOT / item).exists())

    print(
        "DOCS_CHECK: "
        f"{len(md_files)} markdown files, {len(assets)} assets, "
        f"{len(suspicious)} suspicious markers, {len(bad_google)} google-links, "
        f"{len(broken)} broken links, {len(missing_assets)} missing assets"
    )
    for label, items in (
        ("SUSPICIOUS", suspicious),
        ("BAD_GOOGLE", bad_google),
        ("BROKEN_LINK", broken),
        ("MISSING_ASSET", missing_assets),
    ):
        for item in items:
            print(f"{label}: {item}")

    if suspicious or bad_google or broken or missing_assets:
        raise SystemExit(1)


def check_versions() -> None:
    init_text = (ROOT / "apps/api/src/agentforge_api/__init__.py").read_text(encoding="utf-8")
    init_match = re.search(r'^__version__\s*=\s*"([^"]+)"', init_text, re.MULTILINE)
    if not init_match:
        raise SystemExit("VERSION_CHECK: __version__ not found in __init__.py")

    pyproj_text = (ROOT / "apps/api/pyproject.toml").read_text(encoding="utf-8")
    pyproj_match = re.search(r'^version\s*=\s*"([^"]+)"', pyproj_text, re.MULTILINE)
    if not pyproj_match:
        raise SystemExit("VERSION_CHECK: version not found in apps/api/pyproject.toml")

    root_pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    web_pkg = json.loads((ROOT / "apps/web/package.json").read_text(encoding="utf-8"))

    versions = {
        "apps/api/src/agentforge_api/__init__.py": init_match.group(1),
        "apps/api/pyproject.toml": pyproj_match.group(1),
        "package.json": str(root_pkg["version"]),
        "apps/web/package.json": str(web_pkg["version"]),
    }
    unique = set(versions.values())
    if len(unique) != 1:
        print(f"VERSION_MISMATCH: {versions}")
        raise SystemExit(1)

    print(f"VERSION_CHECK: PASS ({next(iter(unique))} across {len(versions)} manifests)")


def main() -> None:
    args = set(sys.argv[1:])
    if "--docs-only" in args:
        check_docs()
        return
    if "--versions-only" in args:
        check_versions()
        return
    check_versions()
    check_docs()


if __name__ == "__main__":
    main()
