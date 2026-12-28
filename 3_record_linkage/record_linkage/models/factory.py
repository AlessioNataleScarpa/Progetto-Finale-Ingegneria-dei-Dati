"""Factory centralizzata per modelli System One e LLM generativi (GoF Factory)."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.decisions import BaseDecisionModel
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenAIClassifier

from record_linkage.domain.errors import ConfigurationError

from .clef_bootstrap import DEFAULT_OLLAMA_BASE_URL, ClefFlashBootstrapper
from .fakes import FakeChatModel, FakeDecisionModel
from .resilient_proxy import (
    DiskJsonlCache,
    ResilientChatClient,
    ResilientDecisionClient,
    TelemetryStore,
)
from .systemone_adapter import SystemOneHttpDecisionModel


def _resolve_gemini_api_key() -> str:
    load_dotenv()
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    if not key.strip():
        raise ConfigurationError(
            "Chiave API Google AI Studio mancante: imposta GEMINI_API_KEY o GOOGLE_API_KEY "
            "nel file .env oppure nelle variabili d'ambiente."
        )
    return key.strip()


class ModelFactory:
    """Istanzia modelli System One e Chat LLM dietro proxy resilienti."""

    def __init__(
        self,
        *,
        base_dir: str | Path | None = None,
        cache_enabled: bool = True,
        telemetry_path: str | Path | None = None,
        max_retries: int = 3,
    ) -> None:
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).resolve().parents[2]
        self.models_dir = self.base_dir / ".models" / "clef-flash"
        self.cache_dir = self.base_dir / ".cache"
        self.cache = (
            DiskJsonlCache(self.cache_dir / "model_cache.jsonl") if cache_enabled else None
        )
        t_path = Path(telemetry_path) if telemetry_path else self.cache_dir / "decision_telemetry.jsonl"
        self.telemetry = TelemetryStore(t_path)
        self.max_retries = max_retries

    def create_decision_client(
        self,
        name: str,
        *,
        auto_bootstrap: bool = True,
        ollama_base_url: str = DEFAULT_OLLAMA_BASE_URL,
        timeout: float = 60.0,
        fake_model: BaseDecisionModel | None = None,
    ) -> ResilientDecisionClient:
        key = name.strip().lower()
        model: BaseDecisionModel

        if key in {"clef-flash", "clef-flash-local"}:
            active_model = key
            if auto_bootstrap:
                bootstrapper = ClefFlashBootstrapper(
                    models_dir=self.models_dir,
                    base_url=ollama_base_url,
                )
                result = bootstrapper.ensure_ready()
                active_model = result.active_model
            model = SystemOneHttpDecisionModel(
                model=active_model,
                base_url=ollama_base_url,
                timeout=timeout,
            )
        elif key in {"gemini-decision-2", "gemini-decision-1"}:
            api_key = _resolve_gemini_api_key()
            model = GoogleGenAIClassifier(
                model=key,
                api_key=api_key,
                timeout=timeout,
                max_retries=1,  # retry gestito uniformemente dal ResilientDecisionClient
            )
        elif key == "fake-decision":
            model = fake_model or FakeDecisionModel()
        else:
            raise ConfigurationError(
                f"Modello System One sconosciuto: '{name}'. "
                "Valori supportati: clef-flash, gemini-decision-2, gemini-decision-1, fake-decision."
            )

        return ResilientDecisionClient(
            model=model,
            max_retries=self.max_retries,
            cache=self.cache,
            telemetry=self.telemetry,
        )

    def create_chat_client(
        self,
        name: str = "gemma-4-31b-it",
        *,
        temperature: float = 0.0,
        timeout: float = 90.0,
        fake_model: FakeChatModel | None = None,
    ) -> ResilientChatClient:
        key = name.strip().lower()
        if key in {"gemma-4-31b", "gemma-4-31b-it"}:
            api_key = _resolve_gemini_api_key()
            model = ChatGoogleGenerativeAI(
                model="gemma-4-31b-it",
                google_api_key=api_key,
                temperature=temperature,
                timeout=timeout,
                max_retries=1,
            )
            return ResilientChatClient(
                model=model,
                model_name="gemma-4-31b-it",
                max_retries=self.max_retries,
                cache=self.cache,
                telemetry=self.telemetry,
            )
        if key == "fake-chat":
            chat = fake_model or FakeChatModel()
            return ResilientChatClient(
                model=chat,
                model_name="fake-chat",
                max_retries=self.max_retries,
                cache=self.cache,
                telemetry=self.telemetry,
            )
        raise ConfigurationError(
            f"Chat LLM sconosciuto: '{name}'. Valori supportati: gemma-4-31b-it, fake-chat."
        )
