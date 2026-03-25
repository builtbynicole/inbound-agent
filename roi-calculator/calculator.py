#!/usr/bin/env python3
"""Run the inbound triage ROI calculator from benchmark defaults plus optional overrides."""

from __future__ import annotations

import argparse
import json
from copy import deepcopy
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DEFAULTS_PATH = ROOT / "defaults.json"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def merge(base: dict, override: dict) -> dict:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge(base[key], value)
        else:
            base[key] = value
    return base


def get_value(payload: dict, section: str, key: str) -> float:
    return payload[section][key]["value"]


def compute_results(payload: dict) -> dict:
    monthly_inbound = get_value(payload, "user_inputs", "monthly_inbound_volume")
    hot_lead_share = get_value(payload, "user_inputs", "hot_lead_share_pct")
    acv = get_value(payload, "user_inputs", "average_contract_value_usd")
    current_triage_minutes = get_value(payload, "user_inputs", "current_manual_triage_minutes")
    current_sla_rate = get_value(payload, "user_inputs", "current_hot_lead_sla_rate_pct")
    hourly_cost = get_value(payload, "user_inputs", "blended_fully_loaded_hourly_cost_usd")
    annual_system_cost = get_value(payload, "user_inputs", "annual_system_cost_usd")
    one_time_implementation_cost = get_value(payload, "user_inputs", "one_time_implementation_cost_usd")
    agent_triage_minutes = get_value(payload, "agent_inputs", "agent_average_triage_minutes")
    agent_sla_rate = get_value(payload, "agent_inputs", "agent_hot_lead_sla_rate_pct")
    sla_realization = get_value(payload, "internal_assumptions", "sla_realization_pct")
    high_intent_meeting_rate = get_value(payload, "internal_assumptions", "high_intent_meeting_rate_pct")
    meeting_to_opportunity = get_value(payload, "internal_assumptions", "meeting_to_opportunity_rate_pct")
    opportunity_to_close = get_value(payload, "internal_assumptions", "opportunity_to_close_rate_pct")

    monthly_hot_leads = monthly_inbound * hot_lead_share
    additional_hot_leads_hit_sla = monthly_hot_leads * max(agent_sla_rate - current_sla_rate, 0)
    monthly_extra_meetings = additional_hot_leads_hit_sla * sla_realization * high_intent_meeting_rate
    monthly_extra_opportunities = monthly_extra_meetings * meeting_to_opportunity
    monthly_extra_closed_won = monthly_extra_opportunities * opportunity_to_close

    annual_incremental_pipeline = monthly_extra_opportunities * acv * 12
    annual_incremental_revenue = monthly_extra_closed_won * acv * 12

    monthly_hours_saved = monthly_inbound * max(current_triage_minutes - agent_triage_minutes, 0) / 60
    annual_labor_savings = monthly_hours_saved * hourly_cost * 12

    annual_total_benefit = annual_incremental_revenue + annual_labor_savings
    annual_run_cost = annual_system_cost
    first_year_cost = annual_system_cost + one_time_implementation_cost
    annual_net_benefit = annual_total_benefit - annual_system_cost
    first_year_net_benefit = annual_total_benefit - first_year_cost
    first_year_roi_pct = (first_year_net_benefit / first_year_cost * 100) if first_year_cost else 0
    payback_months = (first_year_cost / (annual_net_benefit / 12)) if annual_net_benefit > 0 else None

    return {
        "monthly_hot_leads": monthly_hot_leads,
        "additional_hot_leads_hit_sla": additional_hot_leads_hit_sla,
        "monthly_extra_meetings": monthly_extra_meetings,
        "monthly_extra_opportunities": monthly_extra_opportunities,
        "monthly_extra_closed_won": monthly_extra_closed_won,
        "annual_incremental_pipeline_usd": annual_incremental_pipeline,
        "annual_incremental_revenue_usd": annual_incremental_revenue,
        "monthly_hours_saved": monthly_hours_saved,
        "annual_labor_savings_usd": annual_labor_savings,
        "annual_total_benefit_usd": annual_total_benefit,
        "annual_run_cost_usd": annual_run_cost,
        "first_year_cost_usd": first_year_cost,
        "annual_net_benefit_usd": annual_net_benefit,
        "first_year_net_benefit_usd": first_year_net_benefit,
        "first_year_roi_pct": first_year_roi_pct,
        "payback_months": payback_months,
    }


