"""Discoverability checks: agent-readable files, skills, client configs, one-command start."""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
RAW_PREFIX = "https://raw.githubusercontent.com/NatwarUpadhyay/azure-ecosphere/main/"


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


# --- llms.txt -------------------------------------------------------------------


def test_llms_txt_has_the_standard_sections_and_maps_to_real_files():
    text = read("llms.txt")
    assert text.startswith("# Ecosphere\n")
    assert "\n> " in text
    for heading in ("## Quickstart", "## Agent entry points", "## Docs", "## Optional", "## Best reasons to fork"):
        assert heading in text
    assert "NOT verified" in text
    assert "AGENTS.md" in text and "SKILL.md" in text and "integrations/mcp" in text

    raw_links = re.findall(re.escape(RAW_PREFIX) + r"([^\s)]+)", text)
    assert len(raw_links) >= 15
    missing = [rel for rel in raw_links if not (ROOT / rel).is_file()]
    assert missing == []


# --- instruction files ----------------------------------------------------------


def test_agents_md_documents_real_commands_and_ground_rules():
    text = read("AGENTS.md")
    for command in ("make demo", "make test", "make evals", "make docs", "make console", "docker compose up"):
        assert command in text, command
    assert "src/api/app/main.py" in text
    assert "skills/ecosphere-memory/SKILL.md" in text
    assert "integrations/mcp/" in text
    assert "docs/features.md" in text and "docs/vision-and-goals.md" in text
    lowered = text.lower()
    assert "not verified" in lowered
    assert "never store or print secrets" in lowered
    assert "no unrequested deploys" in lowered
    assert "X-Ecosphere-Tenant" in text and "X-Ecosphere-User" in text
    # Reported test count matches the catalog count used elsewhere in the repo.
    assert "334 tests" in text


def test_claude_md_and_copilot_instructions_point_to_agents_md():
    claude = read("CLAUDE.md")
    assert "AGENTS.md" in claude
    assert "make demo" in claude and "make test" in claude
    assert "llms.txt" in claude
    copilot = read(".github/copilot-instructions.md")
    assert "AGENTS.md" in copilot
    assert "make test" in copilot
    assert "not" in copilot.lower()


# --- agent skills ---------------------------------------------------------------


def _frontmatter(text: str) -> dict:
    assert text.startswith("---\n")
    end = text.index("\n---\n", 4)
    block = text[4:end]
    data = {}
    for line in block.splitlines():
        key, _, value = line.partition(":")
        data[key.strip()] = value.strip()
    return {"data": data, "body": text[end + 5:]}


def test_skills_have_valid_frontmatter_and_actionable_steps():
    memory = _frontmatter(read("skills/ecosphere-memory/SKILL.md"))
    assert memory["data"]["name"] == "ecosphere-memory"
    assert len(memory["data"]["description"]) >= 60
    body = memory["body"]
    assert "http://localhost:8000/mcp" in body
    assert "X-Ecosphere-Tenant" in body and "X-Ecosphere-User" in body
    assert "Guardrails" in body and "not verified" in body.lower()
    assert "remember" in body and "recall" in body and "forget" in body

    planner = _frontmatter(read("skills/ecosphere-cloud-planner/SKILL.md"))
    assert planner["data"]["name"] == "ecosphere-cloud-planner"
    assert len(planner["data"]["description"]) >= 60
    pbody = planner["body"]
    assert "/v1/cloud/plan" in pbody and "plan_deployment" in pbody
    assert "plan_hash" in pbody and "approver" in pbody
    assert "Guardrails" in pbody
    assert "does not deploy" in pbody.lower() or "never deploys" in pbody.lower()


# --- MCP client configs ---------------------------------------------------------


def test_mcp_integration_configs_are_valid_and_share_the_endpoint():
    configs = {
        "claude-desktop.json": "mcpServers",
        "cursor.mcp.json": "mcpServers",
        "vscode.mcp.json": "servers",
    }
    for name, top_key in configs.items():
        data = json.loads(read("integrations/mcp/" + name))
        server = data[top_key]["ecosphere"]
        assert server["url"] == "http://localhost:8000/mcp"
        assert server["type"] == "http"
        headers = server["headers"]
        assert headers["X-Ecosphere-Tenant"] == "contoso"
        assert headers["X-Ecosphere-User"] == "u_482"
    readme = read("integrations/mcp/README.md")
    for name in configs:
        assert name in readme
    assert "not run Claude Desktop" in readme  # honest about what was checked


# --- one-command start ----------------------------------------------------------


def test_compose_file_builds_the_real_dockerfile_in_local_mode():
    compose = yaml.safe_load(read("compose.yaml"))
    service = compose["services"]["ecosphere"]
    context = service["build"]["context"]
    dockerfile = service["build"]["dockerfile"]
    assert context == "./src/api"
    assert (ROOT / context / dockerfile).is_file()
    assert "8000:8000" in service["ports"]
    assert service["environment"]["ECOSPHERE_STORE"] == "memory"
    assert "healthcheck" in service and service["healthcheck"]["test"]


def test_makefile_exposes_the_documented_targets_and_uses_tabs():
    text = read("Makefile")
    raw = text.splitlines()
    for target in ("install", "demo", "test", "evals", "docs", "console", "up", "down", "smoke", "help"):
        assert any(line.startswith(target + ":") for line in raw), target
        assert any(line.startswith(".PHONY") and target in line for line in raw), target
    # Recipe lines must start with a tab for make to parse them.
    recipe_lines = [line for line in raw if line.startswith("\t")]
    assert len(recipe_lines) >= 10
    assert "uvicorn app.main:app" in text
    assert "fail-under=95" in text
    assert "docker compose up --build" in text
    assert "run_planner_evals.py" in text


# --- README ---------------------------------------------------------------------


def test_readme_has_the_agent_entry_section_and_ctas():
    readme = read("README.md")
    assert "For AI agents" in readme
    assert "llms.txt" in readme and "AGENTS.md" in readme
    assert "skills/ecosphere-memory/SKILL.md" in readme
    assert "integrations/mcp/" in readme
    assert "docker compose up" in readme
    assert "Paste this prompt" in readme
    assert "docs/growth-playbook.md" in readme
    assert "Use this template" in readme or "use this template" in readme.lower()
