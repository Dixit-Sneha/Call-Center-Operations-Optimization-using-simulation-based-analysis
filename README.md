# Call Centre Operations Optimization & Discrete Event Simulation

A Python-based operations research project focused on analyzing and improving call center performance through discrete event simulation and queuing theory. The project models customer arrivals, service capacity, agent availability, waiting times, customer abandonment, and operational costs to evaluate different staffing configurations.

## Project Overview

Efficient call center management involves finding the right balance between staffing expenses and customer service quality. This project develops a simulation framework to study queue behavior under different operating conditions. Metrics such as traffic intensity, customer waiting times, abandonment rates, and total operating costs are analyzed to identify suitable staffing levels and improve capacity planning.

### Key Features

* **Queue Simulation:** Uses discrete-event random sampling to represent customer arrival patterns and agent service times.
* **Traffic Intensity Analysis:** Evaluates the workload coefficient ($\rho$) to identify overloaded system conditions where $\rho \geq 1$ and standard steady-state queueing formulas become unsuitable.
* **SLA Monitoring:** Measures the 95th percentile of customer waiting times to evaluate service quality beyond simple average wait-time measurements.
* **Time-Dependent Staffing Analysis:** Models multiple-hour shifts with changing call volumes, including periods of increased demand, to evaluate staffing requirements.
* **Customer Abandonment Modeling:** Introduces customer patience limits, including a 5-minute timeout period, to study how waiting conditions influence call abandonment.
* **Cost Optimization:** Compares staffing costs with customer waiting-time costs to determine an effective balance between workforce size and service performance.
* **30-Day Performance Simulation:** Runs repeated daily simulations to observe fluctuations in waiting times and identify the effect of random variations on operational performance.

---

## Technical Stack & Library Selection

* **`NumPy`**: Generates random distributions for customer arrivals and service durations while maintaining reproducible simulations through controlled random seeds.
* **`Pandas`**: Organizes simulation results, transactional records, cumulative waiting data, and multi-day performance information.
* **`Matplotlib`**: Creates visualizations for arrival patterns, queue behavior, waiting-time distributions, and other simulation results.

---

## Quantitative Analysis & Core Findings

### 1. Single-Agent Bottleneck

* **Initial Configuration:** Arrival rate (λ) = 20 calls/hour and service rate (μ per agent) = 5 calls/hour.
* **Traffic Intensity:** With one agent handling 5 calls per hour against an arrival rate of 20 calls per hour, the workload coefficient reaches $\rho = 4.0$.
* **System Behavior:** Since $\rho \geq 1$, the incoming workload exceeds the available service capacity and the queue continues to grow. Standard steady-state queueing equations therefore produce physically invalid results in this situation. Simulations also showed waiting times exceeding 50 minutes, confirming that one agent cannot support the given demand.

### 2. Multi-Agent Capacity & SLA Evaluation

The simulation tested staffing levels from 1 to 5 agents against the requirement that **95% of customer waiting times remain below 5 minutes**.

| Agent Count  | SLA Status | Operational Findings                                                                                                                      |
| ------------ | ---------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| **1 Agent**  | ❌ Failed   | Severe overload with continuous queue growth.                                                                                             |
| **2 Agents** | ❌ Failed   | Performance improves compared with one agent but remains insufficient.                                                                    |
| **3 Agents** | ❌ Failed   | Produces the lowest overall cost when salary and waiting-time costs are combined, but peak-period waiting times remain around 52 minutes. |
| **4 Agents** | ✅ Passed   | **Optimal configuration** and the smallest workforce that meets the 5-minute SLA requirement.                                             |
| **5 Agents** | ✅ Passed   | Meets the SLA but creates additional cost through excess available capacity.                                                              |

### 3. Shift-Based Demand & Performance Variation

* **Changing Demand:** The largest traffic increase occurs during the 6–8 hour period, when call volume reaches approximately 40 calls/hour. A fixed three-agent schedule is unable to handle this surge effectively.
* **Effect of Breaks:** A 15-minute break taken by one agent, such as during the third hour of a shift, can immediately increase the queue and create additional waiting-time pressure.
* **Daily Variability:** Repeated simulations over 30 days produced noticeable differences in performance despite using the same general configuration. Random fluctuations in customer arrivals can therefore create unexpected spikes in waiting times when staffing is kept close to the minimum requirement.

---

## Strategic Staffing & Optimization Rules

1. **Use Demand-Based Staffing:** Instead of maintaining the same number of agents throughout the entire shift, adjust staffing according to expected call volume. For example, three agents can handle baseline periods while increasing capacity to four or five agents during peak intervals such as the 6–8 hour window.
2. **Schedule Breaks Strategically:** Agent breaks should be staggered rather than overlapping so that sufficient service capacity remains available throughout the shift.
3. **Maintain a Capacity Buffer:** Staffing should not be planned solely around the theoretical minimum. Additional capacity, such as on-call part-time staff or IVR-based call deflection, can help absorb unexpected demand fluctuations and reduce the impact of sudden traffic spikes.
