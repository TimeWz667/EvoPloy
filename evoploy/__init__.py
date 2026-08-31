"""evoploy -- an evolutionary game theory simulation package."""
from evoploy.core.player import Player
from evoploy.core.population import Population
from evoploy.records.recorder import MetaRecorder
from evoploy.simulation import Simulation

__version__ = "0.1.0"

__all__ = ["Player", "Population", "MetaRecorder", "Simulation", "__version__"]
