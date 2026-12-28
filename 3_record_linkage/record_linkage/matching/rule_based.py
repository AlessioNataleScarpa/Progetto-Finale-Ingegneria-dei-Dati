"""Baseline di matching non-LLM basata su regole di similarita' pesate (Slide 6 & 8)."""

from __future__ import annotations

from rapidfuzz import fuzz

from record_linkage.domain.models import CandidatePair, EntityRecord, MatchDecision

from .base import MatchingStrategy


def _title_similarity(a: EntityRecord, b: EntityRecord) -> float | None:
    titles_a = a.all_titles(normalized=True)
    titles_b = b.all_titles(normalized=True)
    if not titles_a or not titles_b:
        return None
    best = 0.0
    for ta in titles_a:
        for tb in titles_b:
            if ta == tb:
                return 1.0
            sort_ratio = fuzz.token_sort_ratio(ta, tb) / 100.0
            seq_ratio = fuzz.ratio(ta, tb) / 100.0
            sim = 0.6 * sort_ratio + 0.4 * seq_ratio
            if sim > best:
                best = sim
    return best


def _year_similarity(a: EntityRecord, b: EntityRecord) -> tuple[float | None, int | None]:
    ya, yb = a.year_int(), b.year_int()
    if ya is None or yb is None:
        return None, None
    diff = abs(ya - yb)
    if diff == 0:
        return 1.0, diff
    if diff == 1:
        return 0.75, diff
    if diff == 2:
        return 0.15, diff
    return 0.0, diff


def _person_overlap(names_a: list[str], names_b: list[str]) -> float | None:
    if not names_a or not names_b:
        return None
    set_a = set(names_a)
    set_b = set(names_b)
    if set_a & set_b:
        exact_jaccard = len(set_a & set_b) / len(set_a | set_b)
    else:
        exact_jaccard = 0.0

    # Fallback cognome per gestire iniziali puntate (es. "E. Lartigau" vs "Eric Lartigau")
    sur_a = {n.split()[-1] for n in names_a if n.split()}
    sur_b = {n.split()[-1] for n in names_b if n.split()}
    surname_jaccard = (len(sur_a & sur_b) / len(sur_a | sur_b)) if (sur_a or sur_b) else 0.0
    return max(exact_jaccard, 0.85 * surname_jaccard)


def _runtime_similarity(a: EntityRecord, b: EntityRecord) -> float | None:
    da, db = a.duration_int(), b.duration_int()
    if da is None or db is None:
        return None
    diff = abs(da - db)
    if diff <= 3:
        return 1.0
    if diff <= 10:
        return 0.75
    if diff <= 20:
        return 0.40
    return 0.0


class RuleBasedMatcher(MatchingStrategy):
    """Matcher deterministico e spiegabile basato su RapidFuzz e regole di dominio Film."""

    name = "regole"

    def __init__(
        self,
        *,
        threshold: float = 0.72,
        weights: dict[str, float] | None = None,
        max_year_diff_for_match: int = 2,
    ) -> None:
        self.threshold = threshold
        self.max_year_diff_for_match = max_year_diff_for_match
        self.weights = weights or {
            "title": 0.45,
            "year": 0.20,
            "director": 0.20,
            "cast": 0.10,
            "runtime": 0.05,
        }

    def score_pair(self, a: EntityRecord, b: EntityRecord) -> tuple[float, int, dict[str, float | int | None]]:
        title_sim = _title_similarity(a, b)
        year_sim, year_diff = _year_similarity(a, b)
        director_sim = _person_overlap(a.director_names(), b.director_names())
        cast_sim = _person_overlap(a.cast_names(limit=5), b.cast_names(limit=5))
        runtime_sim = _runtime_similarity(a, b)

        signals: dict[str, float | None] = {
            "title": title_sim,
            "year": year_sim,
            "director": director_sim,
            "cast": cast_sim,
            "runtime": runtime_sim,
        }

        weighted_sum = 0.0
        total_weight = 0.0
        for key, value in signals.items():
            if value is None:
                continue
            w = self.weights.get(key, 0.0)
            weighted_sum += w * value
            total_weight += w

        score = (weighted_sum / total_weight) if total_weight > 0.0 else 0.0

        # Guardia anti-remake: stesso titolo ma anni lontani (> max_year_diff_for_match)
        if year_diff is not None and year_diff > self.max_year_diff_for_match:
            score = min(score, max(0.0, self.threshold - 0.15))

        is_match = 1 if score >= self.threshold else 0
        details: dict[str, float | int | None] = {
            **{f"sim_{k}": (round(v, 4) if v is not None else None) for k, v in signals.items()},
            "year_diff": year_diff,
        }
        return round(min(1.0, max(0.0, score)), 4), is_match, details

    def match_pairs(self, pairs: list[CandidatePair]) -> list[MatchDecision]:
        decisions: list[MatchDecision] = []
        for pair in pairs:
            score, is_match, details = self.score_pair(pair.record_a, pair.record_b)
            decisions.append(
                MatchDecision(
                    record_id_a=pair.record_id_a,
                    record_id_b=pair.record_id_b,
                    blocking=pair.blocking,
                    metodo=self.name,
                    punteggio=score,
                    match=is_match,
                    details=details,
                )
            )
        return decisions
