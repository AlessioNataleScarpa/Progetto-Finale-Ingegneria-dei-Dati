"""Test doubles deterministici per test offline senza API o Ollama."""

from __future__ import annotations

from typing import Any, Callable

from langchain_core.decisions import (
    BaseDecisionModel,
    Choice,
    ChoiceAnswer,
    ClassifierResponse,
    Noul,
    NoulAnswer,
    Question,
    Score,
    ScoreAnswer,
    State,
)
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.messages.ai import UsageMetadata
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import ConfigDict, Field


class FakeDecisionModel(BaseDecisionModel):
    """Decision model deterministico iniettando una funzione handler opzionale."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    model: str = "fake-decision"
    handler: Callable[[Any, dict[str, Any]], dict[str, Any]] | None = None
    calls: list[tuple[Any, dict[str, Any]]] = Field(default_factory=list)

    @property
    def _provider(self) -> str:
        return "fake"

    def _classify(self, state: State, questions: dict[str, Question]) -> ClassifierResponse:
        self.calls.append((state, dict(questions)))
        answers: dict[str, Any]
        if self.handler is not None:
            answers = self.handler(state, questions)
        else:
            answers = {}
            for qid, q in questions.items():
                if isinstance(q, Noul):
                    answers[qid] = NoulAnswer(type="noul", noul=0.5)
                elif isinstance(q, Choice):
                    keys = list(q.criteria.keys())
                    probs = {k: (1.0 if i == 0 else 0.0) for i, k in enumerate(keys)}
                    answers[qid] = ChoiceAnswer(
                        type="choice",
                        choice=keys[0],
                        probabilities=probs,
                        confidence=1.0,
                    )
                elif isinstance(q, Score):
                    n = len(q.criteria)
                    answers[qid] = ScoreAnswer(
                        type="score",
                        score=0.0,
                        legend={i: c for i, c in enumerate(q.criteria)},
                        probabilities={i: (1.0 if i == 0 else 0.0) for i in range(n)},
                        confidence=1.0,
                    )
        return ClassifierResponse(
            model=self.model,
            answers=answers,
            usage=UsageMetadata(input_tokens=42, output_tokens=0, total_tokens=42),
        )


class FakeChatModel(BaseChatModel):
    """ChatModel deterministico per testare ComEM generativo (Gemma 4 31B) offline."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    model_name: str = "fake-chat"
    handler: Callable[[str], str] | None = None
    calls: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "fake_chat"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        text = messages[-1].content if messages else ""
        prompt = text if isinstance(text, str) else str(text)
        self.calls.append(prompt)
        reply = self.handler(prompt) if self.handler is not None else "[0]"
        msg = AIMessage(
            content=reply,
            usage_metadata=UsageMetadata(input_tokens=64, output_tokens=4, total_tokens=68),
        )
        return ChatResult(generations=[ChatGeneration(message=msg)])
