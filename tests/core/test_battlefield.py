"""Tests for Battlefield.deploy() orchestration, using a fake backend."""

from __future__ import annotations

import pytest

from evoploy.core.allocator import FixedAllocator
from evoploy.core.battlefield import DEFAULT_SEED, Battlefield
from evoploy.core.deployment import AgentPlacement, DeploymentSpec
from evoploy.core.player import Player
from evoploy.examples.hawk_dove import Action, AlwaysHawk
from evoploy.records.recorder import MetaRecorder


class FakeBattlefield(Battlefield):
    """Records the seeds it was handed; produces one deterministic outcome per agent."""

    def __init__(self, seed=DEFAULT_SEED):
        super().__init__(scenario=None, seed=seed)
        self.deployments_built = 0
        self.env_seeds: list = []
        self.dynamics_seeds: list = []

    def build_deployment(self, player_agent_specs, capacity, seed=None):
        self.deployments_built += 1
        placements = []
        for player, n in player_agent_specs:
            for idx in range(n):
                placements.append(
                    AgentPlacement(
                        player_id=player.id,
                        instance_index=idx,
                        location=f"{player.id}:{idx}",
                        neighbor_ids=[],
                    )
                )
        return DeploymentSpec(placements=placements, initial_resources={}, layout_seed=seed)

    def build_model(self, deployment, player_lookup, env_seed=None, dynamics_seed=None):
        self.env_seeds.append(env_seed)
        self.dynamics_seeds.append(dynamics_seed)
        return deployment

    def run(self, model: DeploymentSpec, steps: int) -> dict:
        return {
            "agents": {
                p.location: {"player_id": p.player_id, "action": Action.HAWK, "raw_payoff": 1.5}
                for p in model.placements
            },
            "environment_stats": {"ok": True},
        }


def _players(n=3):
    return [Player(player_id=f"p{i}", strategy=AlwaysHawk()) for i in range(n)]


def test_one_deployment_reused_across_realisations():
    bf = FakeBattlefield(seed=10)
    bf.deploy(_players(), capacity=3, allocator=FixedAllocator(1), realisations=4)
    assert bf.deployments_built == 1


def test_shared_generation_seed_but_distinct_dynamics_seeds():
    bf = FakeBattlefield(seed=100)
    bf.deploy(_players(), capacity=3, allocator=FixedAllocator(1), realisations=3)
    assert len(set(bf.env_seeds)) == 1  # identical env seed
    assert len(set(bf.dynamics_seeds)) == 3  # unique per realisation
    assert bf.env_seeds[0] not in bf.dynamics_seeds


def test_records_written_for_every_realisation():
    rec = MetaRecorder()
    players = _players(3)
    bf = FakeBattlefield(seed=1)
    bf.deploy(players, capacity=3, allocator=FixedAllocator(1), realisations=5, recorder=rec)

    gv = rec.generation_view()
    assert len(gv.all_player_records()) == 15  # 3 players x 5 realisations
    assert len(gv.all_realisation_logs()) == 5
    assert all(log.environment_stats == {"ok": True} for log in gv.all_realisation_logs())
    # short-term player memory populated too
    assert all(len(p._current_gen_records) == 5 for p in players)


def test_explicit_none_seed_passes_none_seeds():
    bf = FakeBattlefield(seed=None)
    bf.deploy(_players(), capacity=3, allocator=FixedAllocator(1), realisations=2)
    assert bf.env_seeds == [None, None]
    assert bf.dynamics_seeds == [None, None]


def test_default_seed_constant_is_11667():
    assert DEFAULT_SEED == 11667


def test_default_battlefield_derives_int_seeds_from_default_and_is_reproducible():
    def run():
        bf = FakeBattlefield()  # no seed -> DEFAULT_SEED
        bf.deploy(_players(), capacity=3, allocator=FixedAllocator(1), realisations=3)
        return bf.env_seeds, bf.dynamics_seeds

    env_seeds, dynamics_seeds = run()
    # generation seed is DEFAULT_SEED + 1; then one dynamics seed per realisation
    assert env_seeds == [DEFAULT_SEED + 1] * 3
    assert dynamics_seeds == [DEFAULT_SEED + 2, DEFAULT_SEED + 3, DEFAULT_SEED + 4]
    assert run() == (env_seeds, dynamics_seeds)  # reproducible across instances


def test_deploy_with_no_players_is_a_noop():
    bf = FakeBattlefield(seed=1)
    bf.deploy([], capacity=0, allocator=FixedAllocator(1), realisations=2)
    assert bf.deployments_built == 1


class AgentIdIsPlayerIdBattlefield(FakeBattlefield):
    """Outcome payloads omit 'player_id' -> deploy() must fall back to agent_id."""

    def run(self, model, steps: int) -> dict:
        return {
            "agents": {
                p.player_id: {"action": Action.HAWK, "raw_payoff": 2.0} for p in model.placements
            },
            "environment_stats": {},
        }


def test_deploy_falls_back_to_agent_id_as_player_id():
    rec = MetaRecorder()
    players = _players(3)
    AgentIdIsPlayerIdBattlefield(seed=1).deploy(
        players, capacity=3, allocator=FixedAllocator(1), realisations=1, recorder=rec
    )
    assert len(rec.generation_view().all_player_records()) == 3


class UnknownAgentBattlefield(FakeBattlefield):
    """Emits an outcome for an agent that maps to no known player."""

    def run(self, model, steps: int) -> dict:
        agents = {
            p.location: {"player_id": p.player_id, "action": Action.HAWK, "raw_payoff": 1.0}
            for p in model.placements
        }
        agents["ghost"] = {"player_id": "nobody", "action": Action.DOVE, "raw_payoff": 9.0}
        return {"agents": agents, "environment_stats": {}}


def test_deploy_skips_unknown_agents():
    rec = MetaRecorder()
    players = _players(3)
    UnknownAgentBattlefield(seed=1).deploy(
        players, capacity=3, allocator=FixedAllocator(1), realisations=1, recorder=rec
    )
    records = rec.generation_view().all_player_records()
    assert len(records) == 3
    assert "nobody" not in {r.player_id for r in records}


def test_abstract_methods_raise():
    class Bare(Battlefield):
        def build_deployment(self, s, c, seed):
            return super().build_deployment(s, c, seed)

        def build_model(self, d, pl, env_seed=None, dynamics_seed=None):
            return super().build_model(d, pl, env_seed, dynamics_seed)

        def run(self, model, steps):
            return super().run(model, steps)

    bf = Bare(scenario=None)
    with pytest.raises(NotImplementedError):
        bf.build_deployment([], 0, None)
    with pytest.raises(NotImplementedError):
        bf.build_model(None, {})
    with pytest.raises(NotImplementedError):
        bf.run(None, 1)
