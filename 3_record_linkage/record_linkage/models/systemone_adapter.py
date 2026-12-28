"""Adapter LangChain BaseDecisionModel per endpoint compatibili /v1/systemone."""

from __future__ import annotations

from typing import Any

import httpx
from langchain_core.decisions import BaseDecisionModel, ClassifierResponse, Question, State
from langchain_core.messages.ai import UsageMetadata
from pydantic import ConfigDict, Field

from record_linkage.domain.errors import ModelExecutionError


class SystemOneHttpDecisionModel(BaseDecisionModel):
    """Connette `langchain_core.decisions` a qualsiasi server /v1/systemone (es. Ollama)."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    model: str = "clef-flash"
    base_url: str = "http://localhost:11434"
    timeout: float = 60.0
    api_key: str | None = None
    extra_headers: dict[str, str] = Field(default_factory=dict)
    transport: httpx.BaseTransport | None = None

    @property
    def _provider(self) -> str:
        return "systemone_http"

    def _endpoint(self) -> str:
        return f"{self.base_url.rstrip('/')}/v1/systemone"

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json", **self.extra_headers}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    @staticmethod
    def _serialize_questions(questions: dict[str, Question]) -> dict[str, Any]:
        serialized: dict[str, Any] = {}
        for qid, question in questions.items():
            if hasattr(question, "model_dump"):
                serialized[qid] = question.model_dump(exclude_none=True)
            elif isinstance(question, dict):
                serialized[qid] = question
            else:
                raise ModelExecutionError(f"Tipo di domanda non supportato per '{qid}': {type(question)}")
        return serialized

    @staticmethod
    def _parse_response(body: dict[str, Any], fallback_model: str) -> ClassifierResponse:
        raw_usage = body.get("usage")
        usage: UsageMetadata | None = None
        if isinstance(raw_usage, dict):
            in_tok = int(raw_usage.get("input_tokens") or 0)
            out_tok = int(raw_usage.get("output_tokens") or 0)
            usage = UsageMetadata(
                input_tokens=in_tok,
                output_tokens=out_tok,
                total_tokens=in_tok + out_tok,
            )

        answers = body.get("answers")
        if not isinstance(answers, dict) or not answers:
            raise ModelExecutionError(
                f"Risposta /v1/systemone priva del campo valido 'answers': {body!r}"
            )

        try:
            return ClassifierResponse.model_validate(
                {
                    "model": body.get("model") or fallback_model,
                    "answers": answers,
                    "usage": usage,
                    "request_id": body.get("request_id"),
                }
            )
        except Exception as exc:
            raise ModelExecutionError(
                f"Impossibile validare la risposta /v1/systemone: {exc}"
            ) from exc

    def _classify(self, state: State, questions: dict[str, Question]) -> ClassifierResponse:
        if not questions:
            raise ModelExecutionError("Almeno una domanda e' obbligatoria per /v1/systemone.")

        payload = {
            "model": self.model,
            "state": state,
            "questions": self._serialize_questions(questions),
        }

        try:
            with httpx.Client(timeout=self.timeout, transport=self.transport) as client:
                response = client.post(
                    self._endpoint(),
                    json=payload,
                    headers=self._headers(),
                )
        except httpx.TimeoutException as exc:
            raise ModelExecutionError(
                f"Timeout ({self.timeout}s) chiamando {self._endpoint()} per modello '{self.model}'."
            ) from exc
        except httpx.HTTPError as exc:
            raise ModelExecutionError(
                f"Errore HTTP chiamando {self._endpoint()} per modello '{self.model}': {exc}"
            ) from exc

        if response.status_code >= 400:
            raise ModelExecutionError(
                f"HTTP {response.status_code} da {self._endpoint()}: {response.text[:300]}"
            )

        try:
            body = response.json()
        except ValueError as exc:
            raise ModelExecutionError(
                f"Risposta JSON non valida da {self._endpoint()}: {response.text[:300]}"
            ) from exc

        return self._parse_response(body, fallback_model=self.model)
