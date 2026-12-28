"""Unit test per il layer System One, bootstrapper Ollama, retry, cache e telemetria."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import httpx
import pytest
from langchain_core.decisions import Choice, Noul

from record_linkage.domain.errors import ConfigurationError, ModelExecutionError, OllamaBootstrapError
from record_linkage.models import (
    ClefFlashBootstrapper,
    DiskJsonlCache,
    FakeChatModel,
    FakeDecisionModel,
    ModelFactory,
    ResilientChatClient,
    ResilientDecisionClient,
    SystemOneHttpDecisionModel,
    TelemetryStore,
)


def test_systemone_http_adapter_parses_noul_and_choice() -> None:
    captured: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/systemone"
        body = json.loads(request.content.decode("utf-8"))
        captured.append(body)
        return httpx.Response(
            200,
            json={
                "model": "clef-flash",
                "answers": {
                    "is_match": {"type": "noul", "noul": 0.91},
                    "pick": {
                        "type": "choice",
                        "choice": "1",
                        "probabilities": {"0": 0.05, "1": 0.95},
                        "confidence": 0.90,
                    },
                },
                "usage": {"input_tokens": 55, "output_tokens": 0},
            },
        )

    adapter = SystemOneHttpDecisionModel(
        model="clef-flash",
        base_url="http://localhost:11434",
        transport=httpx.MockTransport(handler),
    )
    resp = adapter.invoke(
        {
            "state": "Inception (2010)",
            "questions": {
                "is_match": Noul(instructions="Same movie?"),
                "pick": Choice(instructions="Pick one", criteria={"0": "None", "1": "Inception"}),
            },
        }
    )
    assert resp.answers["is_match"].noul == pytest.approx(0.91)
    assert resp.answers["pick"].choice == "1"
    assert resp.usage["input_tokens"] == 55
    assert captured[0]["model"] == "clef-flash"


def test_systemone_http_adapter_handles_http_error() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="internal boom")

    adapter = SystemOneHttpDecisionModel(transport=httpx.MockTransport(handler))
    with pytest.raises(ModelExecutionError, match="HTTP 500"):
        adapter.invoke({"state": "x", "questions": {"q": Noul(instructions="?")}})


def test_resilient_decision_client_retries_caches_and_logs_telemetry(tmp_path: Path) -> None:
    attempts = 0

    def flaky_handler(state, questions):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("HTTP 429 rate limit")
        return {"same": {"type": "noul", "noul": 0.88}}

    fake = FakeDecisionModel(model="gemini-decision-2", handler=flaky_handler)
    cache = DiskJsonlCache(tmp_path / "cache.jsonl")
    telemetry = TelemetryStore(tmp_path / "telemetry.jsonl")
    sleeps: list[float] = []

    client = ResilientDecisionClient(
        fake, max_retries=3, backoff_base_s=0.1, cache=cache, telemetry=telemetry, sleep_fn=sleeps.append
    )

    q = {"same": Noul(instructions="Same?")}
    r1 = client.decide("Pair 1", q, strategy="matching")
    assert r1.answers["same"].noul == pytest.approx(0.88)
    assert attempts == 2
    assert sleeps == [0.1]

    # Second call hits disk cache (no new model invocation)
    r2 = client.decide("Pair 1", q, strategy="matching")
    assert r2.answers["same"].noul == pytest.approx(0.88)
    assert attempts == 2

    events = telemetry.read_all()
    assert len(events) == 2
    assert events[0]["cache_hit"] is False
    assert events[1]["cache_hit"] is True
    assert events[0]["model_type"] == "system_one"


def test_resilient_chat_client_caches_and_logs_telemetry(tmp_path: Path) -> None:
    chat = FakeChatModel(model_name="gemma-4-31b-it", handler=lambda p: "[1]")
    client = ResilientChatClient(
        chat,
        model_name="gemma-4-31b-it",
        cache=DiskJsonlCache(tmp_path / "cache.jsonl"),
        telemetry=TelemetryStore(tmp_path / "telemetry.jsonl"),
    )
    out1 = client.generate("Select best match", strategy="selecting", prompt_id="p1")
    out2 = client.generate("Select best match", strategy="selecting", prompt_id="p1")
    assert out1 == "[1]"
    assert out2 == "[1]"
    assert len(chat.calls) == 1
    events = client.telemetry.read_all()
    assert events[0]["model_type"] == "generative_llm"
    assert events[1]["cache_hit"] is True


def test_clef_bootstrap_downloads_creates_and_probes(tmp_path: Path) -> None:
    gguf_file = tmp_path / "Cloudflare_clef-flash-Q4_K_M.gguf"

    def fake_download(repo: str, filename: str, local_dir: Path) -> Path:
        p = local_dir / filename
        p.write_bytes(b"GGUF")
        return p

    def fake_runner(cmd: list[str], *, check: bool = True, timeout=None):
        return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": []})
        if request.url.path == "/v1/systemone":
            return httpx.Response(
                200, json={"model": "clef-flash-local", "answers": {"same": {"type": "noul", "noul": 0.9}}}
            )
        return httpx.Response(404)

    boot = ClefFlashBootstrapper(
        models_dir=tmp_path,
        downloader=fake_download,
        runner=fake_runner,
        which_fn=lambda _: "ollama",
        transport=httpx.MockTransport(handler),
    )
    res = boot.ensure_ready()
    assert res.active_model == "clef-flash-local"
    assert res.used_native_fallback is False
    assert gguf_file.exists()
    assert (tmp_path / "Modelfile").exists()


def test_clef_bootstrap_falls_back_to_native_pull(tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def fake_download(repo: str, filename: str, local_dir: Path) -> Path:
        p = local_dir / filename
        p.write_bytes(b"GGUF")
        return p

    def fake_runner(cmd: list[str], *, check: bool = True, timeout=None):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": []})
        if request.url.path == "/v1/systemone":
            body = json.loads(request.content.decode("utf-8"))
            if body["model"] == "clef-flash-local":
                return httpx.Response(400, text="missing joint head")
            return httpx.Response(
                200, json={"model": "clef-flash", "answers": {"same": {"type": "noul", "noul": 0.95}}}
            )
        return httpx.Response(404)

    boot = ClefFlashBootstrapper(
        models_dir=tmp_path,
        downloader=fake_download,
        runner=fake_runner,
        which_fn=lambda _: "ollama",
        transport=httpx.MockTransport(handler),
    )
    res = boot.ensure_ready()
    assert res.active_model == "clef-flash"
    assert res.used_native_fallback is True
    assert any("pull" in c for c in calls)


def test_clef_bootstrap_raises_when_ollama_missing(tmp_path: Path) -> None:
    boot = ClefFlashBootstrapper(models_dir=tmp_path, which_fn=lambda _: None)
    with pytest.raises(OllamaBootstrapError, match="non e' installato"):
        boot.ensure_ready()


def test_model_factory_unknown_and_fakes(tmp_path: Path) -> None:
    factory = ModelFactory(base_dir=tmp_path)
    dc = factory.create_decision_client("fake-decision")
    cc = factory.create_chat_client("fake-chat")
    assert dc.model_name == "fake-decision"
    assert cc.model_name == "fake-chat"

    with pytest.raises(ConfigurationError):
        factory.create_decision_client("unknown-model")
    with pytest.raises(ConfigurationError):
        factory.create_chat_client("unknown-chat")
