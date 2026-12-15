# Phillips Curve Proposal: Supply Shocks and Credibility Erosion

**Status:** Proposal approved. The simulation (`src/simulate.py`) is written and tested; results are in `output/`.

## Research question

Based on Mankiw, Chapter 16 (Phillips curve, Okun's law, adaptive vs. anchored expectations, sacrifice ratio):

> If a central bank starts with anchored inflation expectations and an adverse supply shock hits, how much more output and unemployment must be sacrificed if inflation expectations slip (unanchor) compared to when expectations stay anchored?

## Project plan

1. **Proposal (approved):** model, scenarios, calibration, and robustness checks below.
2. **Simulation (done):** a 40-period (annual) simulation in Python (`numpy`, `pandas`, `matplotlib`, `pytest`). See "How to run" below.
3. **Experiment:** the economy starts at the target (2% inflation, unemployment at the natural rate) with mostly anchored expectations. At t = 1 an adverse supply shock adds 2 pp to inflation and fades by half each year.
4. **Scenarios:** credibility **holds** (λ stays at its starting value) vs. credibility **erodes** (λ falls each period inflation runs above target).
5. **Outcomes:** cumulative unemployment and output cost of returning inflation to the target, the extra cost from erosion (eroding − holding), peak unemployment, cumulative excess inflation, credibility remaining, and years to return to target.
6. **Validation:** check the credibility-holds case against the closed-form solution below before reporting any results.
7. **Robustness:** sensitivity to the erosion speed (δ), shock size, and starting credibility. See Section 6.

## The model (annual periods, t = 0…40)

Six equations, staying within the Mankiw Chapter 16 framework.

```
(1) Phillips curve:   π_t = π^e_t − β (u_t − u^n) + v_t
(2) Supply shock:     v_1 = s,   v_t = ρ_v v_{t−1}  for t ≥ 2   (v_0 = 0)
(3) Expectations:     π^e_t = λ_t π* + (1 − λ_t) π_{t−1}
(4) Credibility:      λ_t = max(0, λ_{t−1} − δ · max(0, π_{t−1} − π*)),   λ_0 = λ̄
(5) Policy rule:      u_t − u^n = φ (π^e_t − π*)
(6) Okun's law (gap): (Y_t − Y*_t) / Y*_t = −κ (u_t − u^n)
```

- Equation (4) is the mechanism being tested. Each percentage point of above-target inflation last period costs the central bank δ of credibility.
- δ = 0 means credibility holds.

**Order of calculation each period:** v_t → λ_t → π^e_t (predetermined) → u_t → π_t → output gap. The system is recursive, so nothing has to be solved simultaneously.

**Closed form when credibility holds** (δ = 0, used to test the code). Let x_t = π_t − π*:

```
x_t = ρ x_{t−1} + v_t,   ρ = (1 − λ̄)(1 − βφ)
Cumulative unemployment ≈ φ(1 − λ̄) · s / [(1 − ρ_v)(1 − ρ)]
```

At baseline values this gives 0.91 point-years.

**Stability:** ρ = (1 − λ_t)(1 − βφ). Keep 0 < βφ < 1 for monotone convergence. Erosion raises ρ (slower convergence) but cannot make the system unstable, because λ_t stays between 0 and 1.

### Variables

| Symbol | Meaning |
|---|---|
| π_t | Inflation (%) |
| π^e_t | Expected inflation for period t, formed at the end of t − 1 |
| λ_t | Credibility: weight on the target in expectations |
| v_t | Supply shock (pp added to inflation) |
| u_t | Unemployment rate (%) |
| (Y_t − Y*_t)/Y*_t | Output gap (% of potential) |

### Scenarios

| Scenario | λ̄ | δ | Shock s | Persistence ρ_v |
|---|---|---|---|---|
| Credibility holds | 0.8 | 0 | 2 pp | 0.5 |
| Credibility erodes (moderate) | 0.8 | 0.1 | 2 pp | 0.5 |
| Credibility erodes (fast) | 0.8 | 0.2 | 2 pp | 0.5 |

### Outcome measures

- **Employment cost:** Σ (u_t − u^n), in point-years
- **Output cost:** κ × employment cost, in % of one year's GDP
- **Extra cost of unanchoring:** eroding − holding, also reported as a multiple of the holding cost
- **Peak unemployment gap, peak inflation, cumulative excess inflation Σ (π_t − π*), λ at t = 40, and years until inflation stays within 0.1 pp of the target**

## Parameter table

| Parameter | Meaning | Baseline | Sensitivity range | Source / reason |
|---|---|---|---|---|
| π* | Inflation target (= π_0) | 2% | n/a | Fed's long-run target (adopted 2012) |
| u^n | Natural rate of unemployment | 4.4% | n/a | CBO noncyclical rate (verify current vintage); affects levels only |
| s | Initial supply shock | 2 pp | 1, 2, 3 | Illustrative. Energy, food, and supply-chain shocks drove much of the initial 2021–22 inflation surge (Blanchard & Bernanke, 2023) |
| ρ_v | Shock persistence | 0.5 | 0, 0.5, 0.75 | The shock fades by half each year; ρ_v = 0 is a one-time price-level shock |
| β | Phillips curve slope | 0.4 | 0.1–0.5 | Implied by Mankiw's sacrifice ratio of 5 and κ = 2; recent estimates are flatter (Hazell, Herreño, Nakamura & Steinsson, 2022) |
| κ | Okun coefficient | 2 | n/a | Mankiw's Okun's law; Ball, Leigh & Loungani (2017) |
| λ̄ | Starting credibility | 0.8 | 0.5, 0.8, 1 | Mostly anchored, reflecting evidence of post-1990s anchoring (Bernanke, 2007) |
| δ | Credibility lost per pp of above-target inflation | 0.1 | 0, 0.05, 0.1, 0.2 | No direct empirical estimate; treated as a scenario parameter and tested in Section 6 |
| φ | Policy response to expected inflation | 1.0 | 0.5–2 | Policy choice. Keep βφ < 1 to avoid oscillation |
| T | Horizon | 40 years | 20–50 | Every scenario returns to the target within about 11 years |

## Expected outcomes

These are what the equations imply at baseline values (λ̄ = 0.8, s = 2, ρ_v = 0.5, β = 0.4, φ = 1). The simulation reproduces every value below (checked in `tests/test_simulate.py`); full results are in `output/baseline_summary.csv`.

| Scenario | Unemployment cost (point-years) | Output cost (% of GDP) | Peak unemployment gap | Cumulative excess inflation | λ at t = 40 | Years to target |
|---|---|---|---|---|---|---|
| Credibility holds (δ = 0) | 0.9 | 1.8 | 0.4 | 4.5 | 0.80 | 6 |
| Moderate erosion (δ = 0.1) | 3.4 | 6.9 | 0.8 | 6.1 | 0.19 | 8 |
| Fast erosion (δ = 0.2) | 7.8 | 15.5 | 1.6 | 8.7 | 0.00 | 10 |

### What these imply

1. **Unanchoring multiplies the cost.** With moderate erosion the unemployment cost is about **3.8 times** the cost when credibility holds. With fast erosion it is about **8.5 times**.
2. **Large shocks are disproportionately dangerous.**
   - When credibility holds, cost grows in proportion to the shock: 0.45, 0.91, 1.36 point-years for s = 1, 2, 3.
   - When it erodes (δ = 0.1), cost grows much faster: 0.92, 3.44, 9.33.
   - Bigger shocks push inflation further above target, which erodes more credibility, which makes inflation harder to bring down.
3. **Inflation peaks at the same level (4%) in every scenario.** The shock hits before policy or expectations can react. The difference between scenarios is how long it takes to get back to target, and what that costs.
4. **Full anchoring is a benchmark, not a result.** With λ̄ = 1 and δ = 0, the central bank never needs to tighten. Inflation simply follows the shock back to target, at zero unemployment cost. Starting at λ̄ = 0.8 keeps the holding case realistic.

### Known limitations

- δ drives the result and has no solid empirical estimate.
- Lost credibility never recovers in this model. A rebuilding term could be added as an extension.
- The policy rule responds to expected inflation, not to the shock itself. The model does not study whether the bank should "look through" the shock.
- The natural rate is fixed (no hysteresis), and nothing is discounted.

## Section 6: sensitivity checks

1. **Erosion speed (primary):** δ ∈ {0, 0.05, 0.1, 0.2} × s ∈ {1, 2, 3}, with λ̄ = 0.8. This tests whether the cost of unanchoring rises faster than the shock size, as the hand calculation suggests.
2. **Starting credibility (secondary):** λ̄ ∈ {0.5, 0.8, 1}. Hand calculation, comparing credibility holding with eroding at δ = 0.1:
   - λ̄ = 1 (full anchoring benchmark): 0 → 1.5 point-years. Erosion is costly even when the central bank starts fully credible.
   - λ̄ = 0.8: 0.9 → 3.4 point-years.
   - λ̄ = 0.5: 2.9 → 8.0 point-years.
3. **Phillips curve slope:** β ∈ {0.1, 0.2, 0.4, 0.5}. Flag any case where π_40 is more than 0.05 pp from the target as "not converged."

## How to run

From the project folder (first time only, create the environment):

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Then:

```
.venv/bin/python src/simulate.py    # runs all scenarios, writes output/
.venv/bin/python -m pytest          # checks the model against the closed form and expected outcomes
```

## Folder layout

```
phillips-curve-project/
├── README.md             # this file: project plan, model, parameters
├── requirements.txt      # numpy, pandas, matplotlib, pytest
├── src/
│   └── simulate.py       # the six-equation model, outcome measures, Section 6 checks, figures
├── tests/
│   └── test_simulate.py  # validation against the closed form and README expected outcomes
└── output/               # generated tables (CSV) and figures (PNG)
    ├── baseline_paths.csv             # period-by-period paths, all three scenarios
    ├── baseline_summary.csv           # outcome measures and cost multiples
    ├── sensitivity_erosion_shock.csv  # Section 6.1
    ├── sensitivity_credibility.csv    # Section 6.2
    ├── sensitivity_slope.csv          # Section 6.3
    ├── parameters_used.txt            # baseline parameter values for the run
    ├── fig1_baseline_paths.png        # inflation, unemployment, credibility, output gap
    └── fig2_cost_vs_shock.png         # unemployment cost by shock size and erosion speed
```
