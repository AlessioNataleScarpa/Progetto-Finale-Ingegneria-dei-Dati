"""Modello di dominio e contratti core per la Fase 3 (Record Linkage)."""

from .errors import (
    ClusterConflictError,
    ConfigurationError,
    ModelExecutionError,
    OllamaBootstrapError,
    RecordLinkageError,
    SchemaValidationError,
)
from .models import (
    LIST_COLUMNS,
    SCHEMA_MEDIATO_COLUMNS,
    TITLE_COLUMNS,
    BlockingMetrics,
    CandidateList,
    CandidatePair,
    EntityCluster,
    EntityRecord,
    MatchDecision,
    MatchingMetrics,
    normalize_text,
)

__all__ = [
    "LIST_COLUMNS",
    "SCHEMA_MEDIATO_COLUMNS",
    "TITLE_COLUMNS",
    "BlockingMetrics",
    "CandidateList",
    "CandidatePair",
    "ClusterConflictError",
    "ConfigurationError",
    "EntityCluster",
    "EntityRecord",
    "MatchDecision",
    "MatchingMetrics",
    "ModelExecutionError",
    "OllamaBootstrapError",
    "RecordLinkageError",
    "SchemaValidationError",
    "normalize_text",
]
