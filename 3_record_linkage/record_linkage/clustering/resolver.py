"""Risolutore di cluster multi-sorgente (Union-Find ordinato per punteggio)."""

from __future__ import annotations

from dataclasses import dataclass

from record_linkage.domain.models import EntityCluster, EntityRecord, MatchDecision


@dataclass(frozen=True)
class ClusteringConflict:
    """Registra una coppia positiva scartata per preservare <= 1 record per sorgente."""

    record_id_a: str
    record_id_b: str
    punteggio: float
    conflicting_sources: tuple[str, ...]
    reason: str

    def to_csv_row(self) -> dict[str, str]:
        return {
            "record_id_a": self.record_id_a,
            "record_id_b": self.record_id_b,
            "punteggio": f"{self.punteggio:.4f}",
            "sorgenti_in_conflitto": "|".join(self.conflicting_sources),
            "motivo": self.reason,
        }


@dataclass(frozen=True)
class ClusteringResult:
    clusters: list[EntityCluster]
    conflicts: list[ClusteringConflict]


class _UnionFind:
    def __init__(self, items: list[str]) -> None:
        self.parent = {x: x for x in items}

    def find(self, x: str) -> str:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if ra < rb:
            self.parent[rb] = ra
        else:
            self.parent[ra] = rb


class EntityClusterResolver:
    """Raggruppa record matchati in entita' canoniche `F0001..FNNNN`.

    In modalita' `strict_one_per_source=True` (default PROPOSTA_COLONNE_E_CSV.md §6),
    elabora gli archi positivi in ordine decrescente di punteggio e rifiuta fusioni
    che introdurrebbero due record della stessa sorgente nella stessa entita',
    registrandole in `conflicts` per controllo manuale.
    """

    def __init__(self, *, strict_one_per_source: bool = True, id_prefix: str = "F") -> None:
        self.strict_one_per_source = strict_one_per_source
        self.id_prefix = id_prefix

    def resolve(
        self,
        all_records: list[EntityRecord],
        decisions: list[MatchDecision],
    ) -> ClusteringResult:
        records_by_id = {rec.record_id: rec for rec in all_records}
        all_ids = sorted(records_by_id.keys())
        uf = _UnionFind(all_ids)
        comp_sources: dict[str, set[str]] = {
            rid: {records_by_id[rid].source} for rid in all_ids
        }

        # Deduplica eventuali archi simmetrici tenendo il punteggio massimo
        edge_map: dict[tuple[str, str], MatchDecision] = {}
        for dec in decisions:
            if dec.match != 1:
                continue
            if dec.record_id_a not in records_by_id or dec.record_id_b not in records_by_id:
                continue
            if dec.record_id_a == dec.record_id_b:
                continue
            key = dec.canonical_key
            prev = edge_map.get(key)
            if prev is None or dec.punteggio > prev.punteggio:
                edge_map[key] = dec

        positive_edges = sorted(
            edge_map.values(),
            key=lambda d: (-d.punteggio, d.canonical_key),
        )

        conflicts: list[ClusteringConflict] = []
        for edge in positive_edges:
            ra = uf.find(edge.record_id_a)
            rb = uf.find(edge.record_id_b)
            if ra == rb:
                continue

            overlap = comp_sources[ra] & comp_sources[rb]
            if self.strict_one_per_source and overlap:
                conflicts.append(
                    ClusteringConflict(
                        record_id_a=edge.record_id_a,
                        record_id_b=edge.record_id_b,
                        punteggio=edge.punteggio,
                        conflicting_sources=tuple(sorted(overlap)),
                        reason="Vincolo <=1 record per sorgente (arco scartato per conflitto transitivo)",
                    )
                )
                continue

            uf.union(ra, rb)
            new_root = uf.find(ra)
            old_root = rb if new_root == ra else ra
            comp_sources[new_root] |= comp_sources[old_root]

        groups: dict[str, list[EntityRecord]] = {}
        for rid in all_ids:
            root = uf.find(rid)
            groups.setdefault(root, []).append(records_by_id[rid])

        ordered_groups = sorted(
            groups.values(),
            key=lambda recs: min(r.record_id for r in recs),
        )
        width = max(4, len(str(len(ordered_groups))))
        clusters = [
            EntityCluster(
                entity_id=f"{self.id_prefix}{idx:0{width}d}",
                records=tuple(sorted(group, key=lambda r: r.record_id)),
            )
            for idx, group in enumerate(ordered_groups, start=1)
        ]
        return ClusteringResult(clusters=clusters, conflicts=conflicts)
