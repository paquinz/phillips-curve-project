"""Supply shocks and credibility erosion: a Mankiw Chapter 16 simulation.

Research question: if a central bank starts with anchored inflation
expectations and an adverse supply shock hits, how much more output and
unemployment must be sacrificed if expectations slip (unanchor) compared to
when they stay anchored?

The six equations (annual periods, t = 0..T), as stated in README.md:

    (1) Phillips curve:   pi_t = pi^e_t - beta (u_t - u^n) + v_t
    (2) Supply shock:     v_1 = s,  v_t = rho_v v_{t-1} for t >= 2  (v_0 = 0)
    (3) Expectations:     pi^e_t = lam_t pi* + (1 - lam_t) pi_{t-1}
    (4) Credibility:      lam_t = max(0, lam_{t-1} - delta max(0, pi_{t-1} - pi*))
    (5) Policy rule:      u_t - u^n = phi (pi^e_t - pi*)
    (6) Okun's law (gap): (Y_t - Y*_t) / Y*_t = -kappa (u_t - u^n)

Order of calculation each period: v -> lam -> pi^e -> u -> pi -> output gap.

Run from the project folder:
    .venv/bin/python src/simulate.py
Tables (CSV) and figures (PNG) are written to output/.
"""

from __future__ import annotations

import warnings
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"


# ---------------------------------------------------------------------------
# Parameters (baseline values from the README parameter table)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Params:
    pi_star: float = 2.0   # inflation target, also initial inflation (%)
    u_n: float = 4.4       # natural rate of unemployment (%)
    s: float = 2.0         # initial supply shock (pp added to inflation at t = 1)
    rho_v: float = 0.5     # shock persistence
    beta: float = 0.4      # Phillips curve slope
    kappa: float = 2.0     # Okun coefficient
    lam_bar: float = 0.8   # starting credibility
    delta: float = 0.0     # credibility lost per pp of above-target inflation
    phi: float = 1.0       # policy response to expected inflation
    T: int = 40            # horizon (years)

    def check(self) -> None:
        """Reject impossible values; warn about ones the README rules out."""
        if not 0.0 <= self.lam_bar <= 1.0:
            raise ValueError(f"lam_bar must be in [0, 1], got {self.lam_bar}")
        if self.delta < 0:
            raise ValueError(f"delta must be >= 0, got {self.delta}")
        if self.T < 1:
            raise ValueError(f"T must be >= 1, got {self.T}")
        if self.beta * self.phi >= 1:
            warnings.warn(
                f"beta*phi = {self.beta * self.phi:.2f} >= 1: inflation will "
                "overshoot the target and oscillate (README stability condition).",
                stacklevel=2,
            )


BASELINE = Params()

SCENARIOS = {
    "Credibility holds": replace(BASELINE, delta=0.0),
    "Moderate erosion": replace(BASELINE, delta=0.1),
    "Fast erosion": replace(BASELINE, delta=0.2),
}

TARGET_BAND = 0.1        # "back at target": within 0.1 pp and stays there
CONVERGENCE_TOL = 0.05   # "converged": pi_T within 0.05 pp of the target


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------

def simulate(p: Params) -> pd.DataFrame:
    """Simulate the six-equation model and return one row per period t = 0..T.

    t = 0 is the pre-shock steady state: inflation at target, unemployment at
    the natural rate, credibility at lam_bar.
    """
    p.check()
    n = p.T + 1
    v = np.zeros(n)
    lam = np.zeros(n)
    pi_e = np.zeros(n)
    u_gap = np.zeros(n)
    pi = np.zeros(n)

    lam[0] = p.lam_bar
    pi_e[0] = p.pi_star
    pi[0] = p.pi_star

    for t in range(1, n):
        # (2) supply shock
        v[t] = p.s if t == 1 else p.rho_v * v[t - 1]
        # (4) credibility erodes with last period's above-target inflation
        lam[t] = max(0.0, lam[t - 1] - p.delta * max(0.0, pi[t - 1] - p.pi_star))
        # (3) expectations: weighted average of target and last period's inflation
        pi_e[t] = lam[t] * p.pi_star + (1.0 - lam[t]) * pi[t - 1]
        # (5) policy rule sets the unemployment gap
        u_gap[t] = p.phi * (pi_e[t] - p.pi_star)
        # (1) Phillips curve
        pi[t] = pi_e[t] - p.beta * u_gap[t] + v[t]

    return pd.DataFrame({
        "t": np.arange(n),
        "shock_v": v,
        "credibility_lam": lam,
        "expected_inflation": pi_e,
        "inflation": pi,
        "unemployment_gap": u_gap,
        "unemployment": p.u_n + u_gap,
        "output_gap": -p.kappa * u_gap,   # (6) Okun's law, % of potential
    })


# ---------------------------------------------------------------------------
# Outcome measures (README "Outcome measures")
# ---------------------------------------------------------------------------

