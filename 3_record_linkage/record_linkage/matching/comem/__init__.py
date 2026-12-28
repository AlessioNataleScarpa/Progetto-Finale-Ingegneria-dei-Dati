"""Framework ComEM (tshu-w/ComEM, COLING 2025) adattato a System One e Gemma 4 31B."""

from .pipeline import COMEM_PRESETS, ComEMMatcher
from .strategies import (
    GenerativeComEMStrategy,
    SystemOneComparingStrategy,
    SystemOneMatchingStrategy,
    SystemOneSelectingStrategy,
)

__all__ = [
    "COMEM_PRESETS",
    "ComEMMatcher",
    "GenerativeComEMStrategy",
    "SystemOneComparingStrategy",
    "SystemOneMatchingStrategy",
    "SystemOneSelectingStrategy",
]
