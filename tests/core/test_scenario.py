"""Coverage for the Scenario / Environment / Arbiter abstract layer."""

from __future__ import annotations

import random

import pytest

from evoploy.core.scenario import Arbiter, Environment, Scenario


class MinimalEnvironment(Environment):
    """Implements only the one truly-abstract method."""

    def advance(self, aggregated_actions: dict) -> None:
        return super().advance(aggregated_actions)


class MinimalArbiter(Arbiter):
    def submit_claim(self, player_id, action):
        return super().submit_claim(player_id, action)

    def resolve(self, environment):
        return super().resolve(environment)

    def payoff_for(self, player_id, environment):
        return super().payoff_for(player_id, environment)


class MinimalScenario(Scenario):
    def build_deployment(self, player_agent_specs, capacity, seed):
        return super().build_deployment(player_agent_specs, capacity, seed)

    def build_environment(self, deployment, rng):
        return super().build_environment(deployment, rng)

    def build_arbiter(self):
        return super().build_arbiter()


def test_environment_defaults():
    env = MinimalEnvironment()
    assert env.is_terminal() is False
    assert env.perceive(placement=None) == {}
    assert env.stats() == {}


def test_environment_advance_is_abstract():
    with pytest.raises(NotImplementedError):
        MinimalEnvironment().advance({})


def test_arbiter_methods_are_abstract():
    arbiter = MinimalArbiter()
    with pytest.raises(NotImplementedError):
        arbiter.submit_claim("p", "a")
    with pytest.raises(NotImplementedError):
        arbiter.resolve(environment=None)
    with pytest.raises(NotImplementedError):
        arbiter.payoff_for("p", environment=None)


def test_scenario_methods_are_abstract():
    scenario = MinimalScenario()
    with pytest.raises(NotImplementedError):
        scenario.build_deployment([], 0, None)
    with pytest.raises(NotImplementedError):
        scenario.build_environment(None, random.Random(0))
    with pytest.raises(NotImplementedError):
        scenario.build_arbiter()


def test_cannot_instantiate_incomplete_subclass():
    with pytest.raises(TypeError):
        Environment()
    with pytest.raises(TypeError):
        Arbiter()
    with pytest.raises(TypeError):
        Scenario()
