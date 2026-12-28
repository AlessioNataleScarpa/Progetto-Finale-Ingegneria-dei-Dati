"""GRASP Controller snello per orchestrare la pipeline di Record Linkage (Fase 3)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from record_linkage.blocking.base import BlockingStrategy
from record_linkage.clustering.resolver import ClusteringResult, EntityClusterResolver
from record_linkage.domain.models import EntityRecord, MatchDecision
from record_linkage.io.repository import AlignedCsvRepository
from record_linkage.io.writers import LinkageOutputWriter
from record_linkage.matching.base import MatchingStrategy
from record_linkage.matching.comem.pipeline import ComEMMatcher


@dataclass(frozen=True)
class LinkageRunSummary:
    sources: dict[str, int]
    blocking_strategy: str
    matching_method: str
    candidate_pairs: int
    positive_matches: int
    entities_count: int
    conflicts_count: int
    written_files: dict[str, Path]


class RecordLinkageController:
    """Coordina caricamento, blocking, matching, clustering e scrittura atomica."""

    def __init__(
        self,
        repository: AlignedCsvRepository,
        blocker: BlockingStrategy,
        matcher: MatchingStrategy,
        resolver: EntityClusterResolver,
        writer: LinkageOutputWriter,
        *,
        top_n_candidates: int = 10,
    ) -> None:
        self.repository = repository
        self.blocker = blocker
        self.matcher = matcher
        self.resolver = resolver
        self.writer = writer
        self.top_n_candidates = top_n_candidates

    def run(self) -> LinkageRunSummary:
        records_by_source: dict[str, list[EntityRecord]] = self.repository.load_all()
        all_records = [
            rec
            for src in sorted(records_by_source.keys())
            for rec in records_by_source[src]
        ]

        if isinstance(self.matcher, ComEMMatcher):
            candidate_lists = self.blocker.generate_candidate_lists(
                records_by_source, top_n=self.top_n_candidates
            )
            decisions: list[MatchDecision] = self.matcher.match_candidate_lists(
                candidate_lists
            )
            candidate_count = sum(len(cl.candidates) for cl in candidate_lists)
        else:
            pairs = self.blocker.generate_pairs(records_by_source)
            decisions = self.matcher.match_pairs(pairs)
            candidate_count = len(pairs)

        clustering: ClusteringResult = self.resolver.resolve(all_records, decisions)
        written = self.writer.write_all(decisions, clustering.clusters, clustering.conflicts)

        return LinkageRunSummary(
            sources={s: len(recs) for s, recs in sorted(records_by_source.items())},
            blocking_strategy=self.blocker.name,
            matching_method=self.matcher.name,
            candidate_pairs=candidate_count,
            positive_matches=sum(1 for d in decisions if d.match == 1),
            entities_count=len(clustering.clusters),
            conflicts_count=len(clustering.conflicts),
            written_files=written,
        )
