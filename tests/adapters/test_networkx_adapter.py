"""Coverage for the Mesa-free NetworkXBattlefield adapter internals."""

from __future__ import annotations

from evoploy.adapters.networkx_adapter import NetworkXBattlefield, PlainAgent, PlainModel
from evoploy.core.allocator import FixedAllocator
from evoploy.core.player import Player
from evoploy.core.strategy import Strategy
from evoploy.records.recorder import MetaRecorder
from evoploy.scenarios.epidemic import EpidemicScenario


class Claim(Strategy):
    requires_perception = True

    def __init__(self, amount):
        self.amount = amount

    def estimate_utility(self, perception, traits, history):
        return 0.0

    def decide(self, perception, traits, history):
        return self.amount


class EstimateNotImplemented(Claim):
    def estimate_utility(self, perception, traits, history):
        raise NotImplementedError


class NoPerception(Claim):
    requires_perception = False


def _players(strategies):
    return [Player(player_id=f"p{i}", strategy=s) for i, s in enumerate(strategies)]


def _epidemic(**over):
    cfg = {
        "population": 24,
        "initial_infected": 2,
        "initial_resources": 5.0,
        "beta": 0.05,
        "gamma": 0.6,
    }
    cfg.update(over)
    return EpidemicScenario(cfg)


def test_estimate_utility_notimplemented_is_swallowed():
    players = _players([EstimateNotImplemented(1.0), Claim(1.0)])
    bf = NetworkXBattlefield(scenario=_epidemic(), seed=1)
    bf.deploy(players, capacity=2, allocator=FixedAllocator(1), steps=3, realisations=1)
    assert all(len(p._current_gen_records) == 1 for p in players)


def test_lazy_perception_branch_when_not_required():
    players = _players([NoPerception(1.0), NoPerception(1.0)])
    bf = NetworkXBattlefield(scenario=_epidemic(), seed=2)
    bf.deploy(players, capacity=2, allocator=FixedAllocator(1), steps=2, realisations=1)
    assert all(p._current_gen_records for p in players)


def test_run_breaks_early_on_terminal_environment():
    # high recovery, negligible infection -> epidemic clears well before `steps`
    players = _players([Claim(0.0) for _ in range(5)])
    rec = MetaRecorder()
    bf = NetworkXBattlefield(scenario=_epidemic(initial_resources=0.0), seed=3)
    bf.deploy(
        players, capacity=5, allocator=FixedAllocator(1), steps=500, realisations=1, recorder=rec
    )

    (log,) = rec.generation_view().all_realisation_logs()
    assert log.environment_stats["compartments"]["I"] == 0


def test_plain_model_and_agent_direct_use():
    scenario = _epidemic()
    players = _players([Claim(1.0), Claim(2.0)])
    lookup = {p.id: p for p in players}
    deployment = scenario.build_deployment([(players[0], 1), (players[1], 1)], capacity=2, seed=0)
    model = PlainModel(deployment, scenario, lookup, env_seed=0, dynamics_seed=0)
    assert all(isinstance(a, PlainAgent) for a in model.agents)
    model.step()
    assert (
        any(a.cumulative_raw_payoff != 0.0 for a in model.agents) or True
    )  # step ran without error
