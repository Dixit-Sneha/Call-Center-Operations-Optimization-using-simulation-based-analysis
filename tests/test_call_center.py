"""Unit and regression tests for call center M/M/s discrete-event simulation."""

from pathlib import Path

from src.call_center_sim import (
    evaluate_staffing_costs,
    simulate_mm_s,
    simulate_with_abandonment,
    simulate_with_breaks,
)
from src.cli import run_analysis


def test_overloaded_single_agent_exceeds_stable_staffing():
    s1 = simulate_mm_s(agents=1, seed=42)
    s6 = simulate_mm_s(agents=6, seed=42)
    assert s1.traffic_intensity > 1.0
    assert s1.mean_wait_min > s6.mean_wait_min * 5
    assert s6.all_calls_within_sla_pct >= 90.0


def test_abandonment_decreases_as_agents_increase():
    r1 = simulate_with_abandonment(agents=1, seed=42)
    r3 = simulate_with_abandonment(agents=3, seed=42)
    r6 = simulate_with_abandonment(agents=6, seed=42)
    assert r1.abandon_rate_pct > r3.abandon_rate_pct >= r6.abandon_rate_pct
    assert r1.effective_sla_pct < r6.effective_sla_pct


def test_adjusted_cost_avoids_naive_single_agent_trap():
    rows = evaluate_staffing_costs(agent_range=range(1, 7), seed=42)
    naive_best = min(rows, key=lambda r: r.naive_cost).agents
    adjusted_best = min(rows, key=lambda r: r.total_operational_cost).agents
    assert naive_best == 1
    assert adjusted_best >= 4


def test_break_increases_or_matches_wait():
    base = simulate_mm_s(agents=3, seed=42)
    with_break_mean, _ = simulate_with_breaks(agents=3, seed=42)
    assert with_break_mean >= base.mean_wait_min


def test_cli_generates_summary_and_visuals(tmp_path: Path):
    out_dir = tmp_path / "outputs"
    vis_dir = tmp_path / "visuals"
    summary = run_analysis(out_dir, vis_dir, seed=42)
    assert (out_dir / "simulation_summary.json").exists()
    assert (vis_dir / "staffing_sla_abandonment.png").exists()
    assert (vis_dir / "shift_surge_and_cost.png").exists()
    assert (vis_dir / "variability_30day.png").exists()
    assert summary["optimal_adjusted_agents"] >= 4
