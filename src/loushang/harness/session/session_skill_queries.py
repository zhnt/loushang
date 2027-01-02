"""Read-only Skill catalog queries and body loading for AgentProductSession."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loushang.harness.capabilities.prompt_preflight import SkillBodyLoader
from loushang.harness.resources._skill_catalog_consumer import (
    LoadedSkillBody,
    SkillCatalogSummary,
)
from loushang.harness.resources._skill_catalog_status import (
    SkillCatalogStatusSummary,
)

if TYPE_CHECKING:
    from loushang.harness.session.agent_product import AgentProductSession


class SessionSkillQueries:
    """Project exact-v4 Skill status, effective summaries, and body handles."""

    def __init__(self, session: AgentProductSession) -> None:
        self._session = session

    def list_skill_statuses(self) -> tuple[SkillCatalogStatusSummary, ...]:
        """Return exact-v4 all-Skill status records for Product presentation."""
        consumer = self._session._skill_catalog_consumer
        if consumer is None:
            raise RuntimeError("Session Skill Catalog v4 capture is not available")
        return consumer.list_skill_statuses()

    def skill_discovery_report(self) -> dict[str, object]:
        """Versioned body-free Skills and coverage from one owner generation."""
        from loushang.harness.resources.skills import project_skill_status_summary

        consumer = self._session._skill_catalog_consumer
        if consumer is None:
            raise RuntimeError("Session Skill Catalog capture is not available")
        report = consumer.discovery_report()
        diagnostics = report.pop("diagnostics", [])
        return {
            "version": 1,
            "skills": [
                project_skill_status_summary(item)
                for item in consumer.list_skill_statuses(include_suppressed=True)
            ],
            "discovery": report,
            "diagnostics": diagnostics,
        }

    def effective_skill_summaries(self) -> tuple[SkillCatalogSummary, ...] | None:
        consumer = self._session._skill_catalog_consumer
        if consumer is not None:
            return consumer.list_effective_skills()
        # A Catalog-intended Session must never enumerate the compatibility
        # Bundle while exact-v4 is still being prepared. An empty projection
        # keeps construction body-free; publication rebuilds the view.
        if self._session._initial_resource_catalog_bootstrap is not None:
            return ()
        return None

    def skill_body_loader(self) -> SkillBodyLoader | None:
        if self._session._initial_resource_catalog_bootstrap is None:
            return None
        return self.load_effective_skill_body

    async def load_effective_skill_body(
        self,
        name: str,
    ) -> LoadedSkillBody | None:
        consumer = self._session._skill_catalog_consumer
        if consumer is None:
            raise RuntimeError("Session Skill Catalog v4 capture is not available")
        summary = consumer.get_effective_skill(name)
        if summary is None:
            from loushang.harness.capabilities.prompt_preflight import (
                SkillReferenceUnavailableError,
            )

            raise SkillReferenceUnavailableError(consumer.unavailable_reason(name))
        return await consumer.load(consumer.load_handle(summary))
