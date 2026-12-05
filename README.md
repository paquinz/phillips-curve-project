# Phillips Curve Disinflation Proposal: "Behind the Curve"

**Status:** Proposal stage, awaiting professor approval. No simulation code will be written until the proposal is approved.

## Research question

Based on Mankiw, Chapter 16 (Phillips curve, Okun's law, adaptive vs. anchored expectations, sacrifice ratio):

> When inflation starts above target, does waiting a few periods before tightening demand reduce early unemployment costs, or does it end up requiring a bigger output and unemployment sacrifice later to hit the same inflation goal?

## Project plan

1. **Proposal (current step):** model, scenarios, calibration, and robustness checks below.
2. **After approval:** write a 40-period (annual) simulation in Python (`numpy`, `pandas`, `matplotlib`, `pytest`).
3. **Experiment:** at t = 0 inflation is 5% and demand is running hot (unemployment 0.5 points below the natural rate). The central bank's goal is 2%. It either tightens immediately (D = 0) or waits D ∈ {2, 4, 6} periods first.
4. **Expectation regimes:** compare delay costs when expectations are (a) adaptive, (b) anchored with credibility that stays fixed, and (c) anchored with credibility that erodes while the bank waits.
5. **Outcomes:** early vs. later unemployment costs, gross and net sacrifice, peak unemployment, peak inflation, and time to reach the target.
6. **Validation:** check the immediate-tightening case against the closed-form solution below before reporting any results.
7. **Robustness:** sensitivity to how fast credibility erodes (δ) and to the Phillips curve slope (β). See Section 6.

## The model (annual periods, t = 0…40)

Five equations, staying within the Mankiw Chapter 16 framework. Equation (3) is the only addition: it lets credibility fall while the central bank waits.

```
(1) Phillips curve:   π_t = π^e_t − β (u_t − u^n) + v_t
(2) Expectations:     π^e_t = λ_t π* + (1 − λ_t) π_{t−1}
(3) Credibility:      λ_t = max(0, λ_{t−1} − δ·1[t ≤ D]),   λ_0 = λ̄
(4) Policy rule:      u_t − u^n = −h                   if t ≤ D   (waiting: demand stays hot)
                      u_t − u^n = φ (π^e_t − π*)       if t > D   (tightening)
(5) Okun's law (gap): (Y_t − Y*_t) / Y*_t = −κ (u_t − u^n)
```

**Order of calculation each period:** λ_t → π^e_t (predetermined) → u_t → π_t → output gap. The system is recursive, so nothing has to be solved simultaneously.

**Closed form for immediate tightening** (used to test the code). Let x_t = π_t − π*:

```
x_t = ρ x_{t−1},   ρ = (1 − λ̄)(1 − βφ)
Cumulative unemployment = φ(1 − λ̄)(x_0 − x_T) / (1 − ρ)
```

**Adaptive-case identity (a second code check):** with λ = 0, Σ (u_t − u^n) = (π_0 − π_T) / β, whatever the delay is.

**Stability:** once tightening starts, ρ = (1 − λ_D)(1 − βφ). Keep 0 < βφ < 1 for monotone convergence. If βφ > 1, inflation overshoots below the target and oscillates.

### Variables

| Symbol | Meaning |
|---|---|
| π_t | Inflation (%) |
| π^e_t | Expected inflation for period t, formed at the end of t − 1 |
| λ_t | Credibility: weight on the target in expectations |
| u_t | Unemployment rate (%) |
| (Y_t − Y*_t)/Y*_t | Output gap (% of potential) |

### Scenarios

| Regime | λ̄ | δ | Delays D |
|---|---|---|---|
| A. Adaptive | 0 | 0 | 0, 2, 4, 6 |
| B. Anchored, credibility fixed | 0.5 | 0 | 0, 2, 4, 6 |
| C. Anchored, credibility erodes while waiting | 0.5 | 0.1 | 0, 2, 4, 6 |

### Outcome measures

- **Early cost:** Σ (u_t − u^n) over t = 1–5. A negative value means the economy stayed below the natural rate (a temporary boom).
- **Later cost:** Σ (u_t − u^n) over t = 6–40.
- **Gross unemployment cost:** sum of positive gaps only (point-years of unemployment above the natural rate).
- **Net unemployment cost:** sum of all gaps (booms offset busts).
- **Output cost:** κ × the corresponding unemployment cost, in % of one year's GDP.
- **Sacrifice ratio:** output cost ÷ achieved disinflation (π_0 − π_40).
- **Peak unemployment gap, peak inflation, and years until inflation stays within 0.1 pp of the target.**

## Parameter table

| Parameter | Meaning | Baseline | Sensitivity range | Source / reason |
|---|---|---|---|---|
| π_0 | Initial inflation | 5% | n/a | Starts 3 pp above the target |
| π* | Inflation target | 2% | n/a | Fed's long-run target (adopted 2012) |
| u^n | Natural rate of unemployment | 4.4% | n/a | CBO noncyclical rate (verify current vintage); affects levels only |
| h | How far unemployment sits below u^n while the bank waits | 0.5 pp | 0, 0.5, 1 | Represents an overheated economy; h = 0 isolates pure timing |
| D | Delay before tightening | 0 | 0, 2, 4, 6 | The policy experiment |
| β | Phillips curve slope | 0.4 | 0.1–0.5 | Implied by Mankiw's sacrifice ratio of 5 and κ = 2; recent estimates are flatter (Hazell, Herreño, Nakamura & Steinsson, 2022) |
| κ | Okun coefficient | 2 | n/a | Mankiw's Okun's law; Ball, Leigh & Loungani (2017) |
| λ̄ | Starting credibility | 0 or 0.5 | 0, 0.25, 0.5, 0.75 | Adaptive benchmark vs. partly anchored; evidence of post-1990s anchoring (Bernanke, 2007) |
| δ | Credibility lost per period of waiting | 0.1 | 0, 0.05, 0.1, 0.2 | No direct empirical estimate; treated as a scenario parameter and tested in Section 6 |
| φ | Policy aggressiveness once tightening begins | 1.0 | 0.5–2 | Policy choice. Keep βφ < 1 to avoid oscillation |
| v_t | Supply shock | 0 | n/a | Isolates the role of policy timing |
| T | Horizon | 40 years | 20–50 | Long enough for every delay scenario to reach the target |

## Expected outcomes (preliminary, from a hand calculation)

These are what the equations imply at baseline values (β = 0.4, φ = 1, h = 0.5). The final simulation will confirm them.

Unemployment costs are in point-years.

| Regime | D | Early cost (t = 1–5) | Later cost (t = 6–40) | Gross cost | Net cost | Peak unemployment gap | Peak inflation | Years to target |
|---|---|---|---|---|---|---|---|---|
| A. Adaptive | 0 | 6.9 | 0.6 | 7.5 | 7.5 | 3.0 | 5.0% | 7 |
| A. Adaptive | 4 | 1.8 | 5.7 | 9.5 | 7.5 | 3.8 | 5.8% | 12 |
| A. Adaptive | 6 | −2.5 | 10.0 | 10.5 | 7.5 | 4.2 | 6.2% | 14 |
| B. Fixed credibility | 0 | 2.1 | 0.0 | 2.1 | 2.1 | 1.5 | 5.0% | 3 |
| B. Fixed credibility | 4 | −1.7 | 0.1 | 0.4 | −1.6 | 0.3 | 5.0% | 6 |
| C. Eroding credibility | 0 | 2.1 | 0.0 | 2.1 | 2.1 | 1.5 | 5.0% | 3 |
| C. Eroding credibility | 4 | −0.6 | 1.6 | 3.0 | 1.0 | 1.4 | 5.0% | 9 |
| C. Eroding credibility | 6 | −2.5 | 4.3 | 4.8 | 1.8 | 1.9 | 5.0% | 12 |

### What these imply

1. **Waiting always reduces early costs.** In every regime, early unemployment falls as D rises.
2. **Adaptive expectations: delay moves costs later, it doesn't add to them.** Inflation drifts up by βh = 0.2 pp per year of waiting, so the later recession is deeper (higher peak unemployment, gross cost up by D × h). But the net cost is unchanged at 7.5 point-years, because the early boom exactly pays for the later bust. Whether delay is "worse" depends on whether you count gross or net cost, and on discounting.
3. **Fixed credibility makes waiting look free.** Anchored expectations pull inflation down even without tightening. This shows the model needs equation (3) to capture the behind-the-curve risk.
4. **Eroding credibility produces the behind-the-curve penalty.** Each period of waiting raises the cost of the eventual disinflation, so both later and gross costs rise with D.

### Known limitations

- δ is the parameter that drives the result, and it has no solid empirical estimate.
- The policy rule switches regimes abruptly at t = D. A real central bank would phase in tightening.
- There's no discounting. Discounting future costs would favor waiting.
- The natural rate is fixed (no hysteresis). A deeper later recession could raise u^n, which would strengthen the case against waiting.

## Section 6: sensitivity checks

1. **Credibility erosion (primary):** δ ∈ {0, 0.05, 0.1, 0.2} × D ∈ {0, 2, 4, 6}, with λ̄ = 0.5. This finds the threshold δ above which delay raises the net sacrifice, i.e. when the answer to the research question flips.
2. **Phillips curve slope (secondary):** β ∈ {0.1, 0.2, 0.4, 0.5} for D = 0 and D = 4. A flatter curve makes every point of extra inflation more expensive to remove. Flag any case where π_40 is more than 0.05 pp above the target as "not converged."

## Folder layout

```
phillips-curve-project/
├── README.md      # this file: project plan, model, parameters
├── src/           # simulation code (after proposal approval)
└── output/        # generated tables (CSV) and figures (PNG)
```
