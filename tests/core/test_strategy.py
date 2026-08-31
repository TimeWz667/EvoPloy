"""Coverage for the Strategy abstract base."""

from __future__ import annotations

import random

import pytest

from evoploy.core.strategy import Strategy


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
