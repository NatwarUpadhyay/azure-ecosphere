"""Tests for the illustrative ROI calculator (scripts/roi_calculator.py)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("roi_calculator", ROOT / "scripts" / "roi_calculator.py")
roi = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(roi)


def args(**overrides):
    base = {
        "users": 100.0,
        "turns_per_user_day": 2.0,
        "days_per_month": 10.0,
        "tokens_per_turn_without": 10000.0,
        "tokens_per_turn_with": 4000.0,
        "price_per_million_input_tokens": 5.0,
        "hours_saved_per_month": 20.0,
        "loaded_hourly_cost": 50.0,
        "audit_hours_saved_per_month": 2.0,
        "audit_hourly_cost": 60.0,
        "build_weeks_avoided": 2.0,
        "engineer_hours_saved_per_month": 10.0,
        "engineer_hourly_cost": 100.0,
        "monthly_azure_spend": 0.0,
        "rightsizing_reduction": 0.15,
        "platform_fee_monthly": 0.0,
        "run_cost_monthly": 0.0,
        "deployment_cost": 0.0,
        "json": False,
    }
    base.update(overrides)
    return type("Args", (), base)()


def test_turn_and_token_savings_formula():
    result = roi.compute(args())
    # turns = 100 * 2 * 10 = 2000; tokens saved = 2000 * 6000 = 12,000,000; at $5/1M = $60
    assert result["turns_per_month"] == 2000.0
    assert result["tokens_saved_per_month"] == 12_000_000.0
    assert result["levers_monthly_usd"]["model_tokens"] == 60.0


def test_time_audit_and_maintenance_levers():
    result = roi.compute(args())
    assert result["levers_monthly_usd"]["staff_time"] == 1000.0  # 20 h * $50
    assert result["levers_monthly_usd"]["audit_prep"] == 120.0  # 2 h * $60
    assert result["levers_monthly_usd"]["engineering_maintenance"] == 1000.0  # 10 h * $100
    assert result["levers_monthly_usd"]["cloud_rightsizing"] == 0.0  # spend is 0
    assert result["monthly_benefit_usd"] == 2180.0
    assert result["one_time_build_avoided_usd"] == 8000.0  # 2 weeks * 40 h * $100


def test_rightsizing_lever_and_cost_side():
    result = roi.compute(args(monthly_azure_spend=10000.0, platform_fee_monthly=2000.0, run_cost_monthly=500.0, deployment_cost=6000.0))
    assert result["levers_monthly_usd"]["cloud_rightsizing"] == 1500.0
    assert result["monthly_cost_usd"] == 2500.0
    net = 2180.0 + 1500.0 - 2500.0
    assert result["monthly_net_usd"] == net
    assert result["annual_net_usd"] == round(12 * net + 8000.0, 2)
    assert result["annual_investment_usd"] == 6000.0 + 12 * 2500.0
    assert result["roi_percent_12m"] == round((12 * net + 8000.0) / (6000.0 + 30000.0) * 100, 1)
    assert result["payback_months"] == round(6000.0 / net, 1)
    assert result["cost_per_1000_turns_usd"] == round(2500.0 / 2000.0 * 1000.0, 2)


def test_zero_cost_has_no_roi_or_payback_and_no_divide_by_zero():
    result = roi.compute(args(price_per_million_input_tokens=0.0, hours_saved_per_month=0.0, audit_hours_saved_per_month=0.0,
                              engineer_hours_saved_per_month=0.0, build_weeks_avoided=0.0))
    assert result["monthly_benefit_usd"] == 0.0
    assert result["monthly_net_usd"] == 0.0
    assert result["roi_percent_12m"] is None
    assert result["payback_months"] is None
    assert result["cost_per_1000_turns_usd"] == 0.0  # cost side is zero, so cost per 1,000 turns is $0


def test_net_negative_gives_no_payback():
    result = roi.compute(args(platform_fee_monthly=5000.0, run_cost_monthly=500.0, deployment_cost=1000.0))
    assert result["monthly_net_usd"] < 0
    assert result["roi_percent_12m"] < 0
    assert result["payback_months"] is None


def test_negative_inputs_are_clamped_not_credited():
    result = roi.compute(args(hours_saved_per_month=-100.0, tokens_per_turn_with=50000.0, monthly_azure_spend=-50.0,
                              platform_fee_monthly=-100.0))
    assert result["levers_monthly_usd"]["staff_time"] == 0.0
    assert result["tokens_saved_per_month"] == 0.0
    assert result["levers_monthly_usd"]["cloud_rightsizing"] == 0.0
    assert result["monthly_cost_usd"] == 0.0


def test_cli_json_and_table_output(capsys):
    assert roi.main(["--json", "--users", "10", "--price-per-million-input-tokens", "2"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["turns_per_month"] == 10 * 3 * 21
    assert "ILLUSTRATIVE MODEL" in payload["disclaimer"]
    assert "roi_percent_12m" in payload
    assert "formulas" in payload
    assert roi.main(["--users", "10"]) == 0
    table = capsys.readouterr().out
    assert "ILLUSTRATIVE MODEL" in table
    assert "Monthly net benefit" in table
    assert "Cost per 1,000 turns" in table


def test_parser_defaults_are_documented_as_assumptions():
    parser = roi.build_parser()
    defaults = parser.parse_args([])
    assert defaults.users == 200.0
    assert defaults.days_per_month == 21.0
    assert defaults.price_per_million_input_tokens == 0.0  # price lever is off by default
    assert defaults.platform_fee_monthly == 0.0
    help_text = parser.format_help()
    assert "Illustrative ROI model" in help_text
    assert "ILLUSTRATIVE" in help_text
