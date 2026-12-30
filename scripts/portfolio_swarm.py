"""Portfolio swarm: 50 reviewer agents across the six NatwarUpadhyay repos.

Each agent owns one feature proposal for one repo. The roster is deterministic:
same input gives the same report. This is a planning and review tool, not 50
language-model calls. It reads only local files when a repos directory is given
and makes no network calls.

Usage (from the Ecosphere repo root):
    python scripts/portfolio_swarm.py --markdown
    python scripts/portfolio_swarm.py --json
    python scripts/portfolio_swarm.py --repo risk-engine --focus csv
    python scripts/portfolio_swarm.py --repos-dir ../other-repos
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

SEVERITY_WEIGHT = {"high": 3, "medium": 2, "low": 1}
SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache",
    ".ruff_cache", ".next", "dist", "build", "coverage", ".mypy_cache",
}
TEST_RE = re.compile(r"^def test_", re.M)

# key, display name, GitHub repo, local folder name (inside --repos-dir)
REPOS: list[dict[str, str]] = [
    {"key": "ecosphere", "name": "Ecosphere", "github": "NatwarUpadhyay/azure-ecosphere",
     "folder": "ecosphere", "stack": "FastAPI + React console + Azure Bicep"},
    {"key": "risk-engine", "name": "Delivery Risk Engine",
     "github": "NatwarUpadhyay/agentic-ai-project-delivery-risk-engine",
     "folder": "agentic-ai-project-delivery-risk-engine", "stack": "FastAPI + CLI + HTML form"},
    {"key": "engineer-framework", "name": "Agentic AI Engineer Framework",
     "github": "NatwarUpadhyay/agentic-ai-engineer-framework",
     "folder": "agentic-ai-engineer-framework", "stack": "Gradio + OpenRouter services"},
    {"key": "repo-explainer", "name": "Local Repo Explainer",
     "github": "NatwarUpadhyay/Local_Repo_Explainer",
     "folder": "Local_Repo_Explainer", "stack": "FastAPI + SQLModel + Celery + Next.js"},
    {"key": "autopmo", "name": "AutoPMO", "github": "NatwarUpadhyay/AutoPMO",
     "folder": "AutoPMO", "stack": "FastAPI + deterministic planner + Go CLI"},
    {"key": "blueprint", "name": "Agentic Infrastructure Blueprint",
     "github": "NatwarUpadhyay/agentic-infrastructure-blueprint",
     "folder": "agentic-infrastructure-blueprint", "stack": "Python policy + React HITL UI"},
]
REPO_BY_KEY = {row["key"]: row for row in REPOS}

# id, name, role, repo key, discipline, severity, feature id
_AGENTS: list[tuple[str, str, str, str, str, str, str]] = [
    ("PS01", "Mireille Dufour", "Portfolio Architect", "ecosphere", "Portfolio tooling", "high", "PE01"),
    ("PS02", "Tobias Lindqvist", "Developer Experience Engineer", "ecosphere", "Portfolio tooling", "medium", "PE02"),
    ("PS03", "Anika Deshpande", "Solutions Architect", "ecosphere", "Architecture diagrams", "high", "PE03"),
    ("PS04", "Marcus Oyelaran", "Documentation Lead", "ecosphere", "Portfolio tooling", "medium", "PE04"),
    ("PS05", "Hana Novak", "Test Architect", "ecosphere", "Quality gates", "high", "PE05"),
    ("PS06", "Kenji Watanabe", "Build Engineer", "ecosphere", "Quality gates", "medium", "PE06"),
    ("PS07", "Sofia Lindberg", "Release Engineer", "ecosphere", "Quality gates", "high", "PE07"),
    ("PS08", "Samuel Adeyemi", "Technical Writer", "ecosphere", "Portfolio tooling", "low", "PE08"),
    ("PS09", "Elena Vasquez", "Systems Architect", "ecosphere", "Architecture diagrams", "high", "PE09"),
    ("PS10", "Ravi Krishnan", "CLI Reviewer", "ecosphere", "Portfolio tooling", "low", "PE10"),
    ("PS11", "Paolo Conti", "Scoring Reviewer", "risk-engine", "Scoring", "high", "PR01"),
    ("PS12", "Nadia Haddad", "API Designer", "risk-engine", "API", "medium", "PR02"),
    ("PS13", "Fatima Zahra", "Reporting Engineer", "risk-engine", "Reporting", "high", "PR03"),
    ("PS14", "Henrik Larsen", "Reporting Engineer", "risk-engine", "Reporting", "medium", "PR04"),
    ("PS15", "Grace Mwangi", "Product Analyst", "risk-engine", "Analysis", "high", "PR05"),
    ("PS16", "Lucas Meyer", "Scenario Planner", "risk-engine", "Analysis", "medium", "PR06"),
    ("PS17", "Sana Iqbal", "Risk Analyst", "risk-engine", "Analysis", "medium", "PR07"),
    ("PS18", "Anders Berg", "Backend Engineer", "risk-engine", "API", "low", "PR08"),
    ("PS19", "Mei-Ling Chen", "AI Platform Engineer", "engineer-framework", "Architecture diagrams", "high", "PN01"),
    ("PS20", "Oscar Lindgren", "Security Reviewer", "engineer-framework", "Security", "high", "PN02"),
    ("PS21", "Zainab Ali", "Input Hardening Engineer", "engineer-framework", "Security", "medium", "PN03"),
    ("PS22", "Peter Novak", "Memory Engineer", "engineer-framework", "Agent memory", "high", "PN04"),
    ("PS23", "Yara Saleh", "Privacy Engineer", "engineer-framework", "Privacy", "medium", "PN05"),
    ("PS24", "Tomasz Zielinski", "Reliability Engineer", "engineer-framework", "Reliability", "medium", "PN06"),
    ("PS25", "Leila Farouk", "Parsing Reviewer", "engineer-framework", "Reliability", "low", "PN07"),
    ("PS26", "Rahul Bansal", "Repo Analyzer Engineer", "engineer-framework", "Repo analysis", "medium", "PN08"),
    ("PS27", "Johanna Fischer", "API Engineer", "repo-explainer", "Jobs API", "high", "PL01"),
    ("PS28", "Kwesi Mensah", "API Engineer", "repo-explainer", "Jobs API", "medium", "PL02"),
    ("PS29", "Elena Petrova", "Results Engineer", "repo-explainer", "Results", "high", "PL03"),
    ("PS30", "David Okafor", "Graph Engineer", "repo-explainer", "Results", "medium", "PL04"),
    ("PS31", "Miriam Cohen", "SRE", "repo-explainer", "Operations", "medium", "PL05"),
    ("PS32", "Arjun Kapoor", "Platform Engineer", "repo-explainer", "Operations", "low", "PL06"),
    ("PS33", "Nora Lindholm", "Upload Hardening Engineer", "repo-explainer", "Uploads", "high", "PL07"),
    ("PS34", "Sergio Marques", "Reliability Engineer", "repo-explainer", "Jobs API", "low", "PL08"),
    ("PS35", "Amara Nwosu", "PMO API Engineer", "autopmo", "Projects API", "high", "PA01"),
    ("PS36", "Viktor Petrov", "Reporting Engineer", "autopmo", "Reporting", "medium", "PA02"),
    ("PS37", "Chloe Martin", "Risk Reporting Engineer", "autopmo", "Reporting", "low", "PA03"),
    ("PS38", "Lars Andersen", "Planning Engineer", "autopmo", "Planning", "high", "PA04"),
    ("PS39", "Ayesha Siddiqui", "Scheduling Engineer", "autopmo", "Planning", "medium", "PA05"),
    ("PS40", "Martin Weber", "Planning Engineer", "autopmo", "Planning", "medium", "PA06"),
    ("PS41", "Priya Nair", "Portfolio Analyst", "autopmo", "Portfolio", "high", "PA07"),
    ("PS42", "Daniel Kim", "Data Export Engineer", "autopmo", "Reporting", "low", "PA08"),
    ("PS43", "Sara Lindqvist", "Policy Reviewer", "blueprint", "Policy", "high", "PB01"),
    ("PS44", "Hiroshi Tanaka", "Batch Policy Engineer", "blueprint", "Policy", "medium", "PB02"),
    ("PS45", "Ewa Kowalski", "HITL Engineer", "blueprint", "Human approval", "high", "PB03"),
    ("PS46", "Yusuf Demir", "Audit Engineer", "blueprint", "Audit", "medium", "PB04"),
    ("PS47", "Rachel Goldstein", "Parsing Reviewer", "blueprint", "Human approval", "medium", "PB05"),
    ("PS48", "Carlos Mendes", "CLI Engineer", "blueprint", "Tooling", "low", "PB06"),
    ("PS49", "Nina Patel", "Report Engineer", "blueprint", "Tooling", "low", "PB07"),
    ("PS50", "Tom Becker", "CI Engineer", "blueprint", "Quality gates", "high", "PB08"),
]

# id, repo key, title, detail, evidence path inside the repo, status
_FEATURES: list[tuple[str, str, str, str, str, str]] = [
    ("PE01", "ecosphere", "Portfolio swarm script with 50 agents",
     "Deterministic roster of 50 agents and 50 feature proposals across six repos.", "scripts/portfolio_swarm.py", "done"),
    ("PE02", "ecosphere", "Portfolio swarm JSON and Markdown output",
     "--json and --markdown modes plus --repo and --focus filters.", "scripts/portfolio_swarm.py", "done"),
    ("PE03", "ecosphere", "Portfolio architecture diagrams",
     "High-level Mermaid diagram for each of the six repos and the portfolio map.", "docs/portfolio-architecture.md", "done"),
    ("PE04", "ecosphere", "Portfolio swarm document and feature ledger",
     "Roster, method, 50-feature ledger, status, and non-claims.", "docs/portfolio-swarm.md", "done"),
    ("PE05", "ecosphere", "Portfolio gate script",
     "Checks 50 agents, 50 unique features, 6 repos, HLD Mermaid docs, and evidence files.", "scripts/check_portfolio.py", "done"),
    ("PE06", "ecosphere", "Docs check JSON output",
     "check_docs.py --json prints counts and errors as JSON for CI and tools.", "scripts/check_docs.py", "done"),
    ("PE07", "ecosphere", "Portfolio gate wired into CI",
     "CI runs check_portfolio.py and py_compile for the new scripts.", ".github/workflows/ci.yml", "done"),
    ("PE08", "ecosphere", "README and docs index links",
     "README and docs/README.md link the portfolio architecture and swarm.", "docs/README.md", "done"),
    ("PE09", "ecosphere", "Per-repo high-level architecture docs",
     "Each sibling repo has an HLD Mermaid diagram in its docs folder.", "docs/portfolio-architecture.md", "done"),
    ("PE10", "ecosphere", "Repo and focus filters",
     "--repo and --focus filter the report without changing the roster.", "scripts/portfolio_swarm.py", "done"),
    ("PR01", "risk-engine", "Custom factor weights",
     "Optional weights are validated, normalized, and applied in scoring, API, and CLI.", "src/risk_engine/scoring.py", "done"),
    ("PR02", "risk-engine", "Factor reference endpoint",
     "GET /api/v1/factors returns labels, default weights, scale, and mitigations.", "src/risk_engine/api.py", "done"),
    ("PR03", "risk-engine", "CSV assessment export",
     "CSV report with factors and mitigations, exposed by API and CLI.", "src/risk_engine/report.py", "done"),
    ("PR04", "risk-engine", "HTML self-contained report",
     "HTML report with escaped fields, exposed by API and CLI.", "src/risk_engine/report.py", "done"),
    ("PR05", "risk-engine", "Compare two assessments",
     "Compares index, verdict, and factor ratings with signed deltas.", "src/risk_engine/api.py", "done"),
    ("PR06", "risk-engine", "Scenario ranking",
     "Scores named factor overrides and ranks them from riskiest to safest.", "src/risk_engine/api.py", "done"),
    ("PR07", "risk-engine", "Sensitivity analysis",
     "Shows the index change when each factor moves by one rating.", "src/risk_engine/api.py", "done"),
    ("PR08", "risk-engine", "Batch assessment endpoint",
     "Scores a list of projects and returns counts by verdict colour.", "src/risk_engine/api.py", "done"),
    ("PN01", "engineer-framework", "Mermaid architecture diagram from a ZIP",
     "Builds a deterministic Mermaid diagram from the parsed file tree and languages.", "services/architecture_service.py", "done"),
    ("PN02", "engineer-framework", "Secret scan with masked findings",
     "Detects likely API keys and tokens in previewed files and masks them.", "services/security_service.py", "done"),
    ("PN03", "engineer-framework", "ZIP parser hardening",
     "Skips binary files and unsafe paths, and reports the skipped counts.", "services/repo_analyzer_service.py", "done"),
    ("PN04", "engineer-framework", "Memory dedupe, cap, and delete",
     "Deduplicates facts, caps stored facts, and adds delete by id.", "services/agentic_service.py", "done"),
    ("PN05", "engineer-framework", "PII detection and redaction",
     "Local regex detection and redaction for emails, phones, and card-like numbers.", "services/privacy_service.py", "done"),
    ("PN06", "engineer-framework", "OpenRouter retry and shape guard",
     "Retries transient HTTP errors and reports malformed responses as errors.", "services/openrouter_service.py", "done"),
    ("PN07", "engineer-framework", "Robust planner JSON parser",
     "Strips think blocks and fences, then parses or reports a clear error.", "services/agentic_service.py", "done"),
    ("PN08", "engineer-framework", "Repo structure summary",
     "Language shares, top folders, and entry points from the parsed ZIP.", "services/repo_analyzer_service.py", "done"),
    ("PL01", "repo-explainer", "List jobs with filter and paging",
     "GET /api/v1/jobs supports status, limit, and offset.", "backend/app/api/jobs.py", "done"),
    ("PL02", "repo-explainer", "Delete a job",
     "DELETE /api/v1/jobs/{id} removes the job record.", "backend/app/api/jobs.py", "done"),
    ("PL03", "repo-explainer", "Job result endpoint",
     "GET /api/v1/jobs/{id}/result returns the stored result or a clear error.", "backend/app/api/jobs.py", "done"),
    ("PL04", "repo-explainer", "Real graph endpoint",
     "GET /api/v1/jobs/{id}/graph returns stored nodes and edges, not a placeholder.", "backend/app/api/jobs.py", "done"),
    ("PL05", "repo-explainer", "Database health check",
     "Health endpoint runs SELECT 1 and reports database ok or error.", "backend/app/api/health.py", "done"),
    ("PL06", "repo-explainer", "Request ID middleware",
     "Echoes or generates X-Request-ID on every response.", "backend/app/main.py", "done"),
    ("PL07", "repo-explainer", "Empty archive and junk guard",
     "Rejects archives with no files and skips __MACOSX metadata.", "backend/app/api/jobs.py", "done"),
    ("PL08", "repo-explainer", "Retry a job",
     "POST /api/v1/jobs/{id}/retry resets status and enqueues the job again.", "backend/app/api/jobs.py", "done"),
    ("PA01", "autopmo", "Update a project",
     "PATCH /api/v1/projects/{id} updates fields and recomputes plan and risk.", "api/main.py", "done"),
    ("PA02", "autopmo", "WBS Markdown export",
     "GET /api/v1/projects/{id}/plan/export?format=markdown returns a table.", "api/report.py", "done"),
    ("PA03", "autopmo", "Risk register Markdown export",
     "GET /api/v1/projects/{id}/risk/export returns a sorted risk table.", "api/report.py", "done"),
    ("PA04", "autopmo", "Deterministic task owners",
     "Tasks get owners from the team size and phase role map.", "api/engine.py", "done"),
    ("PA05", "autopmo", "Phase dates from a start date",
     "Optional start_date adds ISO start and end dates to each phase.", "api/engine.py", "done"),
    ("PA06", "autopmo", "Critical path summary",
     "WBS includes the longest sequential task chain and its effort hours.", "api/engine.py", "done"),
    ("PA07", "autopmo", "Portfolio summary endpoint",
     "GET /api/v1/projects/summary counts projects, bands, and total effort.", "api/main.py", "done"),
    ("PA08", "autopmo", "WBS CSV export",
     "GET /api/v1/projects/{id}/plan/export?format=csv returns one row per task.", "api/report.py", "done"),
    ("PB01", "blueprint", "Risk label and stricter policy",
     "Adds risk level and reasons; --yes, --force, --no-wait, and subshell chars need approval or rejection.", "agent/policy.py", "done"),
    ("PB02", "blueprint", "Batch policy classification",
     "classify_many returns a decision per command and summary counts.", "agent/policy.py", "done"),
    ("PB03", "blueprint", "Single-use approval queue",
     "Pending approvals with TTL, single-use consume, and reject.", "agent/approvals.py", "done"),
    ("PB04", "blueprint", "Append-only JSONL audit log",
     "Records policy decisions locally with timestamps, no tamper-proof claim.", "agent/audit_log.py", "done"),
    ("PB05", "blueprint", "Safe LLM command parser",
     "Parses an LLM JSON argument list, strips fences, and classifies it without executing.", "agent/plan.py", "done"),
    ("PB06", "blueprint", "Policy CLI",
     "Checks an argument list from the command line and returns exit codes 0, 2, or 3.", "agent/policy_cli.py", "done"),
    ("PB07", "blueprint", "Markdown decision report",
     "Turns a policy decision into a short Markdown approval card.", "agent/report.py", "done"),
    ("PB08", "blueprint", "Agent tests in CI",
     "CI runs all agent tests and ruff on every agent module.", "agent/test_portfolio_features.py", "done"),
]

AGENTS: list[dict[str, Any]] = [
    {"id": aid, "name": name, "role": role, "repo": repo, "discipline": discipline,
     "severity": severity, "feature_id": feature_id, "weight": SEVERITY_WEIGHT[severity]}
    for aid, name, role, repo, discipline, severity, feature_id in _AGENTS
]
FEATURES: list[dict[str, Any]] = [
    {"id": fid, "repo": repo, "title": title, "detail": detail, "evidence": evidence, "status": status}
    for fid, repo, title, detail, evidence, status in _FEATURES
]
FEATURE_BY_ID = {row["id"]: row for row in FEATURES}


def inventory(ecosphere_root: Path, repos_dir: Path | None) -> list[dict[str, Any]]:
    """Count files and tests in each local repo when its folder is present."""
    rows: list[dict[str, Any]] = []
    for repo in REPOS:
        if repo["key"] == "ecosphere":
            path = ecosphere_root
        elif repos_dir is not None:
            path = repos_dir / repo["folder"]
        else:
            path = None
        row: dict[str, Any] = {"repo": repo["key"], "path": str(path) if path else None,
                               "present": bool(path and path.is_dir())}
        if row["present"]:
            files = python_files = tests = docs = 0
            for item in path.rglob("*"):
                if not item.is_file() or any(part in SKIP_DIRS for part in item.parts):
                    continue
                files += 1
                if item.suffix == ".py":
                    python_files += 1
                    try:
                        tests += len(TEST_RE.findall(item.read_text(encoding="utf-8", errors="ignore")))
                    except OSError:
                        pass
                if item.suffix == ".md":
                    docs += 1
            hld = [name for name in ("docs/architecture.md", "docs/ARCHITECTURE.md")
                   if (path / name).is_file()]
            row.update({"files": files, "python_files": python_files, "test_functions": tests,
                        "markdown_files": docs, "architecture_doc": hld[0] if hld else None})
        rows.append(row)
    return rows


def run(repos_dir: Path | None = None, repo_filter: str = "", focus: str = "",
        ecosphere_root: Path = ROOT) -> dict[str, Any]:
    """Build the portfolio report, optionally filtered by repo or focus text."""
    focus_text = focus.strip()[:200].lower()
    repo_text = repo_filter.strip().lower()
    agents = [row for row in AGENTS
              if not repo_text or row["repo"] == repo_text]
    features = []
    for row in FEATURES:
        if repo_text and row["repo"] != repo_text:
            continue
        if focus_text and focus_text not in " ".join(
            [row["id"], row["title"], row["detail"], row["repo"], row["status"]]
        ).lower():
            continue
        features.append(row)
    agent_ids = {row["id"] for row in agents}
    agents = [row for row in agents if row["feature_id"] in {f["id"] for f in features}] or (
        agents if focus_text else agents
    )
    if focus_text:
        agent_rows = [row for row in AGENTS
                      if row["id"] in agent_ids and row["feature_id"] in {f["id"] for f in features}]
    else:
        agent_rows = agents
    done = sum(1 for row in features if row["status"] == "done")
    return {
        "version": 1,
        "repos": REPOS,
        "agents_total": len(AGENTS),
        "features_total": len(FEATURES),
        "shown_agents": len(agent_rows),
        "shown_features": len(features),
        "done": done,
        "planned": len(features) - done,
        "filters": {"repo": repo_text, "focus": focus_text},
        "inventory": inventory(ecosphere_root, repos_dir),
        "agents": agent_rows,
        "features": features,
        "caveat": (
            "Planning and review tool over local files. No network calls, no live Azure proof, "
            "no customer data, and no promise that a planned feature ships."
        ),
    }


def to_markdown(report_data: dict[str, Any]) -> str:
    lines = [
        "# Portfolio swarm report",
        "",
        f"- Agents in roster: {report_data['agents_total']}",
        f"- Features in ledger: {report_data['features_total']} "
        f"({report_data['done']} done, {report_data['planned']} planned)",
        f"- Shown with current filters: {report_data['shown_agents']} agents, "
        f"{report_data['shown_features']} features",
        "",
        "| Repo | Present | Files | Python files | Test functions | HLD doc |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in report_data["inventory"]:
        lines.append(
            f"| {row['repo']} | {'yes' if row['present'] else 'no'} | {row.get('files', '-')} | "
            f"{row.get('python_files', '-')} | {row.get('test_functions', '-')} | "
            f"{row.get('architecture_doc') or '-'} |"
        )
    lines += ["", "## Features", "", "| ID | Repo | Feature | Status | Evidence |", "| --- | --- | --- | --- | --- |"]
    for row in report_data["features"]:
        lines.append(f"| {row['id']} | {row['repo']} | {row['title']} | {row['status']} | `{row['evidence']}` |")
    lines += ["", "## Agents", "", "| ID | Agent | Role | Repo | Feature | Severity |", "| --- | --- | --- | --- | --- | --- |"]
    for row in report_data["agents"]:
        lines.append(f"| {row['id']} | {row['name']} | {row['role']} | {row['repo']} | {row['feature_id']} | {row['severity']} |")
    lines += ["", f"_{report_data['caveat']}_", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the 50-agent portfolio swarm report.")
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    parser.add_argument("--markdown", action="store_true", help="print Markdown (default)")
    parser.add_argument("--repo", default="", help="filter by repo key, e.g. risk-engine")
    parser.add_argument("--focus", default="", help="filter features by text")
    parser.add_argument("--repos-dir", default="", help="folder that holds the sibling repo checkouts")
    args = parser.parse_args(argv)
    if args.repo and args.repo not in REPO_BY_KEY:
        print(f"unknown repo '{args.repo}'. choices: {', '.join(REPO_BY_KEY)}", file=sys.stderr)
        return 2
    repos_dir = Path(args.repos_dir).resolve() if args.repos_dir else None
    report_data = run(repos_dir=repos_dir, repo_filter=args.repo, focus=args.focus)
    if args.json:
        print(json.dumps(report_data, indent=2))
    else:
        print(to_markdown(report_data), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
