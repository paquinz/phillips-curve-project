"""Checks the simulation against the README's closed form and expected outcomes."""

from dataclasses import replace

import numpy as np
import pytest

from simulate import (
    BASELINE,
    SCENARIOS,
    Params,
    closed_form_unemployment_cost,
    simulate,
    summarize,
)


@pytest.mark.parametrize("changes", [
    {},
    {"lam_bar": 0.5},
    {"rho_v": 0.0},
    {"rho_v": 0.75, "s": 3.0},
    {"beta": 0.2, "phi": 0.5},
])
def test_holding_case_matches_closed_form(changes):
    # The closed form is an infinite-horizon sum; use a long horizon so the
    # truncated tail (e.g. 0.75**39 for a persistent shock) is negligible.
    p = replace(BASELINE, delta=0.0, T=200, **changes)
    sim = summarize(simulate(p), p)["unemployment_cost"]
    assert sim == pytest.approx(closed_form_unemployment_cost(p), abs=1e-9)


def test_holding_path_follows_ar1_recursion():
    p = replace(BASELINE, delta=0.0)
    df = simulate(p)
    x = df["inflation"].to_numpy() - p.pi_star
    rho = (1 - p.lam_bar) * (1 - p.beta * p.phi)
    np.testing.assert_allclose(x[1:], rho * x[:-1] + df["shock_v"].to_numpy()[1:], atol=1e-12)


def test_full_anchoring_is_costless():
    p = replace(BASELINE, lam_bar=1.0, delta=0.0)
    df = simulate(p)
    assert summarize(df, p)["unemployment_cost"] == pytest.approx(0.0, abs=1e-12)
    np.testing.assert_allclose(df["inflation"], p.pi_star + df["shock_v"], atol=1e-12)


def test_no_shock_stays_in_steady_state():
    p = replace(BASELINE, s=0.0, delta=0.2)
    df = simulate(p)
    np.testing.assert_allclose(df["inflation"], p.pi_star)
    np.testing.assert_allclose(df["unemployment"], p.u_n)
    np.testing.assert_allclose(df["credibility_lam"], p.lam_bar)


@pytest.mark.parametrize("delta", [0.0, 0.1, 0.5, 2.0])
def test_credibility_stays_in_bounds_and_never_rises(delta):
    p = replace(BASELINE, delta=delta, s=3.0)
    lam = simulate(p)["credibility_lam"].to_numpy()
    assert lam.min() >= 0.0 and lam.max() <= p.lam_bar
    assert np.all(np.diff(lam) <= 1e-15)
    if delta == 0.0:
        np.testing.assert_allclose(lam, p.lam_bar)


def test_output_cost_is_kappa_times_unemployment_cost():
    p = SCENARIOS["Moderate erosion"]
    out = summarize(simulate(p), p)
    assert out["output_cost"] == pytest.approx(p.kappa * out["unemployment_cost"])


def test_faster_erosion_costs_more():
    costs = [summarize(simulate(replace(BASELINE, delta=d)), BASELINE)["unemployment_cost"]
             for d in (0.0, 0.05, 0.1, 0.2)]
    assert costs == sorted(costs) and costs[0] < costs[-1]


@pytest.mark.parametrize("name, cost, lam_T, years", [
    ("Credibility holds", 0.91, 0.80, 6),
    ("Moderate erosion", 3.44, 0.19, 8),
    ("Fast erosion", 7.76, 0.00, 10),
])
def test_reproduces_readme_expected_outcomes(name, cost, lam_T, years):
    p = SCENARIOS[name]
    out = summarize(simulate(p), p)
    assert out["unemployment_cost"] == pytest.approx(cost, abs=0.005)
    assert out["credibility_at_T"] == pytest.approx(lam_T, abs=0.005)
    assert out["years_to_target"] == years
    assert out["peak_inflation"] == pytest.approx(4.0)
    assert out["converged"]


@pytest.mark.parametrize("bad", [{"lam_bar": 1.2}, {"lam_bar": -0.1}, {"delta": -0.1}, {"T": 0}])
def test_rejects_invalid_parameters(bad):
    with pytest.raises(ValueError):
        simulate(replace(BASELINE, **bad))


def test_warns_when_policy_would_oscillate():
    with pytest.warns(UserWarning, match="oscillate"):
        simulate(Params(beta=0.5, phi=2.5))
