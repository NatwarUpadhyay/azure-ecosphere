"""Portfolio gate: roster shape, feature ledger, HLD docs, and evidence files.

Run from the Ecosphere repo root:
    python scripts/check_portfolio.py
    python scripts/check_portfolio.py --repos-dir ../../work/other-repos

The gate always checks the roster and the local Ecosphere files. When
--repos-dir is given, it also checks each sibling repo's HLD doc and evidence
paths. It makes no network calls.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import portfolio_swarm as swarm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HLD_NAMES = ("docs/architecture.md", "docs/ARCHITECTURE.md")


def check(repos_dir: Path | None = None) -> tuple[list[str], dict[str, int]]:
    errors: list[str] = []
    features = swarm.FEATURES
    agents = swarm.AGENTS
    if len(agents) != 50:
        errors.append(f"expected 50 agents, found {len(agents)}")
    if len(features) != 50:
        errors.append(f"expected 50 features, found {len(features)}")
    if len({a["id"] for a in agents}) != len(agents):
        errors.append("agent ids are not unique")
    if len({f["id"] for f in features}) != len(features):
        errors.append("feature ids are not unique")
    if len({a["feature_id"] for a in agents}) != len(agents):
        errors.append("each agent must own one distinct feature")
    feature_ids = {f["id"] for f in features}
    for agent in agents:
        if agent["feature_id"] not in feature_ids:
            errors.append(f"{agent['id']}: unknown feature {agent['feature_id']}")
        elif swarm.FEATURE_BY_ID[agent["feature_id"]]["repo"] != agent["repo"]:
            errors.append(f"{agent['id']}: repo does not match feature")
    repo_counts: dict[str, int] = {}
    for row in features:
        repo_counts[row["repo"]] = repo_counts.get(row["repo"], 0) + 1
        if row["status"] not in {"done", "planned"}:
            errors.append(f"{row['id']}: bad status {row['status']!r}")
    for repo in swarm.REPOS:
        if repo["key"] not in repo_counts:
            errors.append(f"repo {repo['key']} has no features")

    # Portfolio architecture doc: one Mermaid HLD per repo.
    arch = ROOT / "docs" / "portfolio-architecture.md"
    if not arch.is_file():
        errors.append("docs/portfolio-architecture.md is missing")
    else:
        text = arch.read_text(encoding="utf-8")
        if text.count("```mermaid") < len(swarm.REPOS):
            errors.append("portfolio architecture doc needs at least six Mermaid diagrams")
        for repo in swarm.REPOS:
            if repo["name"] not in text:
                errors.append(f"portfolio architecture doc does not name {repo['name']}")

    # Local Ecosphere evidence files always exist.
    for row in features:
        if row["repo"] == "ecosphere" and not (ROOT / row["evidence"]).exists():
            errors.append(f"{row['id']}: evidence missing: {row['evidence']}")

    # Sibling repos are checked only when their checkouts are provided.
    if repos_dir is not None:
        for repo in swarm.REPOS:
            if repo["key"] == "ecosphere":
                continue
            path = repos_dir / repo["folder"]
            if not path.is_dir():
                errors.append(f"{repo['folder']}: checkout not found in {repos_dir}")
                continue
            hld = next((path / name for name in HLD_NAMES if (path / name).is_file()), None)
            if hld is None:
                errors.append(f"{repo['folder']}: missing docs/architecture.md")
            elif "```mermaid" not in hld.read_text(encoding="utf-8"):
                errors.append(f"{repo['folder']}: architecture doc has no Mermaid diagram")
        for row in features:
            if row["repo"] == "ecosphere":
                continue
            folder = swarm.REPO_BY_KEY[row["repo"]]["folder"]
            if not (repos_dir / folder / row["evidence"]).exists():
                errors.append(f"{row['id']}: evidence missing in {folder}: {row['evidence']}")

    summary = {"agents": len(agents), "features": len(features),
               "done": sum(1 for row in features if row["status"] == "done"),
               "planned": sum(1 for row in features if row["status"] == "planned"),
               "repos": len(swarm.REPOS)}
    return errors, summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the portfolio swarm ledger.")
    parser.add_argument("--repos-dir", default="", help="folder that holds the sibling repo checkouts")
    args = parser.parse_args(argv)
    repos_dir = Path(args.repos_dir).resolve() if args.repos_dir else None
    errors, summary = check(repos_dir)
    for error in errors:
        print(f"FAIL {error}", file=sys.stderr)
    if errors:
        print(f"portfolio check failed: {len(errors)} problem(s)")
        return 1
    print(
        f"portfolio check ok: {summary['agents']} agents, {summary['features']} features "
        f"({summary['done']} done, {summary['planned']} planned), {summary['repos']} repos"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
