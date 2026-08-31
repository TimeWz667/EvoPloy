"""SIR vaccination game mechanics: actions, health states, cost functions."""
from __future__ import annotations

from enum import Enum


class Action(Enum):
    VACCINATE = "Vaccinate"
    NO_VACCINATE = "NoVaccinate"


class Health(Enum):
    SUSCEPTIBLE = "S"
    INFECTED = "I"
    RECOVERED = "R"
    VACCINATED = "V"


BETA = 0.35                        # per-edge transmission probability per step
GAMMA = 0.25                       # recovery probability per step
INITIAL_INFECTED_FRACTION = 0.03
MAX_EPIDEMIC_STEPS = 30

COST_VACCINATION = 1.0
COST_INFECTION = 6.0


def realized_cost(action: Action, got_infected: bool) -> float:
    """Actual cost incurred this realisation -- returned as negative utility."""
    cost = 0.0
    if action is Action.VACCINATE:
        cost += COST_VACCINATION
    if got_infected:
        cost += COST_INFECTION
    return -cost


def expected_cost(action: Action, neighbor_vax_rate: float) -> float:
    """
    Rough ex-ante cost estimate (crude force-of-infection proxy), used by
    RationalVaccinator -- not a full epidemic model.
    """
    if action is Action.VACCINATE:
        return COST_VACCINATION
    infection_prob = min(1.0, max(0.0, BETA * (1 - neighbor_vax_rate)))
    return infection_prob * COST_INFECTION