def years_to_target(path: pd.DataFrame, p: Params) -> Optional[int]:
    """First year t >= 1 after which inflation stays within TARGET_BAND of target."""
    dev = (path["inflation"] - p.pi_star).abs().to_numpy()[1:]   # t = 1..T
    outside = np.nonzero(dev >= TARGET_BAND)[0]
    if len(outside) == 0:
        return 1
    last_outside = outside[-1] + 1        # convert index to year t
    return int(last_outside + 1) if last_outside < p.T else None


def summarize(path: pd.DataFrame, p: Params) -> dict:
    """Outcome measures over t = 1..T for one simulated path."""
    after = path[path["t"] >= 1]
    pi_T = float(path["inflation"].iloc[-1])
    unemployment_cost = float(after["unemployment_gap"].sum())
    return {
        "unemployment_cost": unemployment_cost,                 # point-years
        "output_cost": float(-after["output_gap"].sum()),       # % of one year's GDP
        "peak_unemployment_gap": float(after["unemployment_gap"].max()),
        "peak_unemployment": float(after["unemployment"].max()),
        "peak_inflation": float(after["inflation"].max()),
        "cum_excess_inflation": float((after["inflation"] - p.pi_star).sum()),
        "credibility_at_T": float(path["credibility_lam"].iloc[-1]),
        "years_to_target": years_to_target(path, p),
        "inflation_at_T": pi_T,
        "converged": abs(pi_T - p.pi_star) <= CONVERGENCE_TOL,
    }


def closed_form_unemployment_cost(p: Params) -> float:
    """Cumulative unemployment cost when credibility holds (delta = 0), T -> infinity.

    x_t = rho x_{t-1} + v_t with rho = (1 - lam_bar)(1 - beta phi), so
    sum_t x_t = s / [(1 - rho_v)(1 - rho)] and the unemployment gap is
    phi (1 - lam_bar) x_{t-1}.
    """
    rho = (1.0 - p.lam_bar) * (1.0 - p.beta * p.phi)
    return p.phi * (1.0 - p.lam_bar) * p.s / ((1.0 - p.rho_v) * (1.0 - rho))


def run_grid(base: Params, **grid) -> pd.DataFrame:
    """Simulate every combination of the given parameter values; one row each."""
    names = list(grid)
    rows = []
    for combo in np.array(np.meshgrid(*grid.values(), indexing="ij")).reshape(len(names), -1).T:
        p = replace(base, **{k: float(v) for k, v in zip(names, combo)})
        rows.append({**{k: getattr(p, k) for k in names}, **summarize(simulate(p), p)})
    return pd.DataFrame(rows)


def add_extra_cost(df: pd.DataFrame, by: list) -> pd.DataFrame:
    """Add eroding-minus-holding cost and its multiple, within groups sharing `by`."""
    df = df.copy()
    holding = df[df["delta"] == 0].set_index(by)["unemployment_cost"]
    base = df.set_index(by).index.map(holding)
    df["extra_unemployment_cost"] = df["unemployment_cost"] - base
    with np.errstate(divide="ignore", invalid="ignore"):
        df["cost_multiple_vs_holding"] = np.where(base > 0, df["unemployment_cost"] / base, np.nan)
    return df


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------

# First four categorical slots of the reference palette, in fixed order.
SERIES_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600"]
INK = "#1f1f1f"
INK_SECONDARY = "#6b6b6b"
GRID = "#e6e6e6"


def _style(ax, title: str, ylabel: str) -> None:
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    ax.set_ylabel(ylabel, fontsize=9, color=INK_SECONDARY)
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=INK_SECONDARY, labelsize=8.5)


def plot_baseline_paths(paths: dict, out: Path, t_max: int = 20) -> None:
    import matplotlib.pyplot as plt

    panels = [
        ("inflation", "Inflation", "%", BASELINE.pi_star, "target"),
        ("unemployment", "Unemployment rate", "%", BASELINE.u_n, "natural rate"),
        ("credibility_lam", "Credibility (λ)", "weight on target", None, None),
        ("output_gap", "Output gap", "% of potential", 0.0, None),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.4), sharex=True)
    for ax, (col, title, ylabel, ref, ref_label) in zip(axes.flat, panels):
        if ref is not None:
            ax.axhline(ref, color=INK_SECONDARY, linewidth=1, linestyle=(0, (4, 3)))
            if ref_label:
                ax.annotate(ref_label, (t_max, ref), xytext=(0, 3), textcoords="offset points",
                            ha="right", va="bottom", fontsize=8, color=INK_SECONDARY)
        for color, (name, df) in zip(SERIES_COLORS, paths.items()):
            d = df[df["t"] <= t_max]
            ax.plot(d["t"], d[col], color=color, linewidth=2, label=name)
        _style(ax, title, ylabel)
    # Direct labels on the credibility panel, where the three lines separate cleanly.
    ax = axes[1, 0]
    for name, df in paths.items():
        y = df.loc[df["t"] == t_max, "credibility_lam"].iloc[0]
        ax.annotate(name, (t_max, y), xytext=(-4, 4), textcoords="offset points",
                    ha="right", va="bottom", fontsize=8.5, color=INK)
    for ax in axes[1]:
        ax.set_xlabel("Year", fontsize=9, color=INK_SECONDARY)
        ax.set_xticks(range(0, t_max + 1, 5))
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, 0.945))
    fig.suptitle("A 2 pp supply shock: credibility holding vs. eroding (λ̄ = 0.8)",
                 x=0.06, ha="left", fontsize=13, color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.925))
    fig.savefig(out, dpi=200)
    plt.close(fig)


