"""Serializer: archiving contract for MetaRecorder.archive()/restore()."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Serializer(ABC):
    @abstractmethod
    def dump(self, data: dict, path: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def load(self, path: str) -> dict:
        raise NotImplementedError
