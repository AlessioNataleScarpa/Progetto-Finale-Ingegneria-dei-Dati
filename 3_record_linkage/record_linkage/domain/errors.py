"""Eccezioni tipizzate del dominio Record Linkage."""


class RecordLinkageError(Exception):
    """Eccezione base per tutti gli errori della pipeline Fase 3."""


class SchemaValidationError(RecordLinkageError):
    """Sollevata quando un CSV di input o un record viola il contratto atteso."""


class ModelExecutionError(RecordLinkageError):
    """Sollevata quando un modello System One o LLM fallisce dopo i tentativi consentiti."""


class OllamaBootstrapError(RecordLinkageError):
    """Sollevata quando il bootstrap locale di Cloudflare/clef-flash su Ollama fallisce."""


class ClusterConflictError(RecordLinkageError):
    """Sollevata quando si viola il vincolo di unicita' sorgente in modalita' strict."""


class ConfigurationError(RecordLinkageError):
    """Sollevata per configurazioni mancanti o non valide."""
