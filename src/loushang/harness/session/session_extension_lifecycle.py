"""Extension provider registration and footer projection for AgentProductSession."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from loushang.ai.model import ModelSelection
from loushang.harness.runtime.registration import (
    RegistrationDisposalResult,
    RegistrationLease,
    RegistrationOwner,
)

if TYPE_CHECKING:
    from loushang.harness.session.agent_product import AgentProductSession


class SessionExtensionLifecycle:
    """Coordinate extension provider leases and footer provider/status projections."""

    def __init__(self, session: AgentProductSession) -> None:
        self._session = session

    def abort(self) -> None:
        self._session.abort()

    def register_provider(self, name: str, config: object) -> None:
        session = self._session
        session._extension_provider_controller.register_provider(name, config)
        self.sync_footer_provider_count()

    def bind_provider(
        self,
        name: str,
        config: object,
        owner: RegistrationOwner,
    ) -> RegistrationLease:
        session = self._session
        lease = session._extension_provider_controller.bind_provider(name, config, owner)

        async def dispose_provider() -> RegistrationDisposalResult:
            result = await lease.dispose()
            self.sync_footer_provider_count()
            return result

        def rollback_provider() -> RegistrationDisposalResult:
            result = lease.rollback_registration()
            self.sync_footer_provider_count()
            return result

        self.sync_footer_provider_count()
        return RegistrationLease(
            owner=lease.owner,
            identity=lease.identity,
            dispose=dispose_provider,
            rollback=rollback_provider,
        )

    def stage_provider(
        self,
        name: str,
        config: object,
        owner: RegistrationOwner,
    ) -> RegistrationLease:
        session = self._session
        lease = session._extension_provider_controller.stage_provider(
            name,
            config,
            owner,
        )

        async def dispose_provider() -> RegistrationDisposalResult:
            result = await lease.dispose()
            self.sync_footer_provider_count()
            return result

        def activate_provider() -> None:
            lease.activate()
            self.sync_footer_provider_count()

        def deactivate_provider() -> None:
            lease.deactivate()
            self.sync_footer_provider_count()

        def rollback_provider() -> RegistrationDisposalResult:
            result = lease.rollback_registration()
            self.sync_footer_provider_count()
            return result

        return RegistrationLease(
            owner=lease.owner,
            identity=lease.identity,
            dispose=dispose_provider,
            activate=activate_provider,
            deactivate=deactivate_provider,
            rollback=rollback_provider,
        )

    def bind_provider_removal(
        self,
        name: str,
        owner: RegistrationOwner,
    ) -> RegistrationLease:
        session = self._session
        lease = session._extension_provider_controller.bind_provider_removal(name, owner)

        async def dispose_provider() -> RegistrationDisposalResult:
            result = await lease.dispose()
            self.sync_footer_provider_count()
            return result

        def rollback_provider() -> RegistrationDisposalResult:
            result = lease.rollback_registration()
            self.sync_footer_provider_count()
            return result

        self.sync_footer_provider_count()
        return RegistrationLease(
            owner=lease.owner,
            identity=lease.identity,
            dispose=dispose_provider,
            rollback=rollback_provider,
        )

    def stage_provider_removal(
        self,
        name: str,
        owner: RegistrationOwner,
    ) -> RegistrationLease:
        session = self._session
        lease = session._extension_provider_controller.stage_provider_removal(name, owner)

        async def dispose_provider() -> RegistrationDisposalResult:
            result = await lease.dispose()
            self.sync_footer_provider_count()
            return result

        def activate_provider() -> None:
            lease.activate()
            self.sync_footer_provider_count()

        def deactivate_provider() -> None:
            lease.deactivate()
            self.sync_footer_provider_count()

        def rollback_provider() -> RegistrationDisposalResult:
            result = lease.rollback_registration()
            self.sync_footer_provider_count()
            return result

        return RegistrationLease(
            owner=lease.owner,
            identity=lease.identity,
            dispose=dispose_provider,
            activate=activate_provider,
            deactivate=deactivate_provider,
            rollback=rollback_provider,
        )

    def get_model_selection(self) -> ModelSelection | None:
        return cast(ModelSelection | None, self._session.get_model_selection())

    def unregister_provider(self, name: str) -> None:
        session = self._session
        session._extension_provider_controller.unregister_provider(name)
        self.sync_footer_provider_count()

    def set_extension_status(self, key: str, text: str | None) -> None:
        self._session.footer_data_provider.set_extension_status(key, text)

    def sync_footer_provider_count(self) -> None:
        session = self._session
        providers = {
            selection.provider
            for selection in session._composition.selection_runtime.get_available_models()
            if isinstance(selection.provider, str)
        }
        session.footer_data_provider.set_available_provider_count(len(providers))
