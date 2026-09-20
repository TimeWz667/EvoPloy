"""Coverage for the Strategy abstract base."""

from __future__ import annotations

import math
import random

import pytest

from evoploy.core.strategy import DiscreteChoiceStrategy, Strategy


class MinimalStrategy(Strategy):
    def estimate_utility(self, perception, traits, history):
        return super().estimate_utility(perception, traits, history)

    def decide(self, perception, traits, history):
        return super().decide(perception, traits, history)


def test_abstract_methods_raise():
    s = MinimalStrategy()
    with pytest.raises(NotImplementedError):
        s.estimate_utility({}, {}, [])
    with pytest.raises(NotImplementedError):
        s.decide({}, {}, [])


def test_mutate_default_is_noop():
    s = MinimalStrategy()
    assert s.mutate(random.Random(0)) is None


def test_requires_perception_defaults_true():
    assert MinimalStrategy.requires_perception is True


def test_cannot_instantiate_bare_strategy():
    with pytest.raises(TypeError):
        Strategy()


# ------------------------------------------------------ DiscreteChoiceStrategy


class TwoAlternativeChoice(DiscreteChoiceStrategy):
    """Fixed two-alternative feature map, for exercising the base class alone."""

    def alternative_features(self, perception, traits, history):
        return {"a": {"x": perception.get("x_a", 0.0)}, "b": {"x": perception.get("x_b", 0.0)}}


class IncompleteChoice(DiscreteChoiceStrategy):
    """Deliberately omits alternative_features -- must stay uninstantiable."""


class SuperCallingChoice(DiscreteChoiceStrategy):
    def alternative_features(self, perception, traits, history):
        return super().alternative_features(perception, traits, history)


def test_cannot_instantiate_without_alternative_features():
    with pytest.raises(TypeError):
        IncompleteChoice(beta={})


def test_alternative_features_base_raises():
    with pytest.raises(NotImplementedError):
        SuperCallingChoice(beta={}).alternative_features({}, {}, [])


def test_decide_matches_analytic_softmax_probability():
    strategy = TwoAlternativeChoice(beta={"x": 1.0})
    # utility gap of log(3) -> analytic P(a) = 3/4, P(b) = 1/4
    perception = {"x_a": math.log(3), "x_b": 0.0}
    random.seed(0)
    n = 4000
    picks_a = sum(1 for _ in range(n) if strategy.decide(perception, {}, []) == "a")
    assert abs(picks_a / n - 0.75) < 0.05


def test_estimate_utility_matches_log_sum_exp():
    strategy = TwoAlternativeChoice(beta={"x": 1.0})
    perception = {"x_a": 1.0, "x_b": 2.0}
    expected = math.log(math.exp(1.0) + math.exp(2.0))
    assert strategy.estimate_utility(perception, {}, []) == pytest.approx(expected)


def test_large_utilities_stay_numerically_stable():
    strategy = TwoAlternativeChoice(beta={"x": 1.0})
    perception = {"x_a": 800.0, "x_b": 799.0}
    utility = strategy.estimate_utility(perception, {}, [])
    assert math.isfinite(utility)
    assert strategy.decide(perception, {}, []) in ("a", "b")


def test_mutate_jitters_existing_keys_only():
    strategy = TwoAlternativeChoice(beta={"x": 1.0, "y": -2.0})
    rng = random.Random(0)
    original = dict(strategy.beta)
    for _ in range(50):
        strategy.mutate(rng)
    assert set(strategy.beta.keys()) == set(original.keys())
    assert strategy.beta != original
