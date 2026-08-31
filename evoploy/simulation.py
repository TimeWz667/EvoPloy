"""
Top-level orchestrator: wires Population + Battlefield + Allocator +
Scenario + MetaRecorder together and drives the full multi-generation run.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from evoploy.core.allocator import InstanceAllocator
    from evoploy.core.battlefield import Battlefield
    from evoploy.core.population import Population
    from evoploy.records.recorder import MetaRecorder


class Simulation:
    def __init__(
        self,
        population: "Population",
        battlefield: "Battlefield",
        allocator: "InstanceAllocator",
        recorder: "MetaRecorder",
        capacity: int,
        steps_per_generation: int = 1,
        realisations_per_generation: int = 1,
    ):
        self.population = population
        self.battlefield = battlefield
        self.allocator = allocator
        self.recorder = recorder
        self.capacity = capacity
        self.steps_per_generation = steps_per_generation
        self.realisations_per_generation = realisations_per_generation

    def run_generation(self) -> None:
        """One full generation: deploy -> aggregate -> select/mutate -> advance."""
        self.battlefield.deploy(
            players=self.population.players,
            capacity=self.capacity,
            allocator=self.allocator,
            steps=self.steps_per_generation,
            realisations=self.realisations_per_generation,
            recorder=self.recorder,
        )
        self.population.advance_generation()

    def run(self, generations: int) -> None:
        for _ in range(generations):
            self.run_generation()
