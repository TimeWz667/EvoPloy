"""Coverage for the AgentpyBattlefield stub."""

from __future__ import annotations

import pytest

from evoploy.adapters.agentpy_adapter import AgentpyBattlefield
from evoploy.core.battlefield import Battlefield


def test_is_a_battlefield_subclass():
    assert issubclass(AgentpyBattlefield, Battlefield)


def test_all_methods_raise_not_implemented():
    bf = AgentpyBattlefield(scenario=None)
    with pytest.raises(NotImplementedError):
        bf.build_deployment([], 0, None)
    with pytest.raises(NotImplementedError):
        bf.build_model(None, {})
    with pytest.raises(NotImplementedError):
        bf.run(None, 1)
