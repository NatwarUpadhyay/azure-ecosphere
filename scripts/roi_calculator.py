#!/usr/bin/env python3
"""ROI calculator for an Ecosphere deployment (illustrative model, not a quote).

Every number below is an INPUT you supply. The script only does the arithmetic
and prints the formulas. The defaults are round placeholders, not measured
facts and not vendor prices. Replace every input with data from your invoice,
payroll, ticket system, or pilot before you show a number to a buyer.

Run:
    python scripts/roi_calculator.py --help
    python scripts/roi_calculator.py --users 200 --turns-per-user-day 3 \\
        --price-per-million-input-tokens 3.0 --hours-saved-per-month 40 \\
        --engineer-hourly-cost 85 --platform-fee-monthly 2500 \\
        --run-cost-monthly 600 --deployment-cost 15000 2>/dev/null
"""

from __future__ import annotations

import argparse
import json

DISCLAIMER = (
    "ILLUSTRATIVE MODEL: every value is an input assumption, not a measured fact or a price quote. "
    "Replace inputs with pilot data before sharing."
)

FORMULAS = {
    "turns_per_month": "users * turns_per_user_day * days_per_month",
    "model_savings": "turns_per_month * (tokens_without - tokens_with) / 1_000_000 * price_per_million_input_tokens",
    "time_savings": "hours_saved_per_month * loaded_hourly_cost",
    "audit_savings": "audit_hours_saved_per_month * audit_hourly_cost",
    "maintenance_savings": "engineer_hours_saved_per_month * engineer_hourly_cost",
    "rightsizing_savings": "monthly_azure_spend * rightsizing_reduction",
    "one_time_build_avoided": "build_weeks_avoided * 40 * engineer_hourly_cost",
    "monthly_benefit": "model + time + audit + maintenance + rightsizing savings",
    "monthly_net": "monthly_benefit - (platform_fee_monthly + run_cost_monthly)",
    "annual_net": "12 * monthly_net + one_time_build_avoided",
    "annual_investment": "deployment_cost + 12 * (platform_fee_monthly + run_cost_monthly)",
    "roi_percent_12m": "annual_net / annual_investment * 100 (n/a when investment is 0)",
    "payback_months": "deployment_cost / monthly_net (n/a when monthly_net <= 0)",
    "cost_per_1000_turns": "(platform_fee_monthly + run_cost_monthly) / turns_per_month * 1000",
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Illustrative ROI model for Ecosphere. All inputs are assumptions you supply.",
        epilog=DISCLAIMER,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    # Volume
    p.add_argument("--users", type=float, default=200.0, help="active agent users (default 200)")
    p.add_argument("--turns-per-user-day", type=float, default=3.0, help="turns per active user per day (default 3)")
    p.add_argument("--days-per-month", type=float, default=21.0, help="working days per month (default 21)")
    # Lever 1: tokens saved by context engineering
    p.add_argument("--tokens-per-turn-without", type=float, default=12000.0, help="prompt tokens per turn without memory/context engineering (default 12000)")
    p.add_argument("--tokens-per-turn-with", type=float, default=4000.0, help="prompt tokens per turn with memory + context packet (default 4000)")
    p.add_argument("--price-per-million-input-tokens", type=float, default=0.0, help="your model input token price per 1M tokens, USD (default 0 = lever off)")
    # Lever 2: human time saved
    p.add_argument("--hours-saved-per-month", type=float, default=40.0, help="staff hours saved per month by faster answers (default 40)")
    p.add_argument("--loaded-hourly-cost", type=float, default=45.0, help="loaded hourly cost of a staff user, USD (default 45)")
    # Lever 3: audit and compliance prep
    p.add_argument("--audit-hours-saved-per-month", type=float, default=6.0, help="audit/compliance prep hours saved per month (default 6)")
    p.add_argument("--audit-hourly-cost", type=float, default=60.0, help="loaded hourly cost for audit work, USD (default 60)")
    # Lever 4: engineering build and maintenance avoided
    p.add_argument("--build-weeks-avoided", type=float, default=8.0, help="one-time engineer-weeks avoided by not building memory/audit glue (default 8)")
    p.add_argument("--engineer-hours-saved-per-month", type=float, default=16.0, help="engineer hours saved per month on maintenance (default 16)")
    p.add_argument("--engineer-hourly-cost", type=float, default=85.0, help="loaded engineer hourly cost, USD (default 85)")
    # Lever 5: cloud right-sizing from plans
    p.add_argument("--monthly-azure-spend", type=float, default=0.0, help="current monthly Azure spend in scope, USD (default 0 = lever off)")
    p.add_argument("--rightsizing-reduction", type=float, default=0.15, help="share of spend removed by right-sized plans (default 0.15)")
    # Cost side
    p.add_argument("--platform-fee-monthly", type=float, default=0.0, help="monthly platform or subscription fee, USD (default 0)")
    p.add_argument("--run-cost-monthly", type=float, default=0.0, help="monthly Azure run cost of the stack, USD (default 0)")
    p.add_argument("--deployment-cost", type=float, default=0.0, help="one-time deployment and integration cost, USD (default 0)")
    p.add_argument("--json", action="store_true", help="print JSON instead of a table")
    return p


def compute(args: argparse.Namespace) -> dict:
    """Return the ROI model for the given inputs. Pure arithmetic, no network, no clock."""
    turns = args.users * args.turns_per_user_day * args.days_per_month
    tokens_saved = max(0.0, args.tokens_per_turn_without - args.tokens_per_turn_with) * turns
    model_savings = tokens_saved / 1_000_000 * max(0.0, args.price_per_million_input_tokens)
    time_savings = max(0.0, args.hours_saved_per_month) * max(0.0, args.loaded_hourly_cost)
    audit_savings = max(0.0, args.audit_hours_saved_per_month) * max(0.0, args.audit_hourly_cost)
    maintenance_savings = max(0.0, args.engineer_hours_saved_per_month) * max(0.0, args.engineer_hourly_cost)
    rightsizing_savings = max(0.0, args.monthly_azure_spend) * max(0.0, args.rightsizing_reduction)
    one_time_build_avoided = max(0.0, args.build_weeks_avoided) * 40.0 * max(0.0, args.engineer_hourly_cost)

    monthly_benefit = model_savings + time_savings + audit_savings + maintenance_savings + rightsizing_savings
    monthly_cost = max(0.0, args.platform_fee_monthly) + max(0.0, args.run_cost_monthly)
    monthly_net = monthly_benefit - monthly_cost
    annual_net = 12.0 * monthly_net + one_time_build_avoided
    annual_investment = max(0.0, args.deployment_cost) + 12.0 * monthly_cost

    roi = (annual_net / annual_investment * 100.0) if annual_investment > 0 else None
    payback = (max(0.0, args.deployment_cost) / monthly_net) if monthly_net > 0 and args.deployment_cost > 0 else (0.0 if monthly_net > 0 and args.deployment_cost == 0 else None)
    cost_per_1000 = (monthly_cost / turns * 1000.0) if turns > 0 else None

    return {
        "disclaimer": DISCLAIMER,
        "turns_per_month": turns,
        "tokens_saved_per_month": tokens_saved,
        "levers_monthly_usd": {
            "model_tokens": round(model_savings, 2),
            "staff_time": round(time_savings, 2),
            "audit_prep": round(audit_savings, 2),
            "engineering_maintenance": round(maintenance_savings, 2),
            "cloud_rightsizing": round(rightsizing_savings, 2),
        },
        "one_time_build_avoided_usd": round(one_time_build_avoided, 2),
        "monthly_benefit_usd": round(monthly_benefit, 2),
        "monthly_cost_usd": round(monthly_cost, 2),
        "monthly_net_usd": round(monthly_net, 2),
        "annual_net_usd": round(annual_net, 2),
        "annual_investment_usd": round(annual_investment, 2),
        "roi_percent_12m": round(roi, 1) if roi is not None else None,
        "payback_months": round(payback, 1) if payback is not None else None,
        "cost_per_1000_turns_usd": round(cost_per_1000, 2) if cost_per_1000 is not None else None,
        "formulas": FORMULAS,
    }


def render(result: dict) -> str:
    def usd(value: float | None) -> str:
        return "n/a" if value is None else f"${value:,.2f}"

    def num(value: float | None, suffix: str = "") -> str:
        return "n/a" if value is None else f"{value:,.1f}{suffix}"

    levers = result["levers_monthly_usd"]
    lines = [
        DISCLAIMER,
        "",
        "Monthly value levers (USD)          Formula inputs you supplied",
        "----------------------------------- ---------------------------",
        f"  Model tokens saved              {usd(levers['model_tokens']):>12}   {result['turns_per_month']:,.0f} turns/month, {result['tokens_saved_per_month']:,.0f} tokens saved",
        f"  Staff time saved                {usd(levers['staff_time']):>12}",
        f"  Audit prep saved                {usd(levers['audit_prep']):>12}",
        f"  Engineering maintenance saved   {usd(levers['engineering_maintenance']):>12}",
        f"  Cloud right-sizing              {usd(levers['cloud_rightsizing']):>12}",
        f"  Total monthly benefit           {usd(result['monthly_benefit_usd']):>12}",
        f"  Monthly cost (platform + Azure) {usd(result['monthly_cost_usd']):>12}",
        f"  Monthly net benefit             {usd(result['monthly_net_usd']):>12}",
        "",
        f"One-time build avoided (engineer-weeks): {usd(result['one_time_build_avoided_usd'])}",
        f"Annual net (12 months + one-time):       {usd(result['annual_net_usd'])}",
        f"Annual investment (costs + deploy):      {usd(result['annual_investment_usd'])}",
        f"12-month ROI:                            {num(result['roi_percent_12m'], '%')}",
        f"Payback period:                          {num(result['payback_months'], ' months')}",
        f"Cost per 1,000 turns (cost side):        {usd(result['cost_per_1000_turns_usd'])}",
        "",
        "Formulas:",
    ]
    lines += [f"  {name} = {formula}" for name, formula in result["formulas"].items()]
    lines += ["", "Next step: measure the inputs in a 30-day pilot (docs/roi-model.md) before you quote any number."]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    result = compute(args)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(render(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
