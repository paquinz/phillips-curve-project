# Phillips Curve Disinflation Proposal

**Status:** Proposal stage, awaiting professor approval. No simulation code will be written until the proposal is approved.

## Research question

Based on Mankiw, Chapter 16 (Phillips curve, Okun's law, adaptive vs. anchored expectations, sacrifice ratio):

> How much output and employment must be sacrificed to lower inflation by 3 percentage points when expectations are anchored to a central bank target versus when they form adaptively from past inflation?

## Project plan

1. **Proposal (current step):** model, calibration, and robustness checks below.
2. **After approval:** write a 30-period (annual) simulation in Python (`numpy`, `pandas`, `matplotlib`, `pytest`).
3. **Experiment:** the economy starts in steady state at 5% inflation. At t = 1 the central bank cuts its target to 2%. Repeat the experiment across expectation regimes λ ∈ {0, 0.25, 0.5, 0.75, 1}.
4. **Outcomes:** cumulative cyclical unemployment (point-years), cumulative output loss (% of one year's GDP), sacrifice ratio, inflation reached at t = 30, and peak unemployment.
5. **Validation:** check the simulation against the closed-form solution below before reporting any results.
6. **Robustness:** sensitivity of results to the Phillips curve slope β (see Section 6 below).

## The model (annual periods, t = 0…30)

```
(1) Phillips curve:   π_t = π^e_t − β (u_t − u^n) + v_t
(2) Expectations:     π^e_t = λ π* + (1 − λ) π_{t−1}
                        λ = 0 adaptive, λ = 1 fully anchored to the (new) target
(3) Policy rule:      u_t − u^n = φ (π^e_t − π*)
(4) Okun's law (gap): (Y_t − Y*_t) / Y*_t = −κ (u_t − u^n)
```

**Order of calculation each period:** π^e_t (predetermined) → u_t → π_t → output gap. The system is recursive, so nothing has to be solved simultaneously.

**Closed form** (used to test the code). Let x_t = π_t − π*:

```
x_t = ρ x_{t−1},   ρ = (1 − λ)(1 − βφ)
u_t − u^n = φ(1 − λ) x_{t−1}            (converges at the same rate ρ)
Cumulative unemployment = φ(1 − λ)(x_0 − x_T) / (1 − ρ)
Sacrifice ratio = κ φ(1 − λ) / (1 − ρ)   (adaptive case: κ/β)
```

**Stability conditions:**

| Condition | Behavior |
|---|---|
| 0 ≤ βφ ≤ 1 | Monotone convergence |
| 1 < βφ < 1 + 1/(1 − λ) | Inflation overshoots below the target and oscillates, but converges |
| βφ = 1 + 1/(1 − λ) | Permanent oscillation (adaptive case: βφ = 2) |
| βφ > 1 + 1/(1 − λ) | Explosive |

**Practical convergence within 30 periods:** |ρ| ≤ 0.87, so that less than 0.05 pp of the 3 pp gap remains at t = 30.

### Variables

| Symbol | Meaning |
|---|---|
| π_t | Inflation (%) |
| π^e_t | Expected inflation for period t, formed at the end of t − 1 |
| u_t | Unemployment rate (%) |
| (Y_t − Y*_t)/Y*_t | Output gap (% of potential) |

### Outcome measures

- **Employment cost:** Σ (u_t − u^n), in point-years
- **Output cost:** Σ −(output gap), in % of one year's GDP
- **Sacrifice ratio:** output cost ÷ achieved disinflation (π_0 − π_30). Report π_30 alongside it.

## Parameter table

| Parameter | Meaning | Baseline | Sensitivity range | Source / reason |
|---|---|---|---|---|
| π_0 | Initial inflation | 5% | n/a | Sets up the 3 pp disinflation |
| π* | Inflation target | 2% | n/a | Fed's long-run target (adopted 2012) |
| u^n | Natural rate of unemployment | 4.4% | n/a | CBO noncyclical rate (verify current vintage); affects levels only |
| β | Phillips curve slope | 0.4 | 0.1–0.5 | Implied by Mankiw's sacrifice ratio of 5 and κ = 2; recent estimates are flatter (Hazell, Herreño, Nakamura & Steinsson, 2022) |
| κ | Okun coefficient | 2 | n/a | Mankiw's Okun's law; Ball, Leigh & Loungani (2017) |
| λ | Weight on target in expectations | grid 0–1 | 0, 0.25, 0.5, 0.75, 1 | Policy experiment; evidence of post-1990s anchoring (Bernanke, 2007) |
| φ | Policy aggressiveness | 1.0 | 0.5–2 | Policy choice; φ = 2 implies a peak unemployment rate of ≈10.4%, close to the 1982 peak. Keep βφ < 1 |
| v_t | Supply shock | 0 | n/a | Isolates the role of expectations |
| T | Horizon | 30 years | n/a | Long enough for baseline disinflation to finish |

**Expected baseline (β = 0.4, φ = 1, κ = 2):**

| Regime | Cumulative unemployment | Sacrifice ratio |
|---|---|---|
| Adaptive (λ = 0) | 7.5 point-years | 5 (matches Mankiw) |
| λ = 0.5 | ≈2.1 point-years | ≈1.4 |
| Fully anchored (λ = 1) | 0 | 0 |

## Section 6: sensitivity check

**Phillips curve slope:** β ∈ {0.1, 0.2, 0.4, 0.5} × λ ∈ {0, 0.5, 1}, holding φ = 1 and κ = 2.

**Why:** recent evidence suggests the Phillips curve is much flatter than the textbook value. This check tests whether the conclusion that anchoring lowers the cost of disinflation holds up when the curve is flat.

**Report for each case:** sacrifice ratio, cumulative unemployment, π_30, and peak unemployment. Flag any case where π_30 is more than 0.05 pp above the target as "not converged."

## Folder layout

```
phillips-curve-project/
├── README.md      # this file: project plan, model, parameters
├── src/           # simulation code (after proposal approval)
└── output/        # generated tables (CSV) and figures (PNG)
```
