"""
MongoBackend: document-store backend. Optional dependency, and not
implemented in this release -- use SQLiteBackend for persistence, or
contribute an implementation. Kept here so the interface is discoverable.
"""

from __future__ import annotations

from evoploy.records.backends.base import StorageBackend
from evoploy.records.schema import PlayerRecord, RealisationLog

_MSG = (
    "MongoBackend is not implemented in this release. "
    "Install the extra with `pip install evoploy[mongodb]` and provide an "
    "implementation, or use SQLiteBackend for local persistence."
)


class MongoBackend(StorageBackend):
    def __init__(
        self,
        connection_url: str = "mongodb://localhost:27017",
        db_name: str = "evoploy",
    ):
        raise NotImplementedError(_MSG)

    def insert_player_record(self, record: PlayerRecord) -> None:
        raise NotImplementedError(_MSG)

    def insert_realisation_log(self, log: RealisationLog) -> None:
        raise NotImplementedError(_MSG)

    def query_player_records(self, player_id=None, generation=None, realisation_id=None):
        raise NotImplementedError(_MSG)

    def query_realisation_logs(self, generation=None, realisation_id=None):
        raise NotImplementedError(_MSG)

    def all_player_records(self):
        raise NotImplementedError(_MSG)

    def all_realisation_logs(self):
        raise NotImplementedError(_MSG)
