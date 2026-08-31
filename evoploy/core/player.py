"""
Player: holds a persistent strategy, traits, a utility function, and
short-term memory (current + last generation only). Long-term history
lives in the MetaRecorder, never here.
"""
from __future__ import annotations

import statistics
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from evoploy.core.strategy import Strategy


@dataclass
class PlayerRecord:
    """One logged realisation outcome for this player (short-term, in-memory)."""
    generation: int
    realisation_id: str
    action: Any
    payoff: float                # utility, post calculate_utility()
    agent_ids: list
    context: dict = field(default_factory=dict)


class Player:
    def __init__(
        self,
        strategy: "Strategy",
        traits: dict | None = None,
        utility_fn: Optional[Callable[[float, dict], float]] = None,
        data_offset: Optional[Callable[[dict], float]] = None,
        player_id: str | None = None,
        recorder: Optional[object] = None,
    ):
        self.id = player_id or str(uuid.uuid4())
        self.strategy = strategy                 # persists for the player's lifetime
        self.traits = traits or {}
        self.utility_fn = utility_fn or (lambda raw_payoff, traits: raw_payoff)
        self.data_offset = data_offset
        self.recorder = recorder

        self.generation: int = 0
        self._current_gen_records: list[PlayerRecord] = []
        self._last_gen_records: list[PlayerRecord] = []   # completed gen, visible to strategy

    # ------------------------------------------------------------------ utility
    def calculate_utility(self, raw_payoff: float) -> float:
        """Apply the utility function plus an optional external-dataset offset."""
        offset = self.data_offset(self.traits) if self.data_offset else 0.0
        return self.utility_fn(raw_payoff, self.traits) + offset

    def keep_record(
        self,
        action: Any,
        raw_payoff: float,
        realisation_id: str,
        agent_ids: list,
        context: dict | None = None,
    ) -> PlayerRecord:
        """Convert a raw payoff into utility and append to short-term memory."""
        utility = self.calculate_utility(raw_payoff)
        record = PlayerRecord(
            generation=self.generation,
            realisation_id=realisation_id,
            action=action,
            payoff=utility,
            agent_ids=list(agent_ids),
            context=context or {},
        )
        self._current_gen_records.append(record)
        return record

    # -------------------------------------------------------------- generations
    def advance_generation(self) -> None:
        """
        Roll the current generation's records into 'last generation', clear
        current, bump the counter. self.strategy is untouched.
        """
        self._last_gen_records = self._current_gen_records
        self._current_gen_records = []
        self.generation += 1

    def visible_history(self) -> list[PlayerRecord]:
        """
        Incomplete-information window for Strategy.decide(): only the most
        recently completed generation's records.
        """
        return list(self._last_gen_records)

    # ------------------------------------------------------------------ signals
    def payoff_history(self) -> list[float]:
        return [r.payoff for r in self._last_gen_records]

    def action_history(self) -> list[Any]:
        return [r.action for r in self._last_gen_records]

    def mean_payoff(self) -> float:
        """Fitness signal: mean utility over every record logged last generation."""
        hist = self.payoff_history()
        return sum(hist) / len(hist) if hist else 0.0

    def variance_payoff(self) -> float:
        """Risk signal: population variance of last generation's payoffs."""
        hist = self.payoff_history()
        return statistics.pvariance(hist) if len(hist) > 1 else 0.0
