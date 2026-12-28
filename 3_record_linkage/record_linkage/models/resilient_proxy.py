"""Proxy resilienti (retry, timeout, cache su disco JSONL, telemetria Slide 8)."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from langchain_core.decisions import BaseDecisionModel, ClassifierResponse, Question, State
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage

from record_linkage.domain.errors import ModelExecutionError

logger = logging.getLogger(__name__)

# Prezzi indicativi USD per 1M token (Slide 8: dichiarazione costi/chiamate)
MODEL_PRICING_USD_PER_1M: dict[str, tuple[float, float]] = {
    "clef-flash": (0.0, 0.0),
    "clef-flash-local": (0.0, 0.0),
    "gemini-decision-2": (0.10, 0.0),
    "gemma-4-31b-it": (0.10, 0.30),
    "fake-decision": (0.0, 0.0),
    "fake-chat": (0.0, 0.0),
}


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    base = model.lower()
    in_rate, out_rate = MODEL_PRICING_USD_PER_1M.get(base, (0.0, 0.0))
    return (input_tokens / 1_000_000.0) * in_rate + (output_tokens / 1_000_000.0) * out_rate


def stable_hash(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True)
class TelemetryEvent:
    timestamp_utc: str
    model: str
    model_type: str  # "system_one" | "generative_llm"
    strategy: str
    schema_hash: str
    input_tokens: int
    output_tokens: int
    latency_ms: float
    cache_hit: bool
    estimated_cost_usd: float


class TelemetryStore:
    """Log append-only JSONL di ogni invocazione (Slide 8)."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def record(self, event: TelemetryEvent) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(event), ensure_ascii=False) + "\n")

    def read_all(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        events: list[dict[str, Any]] = []
        with self.path.open("r", encoding="utf-8") as handle:
            for line_no, line in enumerate(handle, start=1):
                text = line.strip()
                if not text:
                    continue
                try:
                    events.append(json.loads(text))
                except json.JSONDecodeError:
                    logger.warning("Riga telemetria corrotta ignorata (%s:%d)", self.path, line_no)
        return events


class DiskJsonlCache:
    """Cache persistente idempotente su file JSONL indicizzata per SHA-256."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._entries: dict[str, dict[str, Any]] | None = None

    def _load(self) -> dict[str, dict[str, Any]]:
        if self._entries is not None:
            return self._entries
        loaded: dict[str, dict[str, Any]] = {}
        if self.path.exists():
            with self.path.open("r", encoding="utf-8") as handle:
                for line_no, line in enumerate(handle, start=1):
                    text = line.strip()
                    if not text:
                        continue
                    try:
                        obj = json.loads(text)
                        key = obj.get("key")
                        val = obj.get("value")
                        if isinstance(key, str) and isinstance(val, dict):
                            loaded[key] = val
                    except json.JSONDecodeError:
                        logger.warning("Riga cache corrotta ignorata (%s:%d)", self.path, line_no)
        self._entries = loaded
        return loaded

    def get(self, key: str) -> dict[str, Any] | None:
        return self._load().get(key)

    def put(self, key: str, value: dict[str, Any]) -> None:
        entries = self._load()
        entries[key] = value
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"key": key, "value": value}, ensure_ascii=False) + "\n")


def _is_transient_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    tokens = ("429", "500", "502", "503", "504", "timeout", "temporar", "rate limit", "connection")
    return any(tok in msg for tok in tokens)


class ResilientDecisionClient:
    """Wrapper fault-tolerant attorno a qualsiasi `BaseDecisionModel` LangChain."""

    def __init__(
        self,
        model: BaseDecisionModel,
        *,
        max_retries: int = 3,
        backoff_base_s: float = 0.5,
        cache: DiskJsonlCache | None = None,
        telemetry: TelemetryStore | None = None,
        sleep_fn: Any = time.sleep,
    ) -> None:
        self.model = model
        self.max_retries = max(1, max_retries)
        self.backoff_base_s = backoff_base_s
        self.cache = cache
        self.telemetry = telemetry
        self._sleep = sleep_fn

    @property
    def model_name(self) -> str:
        return self.model.model

    @staticmethod
    def _serialize_questions_for_key(questions: dict[str, Question]) -> dict[str, Any]:
        return {
            qid: (q.model_dump(exclude_none=True) if hasattr(q, "model_dump") else q)
            for qid, q in sorted(questions.items())
        }

    def decide(
        self,
        state: State,
        questions: dict[str, Question],
        *,
        strategy: str = "decision",
    ) -> ClassifierResponse:
        q_serialized = self._serialize_questions_for_key(questions)
        schema_hash = stable_hash(q_serialized)[:16]
        cache_key = stable_hash(
            {"kind": "decision", "model": self.model_name, "state": state, "questions": q_serialized}
        )

        if self.cache is not None:
            cached = self.cache.get(cache_key)
            if cached is not None:
                resp = ClassifierResponse.model_validate(cached)
                self._emit_telemetry(strategy, schema_hash, resp, latency_ms=0.0, cache_hit=True)
                return resp

        last_exc: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            t0 = time.perf_counter()
            try:
                resp = self.model.invoke({"state": state, "questions": questions})
                latency_ms = (time.perf_counter() - t0) * 1000.0
                if self.cache is not None:
                    self.cache.put(cache_key, resp.model_dump(mode="json"))
                self._emit_telemetry(
                    strategy, schema_hash, resp, latency_ms=latency_ms, cache_hit=False
                )
                return resp
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_retries and _is_transient_error(exc):
                    delay = self.backoff_base_s * (2 ** (attempt - 1))
                    logger.warning(
                        "Errore transiente %s (tentativo %d/%d), retry tra %.2fs: %s",
                        self.model_name,
                        attempt,
                        self.max_retries,
                        delay,
                        exc,
                    )
                    self._sleep(delay)
                    continue
                break

        raise ModelExecutionError(
            f"Invocazione System One fallita su '{self.model_name}' dopo {self.max_retries} tentativi: {last_exc}"
        ) from last_exc

    def _emit_telemetry(
        self,
        strategy: str,
        schema_hash: str,
        resp: ClassifierResponse,
        *,
        latency_ms: float,
        cache_hit: bool,
    ) -> None:
        if self.telemetry is None:
            return
        usage = resp.usage or {}
        in_tok = int(usage.get("input_tokens", 0)) if isinstance(usage, dict) else 0
        out_tok = int(usage.get("output_tokens", 0)) if isinstance(usage, dict) else 0
        event = TelemetryEvent(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            model=self.model_name,
            model_type="system_one",
            strategy=strategy,
            schema_hash=schema_hash,
            input_tokens=in_tok,
            output_tokens=out_tok,
            latency_ms=round(latency_ms, 2),
            cache_hit=cache_hit,
            estimated_cost_usd=round(estimate_cost_usd(self.model_name, in_tok, out_tok), 8),
        )
        self.telemetry.record(event)


class ResilientChatClient:
    """Wrapper fault-tolerant attorno a qualsiasi `BaseChatModel` LangChain (es. Gemma 4 31B)."""

    def __init__(
        self,
        model: BaseChatModel,
        model_name: str,
        *,
        max_retries: int = 3,
        backoff_base_s: float = 0.5,
        cache: DiskJsonlCache | None = None,
        telemetry: TelemetryStore | None = None,
        sleep_fn: Any = time.sleep,
    ) -> None:
        self.model = model
        self.model_name = model_name
        self.max_retries = max(1, max_retries)
        self.backoff_base_s = backoff_base_s
        self.cache = cache
        self.telemetry = telemetry
        self._sleep = sleep_fn

    def generate(
        self,
        prompt: str,
        *,
        strategy: str = "generative",
        prompt_id: str = "",
    ) -> str:
        schema_hash = stable_hash({"prompt_id": prompt_id, "strategy": strategy})[:16]
        cache_key = stable_hash({"kind": "chat", "model": self.model_name, "prompt": prompt})

        if self.cache is not None:
            cached = self.cache.get(cache_key)
            if cached is not None:
                text = str(cached.get("text", ""))
                in_tok = int(cached.get("input_tokens", 0))
                out_tok = int(cached.get("output_tokens", 0))
                self._emit_telemetry(strategy, schema_hash, in_tok, out_tok, 0.0, True)
                return text

        last_exc: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            t0 = time.perf_counter()
            try:
                message: BaseMessage = self.model.invoke([HumanMessage(content=prompt)])
                latency_ms = (time.perf_counter() - t0) * 1000.0
                text = message.content if isinstance(message.content, str) else str(message.content)
                usage = getattr(message, "usage_metadata", None) or {}
                in_tok = int(usage.get("input_tokens", 0)) if isinstance(usage, dict) else 0
                out_tok = int(usage.get("output_tokens", 0)) if isinstance(usage, dict) else 0
                if self.cache is not None:
                    self.cache.put(
                        cache_key,
                        {"text": text, "input_tokens": in_tok, "output_tokens": out_tok},
                    )
                self._emit_telemetry(strategy, schema_hash, in_tok, out_tok, latency_ms, False)
                return text
            except Exception as exc:
                last_exc = exc
                if attempt < self.max_retries and _is_transient_error(exc):
                    delay = self.backoff_base_s * (2 ** (attempt - 1))
                    logger.warning(
                        "Errore transiente %s (tentativo %d/%d), retry tra %.2fs: %s",
                        self.model_name,
                        attempt,
                        self.max_retries,
                        delay,
                        exc,
                    )
                    self._sleep(delay)
                    continue
                break

        raise ModelExecutionError(
            f"Invocazione LLM fallita su '{self.model_name}' dopo {self.max_retries} tentativi: {last_exc}"
        ) from last_exc

    def _emit_telemetry(
        self,
        strategy: str,
        schema_hash: str,
        in_tok: int,
        out_tok: int,
        latency_ms: float,
        cache_hit: bool,
    ) -> None:
        if self.telemetry is None:
            return
        event = TelemetryEvent(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            model=self.model_name,
            model_type="generative_llm",
            strategy=strategy,
            schema_hash=schema_hash,
            input_tokens=in_tok,
            output_tokens=out_tok,
            latency_ms=round(latency_ms, 2),
            cache_hit=cache_hit,
            estimated_cost_usd=round(estimate_cost_usd(self.model_name, in_tok, out_tok), 8),
        )
        self.telemetry.record(event)
