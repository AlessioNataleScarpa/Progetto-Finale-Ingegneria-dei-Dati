"""Layer di persistenza CSV (Pure Fabrication)."""

from .repository import AlignedCsvRepository
from .writers import LinkageOutputWriter

__all__ = ["AlignedCsvRepository", "LinkageOutputWriter"]
