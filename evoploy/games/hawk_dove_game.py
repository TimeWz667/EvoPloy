"""Classic Hawk-Dove game mechanics: the Action enum and payoff matrix."""
from __future__ import annotations

from enum import Enum


class Action(Enum):
    HAWK = "Hawk"
    DOVE = "Dove"


V = 2.0   # value of the contested resource
C = 4.0   # cost of injury when two Hawks fight
# Analytical ESS (mixed-strategy hawk probability) for reference: V / C = 0.5

_PAYOFF_TABLE = {
    (Action.HAWK, Action.HAWK): ((V - C) / 2, (V - C) / 2),
    (Action.HAWK, Action.DOVE): (V, 0.0),
    (Action.DOVE, Action.HAWK): (0.0, V),
    (Action.DOVE, Action.DOVE): (V / 2, V / 2),
}


def hawk_dove_payoff(action_a: Action, action_b: Action) -> tuple[float, float]:
    return _PAYOFF_TABLE[(action_a, action_b)]


def expected_payoff(action: Action, opponent_hawk_rate: float) -> float:
    """
    Expected payoff of ``action`` against an opponent playing Hawk with
    probability ``opponent_hawk_rate`` -- used by the Rational strategy.
    """
    hawk_result, _ = hawk_dove_payoff(action, Action.HAWK)
    dove_result, _ = hawk_dove_payoff(action, Action.DOVE)
    return opponent_hawk_rate * hawk_result + (1 - opponent_hawk_rate) * dove_result
