"""Registry of modular A12x25 fan builders."""

from builders.ring_shrouded import build_ring_shrouded
from builders.static_pressure import build_static_pressure
from builders.tandem import build_tandem
from builders.turbo_mixedflow import build_turbo_mixedflow

__all__ = [
    "build_ring_shrouded",
    "build_static_pressure",
    "build_tandem",
    "build_turbo_mixedflow",
]
