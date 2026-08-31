"""
MetaRecorder: single source of truth for the whole model. Owns ONE
StorageBackend instance (in-memory default, or SQLite); hands out scoped
views (GenerationView, BattlefieldView, PlayerView) rather than exposing
the backend directly. Also provides archive/restore via pluggable
Serializer adapters (JSON, pickle).
"""

from __future__ import annotations

from evoploy.records.backends.base import StorageBackend
from evoploy.records.backends.memory import InMemoryBackend
from evoploy.records.serializers.base import Serializer
from evoploy.records.views import BattlefieldView, GenerationView, PlayerView


class MetaRecorder:
    def __init__(self, backend: StorageBackend | None = None):
        self.backend = backend or InMemoryBackend()

    def generation_view(self) -> GenerationView:
        return GenerationView(self.backend)

    def battlefield_view(self, realisation_id: str) -> BattlefieldView:
        return BattlefieldView(self.backend, realisation_id)

    def player_view(self, player_id: str) -> PlayerView:
        return PlayerView(self.backend, player_id)

    def archive(self, path: str, serializer: Serializer) -> None:
        gv = self.generation_view()
        serializer.dump(
            {
                "player_records": gv.all_player_records(),
                "realisation_logs": gv.all_realisation_logs(),
            },
            path,
        )

    def restore(self, path: str, serializer: Serializer) -> dict:
        """Load archived data back; caller replays it into a backend as needed."""
        return serializer.load(path)
