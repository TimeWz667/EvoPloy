"""InMemoryBackend: no persistence -- pure Python lists. Fast, gone at exit."""

from __future__ import annotations

from evoploy.records.backends.base import StorageBackend
from evoploy.records.schema import PlayerRecord, RealisationLog


class InMemoryBackend(StorageBackend):
    def __init__(self):
        self._player_records: list[PlayerRecord] = []
        self._realisation_logs: list[RealisationLog] = []

    def insert_player_record(self, record: PlayerRecord) -> None:
        self._player_records.append(record)

    def insert_realisation_log(self, log: RealisationLog) -> None:
        self._realisation_logs.append(log)

    def query_player_records(self, player_id=None, generation=None, realisation_id=None):
        return [
            r
            for r in self._player_records
            if (player_id is None or r.player_id == player_id)
            and (generation is None or r.generation == generation)
            and (realisation_id is None or r.realisation_id == realisation_id)
        ]

    def query_realisation_logs(self, generation=None, realisation_id=None):
        return [
            log
            for log in self._realisation_logs
            if (generation is None or log.generation == generation)
            and (realisation_id is None or log.realisation_id == realisation_id)
        ]

    def all_player_records(self):
        return list(self._player_records)

    def all_realisation_logs(self):
        return list(self._realisation_logs)
