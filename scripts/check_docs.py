"""Docs check: Mermaid fences, local links, and SVG assets.

Run from the repo root: python scripts/check_docs.py
Exits non-zero when a diagram block is malformed, a local link points to a
missing file, or a docs SVG does not parse.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIAGRAM_KEYWORDS = (
    "flowchart",
    "graph",
    "sequenceDiagram",
    "stateDiagram",
    "stateDiagram-v2",
    "classDiagram",
    "erDiagram",
    "gantt",
    "pie",
    "journey",
)
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
MERMAID_RE = re.compile(r"```mermaid\n(.*?)```", re.S)


def markdown_files() -> list[Path]:
    files = [ROOT / "README.md", ROOT / "PLAN.md", ROOT / "SECURITY.md"]
    files += sorted((ROOT / "docs").rglob("*.md"))
    files += sorted((ROOT / "samples").glob("*.md"))
    return [path for path in files if path.exists()]


def check_mermaid() -> tuple[int, list[str]]:
    count = 0
    errors: list[str] = []
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        fences = text.count("```mermaid")
        blocks = MERMAID_RE.findall(text)
        if fences != len(blocks):
            errors.append(f"{path.relative_to(ROOT)}: unclosed or malformed mermaid fence")
        for index, block in enumerate(blocks, start=1):
            first = next((line.strip() for line in block.splitlines() if line.strip()), "")
            if not first.startswith(DIAGRAM_KEYWORDS):
                errors.append(
                    f"{path.relative_to(ROOT)} mermaid #{index}: unknown diagram type '{first[:40]}'"
                )
            count += 1
    return count, errors


def check_links() -> tuple[int, list[str]]:
    checked = 0
    errors: list[str] = []
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            local = urllib.parse.unquote(target.split("#", 1)[0])
            if not local:
                continue
            checked += 1
            if not (path.parent / local).resolve().exists():
                errors.append(f"{path.relative_to(ROOT)}: link target missing: {target}")
    return checked, errors


def check_svgs() -> tuple[int, list[str]]:
    checked = 0
    errors: list[str] = []
    for path in sorted((ROOT / "docs" / "assets").glob("*.svg")):
        checked += 1
        try:
            ET.parse(path)
        except ET.ParseError as exc:
            errors.append(f"{path.relative_to(ROOT)}: invalid SVG XML: {exc}")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for name in ("architecture-flow.svg", "memory-lifecycle.svg", "hero-animated.svg"):
        if f"docs/assets/{name}" not in readme:
            errors.append(f"README.md: missing reference to docs/assets/{name}")
    return checked, errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check Mermaid diagrams, local links, and SVG assets.")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)
    diagrams, mermaid_errors = check_mermaid()
    links, link_errors = check_links()
    svgs, svg_errors = check_svgs()
    errors = mermaid_errors + link_errors + svg_errors
    if args.json:
        print(json.dumps({"ok": not errors, "diagrams": diagrams, "links": links,
                          "svgs": svgs, "errors": errors}, indent=2))
        return 0 if not errors else 1
    for error in errors:
        print(f"FAIL {error}", file=sys.stderr)
    if errors:
        print(f"docs check failed: {len(errors)} problem(s)")
        return 1
    print(f"docs check ok: {diagrams} mermaid diagrams, {links} local links, {svgs} svg assets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
