"""Owner-native evidence for the v5 partial-safe Skill selection contract.

The original v2 source records and load receipts remain unchanged. Old v4
projections never accept a v3 selection snapshot without this new evidence.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace

from loushang.harness.resources._catalog_records import (
    ResourceCatalogSnapshot,
    ResourceSourceSnapshot,
    catalog_snapshot_fingerprint,
    fingerprint_catalog_value,
)
from loushang.harness.resources.skill_discovery import (
    SkillDiscoveryCoverage,
    SkillDiscoveryPolicy,
    skill_rank,
)


def source_skill_coverage(
    source: ResourceSourceSnapshot,
) -> tuple[SkillDiscoveryCoverage, ...]:
    result = []
    for diagnostic in source.diagnostics:
        if diagnostic.code != "skill_discovery_coverage":
            continue
        if source.source_generation_ref.source_id != "harness.resources.source.native":
            raise ValueError(
                "Only the Native owner may supply Skill discovery coverage"
            )
        data = json.loads(dict(diagnostic.details)["coverage"])
        policy = data["policy"]
        status = data["status"]
        if status not in {"complete_within_policy", "incomplete", "not_scanned"}:
            raise ValueError("Invalid Skill coverage status")
        result.append(
            SkillDiscoveryCoverage(
                data["rootId"],
                data["path"],
                data["sourceClass"],
                data["distance"],
                SkillDiscoveryPolicy(
                    policy["maxDepth"],
                    policy["maximumEntries"],
                    policy["maximumBytes"],
                    policy["maximumIgnoreWork"],
                ),
                status,
                data["reason"],
                data["entries"],
                data["capturedBytes"],
                data["pruned"],
                tuple(data["frontier"]),
                tuple((item["name"], item["path"]) for item in data["observations"]),
            )
        )
    return tuple(sorted(result, key=lambda item: (item.rank, item.root_id)))


@dataclass(frozen=True, slots=True)
class SkillDiscoveryEvidence:
    sources: tuple[ResourceSourceSnapshot, ...]
    coverage: tuple[SkillDiscoveryCoverage, ...]
    catalog_fingerprint: str
    evidence_fingerprint: str

    def validate_for(self, snapshot: ResourceCatalogSnapshot) -> None:
        if (
            snapshot.catalog_contract_version != 3
            or snapshot.snapshot_fingerprint != self.catalog_fingerprint
        ):
            raise ValueError("Skill discovery evidence belongs to another Catalog")
        expected = fingerprint_catalog_value(
            "loushang.skill-discovery-evidence/v1",
            {
                "sources": [item.snapshot_fingerprint for item in self.sources],
                "coverage": [item.to_payload() for item in self.coverage],
            },
        )
        if expected != self.evidence_fingerprint:
            raise ValueError("Skill discovery evidence was changed")
        if (
            tuple(sorted(item.snapshot_fingerprint for item in self.sources))
            != snapshot.source_generation_fingerprints
        ):
            raise ValueError("Skill discovery evidence has foreign source inputs")
        coverage = tuple(
            item for source in self.sources for item in source_skill_coverage(source)
        )
        if coverage != self.coverage:
            raise ValueError("Skill discovery coverage does not match its source")
        for source in self.sources:
            if not source.complete and (
                source.source_generation_ref.source_id
                != "harness.resources.source.native"
                or not any(
                    item.status != "complete_within_policy"
                    for item in source_skill_coverage(source)
                )
            ):
                raise ValueError("Required Resource discovery is incomplete")
        barriers = [
            item.rank for item in coverage if item.status != "complete_within_policy"
        ]
        if barriers:
            barrier = min(barriers)
            for entry in snapshot.effective_entries:
                if entry.identity.resource_kind != "skill":
                    continue
                for fingerprint in entry.candidate_fingerprints:
                    candidate = snapshot.candidate_by_fingerprint(fingerprint)
                    if (
                        skill_rank(candidate.source_class, candidate.source_root_order)
                        >= barrier
                    ):
                        raise ValueError(
                            "Incomplete Skill root did not suppress lower ranks"
                        )

    def report(self) -> dict[str, object]:
        return {
            "version": 1,
            "complete": all(item.complete for item in self.sources),
            "roots": [item.to_payload() for item in self.coverage],
            "evidenceFingerprint": self.evidence_fingerprint,
        }


def seal_skill_selection(
    snapshot: ResourceCatalogSnapshot,
    sources: tuple[ResourceSourceSnapshot, ...],
) -> tuple[ResourceCatalogSnapshot, SkillDiscoveryEvidence | None]:
    coverage = tuple(
        item for source in sources for item in source_skill_coverage(source)
    )
    fingerprint = fingerprint_catalog_value(
        "loushang.skill-discovery-evidence/v1",
        {
            "sources": [item.snapshot_fingerprint for item in sources],
            "coverage": [item.to_payload() for item in coverage],
        },
    )
    binding = fingerprint_catalog_value(
        "loushang.skill-selection-engine/v3",
        {
            "engine": snapshot.engine_binding_fingerprint,
            "discovery": fingerprint,
        },
    )
    values = {
        name: getattr(snapshot, name)
        for name in (
            "catalog_generation",
            "source_generation_fingerprints",
            "merge_policy_revision",
            "activation_policy_fingerprint",
            "candidate_summaries",
            "effective_entries",
            "merge_decisions",
            "diagnostics",
            "complete",
        )
    }
    selected = replace(
        snapshot,
        catalog_contract_version=3,
        engine_binding_fingerprint=binding,
        snapshot_fingerprint=catalog_snapshot_fingerprint(
            catalog_contract_version=3, engine_binding_fingerprint=binding, **values
        ),
    )
    evidence = SkillDiscoveryEvidence(
        sources, coverage, selected.snapshot_fingerprint, fingerprint
    )
    evidence.validate_for(selected)
    return selected, evidence