def format_currency(value: float) -> str:
    return f"${value:,.0f}"


def format_ratio(value: float) -> str:
    return f"{value * 100:.1f}%"


def print_summary(payload: dict, results: dict) -> None:
    print("Inbound Triage ROI Calculator")
    print("=" * 28)
    print(f"Segment: {payload['metadata']['segment']}")
    print()
    print("User inputs")
    print("-" * 11)
    print(f"Monthly inbound volume: {get_value(payload, 'user_inputs', 'monthly_inbound_volume'):.0f}")
    print(f"Hot lead share: {format_ratio(get_value(payload, 'user_inputs', 'hot_lead_share_pct'))}")
    print(f"Current SLA hit rate: {format_ratio(get_value(payload, 'user_inputs', 'current_hot_lead_sla_rate_pct'))}")
    print(f"Agent SLA hit rate: {format_ratio(get_value(payload, 'agent_inputs', 'agent_hot_lead_sla_rate_pct'))}")
    print(f"Current triage minutes: {get_value(payload, 'user_inputs', 'current_manual_triage_minutes'):.1f}")
    print(f"Agent triage minutes: {get_value(payload, 'agent_inputs', 'agent_average_triage_minutes'):.1f}")
    print(f"Average contract value: {format_currency(get_value(payload, 'user_inputs', 'average_contract_value_usd'))}")
    print(f"Annual system cost: {format_currency(get_value(payload, 'user_inputs', 'annual_system_cost_usd'))}")
    print()
    print("Outputs")
    print("-" * 7)
    print(f"Additional hot leads hit SLA monthly: {results['additional_hot_leads_hit_sla']:.1f}")
    print(f"Monthly hours saved: {results['monthly_hours_saved']:.1f}")
    print(f"Annual labor savings: {format_currency(results['annual_labor_savings_usd'])}")
    print(f"Monthly extra meetings: {results['monthly_extra_meetings']:.1f}")
    print(f"Monthly extra opportunities: {results['monthly_extra_opportunities']:.1f}")
    print(f"Monthly extra closed-won: {results['monthly_extra_closed_won']:.1f}")
    print(f"Annual incremental pipeline: {format_currency(results['annual_incremental_pipeline_usd'])}")
    print(f"Annual incremental revenue: {format_currency(results['annual_incremental_revenue_usd'])}")
    print(f"Annual total benefit: {format_currency(results['annual_total_benefit_usd'])}")
    print(f"Annual run cost: {format_currency(results['annual_run_cost_usd'])}")
    print(f"First-year cost: {format_currency(results['first_year_cost_usd'])}")
    print(f"First-year net benefit: {format_currency(results['first_year_net_benefit_usd'])}")
    print(f"First-year ROI: {results['first_year_roi_pct']:.1f}%")
    payback = f"{results['payback_months']:.1f} months" if results["payback_months"] is not None else "No payback"
    print(f"Payback: {payback}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--defaults", default=str(DEFAULTS_PATH))
    parser.add_argument("--overrides", help="Optional JSON file containing values to merge on top of defaults.")
    parser.add_argument("--json", action="store_true", help="Emit the merged payload and computed results as JSON.")
    args = parser.parse_args()

    payload = load_json(Path(args.defaults))
    if args.overrides:
        payload = merge(deepcopy(payload), load_json(Path(args.overrides)))

    results = compute_results(payload)

    if args.json:
        print(json.dumps({"inputs": payload, "results": results}, indent=2))
        return

    print_summary(payload, results)


if __name__ == "__main__":
    main()
