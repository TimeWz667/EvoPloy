"""
Access-scoped views over a StorageBackend. This is where access rules are
structurally enforced, not just by convention:

- GenerationView  : full read access across all generations/realisations.
                    Used by Population and the FastAPI layer.
- BattlefieldView : write access, read restricted to the CURRENT realisation.
                    A Battlefield cannot query past realisations through it.
- PlayerView      : read-only, restricted to one player's own records. Used
                    for Population bookkeeping -- NEVER exposed to Strategy.decide().
"""

from __future__ import annotations

from evoploy.records.backends.base import StorageBackend
from evoploy.records.schema import PlayerRecord, RealisationLog


class GenerationView:
    def __init__(self, backend: StorageBackend):
        self._backend = backend

    def all_player_records(self) -> list[PlayerRecord]:
        return self._backend.all_player_records()

    def all_realisation_logs(self) -> list[RealisationLog]:
        return self._backend.all_realisation_logs()

    def player_records(self, player_id: str, generation: int | None = None) -> list[PlayerRecord]:
        return self._backend.query_player_records(player_id=player_id, generation=generation)

    def generation_records(self, generation: int) -> list[PlayerRecord]:
        return self._backend.query_player_records(generation=generation)

    def realisation_logs(self, generation: int | None = None) -> list[RealisationLog]:
        return self._backend.query_realisation_logs(generation=generation)


class BattlefieldView:
    def __init__(self, backend: StorageBackend, realisation_id: str):
        self._backend = backend
        self._realisation_id = realisation_id

    def write_player_record(self, record: PlayerRecord) -> None:
        if record.realisation_id != self._realisation_id:
            raise PermissionError("BattlefieldView can only write to its own realisation")
        self._backend.insert_player_record(record)

    def write_realisation_log(self, log: RealisationLog) -> None:
        if log.realisation_id != self._realisation_id:
            raise PermissionError("BattlefieldView can only write to its own realisation")
        self._backend.insert_realisation_log(log)

    def current_realisation_records(self) -> list[PlayerRecord]:
        return self._backend.query_player_records(realisation_id=self._realisation_id)


class PlayerView:
    def __init__(self, backend: StorageBackend, player_id: str):
        self._backend = backend
        self._player_id = player_id

    def own_records(self, generation: int | None = None) -> list[PlayerRecord]:
        return self._backend.query_player_records(player_id=self._player_id, generation=generation)
