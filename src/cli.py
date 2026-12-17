"""CLI entrypoint generating reproducible call center simulation KPIs and charts."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.call_center_sim import (
    evaluate_staffing_costs,
    simulate_mm_s,
    simulate_multi_day,
    simulate_time_varying,
    simulate_with_abandonment,
    simulate_with_breaks,
)


def run_analysis(out_dir: Path, visuals_dir: Path, seed: int = 42) -> dict:
    """Execute full queueing, abandonment, surge, break, cost, and multi-day analysis."""
    out_dir.mkdir(parents=True, exist_ok=True)
    visuals_dir.mkdir(parents=True, exist_ok=True)

    agent_levels = range(1, 8)
    mm_s_rows = [simulate_mm_s(agents=s, seed=seed) for s in agent_levels]
    ab_rows = [simulate_with_abandonment(agents=s, seed=seed) for s in agent_levels]
    cost_rows = evaluate_staffing_costs(agent_range=agent_levels, seed=seed)

    surge_periods = [(0.0, 2.0, 30.0), (2.0, 6.0, 20.0), (6.0, 8.0, 40.0)]
    surge_by_agents = [
        {
            "agents": s,
            "mean_wait_min": simulate_time_varying(agents=s, periods=surge_periods, seed=seed)[0],
            "p95_wait_min": simulate_time_varying(agents=s, periods=surge_periods, seed=seed)[1],
        }
        for s in range(3, 8)
    ]

    break_no = simulate_mm_s(agents=4, seed=seed)
    break_yes = simulate_with_breaks(agents=4, seed=seed)

    # Optimal staffing level minimizing abandonment-adjusted total cost
    optimal_cost = min(cost_rows, key=lambda r: r.total_operational_cost)
    multi_day = simulate_multi_day(days=30, agents=optimal_cost.agents, base_seed=seed)

    # Figure 1: Staffing vs Wait Time, Abandonment, and Effective SLA
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), dpi=150)
    agents_x = [r.agents for r in ab_rows]

    axes[0].plot(agents_x, [r.mean_wait_min for r in mm_s_rows], "o-", color="#171715", label="No Abandon")
    axes[0].plot(agents_x, [r.served_mean_wait_min for r in ab_rows], "s--", color="#a8432a", label="With Abandon")
    axes[0].set_title("Mean Wait Time vs. Agents")
    axes[0].set_xlabel("Staffed Agents")
    axes[0].set_ylabel("Mean Wait (min)")
    axes[0].grid(alpha=0.25)
    axes[0].legend(fontsize=8)

    axes[1].plot(agents_x, [r.abandon_rate_pct for r in ab_rows], "^-", color="#a8432a")
    axes[1].set_title("Caller Abandonment Rate (5-min Patience)")
    axes[1].set_xlabel("Staffed Agents")
    axes[1].set_ylabel("Abandonment (%)")
    axes[1].grid(alpha=0.25)

    axes[2].plot(agents_x, [r.effective_sla_pct for r in ab_rows], "d-", color="#2563eb", label="Actual SLA (All Arrivals)")
    axes[2].axhline(95.0, color="#6b7280", linestyle="--", label="95% SLA Target")
    axes[2].set_title("Effective SLA Attainment (<= 5 min)")
    axes[2].set_xlabel("Staffed Agents")
    axes[2].set_ylabel("SLA Compliance (%)")
    axes[2].grid(alpha=0.25)
    axes[2].legend(fontsize=8)

    fig.tight_layout()
    fig.savefig(visuals_dir / "staffing_sla_abandonment.png", bbox_inches="tight")
    plt.close(fig)

    # Figure 2: Cost Model Comparison (Naive vs Abandonment-Penalized) & Shift Surge Wait
    fig2, axes2 = plt.subplots(1, 2, figsize=(11.5, 4.3), dpi=150)
    axes2[0].plot([r.agents for r in cost_rows], [r.total_operational_cost for r in cost_rows], "o-", color="#a8432a", label="Adjusted Cost ($15/abandon)")
    axes2[0].plot([r.agents for r in cost_rows], [r.naive_cost for r in cost_rows], "s--", color="#6b7280", label="Naive Cost (Wages + Served Wait)")
    axes2[0].scatter([optimal_cost.agents], [optimal_cost.total_operational_cost], color="#171715", zorder=5, label=f"Optimal Adjusted = {optimal_cost.agents}")
    axes2[0].set_title("Staffing Cost vs. Abandonment Penalty")
    axes2[0].set_xlabel("Staffed Agents")
    axes2[0].set_ylabel("Daily Cost (USD)")
    axes2[0].grid(alpha=0.25)
    axes2[0].legend(fontsize=8)

    axes2[1].bar([str(r["agents"]) for r in surge_by_agents], [r["p95_wait_min"] for r in surge_by_agents], color="#171715", alpha=0.85)
    axes2[1].axhline(5.0, color="#a8432a", linestyle="--", label="5-min SLA Target")
    axes2[1].set_title("Time-Varying Shift Surge (Peak 40 calls/hr) P95 Wait")
    axes2[1].set_xlabel("Staffed Agents")
    axes2[1].set_ylabel("95th-Percentile Wait (min)")
    axes2[1].grid(axis="y", alpha=0.25)
    axes2[1].legend(fontsize=8)

    fig2.tight_layout()
    fig2.savefig(visuals_dir / "shift_surge_and_cost.png", bbox_inches="tight")
    plt.close(fig2)

    # Figure 3: 30-Day Sensitivity Analysis at Optimal Staffing Level
    df_30 = pd.DataFrame(multi_day)
    fig3, axes3 = plt.subplots(1, 2, figsize=(11.5, 4.0), dpi=150)
    axes3[0].plot(df_30["day"], df_30["effective_sla_pct"], "o-", color="#171715")
    axes3[0].axhline(95.0, color="#a8432a", linestyle="--", label="95% Target")
    axes3[0].set_title(f"30-Day Daily SLA Variability ({optimal_cost.agents} Agents)")
    axes3[0].set_xlabel("Simulated Day")
    axes3[0].set_ylabel("Effective SLA (%)")
    axes3[0].grid(alpha=0.25)
    axes3[0].legend(fontsize=8)

    axes3[1].hist(df_30["abandon_rate_pct"], bins=10, color="#a8432a", edgecolor="white")
    axes3[1].set_title(f"30-Day Abandonment Distribution ({optimal_cost.agents} Agents)")
    axes3[1].set_xlabel("Abandonment Rate (%)")
    axes3[1].set_ylabel("Days Count")
    axes3[1].grid(axis="y", alpha=0.25)

    fig3.tight_layout()
    fig3.savefig(visuals_dir / "variability_30day.png", bbox_inches="tight")
    plt.close(fig3)

    summary = {
        "parameters": {
            "arrival_rate_per_hr": 20.0,
            "service_rate_per_agent_hr": 5.0,
            "shift_hours": 8.0,
            "patience_min": 5.0,
            "hourly_wage_usd": 20.0,
            "wait_cost_per_min_usd": 0.50,
            "abandon_penalty_usd": 15.0,
            "seed": seed,
        },
        "no_abandonment_queue": [
            {
                "agents": r.agents,
                "traffic_intensity": round(r.traffic_intensity, 3),
                "total_calls": r.total_calls,
                "mean_wait_min": round(r.mean_wait_min, 2),
                "p95_wait_min": round(r.p95_wait_min, 2),
                "sla_within_5m_pct": round(r.all_calls_within_sla_pct, 2),
            }
            for r in mm_s_rows
        ],
        "with_abandonment": [
            {
                "agents": r.agents,
                "total_calls": r.total_calls,
                "served_calls": r.served_calls,
                "abandoned_calls": r.abandoned_calls,
                "abandon_rate_pct": round(r.abandon_rate_pct, 2),
                "served_mean_wait_min": round(r.served_mean_wait_min, 2),
                "effective_sla_pct": round(r.effective_sla_pct, 2),
            }
            for r in ab_rows
        ],
        "cost_analysis": [
            {
                "agents": c.agents,
                "staff_cost": round(c.staff_cost, 2),
                "served_wait_cost": round(c.served_wait_cost, 2),
                "abandon_cost": round(c.abandon_cost, 2),
                "naive_cost": round(c.naive_cost, 2),
                "total_operational_cost": round(c.total_operational_cost, 2),
            }
            for c in cost_rows
        ],
        "optimal_adjusted_agents": optimal_cost.agents,
        "optimal_adjusted_cost_usd": round(optimal_cost.total_operational_cost, 2),
        "break_impact_4_agents": {
            "baseline_mean_wait_min": round(break_no.mean_wait_min, 2),
            "with_15min_break_mean_wait_min": round(break_yes[0], 2),
            "with_15min_break_p95_wait_min": round(break_yes[1], 2),
        },
        "multi_day_30d_summary": {
            "agents": optimal_cost.agents,
            "mean_sla_pct": round(float(df_30["effective_sla_pct"].mean()), 2),
            "min_sla_pct": round(float(df_30["effective_sla_pct"].min()), 2),
            "mean_abandon_pct": round(float(df_30["abandon_rate_pct"].mean()), 2),
        },
    }

    (out_dir / "simulation_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    summary = run_analysis(root / "outputs", root / "visuals", seed=42)
    print(f"Optimal cost-adjusted staffing level: {summary['optimal_adjusted_agents']} agents "
          f"(${summary['optimal_adjusted_cost_usd']:.2f})")
    print(f"30-day mean effective SLA: {summary['multi_day_30d_summary']['mean_sla_pct']}%")


if __name__ == "__main__":
    main()
