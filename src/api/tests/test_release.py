"""Release gates: version consistency, changelog, release docs, and packaging hygiene."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import yaml

import app
from app.main import VERSION

ROOT = Path(__file__).resolve().parents[3]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_version_is_consistent_everywhere():
    assert re.fullmatch(r"\d+\.\d+\.\d+", VERSION)
    assert VERSION == app.__version__

    pyproject = tomllib.loads(read("src/api/pyproject.toml"))
    assert pyproject["project"]["version"] == VERSION

    package = json.loads(read("src/api/console-ui/package.json"))
    assert package["version"] == VERSION

    lock = json.loads(read("src/api/console-ui/package-lock.json"))
    assert lock["version"] == VERSION
    assert lock["packages"][""]["version"] == VERSION

    spec = yaml.safe_load(read("agents/knowledge-agent/ecosphere-tools.openapi.yaml"))
    assert spec["info"]["version"] == VERSION

    azure = yaml.safe_load(read("azure.yaml"))
    assert azure["metadata"]["template"].endswith("@" + VERSION)


def test_changelog_documents_the_current_release():
    changelog = read("CHANGELOG.md")
    assert changelog.startswith("# Changelog")
    assert f"## [{VERSION}]" in changelog
    assert f"/releases/tag/v{VERSION}" in changelog
    # The release must state what is not verified yet.
    assert "not verified" in changelog.lower()


def test_docs_reference_the_current_version_and_release_files():
    readme = read("README.md")
    assert f"v{VERSION}" in readme
    assert "CHANGELOG.md" in readme
    assert "docs/release-checklist.md" in readme
    assert (ROOT / "LICENSE").exists()
    assert (ROOT / "SECURITY.md").exists()
    assert (ROOT / "docs/release-checklist.md").exists()
    # No stale release strings left in the user-facing docs.
    for path in ("README.md", "docs/architecture-roadmap.md"):
        assert "v0.6.0" not in read(path), path
        assert "version 0.6.0" not in read(path), path


def test_release_checklist_covers_local_gates_and_cloud_gates():
    checklist = read("docs/release-checklist.md")
    assert f"v{VERSION}" in checklist
    for marker in (
        "pytest -q",
        "run_evals.py",
        "check_docs.py",
        "fail-under=95",
        "azd up",
        "Restore drill",
        "Cost window",
        "Rollback",
    ):
        assert marker in checklist, marker


def test_supported_versions_in_security_policy():
    security = read("SECURITY.md")
    major = VERSION.split(".")[0]
    assert f"`{major}.0.x`" in security or f"`{VERSION}`" in security


def test_container_image_runs_as_non_root_with_healthcheck():
    dockerfile = read("src/api/Dockerfile")
    assert "USER appuser" in dockerfile
    assert "HEALTHCHECK" in dockerfile
    assert "useradd" in dockerfile
    ignore = read("src/api/.dockerignore")
    for pattern in ("__pycache__", "tests/", ".venv", "console-ui/"):
        assert pattern in ignore


def test_docs_check_script_passes():
    result = subprocess.run(
        [sys.executable, "scripts/check_docs.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "docs check ok" in result.stdout


def test_frontend_tests_and_pitch_surface_are_wired():
    package = json.loads(read("src/api/console-ui/package.json"))
    assert package["scripts"]["test"] == "vitest run"
    assert package["scripts"]["test:coverage"] == "vitest run --coverage"
    for dep in ("vitest", "jsdom", "@testing-library/react", "@testing-library/jest-dom", "@testing-library/user-event"):
        assert dep in package["devDependencies"], dep
    config = read("src/api/console-ui/vite.config.js")
    assert 'environment: "jsdom"' in config
    assert "setupFiles" in config
    assert "thresholds" in config
    workflow = yaml.safe_load(read(".github/workflows/ci.yml"))
    steps = {step.get("name"): step for step in workflow["jobs"]["test"]["steps"]}
    assert "Console unit tests" in steps
    assert "npm run test:coverage" in steps["Console unit tests"]["run"]
    assert "Console build and size budget" in steps
    docs = read("docs/pitch-and-pricing.md")
    for marker in ("$5,000", "$1,500", "$40,000", "zero paying customers", "applicant tracking system (ATS)", "agent loop", "MCP"):
        assert marker.lower() in docs.lower(), marker
    site = read("src/api/console-ui/src/components/PitchSections.jsx")
    for marker in ("Paid pilot", "$5,000", "$1,500", "$40,000", "ATS_KEYWORDS", "Multi-step tool loop is planned", "applicant tracking system"):
        assert marker in site, marker


def test_ci_workflow_runs_release_gates():
    workflow = yaml.safe_load(read(".github/workflows/ci.yml"))
    steps = {step.get("name"): step for step in workflow["jobs"]["test"]["steps"]}
    assert "Unit tests with branch coverage" in steps
    assert "--fail-under=95" in steps["Unit tests with branch coverage"]["run"]
    assert steps["Eval gate"]["run"] == "python evals/run_evals.py"
    assert "check_docs.py" in steps["Docs diagrams, links, and SVG assets"]["run"]
