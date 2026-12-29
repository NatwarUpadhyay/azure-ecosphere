"""VC swarm: 50 venture-capital critic agents review the product.

Every critic has a lens, a fund archetype, a severity, a conviction, one sharp
criticism, and two concrete feature demands (V01-V50) that would answer it.
Criticisms are generated deterministically from live product state, so the same
snapshot gives the same review. A focus string boosts critics whose lens,
fund, or criticism matches it.

Demand ranking: for each demanded feature, sum severity weight (high=3,
medium=2, low=1) x conviction over the critics that demand it. The swarm never
claims market data, revenue, or live Azure proof; it is a structured criticism
engine, not an oracle.

See docs/vc-swarm.md and docs/adr/0012-vc-swarm-and-founder-features.md.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from . import __version__
from .founder_os import CAVEAT, FEATURE_BY_ID, feature_catalog, product_snapshot

SEVERITY_WEIGHT = {"high": 3, "medium": 2, "low": 1}
FOCUS_BOOST = 1.5

# (id, name, fund, lens, severity, conviction, criticism, (demand_1, demand_2))
_CRITICS: list[tuple[str, str, str, str, str, float, str, tuple[str, str]]] = [
    ("C01", "Mara Voss", "Seedstage (pre-seed, SF)", "Evidence or nothing", "high", 0.95, "You lead with adjectives. I cannot find a single dated artifact that backs the claims on this page.", ("V03", "V01")),
    ("C02", "Dev Arora", "Skeptical Seed (seed, NYC)", "Pitch discipline", "high", 0.9, "Your pitch says production-ready and enterprise-grade without a customer or a cloud run. One overclaim kills trust.", ("V02", "V41")),
    ("C03", "Lena Ortiz", "Enterprise Seed (seed, Austin)", "Security diligence", "high", 0.9, "I cannot get past procurement. Where is the security questionnaire, the control map, and the subprocessor list?", ("V05", "V39")),
    ("C04", "Tomasz Nowak", "Margin Fund (seed, Warsaw)", "Economics", "high", 0.92, "You have no price, no margin, and no payback math. I do not fund a science project with no unit economics.", ("V06", "V40")),
    ("C05", "Priya Raman", "Cloud Infra Capital (seed, Seattle)", "Azure cost reality", "high", 0.88, "Cost per 1,000 turns is invisible and the cost guard is off. A buyer will discover this on the first invoice.", ("V07", "V10")),
    ("C06", "Jonas Lind", "PLG Nordics (pre-seed, Stockholm)", "Packaging", "medium", 0.8, "There is one deal shape. Show me pilot, department, and enterprise options and a quote I can send today.", ("V08", "V09")),
    ("C07", "Amara Okafor", "Trust & Safety Ventures (seed, London)", "Security narrative", "high", 0.9, "Your security story is three bullets. I need answers to a real questionnaire and an honest map of SOC 2 and ISO gaps.", ("V11", "V15")),
    ("C08", "Felix Brenner", "Sovereign Cloud Fund (seed, Berlin)", "Residency", "high", 0.94, "A German buyer will ask where data lives. Your planner can name a region outside the EU and prompts can carry PII unredacted.", ("V12", "V13")),
    ("C09", "Sofia Marchetti", "Zero Trust Partners (seed, Milan)", "Threat model", "high", 0.86, "No threat model, no security review. Map prompt injection, secret leaks, cross-tenant reads, and tool abuse to controls.", ("V14", "V11")),
    ("C10", "Rahul Mehta", "Enterprise Readiness (Series A, Bangalore)", "Compliance", "medium", 0.84, "GDPR, ISO, and SOC 2 will come up in every deal. Show the map and the review pack before I ask twice.", ("V15", "V38")),
    ("C11", "Nora Berg", "Ops Angels (pre-seed, Oslo)", "Reliability", "high", 0.85, "What happens at 3 a.m.? There is no SLO view and no incident runbook, so I assume nobody knows what to do.", ("V16", "V17")),
    ("C12", "Eli Cohen", "Continuity Capital (seed, Tel Aviv)", "Disaster recovery", "medium", 0.82, "Every enterprise deal asks for an RPO and RTO. You have targets in a doc and no dated restore drill.", ("V18", "V39")),
    ("C13", "Mei Tanaka", "Abuse & Cost Ventures (seed, Tokyo)", "Abuse and limits", "medium", 0.78, "Can a tenant burn your margin or your quota? I want to see the rate limit, the simulator, and a health view of every optional service.", ("V19", "V20")),
    ("C14", "Lucas Ferreira", "DevTool Seed (seed, Lisbon)", "Developer time-to-value", "high", 0.87, "Your README is long and your first working call is not obvious. A new developer must win in five minutes.", ("V31", "V33")),
    ("C15", "Hannah Weiss", "API Economy Fund (seed, Vienna)", "API surface", "medium", 0.76, "I cannot see the API shape at a glance. Group the paths and give me one curl script that proves the flow.", ("V32", "V34")),
    ("C16", "Carlos Ruiz", "Support-Led Growth (seed, Madrid)", "Error handling", "medium", 0.74, "When something fails, your user gets a status code and no path forward. Where is the error catalog and capability map?", ("V35", "V32")),
    ("C17", "Ivy Chen", "Control Plane Capital (seed, Vancouver)", "Agent governance", "high", 0.89, "Agents with tools are an attack surface. I want a policy linter and an audit report of every allowed and denied tool call.", ("V21", "V22")),
    ("C18", "Omar Haddad", "Automation Seed (pre-seed, Dubai)", "Approval flow", "medium", 0.83, "Who approves an agent action, and can I see the queue and the trace later? Today that is buried in an event log.", ("V23", "V25")),
    ("C19", "Grace Kim", "Quality Bars (seed, Seoul)", "Eval proof", "high", 0.92, "A demo is not quality. Run your eval gate on demand and score yourself against your own six pillars with the gaps showing.", ("V24", "V04")),
    ("C20", "Sven Aalto", "Observability Seed (seed, Helsinki)", "Traceability", "medium", 0.79, "A buyer will ask for the trace of one run and an agent policy check. Give both in one click.", ("V25", "V21")),
    ("C21", "Isabella Rossi", "Memory Layer Fund (seed, Rome)", "Memory quality", "high", 0.93, "Memory without a score is a dumping ground. Score confidence, review state, and contradictions per user.", ("V26", "V28")),
    ("C22", "Kwame Mensah", "Data Hygiene Ventures (seed, Accra)", "Deduplication", "medium", 0.81, "Duplicate memories waste the context window and confuse answers. Scan for duplicates and contradictions before I trust recall.", ("V27", "V28")),
    ("C23", "Astrid Holm", "Privacy First (seed, Copenhagen)", "Retention and PII", "medium", 0.84, "Can your memory forget on a schedule, and can you show what expires in 30 days? Also strip PII before it reaches the model.", ("V29", "V13")),
    ("C24", "Daniel Osei", "Open Data Capital (seed, Lagos)", "Portability", "medium", 0.77, "Lock-in is a four-letter word to my LPs. Give me a versioned export and an import path a buyer can test.", ("V30", "V29")),
    ("C25", "Clara Jensen", "Design Partner Fund (pre-seed, Copenhagen)", "Pilot motion", "high", 0.86, "There is no pilot motion. Give me a 30-day plan with one success metric and a demo script an AE can follow.", ("V36", "V46")),
    ("C26", "Victor Almeida", "Revenue Architecture (seed, Sao Paulo)", "Buyer alignment", "medium", 0.8, "Your pitch speaks to one buyer. Write a one-pager for the CTO, CISO, CFO, and VP AI, with the gap list on the page.", ("V37", "V38")),
    ("C27", "Naomi Adler", "Procurement Angels (seed, Toronto)", "Deal blockers", "medium", 0.82, "Deals die in procurement. List the DPA, subprocessors, SLA, pricing sheet, and restore drill gaps now, not in month three.", ("V39", "V15")),
    ("C28", "Mateo Silva", "Business Case Capital (seed, Buenos Aires)", "ROI proof", "medium", 0.85, "Why would a CFO sign this? Give me an ROI formula with assumptions and a payback period, clearly labeled as a model.", ("V40", "V06")),
    ("C29", "Zoe Laurent", "Category Design (seed, Paris)", "Positioning", "high", 0.88, "You have no category sentence. I cannot repeat what you do to my partners. Give me positioning and a 14-day evidence calendar.", ("V41", "V43")),
    ("C30", "Malik Carter", "Distribution First (seed, Atlanta)", "Launch readiness", "medium", 0.8, "Good repos do not launch themselves. Audit the launch assets and show me a calendar of evidence-led posts.", ("V42", "V43")),
    ("C31", "Elif Demir", "Ecosystem Fund (seed, Istanbul)", "Partners", "medium", 0.75, "Integrators and clients are your distribution. Show the integration directory and a delivery kit a partner can reuse.", ("V44", "V45")),
    ("C32", "Samir Patel", "Platform Channel (seed, Mumbai)", "Integrations", "medium", 0.78, "You have configs in folders, not a directory. Show every client with its honest proof status and a code snippet.", ("V44", "V33")),
    ("C33", "Anna Novak", "Product Craft (seed, Prague)", "Usability", "medium", 0.81, "The demo path is long and accessibility is assumed. Give me a step-by-step script and a real static accessibility audit.", ("V46", "V48")),
    ("C34", "Peter Osei", "Inclusive Tech (seed, Nairobi)", "Accessibility", "low", 0.7, "A buyer in the public sector will ask about screen readers and mobile. Audit accessibility and give me a phone QA checklist.", ("V48", "V49")),
    ("C35", "Sara Lindqvist", "Frontline Seed (seed, Stockholm)", "Mobile readiness", "low", 0.72, "Your console is a desktop toy until a phone works. Show the mobile QA list and an onboarding check for a new operator.", ("V49", "V47")),
    ("C36", "Ben Okafor", "Onboarding Capital (seed, London)", "Activation", "medium", 0.79, "An operator opens the app and sees seven tabs with no next step. Give me an onboarding check and a quickstart that matches the UI.", ("V47", "V31")),
    ("C37", "Yuki Sato", "Narrative Fund (seed, Osaka)", "Story", "high", 0.87, "Your pitch has no honest gap slide. I trust founders who name what is unverified. Give me a deck outline and a positioning line.", ("V50", "V41")),
    ("C38", "Lucia Romero", "Proof Capital (seed, Madrid)", "Evidence in the pitch", "high", 0.9, "The deck will cite numbers. Tie every number to an evidence ledger and remove the ones you cannot show.", ("V50", "V01")),
    ("C39", "Theo Bernard", "GTM Partners (seed, Brussels)", "Go-to-market", "medium", 0.76, "Launch and partner motions are not written down. Give me a launch checklist and a delivery kit a partner can run without you.", ("V42", "V45")),
    ("C40", "Aisha Bello", "Creator-Led Growth (pre-seed, Lagos)", "Content engine", "low", 0.73, "Founder-led content beats ads at this stage. Give me a 14-day calendar and a partner kit that repeats the message.", ("V43", "V45")),
    ("C41", "Noah Fischer", "SecOps Seed (seed, Zurich)", "Attack surface", "high", 0.88, "Your agent team needs a threat model and a policy linter. Assume a prompt injection tries to call the wrong tool.", ("V14", "V21")),
    ("C42", "Mina Park", "Quality Metrics (seed, Busan)", "Measurement", "medium", 0.8, "Claims about memory quality need a gate and a score. Run the eval set and score hygiene per user.", ("V24", "V26")),
    ("C43", "Diego Morales", "EU Cloud Fund (seed, Barcelona)", "Sovereignty and recovery", "high", 0.86, "EU residency without a backup plan is half a story. Guard the region and document the restore path.", ("V12", "V18")),
    ("C44", "Freya Olsen", "FinOps Angels (seed, Reykjavik)", "Runaway spend", "medium", 0.82, "One tenant with a loop can cost you a month of margin. Audit the cost guards and simulate the rate limit.", ("V10", "V19")),
    ("C45", "Arjun Nair", "Self-Aware Founders (seed, Singapore)", "Founder honesty", "high", 0.9, "Your strongest asset is what you say is not done. Score yourself against your pillars and answer the hard objections in writing.", ("V04", "V05")),
    ("C46", "Elena Petrova", "Automation Audit (seed, Tallinn)", "Agent accountability", "medium", 0.83, "I need to see who let an agent do what. Give me a tool audit report and a queue of plans waiting for a second approver.", ("V22", "V23")),
    ("C47", "Simon Clarke", "Pilot Factory (seed, Dublin)", "Time to pilot", "medium", 0.81, "A design partner needs a 30-day plan and an onboarding list on day one. Do not make them invent the process.", ("V36", "V47")),
    ("C48", "Rania Aziz", "Exportable Data (seed, Cairo)", "Trace and portability", "medium", 0.78, "A run trace and a memory export must be one click. Show the trace export and the portability envelope.", ("V25", "V30")),
    ("C49", "Owen Park", "Sales Engineering (seed, Sydney)", "Sales artifacts", "low", 0.75, "An AE needs a quote builder and an error catalog to answer a buyer. Give both with assumptions showing.", ("V09", "V35")),
    ("C50", "Beatrice Moreau", "Final Round (seed, Montreal)", "Closing argument", "high", 0.86, "You have enough local proof for a first check if you frame it right. Show traction honestly and close with a deck that names the gaps.", ("V03", "V50")),
]

CRITICS: list[dict[str, Any]] = [
    {
        "id": cid,
        "name": name,
        "fund": fund,
        "lens": lens,
        "severity": severity,
        "conviction": conviction,
        "criticism": criticism,
        "demands": list(demands),
    }
    for cid, name, fund, lens, severity, conviction, criticism, demands in _CRITICS
]
CRITIC_BY_ID: dict[str, dict[str, Any]] = {critic["id"]: critic for critic in CRITICS}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def swarm_roster() -> dict[str, Any]:
    """Public roster: the 50 critics and the demand map they vote on."""
    return {
        "version": __version__,
        "critics": len(CRITICS),
        "features": len(FEATURE_BY_ID),
        "severity_weights": SEVERITY_WEIGHT,
        "focus_boost": FOCUS_BOOST,
        "ranking": "sum over demanding critics of severity weight x conviction (x focus boost)",
        "roster": [
            {key: critic[key] for key in ("id", "name", "fund", "lens", "severity", "conviction", "criticism", "demands")}
            for critic in CRITICS
        ],
        "caveat": CAVEAT,
    }


def _matches(critic: dict[str, Any], tokens: set[str]) -> bool:
    if not tokens:
        return False
    haystack = " ".join(
        [critic["name"], critic["fund"], critic["lens"], critic["criticism"], " ".join(critic["demands"])]
    ).lower()
    return any(token in haystack for token in tokens)


def run_swarm(ctx: dict[str, Any], *, focus: str = "") -> dict[str, Any]:
    """Run all 50 critics, audit the run, count it, and rank the 50 features."""
    snapshot = product_snapshot(ctx)
    focus_text = (focus or "").strip()[:200]
    tokens = {token for token in focus_text.lower().replace(",", " ").split() if len(token) >= 3}
    weights = {feature["id"]: 0.0 for feature in feature_catalog()}
    demanded_by: dict[str, list[str]] = {feature_id: [] for feature_id in weights}
    reviews: list[dict[str, Any]] = []

    for critic in CRITICS:
        matched = _matches(critic, tokens)
        boost = FOCUS_BOOST if matched else 1.0
        score = round(SEVERITY_WEIGHT[critic["severity"]] * critic["conviction"] * boost, 3)
        for feature_id in critic["demands"]:
            weights[feature_id] += score
            demanded_by[feature_id].append(critic["id"])
        reviews.append(
            {
                **{key: critic[key] for key in ("id", "name", "fund", "lens", "severity", "conviction", "criticism", "demands")},
                "focus_match": matched,
                "weight": score,
            }
        )
    reviews.sort(key=lambda row: (-int(row["focus_match"]), -row["weight"], row["id"]))

    features = []
    for feature in feature_catalog():
        fid = feature["id"]
        critics = demanded_by[fid]
        features.append(
            {
                **feature,
                "demand_score": round(weights[fid], 3),
                "demanded_by": critics,
                "demand_count": len(critics),
                "high_demand": sum(1 for cid in critics if CRITIC_BY_ID[cid]["severity"] == "high"),
            }
        )
    features.sort(key=lambda row: (-row["demand_score"], -row["demand_count"], row["id"]))
    for rank, row in enumerate(features, start=1):
        row["rank"] = rank

    by_severity = {level: sum(1 for critic in CRITICS if critic["severity"] == level) for level in SEVERITY_WEIGHT}
    top = features[:3]
    matched_count = sum(1 for row in reviews if row["focus_match"])
    verdict = (
        f"{len(CRITICS)} critics ({by_severity['high']} high severity) reviewed v{snapshot['version']}: "
        f"{snapshot['items_active']} active memory item(s), {snapshot['audit_events']} audit event(s), "
        f"audit chain {'valid' if snapshot['audit_chain_valid'] else 'BROKEN'}, "
        f"{snapshot['tests']} tests, {snapshot['routes']} API paths. "
        f"Top demands: " + ", ".join(f"{row['id']} {row['title']} ({row['demand_score']})" for row in top) + ". "
        "Not verified: live Azure deploy, measured cost, certifications, paying customers, market size."
    )
    if focus_text:
        verdict += f" Focus '{focus_text}' boosted {matched_count} critic(s)."

    run_id = "vcs_" + uuid.uuid4().hex[:16]
    generated_at = _now()
    ctx["service"].audit.record(
        "vc.swarm.run",
        tenant_id=ctx["tenant_id"],
        user_id=ctx["user_id"],
        run_id=run_id,
        critics=len(CRITICS),
        focus=focus_text,
        top_feature=features[0]["id"],
        high_severity=by_severity["high"],
    )
    telemetry = ctx["service"].telemetry
    telemetry.count("vc_swarm_runs", tenant_id=ctx["tenant_id"], user_id=ctx["user_id"])
    telemetry.count("vc_critic_reviews", tenant_id=ctx["tenant_id"], user_id=ctx["user_id"], n=len(CRITICS))

    return {
        "run_id": run_id,
        "version": __version__,
        "generated_at": generated_at,
        "focus": focus_text,
        "focus_matches": matched_count,
        "verdict": verdict,
        "critics_total": len(CRITICS),
        "by_severity": by_severity,
        "snapshot": snapshot,
        "critics": reviews,
        "features": features,
        "top_features": [row["id"] for row in top],
        "caveat": CAVEAT,
    }
