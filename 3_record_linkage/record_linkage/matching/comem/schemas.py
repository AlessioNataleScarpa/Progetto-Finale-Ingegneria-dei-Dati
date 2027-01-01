"""Prompt template (da tshu-w/ComEM, Tab. 5) e schemi tipizzati System One."""

from __future__ import annotations

import re

from jinja2 import Template
from langchain_core.decisions import Choice, Noul, NoulCriteria

from record_linkage.domain.models import EntityRecord

# Template fedeli a tshu-w/ComEM, src/{matching,comparing,selecting}.py (COLING 2025, Tab. 5)
MATCHING_TEMPLATE = Template(
    """Do the two entity records refer to the same real-world film? Answer "Yes" if they do and "No" if they do not.
Remember: the same film may have an Italian title and an English/original title, and release year can differ by ±1 year across sources. Remakes from different years or sequels with different numbers are NOT the same film.

Record 1: {{ record_left }}
Record 2: {{ record_right }}
"""
)

COMPARING_TEMPLATE = Template(
    """Which of the following two candidate records is more likely to refer to the same real-world film as the given anchor record? Answer with "Record A" or "Record B".

Given entity record:
{{ anchor }}

Record A: {{ candidate_a }}
Record B: {{ candidate_b }}
"""
)

SELECTING_TEMPLATE = Template(
    """Select a record from the following candidates that refers to the same real-world film as the given record. Answer with the corresponding record number surrounded by "[]" (e.g. "[1]") or "[0]" if none matches.
Remember: Italian and English/original titles can refer to the same film, release year can differ by ±1 year, whereas remakes from different years or sequels are NOT matches.

Given entity record:
{{ anchor }}

Candidate records:{% for candidate in candidates %}
[{{ loop.index }}] {{ candidate }}{% endfor %}
"""
)

# Estensione oltre il vincolo 1-a-1 di ComEM: permette selezioni multiple [1, 3] o [0]
MULTI_SELECTING_TEMPLATE = Template(
    """Select ALL records from the following candidates that refer to the same real-world film as the given record (there may be zero, one, or multiple matching records).
Answer ONLY with bracketed numbers separated by commas (e.g. "[1]" or "[1, 3]") or "[0]" if none matches.

Given entity record:
{{ anchor }}

Candidate records:{% for candidate in candidates %}
[{{ loop.index }}] {{ candidate }}{% endfor %}
"""
)


def format_pair_state(anchor: EntityRecord, candidate: EntityRecord) -> str:
    return (
        f"Record 1 (Anchor): {anchor.to_comem_text()}\n"
        f"Record 2 (Candidate): {candidate.to_comem_text()}"
    )


def format_compare_state(
    anchor: EntityRecord, candidate_a: EntityRecord, candidate_b: EntityRecord
) -> str:
    return (
        f"Anchor Record: {anchor.to_comem_text()}\n"
        f"Record A: {candidate_a.to_comem_text()}\n"
        f"Record B: {candidate_b.to_comem_text()}"
    )


def format_selection_state(
    anchor: EntityRecord, candidates: list[EntityRecord] | tuple[EntityRecord, ...]
) -> str:
    lines = [f"Anchor Record: {anchor.to_comem_text()}", "Candidate Records:"]
    for idx, cand in enumerate(candidates, start=1):
        lines.append(f"[{idx}] {cand.to_comem_text()}")
    return "\n".join(lines)


def build_matching_question() -> Noul:
    return Noul(
        instructions=(
            "Do Record 1 and Record 2 refer to the same real-world film? "
            "Account for Italian vs English/original titles and ±1 year release offsets; "
            "distinguish remakes from different years and sequels."
        ),
        criteria=NoulCriteria(
            true="Same film (consistent title/translation, director, cast, and release year within ±1).",
            false="Different films (remake from another year, sequel, or different director/cast).",
        ),
    )


def build_comparing_question() -> Choice:
    return Choice(
        instructions=(
            "Which candidate record (A or B) is more likely to refer to the same "
            "real-world film as the Anchor Record?"
        ),
        criteria={
            "A": "Record A matches the Anchor Record better than Record B.",
            "B": "Record B matches the Anchor Record better than Record A.",
        },
    )


def build_selecting_question(candidates: list[EntityRecord] | tuple[EntityRecord, ...]) -> Choice:
    criteria: dict[str, str] = {
        "0": "None of the candidate records refer to the same film as the Anchor Record."
    }
    for idx, cand in enumerate(candidates, start=1):
        criteria[str(idx)] = f"Candidate [{idx}] ({cand.primary_title()}, {cand.get('anno') or 'n/d'})"
    return Choice(
        instructions=(
            "Select the single candidate index that refers to the same real-world film as "
            "the Anchor Record, or '0' if none matches. Account for IT/EN title translations "
            "and ±1 year offsets; reject remakes from different years and sequels."
        ),
        criteria=criteria,
    )


def build_multi_selecting_questions(
    candidates: list[EntityRecord] | tuple[EntityRecord, ...]
) -> dict[str, Noul]:
    """Costruisce k domande Noul parallele sullo stesso stato condiviso (1-a-N in 1 pass)."""
    questions: dict[str, Noul] = {}
    for idx, cand in enumerate(candidates, start=1):
        questions[f"match_{idx}"] = Noul(
            instructions=(
                f"Considering ALL candidates shown in context, does Candidate [{idx}] "
                f"({cand.primary_title()}, {cand.get('anno') or 'n/d'}) refer to the same "
                f"real-world film as the Anchor Record?"
            ),
            criteria=NoulCriteria(
                true=f"Candidate [{idx}] is the same film as the Anchor Record.",
                false=f"Candidate [{idx}] is NOT the same film as the Anchor Record.",
            ),
        )
    return questions


# --- Parser robusti per output LLM generativi (Gemma 4 31B) ---

_INDEX_BRACKET_RE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
_ANY_INT_RE = re.compile(r"\b(\d+)\b")


def parse_yes_no(text: str) -> float:
    lowered = (text or "").strip().lower()
    if re.search(r"\byes\b|\bs[ìi]\b", lowered) and not re.search(r"\bno\b", lowered):
        return 1.0
    if re.search(r"\bno\b", lowered):
        return 0.0
    return 0.5


def parse_selection_index(text: str, max_index: int) -> int:
    """Restituisce l'indice in `[0, max_index]` (`0` = none)."""
    match = _INDEX_BRACKET_RE.search(text or "")
    if match:
        first = int(match.group(1).split(",")[0].strip())
        if 0 <= first <= max_index:
            return first
    fallback = _ANY_INT_RE.search(text or "")
    if fallback:
        val = int(fallback.group(1))
        if 0 <= val <= max_index:
            return val
    return 0


def parse_multi_selection_indices(text: str, max_index: int) -> set[int]:
    """Restituisce l'insieme di indici selezionati in `[1, max_index]` (vuoto se `[0]`)."""
    raw = text or ""
    matches = _INDEX_BRACKET_RE.findall(raw)
    selected: set[int] = set()
    if matches:
        for grp in matches:
            for part in grp.split(","):
                idx = int(part.strip())
                if idx == 0:
                    continue
                if 1 <= idx <= max_index:
                    selected.add(idx)
        return selected

    for m in _ANY_INT_RE.finditer(raw):
        idx = int(m.group(1))
        if 1 <= idx <= max_index:
            selected.add(idx)
    return selected
