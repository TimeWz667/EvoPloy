"""
Battlefield: the adapter contract between the evolutionary layer (Player,
Population) and an underlying execution engine (Mesa by default, or a plain
Python scheduler). ``deploy()`` is concrete on the base class and owns:

  - one InstanceAllocator call (capacity -> per-player instance counts)
  - one DeploymentSpec build per generation (fixed layout/neighbors/resources)
  - a shared generation_seed for deployment + environment initial state
  - a per-realisation dynamics_seed for in-run stochasticity
  - writing results through a realisation-scoped BattlefieldView

Subclasses implement build_deployment / build_model / run.

``seed`` defaults to ``DEFAULT_SEED`` (11667), so a battlefield is
reproducible out of the box: this value is what the derived generation and
dynamics seeds count up from, and it is what Mesa feeds to ``numpy.random``
(its per-model ``Generator``) and to the stdlib ``random`` streams the
adapters build. Pass ``seed=None`` for OS entropy, or any other int.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from evoploy.records.schema import PlayerRecord as StoredPlayerRecord
from evoploy.records.schema import RealisationLog

if TYPE_CHECKING:
    from evoploy.core.allocator import InstanceAllocator
    from evoploy.core.deployment import DeploymentSpec
    from evoploy.core.player import Player
    from evoploy.core.scenario import Scenario
    from evoploy.records.recorder import MetaRecorder

#: Default RNG seed for a Battlefield (and therefore for numpy.random via
#: Mesa). Chosen once so runs are reproducible unless a seed is given.
DEFAULT_SEED = 11667


class Battlefield(ABC):
    def __init__(self, scenario: Scenario, seed: int | None = DEFAULT_SEED):
        self.scenario = scenario
        self.seed = seed

    # ------------------------------------------------------------- subclass API
    @abstractmethod
    def build_deployment(
        self,
        player_agent_specs: list[tuple[Player, int]],
        capacity: int,
        seed: int | None,
    ) -> DeploymentSpec:
        raise NotImplementedError

    @abstractmethod
    def build_model(
        self,
        deployment: DeploymentSpec,
        player_lookup: dict,
        env_seed: int | None = None,
        dynamics_seed: int | None = None,
    ):
        """Translate a DeploymentSpec + Scenario into a backend-native model."""
        raise NotImplementedError

    @abstractmethod
    def run(self, model, steps: int) -> dict:
        """
        Execute the backend simulation. Returns:
        {"agents": {agent_id: {"player_id": ..., "action": ..., "raw_payoff": ...}},
         "environment_stats": {...}}
        """
        raise NotImplementedError

    # ---------------------------------------------------------------- orchestration
    def deploy(
        self,
        players: list[Player],
        capacity: int,
        allocator: InstanceAllocator,
        steps: int = 1,
        realisations: int = 1,
        recorder: MetaRecorder | None = None,
    ) -> None:
        """
        One full generation's worth of battlefield activity. ONE
        DeploymentSpec is built and reused across all realisations; each
        realisation gets its own dynamics_seed for stochastic variation.
        """
        allocation = allocator.allocate(players, capacity)
        specs = [(p, allocation[p.id]) for p in players]
        player_lookup = {p.id: p for p in players}
        generation = players[0].generation if players else 0

        # ONE seed for the whole generation -- shared by deployment AND
        # environment initial state, so every realisation starts identically.
        generation_seed = self._next_seed()
        deployment = self.build_deployment(specs, capacity, seed=generation_seed)

        for _ in range(realisations):
            realisation_id = str(uuid.uuid4())
            dynamics_seed = self._next_seed()

            model = self.build_model(
                deployment,
                player_lookup,
                env_seed=generation_seed,
                dynamics_seed=dynamics_seed,
            )
            outcome = self.run(model, steps=steps)
            agent_outcomes = outcome["agents"]
            env_stats = outcome.get("environment_stats", {})
            agent_ids = list(agent_outcomes.keys())

            bf_view = recorder.battlefield_view(realisation_id) if recorder is not None else None

            for agent_id, data in agent_outcomes.items():
                player = player_lookup.get(data.get("player_id", agent_id))
                if player is None:
                    player = player_lookup.get(agent_id)
                if player is None:
                    continue

                record = player.keep_record(
                    action=data["action"],
                    raw_payoff=data["raw_payoff"],
                    realisation_id=realisation_id,
                    agent_ids=agent_ids,
                    context={"steps": steps, "dynamics_seed": dynamics_seed},
                )
                if bf_view is not None:
                    bf_view.write_player_record(
                        StoredPlayerRecord(
                            player_id=player.id,
                            generation=player.generation,
                            realisation_id=realisation_id,
                            action=record.action,
                            raw_payoff=data["raw_payoff"],
                            utility=record.payoff,
                            agent_ids=agent_ids,
                            context=record.context,
                        )
                    )

            if bf_view is not None:
                bf_view.write_realisation_log(
                    RealisationLog(
                        realisation_id=realisation_id,
                        generation=generation,
                        generation_seed=generation_seed,
                        dynamics_seed=dynamics_seed,
                        agent_ids=agent_ids,
                        environment_stats=env_stats,
                    )
                )

    def _next_seed(self) -> int | None:
        if self.seed is None:
            return None
        self.seed += 1
        return self.seed