def plot_cost_vs_shock(grid: pd.DataFrame, out: Path) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7.5, 5))
    deltas = sorted(grid["delta"].unique())
    for color, d in zip(SERIES_COLORS, deltas):
        g = grid[grid["delta"] == d].sort_values("s")
        label = "δ = 0 (holds)" if d == 0 else f"δ = {d:g}"
        ax.plot(g["s"], g["unemployment_cost"], color=color, linewidth=2,
                marker="o", markersize=8, markeredgecolor="white", markeredgewidth=2,
                label=label)
        last = g.iloc[-1]
        ax.annotate(f"{label}: {last['unemployment_cost']:.1f}", (last["s"], last["unemployment_cost"]),
                    xytext=(10, 0), textcoords="offset points", va="center", fontsize=8.5, color=INK)
    _style(ax, "Unemployment cost of a supply shock, by erosion speed (λ̄ = 0.8)",
           "cumulative unemployment gap (point-years)")
    ax.set_xlabel("Supply shock size s (pp)", fontsize=9, color=INK_SECONDARY)
    ax.set_xticks(sorted(grid["s"].unique()))
    ax.set_xlim(0.8, 3.75)
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(out, dpi=200)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main: baseline, validation, Section 6 sensitivity checks
# ---------------------------------------------------------------------------

def main() -> None:
    import matplotlib
    matplotlib.use("Agg")

    OUTPUT_DIR.mkdir(exist_ok=True)
    pd.set_option("display.width", 140)
    pd.set_option("display.precision", 2)

    # Validation: credibility-holds case vs. closed form (README "Validation")
    sim = summarize(simulate(BASELINE), BASELINE)["unemployment_cost"]
    exact = closed_form_unemployment_cost(BASELINE)
    print(f"Validation (delta = 0): simulated {sim:.6f} vs closed form {exact:.6f} point-years")
    if abs(sim - exact) > 1e-6:
        raise RuntimeError("Simulation does not match the closed-form solution.")

    # Baseline scenarios
    paths = {name: simulate(p) for name, p in SCENARIOS.items()}
    pd.concat([df.assign(scenario=name) for name, df in paths.items()]).to_csv(
        OUTPUT_DIR / "baseline_paths.csv", index=False)
    summary = pd.DataFrame(
        [{"scenario": name, "delta": p.delta, **summarize(paths[name], p)} for name, p in SCENARIOS.items()])
    summary = add_extra_cost(summary.assign(key=0), by=["key"]).drop(columns="key")
    summary.to_csv(OUTPUT_DIR / "baseline_summary.csv", index=False)
    print("\nBaseline scenarios")
    print(summary[["scenario", "unemployment_cost", "output_cost", "peak_unemployment_gap",
                   "cum_excess_inflation", "credibility_at_T", "years_to_target",
                   "cost_multiple_vs_holding"]].to_string(index=False))

    # Section 6.1: erosion speed x shock size
    erosion = add_extra_cost(run_grid(BASELINE, delta=[0, 0.05, 0.1, 0.2], s=[1, 2, 3]), by=["s"])
    erosion.to_csv(OUTPUT_DIR / "sensitivity_erosion_shock.csv", index=False)
    print("\nSection 6.1: unemployment cost (point-years), rows = delta, columns = shock size s")
    print(erosion.pivot(index="delta", columns="s", values="unemployment_cost").to_string())

    # Section 6.2: starting credibility
    cred = add_extra_cost(run_grid(BASELINE, lam_bar=[0.5, 0.8, 1.0], delta=[0, 0.1]), by=["lam_bar"])
    cred.to_csv(OUTPUT_DIR / "sensitivity_credibility.csv", index=False)
    print("\nSection 6.2: unemployment cost (point-years), rows = lam_bar, columns = delta")
    print(cred.pivot(index="lam_bar", columns="delta", values="unemployment_cost").to_string())

    # Section 6.3: Phillips curve slope
    slope = add_extra_cost(run_grid(BASELINE, beta=[0.1, 0.2, 0.4, 0.5], delta=[0, 0.1]), by=["beta"])
    slope.to_csv(OUTPUT_DIR / "sensitivity_slope.csv", index=False)
    print("\nSection 6.3: unemployment cost (point-years) and convergence, by beta")
    print(slope[["beta", "delta", "unemployment_cost", "inflation_at_T", "converged"]].to_string(index=False))
    if not slope["converged"].all():
        print("WARNING: some slope cases did not converge within T periods.")

    # Figures
    plot_baseline_paths(paths, OUTPUT_DIR / "fig1_baseline_paths.png")
    plot_cost_vs_shock(erosion, OUTPUT_DIR / "fig2_cost_vs_shock.png")

    with open(OUTPUT_DIR / "parameters_used.txt", "w") as f:
        for k, val in asdict(BASELINE).items():
            f.write(f"{k} = {val}\n")
    print(f"\nWrote tables and figures to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
