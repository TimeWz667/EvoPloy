"""Coverage for the reference EpidemicScenario example."""

from __future__ import annotations

import random

from evoploy.examples.epidemic import EpidemicScenario


def _env(**overrides):
    config = {
        "population": 30,
        "initial_infected": 3,
        "initial_resources": 0.0,
        "beta": 0.05,
        "gamma": 0.6,
    }
    config.update(overrides)
    return EpidemicScenario(config).build_environment(deployment=None, rng=random.Random(0))


def test_compartments_conserve_population():
    env = _env()
    total = sum(env.compartments.values())
    for _ in range(20):
        env.advance({"total_granted": 0.0})
        assert sum(env.compartments.values()) == total


def test_epidemic_burns_out_and_is_terminal():
    env = _env()
    for _ in range(200):
        if env.is_terminal():
            break
        env.advance({"total_granted": 0.0})
    assert env.is_terminal()
    assert env.compartments["I"] == 0


def test_proportional_arbiter_splits_scarce_pool():
    scenario = EpidemicScenario({"population": 10, "initial_infected": 1, "initial_resources": 6.0})
    env = scenario.build_environment(None, random.Random(0))
    arbiter = scenario.build_arbiter()

    arbiter.submit_claim("a", 6.0)
    arbiter.submit_claim("b", 2.0)
    aggregated = arbiter.resolve(env)

    assert aggregated["total_granted"] == 6.0  # capped at the pool
    assert arbiter.payoff_for("a", env) > arbiter.payoff_for("b", env)
    # claims 6:2 -> scale 6/8 -> a granted 4.5, payoff = 0.9 * 4.5
    assert abs(arbiter.payoff_for("a", env) - 4.5 * 0.9) < 1e-9
    assert abs(arbiter.payoff_for("b", env) - 1.5 * 0.9) < 1e-9


def test_perceive_reports_infected_fraction_and_pool():
    env = _env(initial_resources=5.0)
    p = env.perceive(placement=None)
    assert p["resource_pool"] == 5.0
    assert 0.0 < p["infected_fraction"] < 1.0
