"""Discrete-event M/M/s queueing simulation for call center staffing and SLA planning."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class QueueSimulationResult:
    """Summary metrics for an M/M/s simulation without caller abandonment."""

    agents: int
    total_calls: int
    mean_wait_min: float
    p95_wait_min: float
    max_wait_min: float
    avg_system_size: float
    traffic_intensity: float
    all_calls_within_sla_pct: float


@dataclass(frozen=True)
class AbandonmentResult:
    """Summary metrics when impatient callers leave after exceeding patience."""

    agents: int
    total_calls: int
    served_calls: int
    abandoned_calls: int
    abandon_rate_pct: float
    served_mean_wait_min: float
    served_p95_wait_min: float
    effective_sla_pct: float
    avg_queue_len: float
    served_waits_min: np.ndarray


@dataclass(frozen=True)
class StaffingCostRow:
    """Breakdown of wages, served-wait cost, and abandonment penalty by agent count."""

    agents: int
    staff_cost: float
    served_wait_cost: float
    abandon_cost: float
    naive_cost: float
    total_operational_cost: float
    abandon_rate_pct: float
    effective_sla_pct: float


def _generate_poisson_arrivals(
    rng: np.random.Generator,
    arrival_rate_per_hr: float,
    shift_hours: float,
) -> np.ndarray:
    """Generate sorted Poisson event timestamps within [0, shift_hours)."""
    arrivals: list[float] = []
    t = 0.0
    while True:
        t += float(rng.exponential(1.0 / arrival_rate_per_hr))
        if t >= shift_hours:
            break
        arrivals.append(t)
    return np.array(arrivals, dtype=float)


def simulate_mm_s(
    agents: int,
    arrival_rate: float = 20.0,
    service_rate: float = 5.0,
    shift_hours: float = 8.0,
    sla_target_min: float = 5.0,
    seed: int = 1,
) -> QueueSimulationResult:
    """Simulate a standard FCFS M/M/s queue where all arrivals remain until served."""
    if agents < 1:
        raise ValueError("agents must be >= 1")
    rng = np.random.default_rng(seed)
    arrivals = _generate_poisson_arrivals(rng, arrival_rate, shift_hours)
    n_calls = len(arrivals)
    if n_calls == 0:
        return QueueSimulationResult(agents, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 100.0)

    services = rng.exponential(1.0 / service_rate, n_calls)
    next_free = np.zeros(agents, dtype=float)
    wait_hrs = np.zeros(n_calls, dtype=float)
    system_sizes = np.zeros(n_calls, dtype=float)
    departures: list[float] = []

    for idx, arrival_t in enumerate(arrivals):
        active_departures = [d for d in departures if d > arrival_t]
        departures = active_departures
        system_sizes[idx] = len(departures)

        server_idx = int(np.argmin(next_free))
        start_t = max(float(arrival_t), float(next_free[server_idx]))
        wait_hrs[idx] = start_t - float(arrival_t)
        finish_t = start_t + float(services[idx])
        next_free[server_idx] = finish_t
        departures.append(finish_t)

    waits_min = wait_hrs * 60.0
    within_sla = float(np.mean(waits_min <= sla_target_min) * 100.0)
    rho = arrival_rate / (agents * service_rate)

    return QueueSimulationResult(
        agents=agents,
        total_calls=n_calls,
        mean_wait_min=float(np.mean(waits_min)),
        p95_wait_min=float(np.percentile(waits_min, 95)),
        max_wait_min=float(np.max(waits_min)),
        avg_system_size=float(np.mean(system_sizes)),
        traffic_intensity=float(rho),
        all_calls_within_sla_pct=within_sla,
    )


def simulate_with_abandonment(
    agents: int,
    arrival_rate: float = 20.0,
    service_rate: float = 5.0,
    shift_hours: float = 8.0,
    patience_min: float = 5.0,
    seed: int = 1,
) -> AbandonmentResult:
    """Simulate an M/M/s queue where callers abandon if wait exceeds patience_min."""
    if agents < 1:
        raise ValueError("agents must be >= 1")
    rng = np.random.default_rng(seed)
    arrivals = _generate_poisson_arrivals(rng, arrival_rate, shift_hours)
    n_calls = len(arrivals)
    if n_calls == 0:
        return AbandonmentResult(
            agents, 0, 0, 0, 0.0, 0.0, 0.0, 100.0, 0.0, np.array([], dtype=float)
        )

    patience_hr = patience_min / 60.0
    services = rng.exponential(1.0 / service_rate, n_calls)
    next_free = np.zeros(agents, dtype=float)
    served_waits_hr: list[float] = []
    abandoned_calls = 0
    departures: list[float] = []
    queue_lengths: list[int] = []

    for idx, arrival_t in enumerate(arrivals):
        departures = [d for d in departures if d > arrival_t]
        queue_lengths.append(max(0, len(departures) - agents))

        server_idx = int(np.argmin(next_free))
        start_t = max(float(arrival_t), float(next_free[server_idx]))
        wait_hr = start_t - float(arrival_t)

        if wait_hr > patience_hr:
            abandoned_calls += 1
        else:
            served_waits_hr.append(wait_hr)
            finish_t = start_t + float(services[idx])
            next_free[server_idx] = finish_t
            departures.append(finish_t)

    served_waits_min = np.array(served_waits_hr, dtype=float) * 60.0
    served_count = len(served_waits_min)
    abandon_rate = (abandoned_calls / n_calls) * 100.0
    # True SLA compliance measures total arrivals served within threshold (excluding drops)
    effective_sla = (
        float(np.sum(served_waits_min <= patience_min) / n_calls * 100.0)
        if n_calls > 0
        else 100.0
    )

    return AbandonmentResult(
        agents=agents,
        total_calls=n_calls,
        served_calls=served_count,
        abandoned_calls=abandoned_calls,
        abandon_rate_pct=float(abandon_rate),
        served_mean_wait_min=float(np.mean(served_waits_min)) if served_count else 0.0,
        served_p95_wait_min=float(np.percentile(served_waits_min, 95)) if served_count else 0.0,
        effective_sla_pct=effective_sla,
        avg_queue_len=float(np.mean(queue_lengths)) if queue_lengths else 0.0,
        served_waits_min=served_waits_min,
    )


def simulate_time_varying(
    agents: int,
    periods: list[tuple[float, float, float]] | None = None,
    service_rate: float = 5.0,
    seed: int = 1,
) -> tuple[float, float, int]:
    """Simulate piecewise non-stationary arrival intensities across a shift."""
    if periods is None:
        periods = [(0.0, 2.0, 30.0), (2.0, 6.0, 20.0), (6.0, 8.0, 40.0)]
    rng = np.random.default_rng(seed)
    arrival_list: list[float] = []
    for start_hr, end_hr, rate in periods:
        t = start_hr
        while True:
            t += float(rng.exponential(1.0 / rate))
            if t >= end_hr:
                break
            arrival_list.append(t)

    arrivals = np.sort(np.array(arrival_list, dtype=float))
    n_calls = len(arrivals)
    if n_calls == 0:
        return 0.0, 0.0, 0

    services = rng.exponential(1.0 / service_rate, n_calls)
    next_free = np.zeros(agents, dtype=float)
    waits_hr = np.zeros(n_calls, dtype=float)
    for idx, arrival_t in enumerate(arrivals):
        server_idx = int(np.argmin(next_free))
        start_t = max(float(arrival_t), float(next_free[server_idx]))
        waits_hr[idx] = start_t - float(arrival_t)
        next_free[server_idx] = start_t + float(services[idx])

    waits_min = waits_hr * 60.0
    return float(np.mean(waits_min)), float(np.percentile(waits_min, 95)), n_calls


def simulate_with_breaks(
    agents: int,
    arrival_rate: float = 20.0,
    service_rate: float = 5.0,
    shift_hours: float = 8.0,
    break_start_hr: float = 3.0,
    break_duration_hr: float = 0.25,
    seed: int = 1,
) -> tuple[float, float]:
    """Simulate a single-agent staggered break window reducing live server capacity by one."""
    if agents < 2:
        raise ValueError("agents must be >= 2 when one agent steps off for a break")
    rng = np.random.default_rng(seed)
    arrivals = _generate_poisson_arrivals(rng, arrival_rate, shift_hours)
    n_calls = len(arrivals)
    if n_calls == 0:
        return 0.0, 0.0

    services = rng.exponential(1.0 / service_rate, n_calls)
    next_free = np.zeros(agents, dtype=float)
    waits_hr = np.zeros(n_calls, dtype=float)
    break_end = break_start_hr + break_duration_hr

    for idx, arrival_t in enumerate(arrivals):
        if break_start_hr <= arrival_t < break_end:
            active_indices = np.arange(1, agents)
        else:
            active_indices = np.arange(0, agents)

        local_idx = int(np.argmin(next_free[active_indices]))
        server_idx = int(active_indices[local_idx])
        start_t = max(float(arrival_t), float(next_free[server_idx]))
        waits_hr[idx] = start_t - float(arrival_t)
        next_free[server_idx] = start_t + float(services[idx])

    waits_min = waits_hr * 60.0
    return float(np.mean(waits_min)), float(np.percentile(waits_min, 95))


def evaluate_staffing_costs(
    agent_range: range = range(1, 7),
    arrival_rate: float = 20.0,
    service_rate: float = 5.0,
    shift_hours: float = 8.0,
    patience_min: float = 5.0,
    hourly_wage: float = 20.0,
    wait_cost_per_min: float = 0.50,
    abandon_penalty: float = 15.0,
    seed: int = 42,
) -> list[StaffingCostRow]:
    """Evaluate total operational cost with explicit abandonment penalty across staffing levels."""
    rows: list[StaffingCostRow] = []
    for s in agent_range:
        res = simulate_with_abandonment(
            agents=s,
            arrival_rate=arrival_rate,
            service_rate=service_rate,
            shift_hours=shift_hours,
            patience_min=patience_min,
            seed=seed,
        )
        staff_cost = s * hourly_wage * shift_hours
        wait_cost = float(np.sum(res.served_waits_min) * wait_cost_per_min)
        abandon_cost = res.abandoned_calls * abandon_penalty
        naive_cost = staff_cost + wait_cost
        total_cost = naive_cost + abandon_cost

        rows.append(
            StaffingCostRow(
                agents=s,
                staff_cost=float(staff_cost),
                served_wait_cost=wait_cost,
                abandon_cost=float(abandon_cost),
                naive_cost=float(naive_cost),
                total_operational_cost=float(total_cost),
                abandon_rate_pct=res.abandon_rate_pct,
                effective_sla_pct=res.effective_sla_pct,
            )
        )
    return rows


def simulate_multi_day(
    days: int = 30,
    agents: int = 5,
    arrival_rate: float = 20.0,
    service_rate: float = 5.0,
    shift_hours: float = 8.0,
    patience_min: float = 5.0,
    base_seed: int = 100,
) -> list[dict[str, float]]:
    """Run independent daily simulations to measure stochastic SLA & abandonment variability."""
    records: list[dict[str, float]] = []
    for day in range(days):
        res = simulate_with_abandonment(
            agents=agents,
            arrival_rate=arrival_rate,
            service_rate=service_rate,
            shift_hours=shift_hours,
            patience_min=patience_min,
            seed=base_seed + day,
        )
        records.append(
            {
                "day": float(day + 1),
                "total_calls": float(res.total_calls),
                "served_mean_wait_min": res.served_mean_wait_min,
                "served_p95_wait_min": res.served_p95_wait_min,
                "abandon_rate_pct": res.abandon_rate_pct,
                "effective_sla_pct": res.effective_sla_pct,
            }
        )
    return records
