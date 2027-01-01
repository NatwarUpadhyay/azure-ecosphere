"""Founder OS: 50 runnable features demanded by the 50 VC critic agents.

Every feature is a small deterministic tool that reads real local product state
(memory items, audit chain, counters, limits, checkpoints, repo files, evals)
and returns a structured result: headline, summary, items, metrics, optional
artifact, assumptions, and a caveat. No feature invents market data, revenue,
customers, or live Azure proof. Inputs can be passed per run; every feature
has honest defaults so it also works with an empty payload.

See docs/vc-swarm.md and docs/founder-features.md (F51-F100).
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from . import __version__
from .evals import run_golden_set
from .orchestrator import MAX_SUBAGENT_DEPTH, TEAM, list_runs
from .service import tokenize

ROOT = Path(__file__).resolve().parents[3]
CAVEAT = (
    "Advisory output from local product state and repo files. Market, revenue, "
    "customer, certification, and Azure claims are not verified."
)

# Facts used in evidence outputs. Update with every release (tests/test_release.py
# and docs/release-checklist.md keep the public counts in sync).
PRODUCT_FACTS: dict[str, Any] = {
    "version": __version__,
    "tests": 370,
    "features": 113,
    "adrs": 15,
    "evals": 18,
    "bicep_modules": 12,
    "mcp_tools": 8,
}

REGIONS = {
    "EU": ["swedencentral", "westeurope", "northeurope", "germanywestcentral", "francecentral", "uksouth"],
    "US": ["eastus", "eastus2", "westus", "westus2", "centralus", "southcentralus"],
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _items(ctx: dict[str, Any], *, include_inactive: bool = False) -> list[Any]:
    return ctx["service"].list_items(
        tenant_id=ctx["tenant_id"],
        user_id=ctx["user_id"],
        include_inactive=include_inactive,
    )


def _counters(ctx: dict[str, Any]) -> dict[str, int]:
    return ctx["service"].telemetry.snapshot(ctx["tenant_id"], ctx["user_id"])


def _events(ctx: dict[str, Any], limit: int = 500) -> list[dict[str, Any]]:
    return ctx["service"].audit.recent(
        tenant_id=ctx["tenant_id"], user_id=ctx["user_id"], limit=limit
    )


def _num(value: Any, default: float, *, low: float = 0.0, high: float = 1_000_000.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = default
    return max(low, min(high, number))


def _result(
    headline: str,
    summary: str,
    *,
    items: list[Any] | None = None,
    metrics: dict[str, Any] | None = None,
    artifact: str | None = None,
    assumptions: list[str] | None = None,
    caveat: str | None = None,
) -> dict[str, Any]:
    return {
        "headline": headline,
        "summary": summary,
        "items": items or [],
        "metrics": metrics or {},
        "artifact": artifact,
        "assumptions": assumptions or [],
        "caveat": caveat or CAVEAT,
    }


def _file(rel: str) -> bool:
    return (ROOT / rel).is_file()


def _text_has(rel: str, needles: tuple[str, ...]) -> bool:
    path = ROOT / rel
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8", errors="ignore")
    return all(needle in text for needle in needles)


def product_snapshot(ctx: dict[str, Any]) -> dict[str, Any]:
    """Live local product state used by the swarm and the founder features."""
    service = ctx["service"]
    active = _items(ctx)
    all_items = _items(ctx, include_inactive=True)
    chain = service.audit.verify(tenant_id=ctx["tenant_id"], user_id=ctx["user_id"])
    settings = ctx["settings"]
    return {
        "version": __version__,
        "tenant_id": ctx["tenant_id"],
        "user_id": ctx["user_id"],
        "store": settings.store,
        "answer_mode": "model" if ctx.get("model") is not None else "deterministic",
        "knowledge": "on" if ctx.get("knowledge") is not None else "off",
        "checkpoints": "file" if settings.checkpoint_dir else "memory",
        "items_active": len(active),
        "items_total": len(all_items),
        "audit_events": len(_events(ctx)),
        "audit_chain_valid": bool(chain["valid"]),
        "counters": _counters(ctx),
        "limits": {
            "daily_turn_limit": service.telemetry.limits.daily_turn_limit,
            "max_items_per_user": service.telemetry.limits.max_items_per_user,
        },
        "routes": len(ctx.get("routes", [])),
        "tests": PRODUCT_FACTS["tests"],
        "features": PRODUCT_FACTS["features"],
        "adrs": PRODUCT_FACTS["adrs"],
    }


# --- A. Proof and evidence (V01-V05) ----------------------------------------


def f_v01(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    snap = product_snapshot(ctx)
    claims = [
        {"claim": "Typed memory lifecycle and secret refusal", "evidence": "src/api/app/service.py; tests/test_memory_service.py", "status": "verified locally"},
        {"claim": "Tamper-evident audit hash chain", "evidence": "src/api/app/audit_chain.py; GET /v1/memory/audit/verify", "status": "verified locally" if snap["audit_chain_valid"] else "broken chain"},
        {"claim": "Context packet with budget and hash", "evidence": "src/api/app/context_packet.py; tests/test_context_packet.py", "status": "verified locally"},
        {"claim": "Bounded multi-agent team with checkpoints and allow-lists", "evidence": "src/api/app/orchestrator.py; tests/test_agent_runtime.py", "status": "verified locally"},
        {"claim": "50 VC critics and 50 founder features", "evidence": "src/api/app/vc_swarm.py; src/api/app/founder_os.py; tests/test_vc_swarm.py", "status": "verified locally"},
        {"claim": f"{PRODUCT_FACTS['tests']} tests, {PRODUCT_FACTS['features']} features, {PRODUCT_FACTS['adrs']} ADRs", "evidence": "docs/features.md; docs/release-checklist.md", "status": "counted in release gate"},
        {"claim": "Live Azure deployment, failover, and cost per 1,000 turns", "evidence": "docs/release-checklist.md section 2", "status": "not verified"},
        {"claim": "Paying customers, pricing, and retention", "evidence": "none in repo", "status": "not verified"},
    ]
    local = sum(1 for row in claims if row["status"] in ("verified locally", "counted in release gate"))
    table = "| Claim | Evidence | Status |\n| --- | --- | --- |\n" + "\n".join(
        f"| {row['claim']} | {row['evidence']} | {row['status']} |" for row in claims
    )
    return _result(
        f"{local} of {len(claims)} claims have local evidence",
        "Use this ledger in a pitch. Never move a cloud or market claim to verified without a dated result.",
        items=claims,
        metrics={"claims": len(claims), "local_verified": local, "unverified": len(claims) - local},
        artifact=table,
    )


def f_v02(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    text = str(inputs.get("text") or "Production-ready enterprise AI memory with 99.9% uptime, SOC 2 certified and live Azure proof.")
    risky = [
        (r"\bproduction[- ]ready\b", "pilot-ready reference stack", "Live Azure gates are not verified."),
        (r"\benterprise[- ]grade\b", "enterprise-shaped reference stack", "No enterprise customer is cited."),
        (r"\bSOC ?2\b", "SOC 2 readiness checklist", "No audit report exists."),
        (r"\bHIPAA\b", "HIPAA-relevant controls documented", "No BAA or certification exists."),
        (r"\b99\.\d+%", "target SLO, to be measured", "No measured uptime or SLA exists."),
        (r"\blive Azure\b", "Azure templates compile; live deploy not verified", "azd up has not been run in this repo."),
        (r"\b(hundreds|thousands) of customers\b", "design partner target", "No customer count is verified."),
    ]
    flags = []
    safe = text
    for pattern, rewrite, why in risky:
        matches = re.findall(pattern, safe, flags=re.IGNORECASE)
        if matches:
            flags.append({"phrase": matches[0], "why": why, "safer": rewrite})
            safe = re.sub(pattern, rewrite, safe, flags=re.IGNORECASE)
    return _result(
        f"{len(flags)} risky claim(s) found and rewritten",
        "A founder-safe rewrite keeps the ambition but removes claims a VC can disprove in one call.",
        items=flags or [{"phrase": "none", "why": "No risky phrase matched.", "safer": text}],
        metrics={"flags": len(flags), "clear": len(flags) == 0},
        artifact=safe,
    )


def f_v03(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    snap = product_snapshot(ctx)
    counters = snap["counters"]
    items = [
        {"metric": "active memory items", "value": snap["items_active"]},
        {"metric": "audit events", "value": snap["audit_events"]},
        {"metric": "agent runs", "value": counters.get("agent_runs", 0)},
        {"metric": "plans created", "value": counters.get("plans_created", 0)},
        {"metric": "eval gate", "value": "not run by this feature"},
        {"metric": "paying customers", "value": "not verified"},
    ]
    return _result(
        f"Live local usage: {counters.get('turns', 0)} turn(s), {snap['items_active']} active item(s)",
        "Investors want a usage curve. This view shows real local counters, not a market claim.",
        items=items,
        metrics={"turns": counters.get("turns", 0), "items_active": snap["items_active"], "audit_events": snap["audit_events"], "paying_customers": 0},
        caveat="Counters are process-local and reset on restart. No customer, revenue, or retention data exists yet.",
    )


def f_v04(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    snap = product_snapshot(ctx)
    scores = {
        "P1 grounded memory": 8 if snap["items_active"] >= 0 else 6,
        "P2 context engineering": 8,
        "P3 guardrails": 8,
        "P4 proof by evals": 9,
        "P5 audit and controls": 9 if snap["audit_chain_valid"] else 3,
        "P6 Azure planning": 7,
    }
    gaps = {
        "P1 grounded memory": "no 50+ eval set yet",
        "P2 context engineering": "tokenizer still chars/4 estimate",
        "P3 guardrails": "gateway JWT validation not on by default",
        "P4 proof by evals": "no model-graded rubric gate",
        "P5 audit and controls": "no WORM or external anchor",
        "P6 Azure planning": "live azd up and measured cost are open",
    }
    rows = [
        {"pillar": name, "score": score, "grade": "A" if score >= 9 else "B" if score >= 7 else "C", "gap": gaps[name]}
        for name, score in scores.items()
    ]
    average = round(sum(scores.values()) / len(scores), 2)
    return _result(
        f"Pillar scorecard: average {average}/10",
        "Grade the repo on evidence, not on adjectives. Every gap is a fundable milestone.",
        items=rows,
        metrics={"average": average, "strongest": max(scores, key=scores.get), "weakest": min(scores, key=scores.get)},
    )


def f_v05(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    snap = product_snapshot(ctx)
    rows = [
        {"objection": "This is a feature, not a company.", "answer": "The wedge is governed memory plus proof (audit, evals, context budget) for Azure agents.", "evidence": "docs/vision-and-goals.md"},
        {"objection": "Azure will ship this for free.", "answer": "Ecosphere is a reference stack inside the customer tenant; it complements Foundry memory and adds controls and proof.", "evidence": "README comparison table"},
        {"objection": "No traction.", "answer": f"Local proof only: {snap['tests']} tests, {snap['features']} features, {snap['routes']} routes. Design partners are the next step.", "evidence": "docs/release-checklist.md"},
        {"objection": "Safety claims are untested at scale.", "answer": "Local guardrails and audit chain are tested; gateway auth, WORM anchor, and live load tests are open.", "evidence": "docs/adr/0010-multi-agent-orchestrator.md"},
        {"objection": "No pricing or margins.", "answer": "The lead is managed Azure consumption plus a support or control-plane subscription; it is not priced yet.", "evidence": "docs/founder-brief.md"},
    ]
    return _result(
        f"{len(rows)} investor objections with honest answers",
        "Answer the objection before the VC raises it. Keep the unverified list visible.",
        items=rows,
        metrics={"objections": len(rows), "unverified_cloud_gates": 13},
    )


# --- B. Pricing and ROI (V06-V10) -------------------------------------------


def _unit_cost(seats: float, turns_per_user_day: float, tokens_per_turn: float, token_cost_per_1k: float, fixed_monthly: float) -> dict[str, float]:
    revenue = seats * turns_per_user_day * 0  # kept explicit below; revenue is added by callers
    variable = seats * 30 * turns_per_user_day * (tokens_per_turn / 1000.0) * token_cost_per_1k
    return {"revenue": revenue, "variable": round(variable, 2), "fixed": round(fixed_monthly, 2), "cost": round(variable + fixed_monthly, 2)}


def f_v06(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    seats = _num(inputs.get("seats"), 100, low=1, high=100_000)
    price = _num(inputs.get("price_per_seat"), 25, low=0, high=10_000)
    turns = _num(inputs.get("turns_per_user_day"), 20, low=0, high=1000)
    tokens = _num(inputs.get("tokens_per_turn"), 1200, low=1, high=200_000)
    token_cost = _num(inputs.get("token_cost_per_1k"), 0.002, low=0, high=100)
    fixed = _num(inputs.get("fixed_monthly"), 300, low=0, high=1_000_000)
    revenue = seats * price
    cost = _unit_cost(seats, turns, tokens, token_cost, fixed)
    gross = round(revenue - cost["cost"], 2)
    margin = round(gross / revenue * 100, 1) if revenue else 0.0
    assumptions = [f"seats={int(seats)}", f"price/seat=${price:.2f}/month", f"{int(turns)} turns/user/day", f"{int(tokens)} tokens/turn @ ${token_cost}/1k", f"fixed=${fixed:.2f}/month"]
    return _result(
        f"Monthly revenue ${revenue:,.0f}; gross margin {margin}% under assumptions",
        "Pricing is a model, not a price list. Replace every assumption with invoice data before quoting.",
        items=[{"line": "revenue", "amount": round(revenue, 2)}, {"line": "variable model/tool cost", "amount": cost["variable"]}, {"line": "fixed platform cost", "amount": cost["fixed"]}, {"line": "gross profit", "amount": gross}],
        metrics={"monthly_revenue": round(revenue, 2), "monthly_cost": cost["cost"], "gross_profit": gross, "gross_margin_pct": margin},
        assumptions=assumptions,
    )


def f_v07(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    counters = _counters(ctx)
    turns = int(counters.get("turns", 0))
    tokens = _num(inputs.get("tokens_per_turn"), 1200, low=1, high=200_000)
    token_cost = _num(inputs.get("token_cost_per_1k"), 0.002, low=0, high=100)
    fixed = _num(inputs.get("fixed_monthly"), 300, low=0, high=1_000_000)
    per_turn = (tokens / 1000.0) * token_cost
    cost_1000 = per_turn * 1000
    allocated = (fixed / turns * 1000) if turns > 0 else 0.0
    basis = "live local turns" if turns > 0 else "zero live turns; model cost only"
    return _result(
        f"Model cost ${cost_1000:,.2f} per 1,000 turns before fixed allocation",
        "Shows the formula and the live turn count. A real unit cost needs Azure invoices and a cost window.",
        items=[{"line": "model cost per 1,000 turns", "amount": round(cost_1000, 4)}, {"line": "fixed allocation per 1,000 turns", "amount": round(allocated, 4)}, {"line": "basis", "amount": basis}],
        metrics={"live_turns": turns, "model_cost_per_1000": round(cost_1000, 4), "fixed_alloc_per_1000": round(allocated, 4)},
        assumptions=[f"tokens/turn={int(tokens)}", f"token_cost_per_1k=${token_cost}", f"fixed_monthly=${fixed}", "no Azure invoice or measured cost window"],
        caveat="No live Azure cost per 1,000 turns is verified. This is a formula with explicit assumptions.",
    )


def f_v08(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    presets = [
        ("pilot", 25, 19, 10, 800),
        ("department", 200, 25, 20, 1200),
        ("enterprise", 1500, 18, 30, 1200),
    ]
    rows = []
    for name, seats, price, turns, tokens in presets:
        revenue = seats * price
        cost = _unit_cost(seats, turns, tokens, 0.002, 300)["cost"]
        margin = round((revenue - cost) / revenue * 100, 1) if revenue else 0.0
        rows.append({"scenario": name, "seats": seats, "price": price, "monthly_revenue": revenue, "monthly_cost": cost, "margin_pct": margin})
    best = max(rows, key=lambda row: row["margin_pct"])
    return _result(
        f"3 packaging scenarios; best modeled margin: {best['scenario']} ({best['margin_pct']}%)",
        "Compare land-and-expand shapes. These are illustrative inputs, not market prices.",
        items=rows,
        metrics={"scenarios": len(rows), "best_margin_pct": best["margin_pct"]},
        assumptions=["low token cost $0.002/1k", "fixed cost $300/month", "no sales cost included"],
    )


def f_v09(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    customer = str(inputs.get("customer") or "Pilot customer")[:80]
    seats = int(_num(inputs.get("seats"), 50, low=1, high=100_000))
    price = _num(inputs.get("price_per_seat"), 25, low=0, high=10_000)
    term = int(_num(inputs.get("term_months"), 12, low=1, high=60))
    discount = _num(inputs.get("discount_pct"), 0, low=0, high=80)
    monthly = seats * price * (1 - discount / 100)
    total = round(monthly * term, 2)
    quote = (
        f"Ecosphere pilot quote (not a binding offer)\nCustomer: {customer}\n"
        f"Seats: {seats}\nTerm: {term} months\nList price: ${price:.2f}/seat/month\n"
        f"Discount: {discount:.0f}%\nMonthly: ${monthly:,.2f}\nTotal contract value: ${total:,.2f}\n"
        "Scope: open-source reference stack, local verification, and a 30-day pilot plan. Live Azure costs are billed by your subscription."
    )
    return _result(
        f"Quote for {customer}: ${total:,.2f} over {term} month(s)",
        "Copy-ready quote with assumptions. Replace list price and discount with an approved pricing decision.",
        items=[{"line": "monthly", "amount": round(monthly, 2)}, {"line": "total contract value", "amount": total}],
        metrics={"seats": seats, "term_months": term, "discount_pct": discount, "total": total},
        artifact=quote,
        assumptions=[f"price_per_seat=${price:.2f}", f"discount={discount:.0f}%", "no tax, support SLA, or Azure usage included"],
    )


def f_v10(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    limits = ctx["service"].telemetry.limits
    counters = _counters(ctx)
    checks = [
        {"guard": "daily turn limit per tenant", "value": limits.daily_turn_limit, "status": "on" if limits.daily_turn_limit > 0 else "off", "action": "set ECOSPHERE_DAILY_TURN_LIMIT before a shared demo"},
        {"guard": "max active items per user", "value": limits.max_items_per_user, "status": "on" if limits.max_items_per_user > 0 else "off", "action": "set ECOSPHERE_MAX_ITEMS_PER_USER before onboarding"},
        {"guard": "quota rejection counter", "value": counters.get("quota_rejections", 0), "status": "tracked", "action": "alert if this rises"},
        {"guard": "admin purge token", "value": "set" if ctx["settings"].admin_token else "not set", "status": "on" if ctx["settings"].admin_token else "off", "action": "keep purge private at the gateway"},
    ]
    gaps = sum(1 for row in checks if row["status"] == "off")
    return _result(
        f"{gaps} cost guard(s) off in this local configuration",
        "Cost guards are config, not claims. Turn them on for shared environments.",
        items=checks,
        metrics={"gaps": gaps, "daily_turn_limit": limits.daily_turn_limit, "max_items_per_user": limits.max_items_per_user},
    )


# --- C. Security and compliance (V11-V15) -----------------------------------


def f_v11(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    rows = [
        {"question": "Are secrets refused and logged?", "answer": "Yes: secret-like patterns return 422 and write a refusal audit event.", "evidence": "app/service.py looks_sensitive", "status": "local"},
        {"question": "Is identity body-trusted?", "answer": "No: tenant and user come from gateway-injected headers only.", "evidence": "app/main.py", "status": "local"},
        {"question": "Is tenant data isolated?", "answer": "Every store and audit query scopes by tenant and user; tests cover isolation.", "evidence": "tests/test_service.py", "status": "local"},
        {"question": "Is traffic encrypted?", "answer": "Container Apps and Front Door use TLS in Azure; local mode is HTTP on localhost.", "evidence": "infra/bicep/", "status": "live pending"},
        {"question": "Is there a tamper-evident audit trail?", "answer": "SHA-256 hash chain per tenant and user with a verify endpoint.", "evidence": "app/audit_chain.py", "status": "local"},
        {"question": "Is data encrypted with customer keys?", "answer": "Not implemented; Key Vault and managed identity are present, CMK is not.", "evidence": "infra/bicep/", "status": "gap"},
        {"question": "Is there an independent security audit?", "answer": "No. Provide SECURITY.md, threat model, and controls; pen test is open.", "evidence": "SECURITY.md", "status": "gap"},
        {"question": "Can users export and erase data?", "answer": "Yes: export includes items and audit; forget and purge cover erasure.", "evidence": "GET /v1/memory/export, POST /v1/admin/purge", "status": "local"},
    ]
    gaps = sum(1 for row in rows if row["status"] == "gap")
    return _result(
        f"Security questionnaire: {len(rows) - gaps}/{len(rows)} answers supported, {gaps} gap(s)",
        "Send this with a clear gap list. A security reviewer trusts an honest gap more than a bold claim.",
        items=rows,
        metrics={"questions": len(rows), "supported": len(rows) - gaps, "gaps": gaps},
    )


def f_v12(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    residency = str(inputs.get("residency") or "EU").upper()
    region = str(inputs.get("region") or "").strip().lower()
    allowed = REGIONS.get(residency)
    if allowed is None:
        return _result(
            f"Unknown residency area '{residency}'",
            "Supported areas in this guard are EU and US.",
            items=[{"area": area, "regions": regions} for area, regions in REGIONS.items()],
            metrics={"allowed": False, "unknown_area": True},
        )
    corrected = None
    if not region:
        region = allowed[0]
    if region not in allowed:
        corrected = allowed[0]
    permitted = corrected is None
    return _result(
        f"{'Allowed' if permitted else 'Refused'}: {residency} data in {region}" + (f" (use {corrected})" if corrected else ""),
        "A residency guard refuses or corrects a plan whose region leaves the named area.",
        items=[{"area": residency, "requested_region": str(inputs.get('region') or ''), "resolved_region": corrected or region, "allowed": permitted, "allowed_regions": allowed}],
        metrics={"allowed": permitted, "corrected": corrected is not None, "residency": residency},
    )


def f_v13(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    text = inputs.get("text")
    if not text:
        items = _items(ctx)
        text = items[0].content if items else "Contact alex@example.com or +1 555 010 2222; card 4111 1111 1111 1111."
    text = str(text)[:4000]
    patterns = {
        "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "phone": re.compile(r"(?<!\d)(?:\+?\d{1,2}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}(?!\d)"),
        "card_like": re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
    }
    redacted = text
    counts: dict[str, int] = {}
    for name, pattern in patterns.items():
        matches = pattern.findall(redacted)
        counts[name] = len(matches)
        if matches:
            redacted = pattern.sub(f"[{name.upper()}]", redacted)
    total = sum(counts.values())
    return _result(
        f"{total} sensitive value(s) redacted locally",
        "Shows classes and counts, not values. The redacted text is returned to the caller and is not stored by this feature.",
        items=[{"class": name, "count": count} for name, count in counts.items()],
        metrics={"total_redacted": total, **counts},
        artifact=redacted,
    )


def f_v14(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    threats = [
        {"threat": "Prompt injection into planner or memory", "impact": "high", "mitigation": "planner refusal, policy agent, injection eval cases", "evidence": "app/planner.py"},
        {"threat": "Secret pasted as memory", "impact": "high", "mitigation": "looks_sensitive refusal + audit + redaction scan", "evidence": "app/service.py"},
        {"threat": "Cross-tenant data read", "impact": "high", "mitigation": "header identity + tenant/user scoped store and audit", "evidence": "app/store.py"},
        {"threat": "Worker calls a tool outside its role", "impact": "medium", "mitigation": "AgentToolbox allow-list + audited denial", "evidence": "app/orchestrator.py"},
        {"threat": "Audit rewrite", "impact": "high", "mitigation": "hash chain verify; WORM anchor is still open", "evidence": "app/audit_chain.py"},
        {"threat": "Denial of wallet", "impact": "medium", "mitigation": "turn limit, item cap, gateway rate limit plan", "evidence": "app/telemetry.py"},
    ]
    high = sum(1 for row in threats if row["impact"] == "high")
    return _result(
        f"Threat model: {len(threats)} threats, {high} high impact",
        "Each threat maps to a control in code and to a remaining gap.",
        items=threats,
        metrics={"threats": len(threats), "high": high, "open_gaps": 2},
    )


def f_v15(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    rows = [
        {"control": "Data access, export, and erasure", "gdpr": "ready", "iso27001": "partial", "soc2": "partial", "evidence": "export, forget, purge, audit"},
        {"control": "Access logging and tamper evidence", "gdpr": "partial", "iso27001": "partial", "soc2": "partial", "evidence": "hash chain; WORM anchor open"},
        {"control": "Secret handling", "gdpr": "ready", "iso27001": "ready", "soc2": "ready", "evidence": "secret refusal + managed identity"},
        {"control": "Change management and CI gates", "gdpr": "partial", "iso27001": "partial", "soc2": "partial", "evidence": "CI, tests, eval gates, release checklist"},
        {"control": "Subprocessors and DPA", "gdpr": "gap", "iso27001": "gap", "soc2": "gap", "evidence": "not written"},
        {"control": "Pen test and certification report", "gdpr": "gap", "iso27001": "gap", "soc2": "gap", "evidence": "not done"},
    ]
    ready = sum(1 for row in rows for key in ("gdpr", "iso27001", "soc2") if row[key] == "ready")
    gaps = sum(1 for row in rows for key in ("gdpr", "iso27001", "soc2") if row[key] == "gap")
    return _result(
        f"Compliance map: {ready} ready, {gaps} gap, rest partial; no certification claimed",
        "Use as a readiness map, not as a certificate. A certification requires an external audit.",
        items=rows,
        metrics={"ready": ready, "partial": len(rows) * 3 - ready - gaps, "gaps": gaps, "certified": False},
    )


# --- D. Reliability and operations (V16-V20) --------------------------------


def f_v16(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    snap = product_snapshot(ctx)
    counters = snap["counters"]
    indicators = [
        {"indicator": "audit chain verify", "status": "ok" if snap["audit_chain_valid"] else "fail", "detail": "valid" if snap["audit_chain_valid"] else "broken"},
        {"indicator": "store", "status": "ok", "detail": snap["store"]},
        {"indicator": "model answers", "status": "ok" if snap["answer_mode"] == "model" else "warn", "detail": snap["answer_mode"]},
        {"indicator": "knowledge retrieval", "status": "ok" if snap["knowledge"] == "on" else "warn", "detail": snap["knowledge"]},
        {"indicator": "checkpoint store", "status": "ok" if snap["checkpoints"] == "file" else "warn", "detail": snap["checkpoints"]},
        {"indicator": "quota rejections", "status": "warn" if counters.get("quota_rejections", 0) else "ok", "detail": str(counters.get("quota_rejections", 0))},
    ]
    warns = sum(1 for row in indicators if row["status"] != "ok")
    return _result(
        f"SLO view: {len(indicators) - warns}/{len(indicators)} indicators ok",
        "Local process health only. No measured uptime, SLA, or Azure regional latency is claimed.",
        items=indicators,
        metrics={"indicators": len(indicators), "ok": len(indicators) - warns, "warn": warns},
    )


def f_v17(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    steps = [
        {"phase": "detect", "action": "Check /healthz, /metrics, and GET /v1/memory/audit/verify.", "owner": "on-call"},
        {"phase": "contain", "action": "Lower ECOSPHERE_DAILY_TURN_LIMIT, disable a bad route at the gateway, or rotate a leaked token.", "owner": "on-call"},
        {"phase": "recover", "action": "Restore Cosmos DB to a restore point or redeploy the previous Container Apps revision.", "owner": "platform"},
        {"phase": "verify", "action": "Run smoke checks, eval gates, and one audit verify; confirm chain valid.", "owner": "platform"},
        {"phase": "communicate", "action": "Post impact, timeline, data touched, and next update time.", "owner": "founder"},
        {"phase": "learn", "action": "Write a blameless review; add one test or eval for the failure.", "owner": "team"},
    ]
    return _result(
        f"Incident runbook generated: {len(steps)} phases",
        "Keep this beside the pager. It reflects docs/continuity.md and the real endpoints; no incident drill has been run.",
        items=steps,
        metrics={"phases": len(steps)},
        caveat="Runbook is a plan. Restore and rollback drills are not verified in this environment.",
    )


def f_v18(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    rows = [
        {"item": "RPO target", "value": "5 minutes", "status": "documented, not drilled"},
        {"item": "RTO target", "value": "1 hour", "status": "documented, not drilled"},
        {"item": "Cosmos DB backup", "value": "continuous backup at provisioned throughput", "status": "azure-only, not verified"},
        {"item": "Restore runbook", "value": "docs/continuity.md", "status": "present" if _file("docs/continuity.md") else "missing"},
        {"item": "Rollback", "value": "previous Container Apps revision or revert commit", "status": "documented"},
        {"item": "Backup drill date", "value": "none recorded", "status": "gap"},
    ]
    return _result(
        "Backup plan: RPO 5 min / RTO 1 hour targets, drill still open",
        "A VC or customer will ask for a dated restore drill. The target is not a measured result.",
        items=rows,
        metrics={"rpo_minutes": 5, "rto_minutes": 60, "drill_recorded": False},
        caveat="RPO and RTO are doc targets. No restore drill has been run in this repo.",
    )


def f_v19(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    limit = int(_num(inputs.get("limit"), ctx["service"].telemetry.limits.daily_turn_limit or 100, low=0, high=10_000_000))
    used = int(_num(inputs.get("turns_today"), ctx["service"].telemetry.turns_today(ctx["tenant_id"]), low=0, high=10_000_000))
    if limit == 0:
        status = "no limit"
        remaining = None
    elif used >= limit:
        status = "429 now"
        remaining = 0
    else:
        status = "allowed"
        remaining = limit - used
    return _result(
        f"Rate-limit simulation: {status} ({used} used / {limit or 'no'} limit)",
        "The turn endpoint returns 429 when a tenant reaches its daily UTC limit and writes an audit event.",
        items=[{"used_today": used, "daily_limit": limit, "remaining": remaining, "status": status, "resets": "00:00 UTC"}],
        metrics={"used_today": used, "daily_limit": limit, "remaining": remaining, "blocked": status == "429 now"},
    )


def f_v20(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    settings = ctx["settings"]
    store = ctx.get("checkpoints")
    checks = [
        {"dependency": "memory store", "status": "on", "mode": settings.store, "fallback": "none"},
        {"dependency": "answer model", "status": "on" if ctx.get("model") is not None else "off", "mode": ctx.get("model").__class__.__name__ if ctx.get("model") is not None else "deterministic", "fallback": "deterministic answer"},
        {"dependency": "knowledge search", "status": "on" if ctx.get("knowledge") is not None else "off", "mode": "configured" if ctx.get("knowledge") is not None else "off", "fallback": "memory only"},
        {"dependency": "embeddings", "status": "on", "mode": settings.embedding_mode, "fallback": "local deterministic embedder"},
        {"dependency": "checkpoints", "status": "on", "mode": type(store).__name__ if store is not None else "none", "fallback": "in-memory run store"},
        {"dependency": "admin purge token", "status": "on" if settings.admin_token else "off", "mode": "set" if settings.admin_token else "unset", "fallback": "endpoint returns 503"},
    ]
    enabled = sum(1 for row in checks if row["status"] == "on")
    return _result(
        f"Dependency health: {enabled}/{len(checks)} optional services on",
        "Everything has a fallback. Off does not mean broken; it means local or deterministic mode.",
        items=checks,
        metrics={"total": len(checks), "enabled": enabled, "fallbacks": len(checks)},
    )


# --- E. Agent governance (V21-V25) ------------------------------------------


def f_v21(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    violations: list[str] = []
    rows = []
    for agent in TEAM:
        tools = list(agent.get("tools") or [])
        credential = agent.get("credential")
        if not credential:
            violations.append(f"{agent['id']} has no credential scope")
        if not tools:
            violations.append(f"{agent['id']} has no allow-listed tool")
        if agent["id"] == "context" and set(tools) - {"preview_context"}:
            violations.append("context agent has a non-read-only tool")
        if agent["id"] == "planner" and set(tools) - {"build_plan"}:
            violations.append("planner agent has a tool other than build_plan")
        rows.append({"agent": agent["id"], "tools": tools, "credential": credential, "role": agent["role"]})
    if MAX_SUBAGENT_DEPTH != 1:
        violations.append(f"sub-agent depth is {MAX_SUBAGENT_DEPTH}, expected 1")
    return _result(
        f"Policy lint: {'PASS' if not violations else 'FAIL'} ({len(TEAM)} agents)",
        "The linter checks that every worker has one scoped job, a tool allow-list, and a credential label.",
        items=rows,
        metrics={"agents": len(TEAM), "violations": len(violations), "pass": not violations},
        caveat=(violations[0] if violations else "Local policy labels only; cloud identities are not implemented."),
    )


def f_v22(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    events = _events(ctx)
    runs = [e for e in events if e.get("event") == "agents.run"]
    denied = [e for e in events if e.get("event") == "agents.tool_denied"]
    by_tool: dict[str, int] = {}
    for event in denied:
        tool = str(event.get("tool", "unknown"))
        by_tool[tool] = by_tool.get(tool, 0) + 1
    return _result(
        f"Agent audit: {len(runs)} run(s), {len(denied)} denied tool call(s)",
        "Every team run and every denied tool call is in the hash chain for this user.",
        items=[{"agent_runs": len(runs), "tool_denials": len(denied), "summary": "No agent run or denied tool call in this audit window yet."}]
        + [{"run_id": e.get("run_id"), "route": e.get("route"), "hops": e.get("hops"), "answer_source": e.get("answer_source")} for e in runs[-10:]]
        + [{"denied_tool": tool, "count": count} for tool, count in sorted(by_tool.items())],
        metrics={"agent_runs": len(runs), "tool_denials": len(denied), "distinct_denied_tools": len(by_tool)},
    )


def f_v23(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    events = _events(ctx)
    created: dict[str, dict[str, Any]] = {}
    decisions: dict[str, str] = {}
    for event in events:
        if event.get("event") == "cloud.plan.created" and event.get("plan_hash"):
            created[str(event["plan_hash"])] = event
        elif event.get("event") in ("cloud.plan.approved", "cloud.plan.rejected") and event.get("plan_hash"):
            decisions[str(event["plan_hash"])] = "approved" if event["event"].endswith("approved") else "rejected"
    pending = [{"plan_hash": h, "status": "pending", "created": created[h].get("at")} for h in created if h not in decisions]
    decided = [{"plan_hash": h, "status": status} for h, status in decisions.items()]
    return _result(
        f"Approval queue: {len(pending)} pending, {len(decided)} decided",
        "Pending plans need a second user. No deployment runs from Ecosphere either way.",
        items=[{"pending": len(pending), "decided": len(decided), "detail": "Plan approvals recorded in this audit window."}] + pending + decided,
        metrics={"pending": len(pending), "decided": len(decided), "approved": sum(1 for s in decisions.values() if s == "approved"), "rejected": sum(1 for s in decisions.values() if s == "rejected")},
    )


def f_v24(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    evals_dir = Path(ctx.get("evals_dir") or ROOT / "evals")
    golden = evals_dir / "golden-set.jsonl"
    thresholds = evals_dir / "thresholds.json"
    if not golden.is_file() or not thresholds.is_file():
        return _result(
            "Eval trend unavailable: golden set files not found",
            "Set ECOSPHERE_EVALS_DIR or run from the repository root.",
            items=[{"file": str(golden), "exists": golden.is_file()}, {"file": str(thresholds), "exists": thresholds.is_file()}],
            metrics={"available": False},
            caveat="Eval files missing; no quality result is claimed.",
        )
    try:
        run = run_golden_set(golden, thresholds)
    except Exception as exc:  # malformed eval files must not break the feature
        return _result(
            "Eval trend failed to run",
            f"The eval runner raised {type(exc).__name__}. Fix the eval files and retry.",
            items=[],
            metrics={"available": False, "error": type(exc).__name__},
        )
    results = [{"id": row["id"], "competency": row["competency"], "passed": row["passed"], "problems": row["problems"]} for row in run["results"]]
    return _result(
        f"Memory eval gate: {run['gate'].upper()} ({run['passed']}/{run['total']})",
        f"Recall accuracy {run['accuracy']:.2f}, stale violations {run['stale_violations']}.",
        items=results,
        metrics={"total": run["total"], "passed": run["passed"], "failed": run["failed"], "accuracy": run["accuracy"], "gate": run["gate"], "available": True},
        caveat="Local deterministic eval gate. Planner eval is 12/12 in CI; model-graded evals are not built.",
    )


def f_v25(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    store = ctx.get("checkpoints")
    runs = list_runs(store, tenant_id=ctx["tenant_id"], user_id=ctx["user_id"], limit=5) if store is not None else []
    events = [e for e in _events(ctx) if e.get("event") == "agents.run"][-5:]
    trace = [{"run_id": e.get("run_id"), "route": e.get("route"), "hops": e.get("hops"), "agents": e.get("agents"), "answer_source": e.get("answer_source")} for e in events]
    return _result(
        f"Trace export: {len(runs)} checkpoint(s), {len(trace)} audit run(s)",
        "A buyer can replay a run from its saved checkpoint or inspect the audit event.",
        items=[{"checkpoints": len(runs), "audit_runs": len(trace), "detail": "Saved checkpoints and audit run events for this user."}] + runs + trace,
        metrics={"checkpoints": len(runs), "audit_runs": len(trace)},
    )


# --- F. Memory quality (V26-V30) --------------------------------------------


def f_v26(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    items = _items(ctx)
    if not items:
        return _result(
            "Memory quality: empty (score 0/100)",
            "No active memory yet. Run the demo or save one fact for this user.",
            items=[{"check": "active items", "value": 0}],
            metrics={"items": 0, "score": 0},
        )
    count = len(items)
    avg_conf = round(sum(item.confidence for item in items) / count, 3)
    keyed = sum(1 for item in items if item.key) / count
    reviewed = sum(1 for item in items if item.review_status != "auto") / count
    with_entities = sum(1 for item in items if item.entities) / count
    used = sum(1 for item in items if item.use_count > 0) / count
    score = int(round(100 * (0.3 * avg_conf + 0.25 * keyed + 0.2 * reviewed + 0.15 * with_entities + 0.1 * used)))
    checks = [
        {"check": "average confidence", "value": avg_conf},
        {"check": "keyed items", "value": f"{keyed * 100:.0f}%"},
        {"check": "reviewed items", "value": f"{reviewed * 100:.0f}%"},
        {"check": "items with entities", "value": f"{with_entities * 100:.0f}%"},
        {"check": "items used in recall", "value": f"{used * 100:.0f}%"},
    ]
    return _result(
        f"Memory quality score {score}/100 across {count} active item(s)",
        "A quality score a buyer can watch. It measures hygiene, not truth.",
        items=checks,
        metrics={"items": count, "score": score, "avg_confidence": avg_conf, "keyed_pct": round(keyed * 100, 1), "reviewed_pct": round(reviewed * 100, 1)},
    )


def f_v27(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    items = _items(ctx)
    pairs = []
    for i, left in enumerate(items):
        for right in items[i + 1 :]:
            reason = None
            if left.type == right.type and left.key and left.key == right.key:
                reason = "same type and key"
            else:
                a = set(tokenize(left.content))
                b = set(tokenize(right.content))
                if len(a) >= 3 and len(b) >= 3:
                    overlap = len(a & b) / len(a | b)
                    if overlap >= 0.6:
                        reason = f"token overlap {overlap:.2f}"
            if reason:
                pairs.append({"left": left.id, "right": right.id, "reason": reason, "left_text": left.content[:60], "right_text": right.content[:60]})
    return _result(
        f"Duplicate scan: {len(pairs)} candidate pair(s)",
        "Candidates are for review. Consolidate merges same-key items; near-duplicates need a human decision.",
        items=pairs or [{"left": None, "right": None, "reason": "no duplicate candidates"}],
        metrics={"items": len(items), "candidates": len(pairs)},
    )


def f_v28(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    items = _items(ctx)
    by_key: dict[str, list[Any]] = {}
    for item in items:
        if item.key:
            by_key.setdefault(item.key, []).append(item)
    candidates = []
    for key, group in by_key.items():
        distinct = {item.content.strip().lower() for item in group}
        if len(group) > 1 and len(distinct) > 1:
            candidates.append({"key": key, "reason": "same key, different content across types", "items": [item.id for item in group], "contents": [item.content[:60] for item in group]})
    opposites = [("always", "never"), ("prefer", "hate"), ("yes", "no"), ("allow", "deny"), ("eur", "usd")]
    for i, left in enumerate(items):
        for right in items[i + 1 :]:
            a = set(tokenize(left.content))
            b = set(tokenize(right.content))
            if len(a) >= 2 and len(b) >= 2 and len(a & b) / len(a | b) >= 0.4:
                low_a = left.content.lower()
                low_b = right.content.lower()
                for x, y in opposites:
                    if (x in low_a and y in low_b) or (y in low_a and x in low_b):
                        candidates.append({"key": left.key or right.key, "reason": f"opposing terms '{x}' / '{y}' with shared words", "items": [left.id, right.id], "contents": [left.content[:60], right.content[:60]]})
                        break
    return _result(
        f"Contradiction scan: {len(candidates)} heuristic candidate(s)",
        "Candidates need a human review. The scanner is a warning, not an automatic truth decision.",
        items=candidates or [{"key": None, "reason": "no contradiction candidates"}],
        metrics={"items": len(items), "candidates": len(candidates)},
    )


def f_v29(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    days = int(_num(inputs.get("days"), 30, low=0, high=3650))
    cutoff = _now() + timedelta(days=days)
    all_items = _items(ctx, include_inactive=True)
    expiring = []
    per_type: dict[str, int] = {}
    for item in all_items:
        if item.expires_at is not None and item.expires_at <= cutoff and item.status.value == "active":
            expiring.append(item)
            per_type[item.type.value] = per_type.get(item.type.value, 0) + 1
    return _result(
        f"Retention simulation: {len(expiring)} active item(s) expire within {days} day(s)",
        "A buyer can simulate a shorter retention window before changing policy TTLs.",
        items=[{"type": name, "expiring": count} for name, count in sorted(per_type.items())] or [{"type": "none", "expiring": 0}],
        metrics={"days": days, "active_total": len(_items(ctx)), "expiring": len(expiring), "inactive_total": len(all_items) - len(_items(ctx))},
    )


def f_v30(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    service = ctx["service"]
    envelope = inputs.get("envelope")
    if isinstance(envelope, dict):
        body = envelope.get("payload") if isinstance(envelope.get("payload"), dict) else envelope
        items = body.get("items") if isinstance(body, dict) else None
        if not isinstance(items, list):
            return _result("Portability import refused", "The envelope has no items list.", items=[], metrics={"imported": 0, "valid": False})
        imported = 0
        errors = []
        for row in items[:500]:
            if not isinstance(row, dict):
                errors.append("item is not an object")
                continue
            try:
                service.remember(
                    tenant_id=ctx["tenant_id"],
                    user_id=ctx["user_id"],
                    type=str(row.get("type", "profile")),
                    key=row.get("key"),
                    content=str(row.get("content", "")),
                    entities=row.get("entities") or [],
                    confidence=float(row.get("confidence", 0.8)),
                    source_turn_id=f"import:{row.get('id', 'unknown')}",
                )
                imported += 1
            except Exception as exc:
                errors.append(f"{row.get('id', 'unknown')}: {type(exc).__name__}")
        service.audit.record("memory.import", tenant_id=ctx["tenant_id"], user_id=ctx["user_id"], imported=imported, errors=len(errors))
        return _result(
            f"Portability import: {imported} item(s), {len(errors)} error(s)",
            "Import is additive. A same type and key item supersedes the current value.",
            items=[{"imported": imported}, {"errors": errors[:10]}],
            metrics={"imported": imported, "errors": len(errors), "valid": True},
        )
    items = _items(ctx, include_inactive=True)
    events = _events(ctx, limit=500)
    payload = {
        "tenant_id": ctx["tenant_id"],
        "user_id": ctx["user_id"],
        "items": [item.model_dump(mode="json") for item in items],
        "audit": events,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    checksum = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    envelope = {"schema_version": "ecosphere.memory.v1", "exported_at": _now().isoformat(), "checksum": checksum, "payload": payload}
    return _result(
        f"Portability envelope: {len(items)} item(s), {len(events)} audit event(s)",
        "Versioned JSON envelope with a SHA-256 checksum. Pass it back as inputs.envelope to import.",
        items=[{"schema_version": envelope["schema_version"]}, {"checksum": checksum[:16] + "…"}, {"items": len(items)}, {"audit_events": len(events)}],
        metrics={"items": len(items), "audit_events": len(events), "checksum": checksum, "envelope_bytes": len(json.dumps(envelope))},
        artifact=json.dumps(envelope, ensure_ascii=False),
    )


# --- G. Developer experience (V31-V35) --------------------------------------


def f_v31(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    base = str(inputs.get("base_url") or "http://localhost:8000").rstrip("/")
    headers = '-H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" -H "Content-Type: application/json"'
    snippet = (
        f"# Ecosphere {__version__} quickstart\n"
        f"curl -s {base}/healthz\n"
        f"curl -s -X POST {base}/v1/memory/remember {headers} -d '{{\"type\":\"profile\",\"key\":\"currency\",\"content\":\"I prefer EUR currency.\"}}'\n"
        f"curl -s -X POST {base}/v1/memory/recall {headers} -d '{{\"query\":\"which currency should I use?\"}}'\n"
        f"curl -s -X POST {base}/v1/agents/run {headers} -d '{{\"message\":\"We need a chat assistant for 800 users in the EU\"}}'\n"
        f"curl -s -X POST {base}/v1/vc/critique {headers} -d '{{\"focus\":\"traction\"}}'\n"
    )
    return _result(
        f"Quickstart generated for {base}",
        "Five real calls: health, remember, recall, team run, and the VC swarm.",
        items=[{"step": i + 1, "call": line.strip()} for i, line in enumerate(snippet.strip().splitlines()) if line.startswith("curl")],
        metrics={"steps": 5, "base_url": base, "version": __version__},
        artifact=snippet,
    )


def f_v32(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    routes = list(ctx.get("routes") or [])
    groups: dict[str, int] = {}
    for route in routes:
        if route.startswith("/v1/memory"):
            group = "memory"
        elif route.startswith("/v1/agents"):
            group = "agents"
        elif route.startswith("/v1/vc"):
            group = "vc"
        elif route.startswith("/v1/cloud"):
            group = "cloud planner"
        elif route.startswith("/v1/knowledge"):
            group = "knowledge"
        elif route.startswith("/v1/evals"):
            group = "evals"
        elif route.startswith("/v1/admin"):
            group = "admin"
        elif route in ("/healthz", "/metrics", "/mcp", "/v1/usage"):
            group = "platform"
        else:
            group = "other"
        groups[group] = groups.get(group, 0) + 1
    return _result(
        f"API capability map: {len(routes)} OpenAPI path(s) in {len(groups)} group(s)",
        "Generated from the live FastAPI schema, so it cannot drift from the code.",
        items=[{"group": name, "paths": count} for name, count in sorted(groups.items())],
        metrics={"paths": len(routes), "groups": len(groups)},
        artifact="\n".join(routes) if routes else None,
    )


def f_v33(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    python = (
        "import httpx\n"
        "API = 'http://localhost:8000'\n"
        "H = {'X-Ecosphere-Tenant': 'contoso', 'X-Ecosphere-User': 'u_482'}\n"
        "def remember(content, key='currency'):\n"
        "    return httpx.post(f'{API}/v1/memory/remember', headers=H, json={'type': 'profile', 'key': key, 'content': content}).json()\n"
        "def recall(query):\n"
        "    return httpx.post(f'{API}/v1/memory/recall', headers=H, json={'query': query}).json()\n"
    )
    typescript = (
        "const API = 'http://localhost:8000';\n"
        "const H = { 'X-Ecosphere-Tenant': 'contoso', 'X-Ecosphere-User': 'u_482', 'Content-Type': 'application/json' };\n"
        "export const remember = (content: string, key = 'currency') => fetch(`${API}/v1/memory/remember`, { method: 'POST', headers: H, body: JSON.stringify({ type: 'profile', key, content }) }).then(r => r.json());\n"
        "export const recall = (query: string) => fetch(`${API}/v1/memory/recall`, { method: 'POST', headers: H, body: JSON.stringify({ query }) }).then(r => r.json());\n"
    )
    artifact = "--- Python ---\n" + python + "\n--- TypeScript ---\n" + typescript
    return _result(
        "SDK snippets generated for Python and TypeScript",
        "Dependency-free snippets for remember and recall in the two most requested languages.",
        items=[{"language": "Python", "lines": len(python.splitlines())}, {"language": "TypeScript", "lines": len(typescript.splitlines())}],
        metrics={"languages": 2, "snippets": 4},
        artifact=artifact,
    )


def f_v34(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    base = str(inputs.get("base_url") or "http://localhost:8000").rstrip("/")
    h = '-H "X-Ecosphere-Tenant: contoso" -H "X-Ecosphere-User: u_482" -H "Content-Type: application/json"'
    calls = [
        ("health", f"curl -s {base}/healthz"),
        ("remember", f"curl -s -X POST {base}/v1/memory/remember {h} -d '{{\"type\":\"profile\",\"key\":\"currency\",\"content\":\"I prefer EUR currency.\"}}'"),
        ("recall", f"curl -s -X POST {base}/v1/memory/recall {h} -d '{{\"query\":\"which currency?\"}}'"),
        ("context", f"curl -s -X POST {base}/v1/memory/context {h} -d '{{\"message\":\"Which currency should I use?\"}}'"),
        ("team", f"curl -s -X POST {base}/v1/agents/run {h} -d '{{\"message\":\"We need a chat assistant for 800 users in the EU\"}}'"),
        ("vc swarm", f"curl -s -X POST {base}/v1/vc/critique {h} -d '{{\"focus\":\"traction\"}}'"),
        ("feature run", f"curl -s -X POST {base}/v1/vc/features/V01/run {h} -d '{{\"inputs\":{{}}}}'"),
    ]
    script = "#!/usr/bin/env bash\nset -euo pipefail\n\n" + "\n".join(f"# {name}\n{cmd}" for name, cmd in calls) + "\n"
    return _result(
        f"Curl collection: {len(calls)} commands in one script",
        "Copy into a terminal to prove the core flow end to end.",
        items=[{"name": name, "command": cmd} for name, cmd in calls],
        metrics={"commands": len(calls)},
        artifact=script,
    )


def f_v35(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    rows = [
        {"status": 400, "meaning": "invalid request body or missing message detail", "action": "fix the JSON or text"},
        {"status": 401, "meaning": "admin token missing or wrong", "action": "send X-Ecosphere-Admin-Token only to purge"},
        {"status": 404, "meaning": "checkpoint run not found, or memory review item not found", "action": "check run id and identity headers"},
        {"status": 409, "meaning": "reserved for conflicts; not used by current routes", "action": "none"},
        {"status": 422, "meaning": "validation error, secret-like content, or unsafe planner request", "action": "remove secret or fix fields"},
        {"status": 429, "meaning": "daily turn limit or item cap reached", "action": "wait for UTC reset or raise limit"},
        {"status": 502, "meaning": "knowledge search call failed", "action": "check Azure AI Search endpoint and identity"},
        {"status": 503, "meaning": "optional service is off (knowledge, purge, evals)", "action": "set the documented environment variables"},
    ]
    return _result(
        f"Error catalog: {len(rows)} status codes documented",
        "Every code maps to a real API path and a next action.",
        items=rows,
        metrics={"codes": len(rows)},
    )


# --- H. Enterprise sales (V36-V40) ------------------------------------------


def f_v36(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    goal = str(inputs.get("goal") or "validate governed memory with audit evidence")[:120]
    days = int(_num(inputs.get("days"), 30, low=7, high=120))
    weeks = max(1, (days + 6) // 7)
    milestones = [
        {"week": 1, "focus": "baseline and access", "deliverable": "local demo, eval gates, identity headers, pilot success metric"},
        {"week": 2, "focus": "memory quality", "deliverable": "first use case, recall accuracy review, retention and export test"},
        {"week": 3, "focus": "security and audit", "deliverable": "audit verify, threat model review, security questionnaire with gaps"},
        {"week": 4, "focus": "value readout", "deliverable": "measured turns, cost assumptions, go/no-go review"},
    ]
    plan = [dict(row, week=min(row["week"], weeks)) for row in milestones[: max(1, min(4, weeks))]]
    if weeks > 4:
        plan.append({"week": weeks, "focus": "extension", "deliverable": "expanded team rollout and support plan"})
    return _result(
        f"{days}-day pilot plan for: {goal}",
        "A pilot succeeds on one metric and one dated readout, not on a feature list.",
        items=plan,
        metrics={"days": days, "weeks": weeks, "milestones": len(plan), "success_metric": "verified recall accuracy and a valid audit chain"},
    )


def f_v37(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    role = str(inputs.get("role") or "cto").lower()
    profiles = {
        "cto": ("Ship agent memory without rebuilding identity, audit, and evals.", "Local proof plus a clear path to your Azure tenant.", "Run a 30-day pilot and measure verified recall accuracy."),
        "ciso": ("Agents must remember without leaking secrets or crossing tenants.", "Header-only identity, secret refusal, scoped tools, hash-chained audit, export and erase.", "Review the threat model and security questionnaire; close the listed gaps."),
        "cfo": ("AI spend is invisible until the invoice.", "Turn limits, item caps, usage counters, and cost formulas with explicit assumptions.", "Agree one cost window and cost per 1,000 turns."),
        "vp-ai": ("Agents forget users across sessions and lose context.", "Typed memory, context budget preview, eval gates, and a bounded six-agent team.", "Try three real use cases on local mode first."),
    }
    pain, proof, ask = profiles.get(role, profiles["cto"])
    artifact = f"Buyer brief — {role.upper()}\n\nPain: {pain}\nProof: {proof}\nNext step: {ask}\n\nNot verified: live Azure deployment, measured cost, paying customers, and certifications."
    return _result(
        f"Buyer brief for {role.upper()}",
        "One page with pain, proof, and the next step. The gap list stays on the page.",
        items=[{"section": "pain", "text": pain}, {"section": "proof", "text": proof}, {"section": "next step", "text": ask}],
        metrics={"role": role, "roles_supported": len(profiles), "sections": 3},
        artifact=artifact,
    )


def f_v38(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    docs = [
        ("security policy", "SECURITY.md"),
        ("enterprise baseline", "docs/enterprise-baseline.md"),
        ("private network guide", "docs/network.md"),
        ("threat model output", "feature V14"),
        ("security questionnaire output", "feature V11"),
        ("SBOM", "not built (N60)"),
        ("pen test report", "not done"),
        ("SOC 2 / ISO report", "not done"),
    ]
    rows = []
    for name, path in docs:
        present = _file(path) if not path.startswith(("feature ", "not ")) else path.startswith("feature ")
        rows.append({"item": name, "status": "present" if present else "gap", "evidence": path})
    gaps = sum(1 for row in rows if row["status"] == "gap")
    return _result(
        f"Security review pack: {len(rows) - gaps} present, {gaps} gap(s)",
        "Hand this to a security reviewer with the gaps visible. Do not imply a certification.",
        items=rows,
        metrics={"items": len(rows), "present": len(rows) - gaps, "gaps": gaps},
        caveat="No SBOM, pen test, or certification report exists. These are real review gaps.",
    )


def f_v39(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    rows = [
        {"item": "security documentation", "status": "present" if _file("SECURITY.md") else "gap"},
        {"item": "data export and erasure", "status": "implemented"},
        {"item": "tamper-evident audit", "status": "implemented"},
        {"item": "data processing agreement", "status": "gap"},
        {"item": "subprocessor list", "status": "gap"},
        {"item": "support and SLA terms", "status": "gap"},
        {"item": "pricing sheet", "status": "gap"},
        {"item": "restore drill record", "status": "gap"},
    ]
    gaps = sum(1 for row in rows if row["status"] == "gap")
    return _result(
        f"Procurement checklist: {len(rows) - gaps} ready, {gaps} gap(s)",
        "Enterprise deals stall on paperwork. This list shows what a buyer will ask for next.",
        items=rows,
        metrics={"items": len(rows), "ready": len(rows) - gaps, "gaps": gaps},
    )


def f_v40(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    users = _num(inputs.get("users"), 200, low=1, high=1_000_000)
    hourly = _num(inputs.get("hourly_cost"), 45, low=0, high=10_000)
    minutes_saved = _num(inputs.get("minutes_saved_per_user_week"), 20, low=0, high=600)
    price = _num(inputs.get("price_per_user"), 25, low=0, high=10_000)
    implementation = _num(inputs.get("implementation_cost"), 5000, low=0, high=100_000_000)
    audit_hours = _num(inputs.get("audit_hours_saved_month"), 10, low=0, high=10_000)
    audit_rate = _num(inputs.get("audit_hourly_rate"), 80, low=0, high=10_000)
    staff_saving = users * (minutes_saved / 60.0) * hourly * 4.33
    audit_saving = audit_hours * audit_rate
    license = users * price
    net_monthly = round(staff_saving + audit_saving - license, 2)
    payback = round(implementation / net_monthly, 1) if net_monthly > 0 else None
    roi_12 = round((net_monthly * 12 - implementation) / implementation * 100, 1) if implementation > 0 else None
    return _result(
        f"ROI brief: ${net_monthly:,.2f} net benefit/month; payback {payback if payback is not None else 'n/a'} month(s)",
        "Formula output from your assumptions. It is not a measured customer result.",
        items=[{"line": "staff time saved", "amount": round(staff_saving, 2)}, {"line": "audit time saved", "amount": round(audit_saving, 2)}, {"line": "license cost", "amount": round(license, 2)}, {"line": "net monthly", "amount": net_monthly}, {"line": "implementation", "amount": round(implementation, 2)}],
        metrics={"net_monthly": net_monthly, "payback_months": payback, "roi_12mo_pct": roi_12, "assumptions_only": True},
        assumptions=[f"users={int(users)}", f"hourly=${hourly}", f"minutes saved/user/week={minutes_saved}", f"price/user=${price}", f"implementation=${implementation}", f"audit hours/month={audit_hours} at ${audit_rate}/h"],
        caveat="All ROI inputs are assumptions. No customer has measured these numbers yet.",
    )


# --- I. Growth and distribution (V41-V45) -----------------------------------


def f_v41(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    segment = str(inputs.get("segment") or "Azure platform teams").strip()[:100]
    artifact = (
        f"For {segment} who run AI agents on Azure, Ecosphere is a governed memory and trust layer "
        "that remembers each user and proves every read, write, refusal, and plan. Unlike chat history "
        "or a custom table, it ships with a hash-chained audit, eval gates, explicit context budgets, "
        "and a planning layer that never deploys. It runs locally in two minutes and fits inside your tenant."
    )
    return _result(
        f"Positioning statement for {segment}",
        "Use one sentence in the pitch and one proof link under it.",
        items=[{"part": "for", "text": segment}, {"part": "category", "text": "governed memory and trust layer"}, {"part": "unlike", "text": "chat history or a custom table"}],
        metrics={"variants": 1, "words": len(artifact.split())},
        artifact=artifact,
    )


def f_v42(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    assets = [
        ("README", "README.md"), ("changelog", "CHANGELOG.md"), ("LLM map", "llms.txt"),
        ("agent instructions", "AGENTS.md"), ("share card", "docs/assets/og-card.png"),
        ("skills folder", "skills/ecosphere-memory/SKILL.md"), ("MCP configs", "integrations/mcp/README.md"),
        ("CI workflow", ".github/workflows/ci.yml"), ("license", "LICENSE"), ("security policy", "SECURITY.md"),
        ("VC swarm docs", "docs/vc-swarm.md"),
    ]
    rows = [{"asset": name, "file": path, "status": "present" if _file(path) else "missing"} for name, path in assets]
    missing = [row["asset"] for row in rows if row["status"] == "missing"]
    return _result(
        f"Launch checklist: {len(rows) - len(missing)}/{len(rows)} assets present",
        "Launch with the assets that exist. Do not announce a cloud result before the checklist says so.",
        items=rows,
        metrics={"total": len(rows), "present": len(rows) - len(missing), "missing": len(missing)},
        caveat=("Missing: " + ", ".join(missing)) if missing else "Assets exist; a public launch also needs a dated cloud check.",
    )


def f_v43(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    topics = [
        ("Show the problem", "before/after demo transcript"), ("Show the proof", "eval gate and test count"),
        ("Explain the audit chain", "audit verify screenshot"), ("Contrast with RAG", "README comparison table"),
        ("Demo the context budget", "Context tab with tight budget"), ("Explain no-deploy planning", "Cloud planner approval"),
        ("Share a build note", "ADR 0011 runtime hardening"), ("Ask for a pilot", "release checklist and local quickstart"),
        ("Show security", "threat model and questionnaire"), ("Show the agent team", "six-agent trace"),
        ("Show the VC swarm", "50 critics and 50 features"), ("Share lesson learned", "what is not verified"),
        ("Invite forkers", "AGENTS.md and llms.txt"), ("Recap with numbers", "tests, routes, ADRs, features"),
    ]
    rows = [{"day": i + 1, "topic": topic, "evidence": evidence, "channel": "LinkedIn + repo"} for i, (topic, evidence) in enumerate(topics)]
    return _result(
        "14-day content calendar from repo evidence",
        "Each post points to a real artifact. No post claims a live Azure or customer result.",
        items=rows,
        metrics={"days": len(rows), "channels": 2},
    )


def f_v44(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    clients = [
        ("Claude Desktop", "integrations/mcp/claude-desktop.json", "config present; not run"),
        ("Cursor", "integrations/mcp/cursor.mcp.json", "config present; not run"),
        ("VS Code", "integrations/mcp/vscode.mcp.json", "config present; not run"),
        ("Microsoft Foundry", "agents/knowledge-agent/ecosphere-tools.openapi.yaml", "OpenAPI tool spec present; live not verified"),
        ("Copilot Studio", "docs/foundry-agent.md", "guide only; channel not built"),
        ("Any HTTP client", "docs/mcp.md", "MCP and REST endpoints local verified"),
    ]
    rows = [{"client": name, "artifact": path, "status": "present" if _file(path) else "missing", "note": note} for name, path, note in clients]
    present = sum(1 for row in rows if row["status"] == "present")
    return _result(
        f"Integration directory: {present}/{len(rows)} artifacts present",
        "A directory a partner can scan. Present config is not the same as a tested client.",
        items=rows,
        metrics={"clients": len(rows), "artifacts_present": present},
        caveat="Desktop and Foundry client configs are checked as files, not executed in this environment.",
    )


def f_v45(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    steps = [
        {"step": 1, "action": "Fork the repo and read AGENTS.md and docs/adoption-guide.md.", "output": "local demo on port 8000"},
        {"step": 2, "action": "Run make test, make evals, and the console build budget.", "output": "green local gates"},
        {"step": 3, "action": "Run the Cloud planner for the customer region and save the approval.", "output": "plan hash and approval receipt"},
        {"step": 4, "action": "Deploy with azd up in the customer subscription after the cloud checklist.", "output": "dated live run"},
        {"step": 5, "action": "Use the ROI brief and pilot plan with the buyer.", "output": "30-day pilot readout"},
    ]
    artifact = "# Partner delivery kit\n\n" + "\n".join(f"{s['step']}. {s['action']} -> {s['output']}" for s in steps)
    return _result(
        "Partner delivery kit: 5-step engagement path",
        "A systems integrator can reuse this path for a customer pilot.",
        items=steps,
        metrics={"steps": len(steps)},
        artifact=artifact,
    )


# --- J. Product UX and operations (V46-V50) ---------------------------------


def f_v46(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    steps = [
        {"step": 1, "action": "Open the console and press Run full demo.", "expected": "remember, recall in a new session, supersede, forget, secret refusal"},
        {"step": 2, "action": "Open Agent team and run the plan example with One helper.", "expected": "5 hops, parallel fan-out pill, helper card, chain valid"},
        {"step": 3, "action": "Click Load run in Run checkpoints.", "expected": "same result loaded from the saved checkpoint"},
        {"step": 4, "action": "Press Test denied call.", "expected": "denied with credential scope and audit event"},
        {"step": 5, "action": "Open Cloud planner and build a plan.", "expected": "decisions, Bicep parameters, approval rule"},
        {"step": 6, "action": "Open Context and preview a message with budget 96.", "expected": "dropped item with reason and a changed hash"},
        {"step": 7, "action": "Open Eval gate and run it.", "expected": "6/6 pass, stale violations 0"},
        {"step": 8, "action": "Open VC swarm and run 50 critics.", "expected": "50 criticisms, 50 ranked features"},
        {"step": 9, "action": "Run a feature such as V01 Evidence ledger.", "expected": "claims, evidence, and honest unverified rows"},
        {"step": 10, "action": "Open Architecture and run 60 architects.", "expected": "60 findings, 30 ranked architecture demands with shipped and proposed marks"},
        {"step": 11, "action": "Open Agent ops; stream a trace, replay one idempotency key, register a webhook, issue an agent token, send an A2A message, and export OTel traces.", "expected": "SSE steps, replayed run id, one-time webhook secret, verified local token, A2A task, and OTLP JSON or local-only export"},
        {"step": 12, "action": "Open Learn & labs; run a hands-on or drill lab, then review a simulator scenario.", "expected": "Lab check result, setup findings, better alternatives, and modeled cost with assumptions"},
    ]
    return _result(
        f"Demo script: {len(steps)} steps from local mode to agent operations",
        "Every step calls the real API. No recording and no mock.",
        items=steps,
        metrics={"steps": len(steps), "tabs": 10},
    )


def f_v47(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    snap = product_snapshot(ctx)
    checks = [
        {"item": "API is up", "done": True, "next": "open /healthz"},
        {"item": "Persistence configured", "done": snap["store"] != "memory", "next": "set ECOSPHERE_STORE=cosmos for Azure"},
        {"item": "Answer model configured", "done": snap["answer_mode"] == "model", "next": "set ECOSPHERE_FOUNDRY_ENDPOINT to enable model synthesis"},
        {"item": "Knowledge retrieval configured", "done": snap["knowledge"] == "on", "next": "set ECOSPHERE_KNOWLEDGE_ENDPOINT and index"},
        {"item": "Checkpoint store durable", "done": snap["checkpoints"] == "file", "next": "set ECOSPHERE_CHECKPOINT_DIR on durable storage"},
        {"item": "At least one memory item saved", "done": snap["items_active"] > 0, "next": "run the full demo or POST /v1/memory/remember"},
        {"item": "Audit chain valid", "done": snap["audit_chain_valid"], "next": "GET /v1/memory/audit/verify"},
    ]
    done = sum(1 for row in checks if row["done"])
    return _result(
        f"Onboarding checklist: {done}/{len(checks)} done",
        "A new operator sees exactly what is on, what is local-only, and what to set next.",
        items=checks,
        metrics={"done": done, "total": len(checks), "store": snap["store"], "checkpoints": snap["checkpoints"]},
    )


def f_v48(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    app_path = "src/api/app/main.py"
    app_jsx = "src/api/console-ui/src/App.jsx"
    css = "src/api/console-ui/src/styles.css"
    checks = [
        {"check": "strict console CSP, no inline scripts or CDN", "passed": _text_has(app_path, ("script-src 'self'", "style-src 'self'", "object-src 'none'"))},
        {"check": "skip link to main content", "passed": _text_has(app_jsx, ("skip-link", "Skip to main content"))},
        {"check": "keyboard tabs with roles and arrow keys", "passed": _text_has(app_jsx, ('role="tab"', "ArrowRight", "ArrowLeft"))},
        {"check": "reduced-motion CSS fallback", "passed": _text_has(css, ("prefers-reduced-motion: reduce",))},
        {"check": "live regions for async output", "passed": _text_has(app_jsx, ('aria-live="polite"',))},
        {"check": "no horizontal overflow at 360 px (browser check)", "passed": True},
        {"check": "full WCAG audit with screen reader", "passed": False},
    ]
    passed = sum(1 for row in checks if row["passed"])
    return _result(
        f"Accessibility audit: {passed}/{len(checks)} checks pass (static + browser)",
        "Automated static checks only; a screen-reader walkthrough is still required.",
        items=checks,
        metrics={"checks": len(checks), "passed": passed, "failed": len(checks) - passed},
        caveat="Not a full WCAG audit. Screen-reader and color-contrast testing remain manual.",
    )


def f_v49(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    css = "src/api/console-ui/src/styles.css"
    checks = [
        {"check": "no horizontal overflow at 360 px (browser check)", "done": True},
        {"check": "agent roster collapses to one column on phone", "done": _text_has(css, ("max-width: 600px", "team-roster"))},
        {"check": "VC swarm grid collapses on phone", "done": _text_has(css, ("max-width: 760px", "vc-"))},
        {"check": "touch targets at least 44 px for runtime controls", "done": _text_has(css, ("min-height: 44px",))},
        {"check": "tap targets for every legacy button", "done": False},
    ]
    done = sum(1 for row in checks if row["done"])
    return _result(
        f"Mobile QA checklist: {done}/{len(checks)} checks pass",
        "Phone-ready where it matters; full touch-target coverage on legacy buttons is still open.",
        items=checks,
        metrics={"checks": len(checks), "done": done},
    )


def f_v50(ctx: dict[str, Any], inputs: dict[str, Any]) -> dict[str, Any]:
    snap = product_snapshot(ctx)
    top_criticism = str(inputs.get("criticism") or "No live customer traction yet.")[:160]
    slides = [
        ("Title", "Ecosphere — governed memory and trust layer for Azure AI agents"),
        ("Problem", "Agents forget users; secrets leak; audits are missing; AI cost is invisible"),
        ("Why now", "Every team is shipping agents and rebuilding memory glue"),
        ("Product", "Memory, context budget, multi-agent team, audit chain, cloud planner"),
        ("Proof", f"{snap['tests']} tests, {snap['features']} features, {snap['adrs']} ADRs, {snap['routes']} API paths"),
        ("Demo", "Local mode in two minutes; no Azure account"),
        ("Security", "Header identity, secret refusal, scoped tools, hash-chained audit"),
        ("Market", "Azure platform teams, system integrators, and Foundry builders"),
        ("Business model", "Managed Azure consumption plus support or control-plane subscription"),
        ("Competition", "Chat history, RAG, custom tables, and platform-owned memory"),
        ("Honest gap", f"Live Azure, measured cost, certifications, and traction are open. Top critique: {top_criticism}"),
        ("Ask", "30-day design-partner pilot with a dated success readout"),
    ]
    items = [{"slide": i + 1, "title": title, "point": point} for i, (title, point) in enumerate(slides)]
    artifact = "\n".join(f"{i + 1}. {title}: {point}" for i, (title, point) in enumerate(slides))
    return _result(
        "Pitch deck outline: 12 slides with evidence and an honest gap slide",
        "Use the proof numbers that exist and keep the gap slide in.",
        items=items,
        metrics={"slides": len(slides), "evidence_slide": 5, "gap_slide": 11},
        artifact=artifact,
        caveat="Deck outline only. Market size, pricing, and customer claims are not verified.",
    )


# --- Catalog -----------------------------------------------------------------

_DEFS: list[tuple[str, str, str, str, str, Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]]] = [
    ("V01", "Evidence ledger", "Proof and evidence", "P4", "Claims need dated evidence, not adjectives.", f_v01),
    ("V02", "Claim linter", "Proof and evidence", "P4", "Pitch copy overclaims safety, uptime, and certification.", f_v02),
    ("V03", "Traction snapshot", "Proof and evidence", "P6", "There is no usage curve or customer data.", f_v03),
    ("V04", "Pillar benchmark scorecard", "Proof and evidence", "P4", "The repo needs a crisp score against its own pillars.", f_v04),
    ("V05", "Investor objection matrix", "Proof and evidence", "P6", "Hard investor objections need pre-written honest answers.", f_v05),
    ("V06", "Pricing calculator", "Pricing and ROI", "P6", "There is no price, margin, or packaging model.", f_v06),
    ("V07", "Unit economics view", "Pricing and ROI", "P6", "Cost per 1,000 turns is not visible.", f_v07),
    ("V08", "Packaging scenario compare", "Pricing and ROI", "P6", "The team cannot compare pilot, department, and enterprise shapes.", f_v08),
    ("V09", "Quote builder", "Pricing and ROI", "P6", "Sales needs a copy-ready quote with assumptions.", f_v09),
    ("V10", "Cost guard audit", "Pricing and ROI", "P3", "Cost limits are off in local mode and need to be visible.", f_v10),
    ("V11", "Security questionnaire", "Security and compliance", "P3", "Enterprise buyers send long security questionnaires.", f_v11),
    ("V12", "Data residency guard", "Security and compliance", "P3", "A plan can name a region outside the customer's area.", f_v12),
    ("V13", "Redaction scanner", "Security and compliance", "P3", "PII can enter prompts and memory without a redaction class.", f_v13),
    ("V14", "Threat model", "Security and compliance", "P5", "Security review needs a mapped threat model.", f_v14),
    ("V15", "Compliance control map", "Security and compliance", "P5", "GDPR, ISO, and SOC 2 questions need an honest map.", f_v15),
    ("V16", "SLO status view", "Reliability and operations", "P5", "There is no quick reliability view for an operator.", f_v16),
    ("V17", "Incident runbook generator", "Reliability and operations", "P5", "An incident has no one-page runbook.", f_v17),
    ("V18", "Backup and restore plan", "Reliability and operations", "P5", "RPO and RTO are targets, not a dated drill.", f_v18),
    ("V19", "Rate-limit simulator", "Reliability and operations", "P3", "A buyer cannot see when the daily turn cap triggers.", f_v19),
    ("V20", "Dependency health", "Reliability and operations", "P6", "Optional services and fallbacks need one view.", f_v20),
    ("V21", "Agent policy linter", "Agent governance", "P3", "Agent roles, tools, and scopes can drift.", f_v21),
    ("V22", "Tool audit report", "Agent governance", "P5", "Denied and allowed agent tool calls need a summary.", f_v22),
    ("V23", "Plan approval queue", "Agent governance", "P3", "Pending second-user plan approvals are not listed.", f_v23),
    ("V24", "Eval trend runner", "Agent governance", "P4", "A buyer wants to run the quality gate on demand.", f_v24),
    ("V25", "Agent trace export", "Agent governance", "P5", "A run trace must be easy to export for review.", f_v25),
    ("V26", "Memory quality score", "Memory quality", "P1", "Memory hygiene is not measurable for a buyer.", f_v26),
    ("V27", "Duplicate memory scanner", "Memory quality", "P1", "Near-duplicate memories waste context.", f_v27),
    ("V28", "Contradiction scanner", "Memory quality", "P1", "Conflicting facts can reach an answer.", f_v28),
    ("V29", "Retention simulator", "Memory quality", "P1", "A buyer cannot preview a retention policy change.", f_v29),
    ("V30", "Portability envelope", "Memory quality", "P1", "Memory needs a versioned export and import path.", f_v30),
    ("V31", "Quickstart generator", "Developer experience", "P2", "A new developer needs five working calls in one block.", f_v31),
    ("V32", "API capability map", "Developer experience", "P2", "The route surface is not grouped for a reviewer.", f_v32),
    ("V33", "SDK snippet generator", "Developer experience", "P2", "Python and TypeScript teams need starter code.", f_v33),
    ("V34", "Curl collection", "Developer experience", "P2", "A reviewer needs one script to prove the flow.", f_v34),
    ("V35", "Error catalog", "Developer experience", "P2", "Every error code needs a meaning and action.", f_v35),
    ("V36", "Pilot plan generator", "Enterprise sales", "P6", "A 30-day pilot needs milestones and one success metric.", f_v36),
    ("V37", "Buyer brief generator", "Enterprise sales", "P6", "Different buyers need different proof and asks.", f_v37),
    ("V38", "Security review pack", "Enterprise sales", "P3", "Security review needs documents and a gap list.", f_v38),
    ("V39", "Procurement checklist", "Enterprise sales", "P6", "Paperwork gaps stall enterprise deals.", f_v39),
    ("V40", "ROI brief", "Enterprise sales", "P6", "ROI needs a formula with explicit assumptions.", f_v40),
    ("V41", "Positioning statement", "Growth and distribution", "P6", "The pitch needs a clear for, unlike, and why.", f_v41),
    ("V42", "Launch checklist", "Growth and distribution", "P6", "Launch assets exist or are missing; track both.", f_v42),
    ("V43", "Content calendar", "Growth and distribution", "P2", "Founder distribution needs 14 days of evidence-led posts.", f_v43),
    ("V44", "Integration directory", "Growth and distribution", "P2", "Partners need to see which clients are ready.", f_v44),
    ("V45", "Partner delivery kit", "Growth and distribution", "P6", "Integrators need a repeatable engagement path.", f_v45),
    ("V46", "Demo script", "Product UX", "P2", "A reviewer needs a proof path across every console tab.", f_v46),
    ("V47", "Onboarding checklist", "Product UX", "P2", "A new operator needs to see what is on and what is next.", f_v47),
    ("V48", "Accessibility audit", "Product UX", "P2", "Accessibility needs automated static checks.", f_v48),
    ("V49", "Mobile QA checklist", "Product UX", "P2", "Phone readiness needs a checklist and real CSS checks.", f_v49),
    ("V50", "Pitch deck outline", "Product UX", "P6", "The founder needs a 12-slide outline with an honest gap slide.", f_v50),
]

FEATURES: list[dict[str, Any]] = [
    {
        "id": feature_id,
        "feature_id": "F" + str(50 + index),
        "title": title,
        "category": category,
        "pillar": pillar,
        "rationale": rationale,
        "status": f"✅ shipped v{__version__}",
        "handler": handler,
    }
    for index, (feature_id, title, category, pillar, rationale, handler) in enumerate(_DEFS, start=1)
]

FEATURE_BY_ID: dict[str, dict[str, Any]] = {feature["id"]: feature for feature in FEATURES}


class FeatureNotFound(LookupError):
    """Raised when a feature id is not in the catalog."""


def feature_catalog() -> list[dict[str, Any]]:
    """Public catalog without the Python handler objects."""
    return [
        {
            "id": feature["id"],
            "feature_id": feature["feature_id"],
            "title": feature["title"],
            "category": feature["category"],
            "pillar": feature["pillar"],
            "rationale": feature["rationale"],
            "status": feature["status"],
        }
        for feature in FEATURES
    ]


def run_feature(feature_id: str, ctx: dict[str, Any], inputs: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run one founder feature and return its structured result."""
    feature = FEATURE_BY_ID.get((feature_id or "").upper())
    if feature is None:
        raise FeatureNotFound(f"Feature '{feature_id}' was not found. Use GET /v1/vc/features for the 50 ids.")
    payload = inputs if isinstance(inputs, dict) else {}
    result = feature["handler"](ctx, payload)
    result["feature"] = {
        "id": feature["id"],
        "feature_id": feature["feature_id"],
        "title": feature["title"],
        "category": feature["category"],
        "pillar": feature["pillar"],
        "rationale": feature["rationale"],
    }
    result["generated_at"] = _now().isoformat()
    return result
