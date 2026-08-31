"""
StorageBackend: common interface implemented by every persistence option
(in-memory, SQLite; SQLAlchemy/Mongo are optional-dependency stubs).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from evoploy.records.schema import PlayerRecord, RealisationLog


class StorageBackend(ABC):
    @abstractmethod
    def insert_player_record(self, record: PlayerRecord) -> None:
        raise NotImplementedError

    @abstractmethod
    def insert_realisation_log(self, log: RealisationLog) -> None:
        raise NotImplementedError

    @abstractmethod
    def query_player_records(
        self,
        player_id: str | None = None,
        generation: int | None = None,
        realisation_id: str | None = None,
    ) -> list[PlayerRecord]:
        raise NotImplementedError

    @abstractmethod
    def query_realisation_logs(
        self, generation: int | None = None, realisation_id: str | None = None
    ) -> list[RealisationLog]:
        raise NotImplementedError

    @abstractmethod
    def all_player_records(self) -> list[PlayerRecord]:
        raise NotImplementedError

    @abstractmethod
    def all_realisation_logs(self) -> list[RealisationLog]:
        raise NotImplementedError
