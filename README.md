# Call Center Operations Optimization & Discrete-Event Simulation

A Python operations research and queueing analytics project modeling call center arrival bottlenecks, caller abandonment behavior, time-varying peak shifts, and SLA-aware staffing cost optimization using discrete-event `M/M/s` simulation.

![Staffing SLA & Abandonment](visuals/staffing_sla_abandonment.png)

## Business Problem & Scope

Call center staffing balances labor payroll against service delays and lost callers. When incoming traffic approaches or exceeds agent capacity (`traffic intensity rho >= 1`), analytical steady-state equations break down and queues grow unboundedly unless callers abandon.

This project builds a reproducible simulation toolkit (`src/call_center_sim.py` + `src/cli.py`) alongside the exploratory notebook ([Sneha_Dixit_Call_Centre.ipynb](Sneha_Dixit_Call_Centre.ipynb)) to measure:
- **Queue Instability (`rho >= 1`)**: Contrast overloaded configurations (`1 - 4` agents) against stable staffing (`5 - 7` agents).
- **Caller Abandonment (`5-minute patience`)**: Measure abandonment rates and true SLA compliance across *all* arriving callers rather than only served callers.
- **Cost Optimization Fix**: Correct a common simulation artifact where zero-penalty abandonment makes severely understaffed shifts appear cheapest (`1` agent under unpenalized wait cost), introducing explicit abandonment penalties (`$15/abandoned call`) alongside `$20/hr` agent wages and `$0.50/min` wait costs.
- **Peak Surge & Break Sensitivity**: Evaluate time-varying hourly arrivals (`30 -> 20 -> 40` calls/hr) and staggered 15-minute breaks.
- **30-Day Monte Carlo Variability**: Quantify daily SLA volatility under optimal staffing.

### Analytical Scope & Limitations
Because this study simulates synthetic exponential arrivals and handling times (`lambda = 20` calls/hr, `mu = 5` calls/agent/hr, `shift = 8` hours, `seed = 42`) rather than ingesting an empirical call-log dataset:
- **Supported Metrics**: Wait-time distributions, P95 wait times, traffic intensity, queue size, abandonment rate, SLA compliance, shift surge pressure, and staffing cost tradeoffs.
- **Unavailable Metrics**: First Call Resolution (FCR), Customer Satisfaction (CSAT), and individual per-agent AHT variance require historical agent-level call records and are outside the simulation schema.

---

## Verified Simulation Findings (`seed = 42`, `8h` shift)

| Agents | `rho` | Mean Wait (No Abandon) | P95 Wait (No Abandon) | Abandon Rate (`5m` Patience) | Effective SLA (`<= 5m`) | Naive Cost | Adjusted Cost (`$15/Abandon`) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| **1** | `4.000` | `747.45 min` | `1328.78 min` | `78.57%` | `21.43%` | `$205.05` *(trap)* | `$2,185.05` |
| **2** | `2.000` | `261.21 min` | `441.79 min` | `57.14%` | `42.86%` | `$408.83` | `$1,848.83` |
| **3** | `1.333` | `102.01 min` | `158.11 min` | `30.36%` | `69.64%` | `$570.59` | `$1,335.59` |
| **4** | `1.000` | `25.76 min` | `49.15 min` | `17.86%` | `82.14%` | `$716.68` | `$1,166.68` |
| **5** | `0.800` | `4.50 min` | `13.48 min` | `9.52%` | `90.48%` | `$856.44` | `$1,096.44` |
| **6** | `0.667` | `0.75 min` | `5.81 min` | `2.98%` | **`97.02%`** | `$978.70` | **`$1,053.70` (Optimal)** |
| **7** | `0.571` | `0.11 min` | `0.52 min` | `0.60%` | `99.40%` | `$1,126.22` | `$1,141.22` |

### Key Operational Insights
1. **Optimal Baseline Staffing (`6` Agents)**: Once caller abandonment penalties are priced into operational cost, **6 agents** minimizes total daily cost (`$1,053.70`) and exceeds the **95% SLA target** (`97.02%` effective SLA, `2.98%` abandonment).
2. **30-Day Stochastic Variability (`6` Agents)**: Across 30 simulated days, average effective SLA measured **`94.48%`**, dropping to **`87.21%`** on high-variance arrival days (`mean abandonment: 5.52%`), showing why staffing strictly at theoretical thresholds leaves shifts exposed without flexible overflow capacity.
3. **Surge Intervals Require Dynamic Scheduling**: During non-stationary surges reaching `40 calls/hr` (`hours 6-8`), static `5-6` agent schedules suffer `55-97 min` P95 wait times without dedicated peak-window reinforcement.

![Cost Tradeoff and Shift Surge](visuals/shift_surge_and_cost.png)
![30-Day SLA Variability](visuals/variability_30day.png)

---

## Repository Structure

```text
Call-Center-Operations-Optimization-using-simulation-based-analysis/
├── .github/workflows/ci.yml
├── src/
│   ├── __init__.py
│   ├── call_center_sim.py
│   └── cli.py
├── tests/
│   └── test_call_center.py
├── visuals/
│   ├── staffing_sla_abandonment.png
│   ├── shift_surge_and_cost.png
│   └── variability_30day.png
├── Sneha_Dixit_Call_Centre.ipynb
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Setup & Execution

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt pytest ruff

# Run lint & tests
ruff check src/ tests/
pytest tests/ -v

# Regenerate simulation_summary.json & visuals/ PNGs
python -m src.cli
```
