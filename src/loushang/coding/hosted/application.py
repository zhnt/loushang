"""Coding-owned foreground Product edge for the G12 hosted application."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import field
from secrets import token_hex
from typing import TYPE_CHECKING, Literal, Protocol

from loushang.apphost import (
    AdmissionGenerationSourceV1,  # noqa: F401 (foreground request annotation)
    AppHostShutdownBudgetV1,  # noqa: F401 (foreground request annotation)
    ProductCandidateValidatorV1,  # noqa: F401 (foreground request annotation)
)
from loushang.apphost.application import (
    HostedApplicationActivationV1,  # noqa: F401 (foreground request annotation)
    HostedApplicationRuntimeV1,
)
from loushang.apphost.integrations._foreground_application import (
    _ForegroundApplicationBinding,
    _ForegroundApplicationInput,
    _ManagedForegroundCatalogPolicy,
)
from loushang.apphost.integrations._session_projection import (
    CodingHostedEventProjectionV1,
    CodingHostedSnapshotProjectionV1,
)
from loushang.apphost.integrations.session_control import (
    CodingHostedSessionBindingV1,
    CodingHostedSessionV1,
    _ForegroundExecutionPublication,
    _ForegroundSessionResolver,
)
from loushang.apphost.integrations.session_product import (
    _ForegroundProductFactory,
    _ForegroundProfileFactory,
    _SessionCatalogOwner,
    _SessionFactory,
)
from loushang.appservice import HostedSessionPortV1
from loushang.appservice.discovery_ports import (
    HostedSessionDiscoveryBindingV1,  # noqa: F401 (foreground request annotation)
)
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.coding import _CODING_PRODUCT_ID as CODING_PRODUCT_ID
from loushang.coding.hosted._goal_config import HostedGoalSetup
from loushang.coding.hosted._method_config import CodingHostedMethodV1
from loushang.foundation.dataclass_records import compatibility_record

if TYPE_CHECKING:
    from loushang.coding.hosted.managed.catalog import CodingManagedSessionCatalogV1
    from loushang.coding.hosted.session import CodingRealHostedSessionV1
    from loushang.coding.hosted.workspace_catalog import CodingWorkspaceCatalog

CODING_HOSTED_APPLICATION_PROFILE_ID = "coding.hosted-mux"
CODING_MANAGED_APPLICATION_PROFILE_ID = "coding.managed-mux"
CODING_HOSTED_APPLICATION_PROFILE_VERSION = "1"
CODING_HOSTED_APPLICATION_MAX_CANDIDATES = 256


def _managed_catalog_type() -> type[CodingManagedSessionCatalogV1]:
    from loushang.coding.hosted.managed.catalog import CodingManagedSessionCatalogV1

    return CodingManagedSessionCatalogV1


def _workspace_catalog_type() -> type[CodingWorkspaceCatalog]:
    from loushang.coding.hosted.workspace_catalog import CodingWorkspaceCatalog

    return CodingWorkspaceCatalog


_MANAGED_CATALOG = _ManagedForegroundCatalogPolicy(
    product_id=CODING_PRODUCT_ID,
    profile_id=CODING_MANAGED_APPLICATION_PROFILE_ID,
    canonical_type=_managed_catalog_type,
    workspace_type=_workspace_catalog_type,
)


class CodingForegroundSessionFactoryV1(_SessionFactory[CodingHostedSessionBindingV1], Protocol):
    """Create one independently owned Coding Session from an opened candidate."""


class CodingHostedSessionOwnerV1(_SessionCatalogOwner, Protocol):
    """Product-selected catalog resources, separate from delivered Sessions."""


@compatibility_record
class CodingForegroundHostedApplicationRequestV1(_ForegroundApplicationInput):
    """Complete explicit input for one Coding foreground hosted application."""

    session_factory: CodingForegroundSessionFactoryV1 = field(repr=False)
    profile_id: str = CODING_HOSTED_APPLICATION_PROFILE_ID
    profile_version: str = CODING_HOSTED_APPLICATION_PROFILE_VERSION
    operation_id_factory: Callable[[], str] = field(
        default=lambda: token_hex(16),
        repr=False,
    )
    method: CodingHostedMethodV1 | None = field(default=None, repr=False, kw_only=True)
    goal: HostedGoalSetup | None = field(default=None, repr=False, kw_only=True)
    session_owner: CodingHostedSessionOwnerV1 | None = field(default=None, repr=False)
    managed_selection: bool = False
    managed_mux: ManagedMuxServiceBindingV1 | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        self._admit_foreground_configuration(
            product_id=CODING_PRODUCT_ID, product_label="Coding",
            method=self.method, method_type=CodingHostedMethodV1,
            goal=self.goal, goal_type=HostedGoalSetup,
            managed_selection=self.managed_selection,
            require_managed_selection=_MANAGED_CATALOG.require_selection,
            load_execution=_load_execution_publisher,
        )


class CodingForegroundProductFactoryV1(_ForegroundProductFactory[CodingHostedSessionBindingV1]):
    """Create foreground Product Sessions without a Hosting/Worker owner."""

    __slots__ = ()
    _product_id = CODING_PRODUCT_ID
    _product_label = "Coding"


def _live_session_type() -> type[CodingRealHostedSessionV1]:
    from loushang.coding.hosted.session import CodingRealHostedSessionV1

    return CodingRealHostedSessionV1


def _load_scoped_work(kind: Literal["Goal", "Method"]) -> Callable[..., HostedSessionPortV1]:
    if kind == "Goal":
        from loushang.coding.hosted.goal import CodingHostedGoalSessionV1

        return CodingHostedGoalSessionV1
    from loushang.coding.hosted.method import CodingHostedMethodSessionV1

    return CodingHostedMethodSessionV1


def _load_execution_publisher() -> _ForegroundExecutionPublication[
    CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1,
]:
    from loushang.coding.hosted.execution import _EXECUTION_PUBLICATION

    return _EXECUTION_PUBLICATION


class CodingAppHostHostedSessionResolverV1(
    _ForegroundSessionResolver[CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1],
):
    """Resolve G11 Session requests exclusively through canonical AppHost routes."""

    __slots__ = ()

    _product_id = CODING_PRODUCT_ID
    _product_label = "Coding"
    _candidate_limit = CODING_HOSTED_APPLICATION_MAX_CANDIDATES
    _cleanup_error = "coding_foreground_cleanup_incomplete"
    _select_workspace_catalog = staticmethod(_MANAGED_CATALOG.workspace_catalog)
    _require_managed_selection = staticmethod(_MANAGED_CATALOG.require_selection)
    _method_type = CodingHostedMethodV1
    _publish_session = staticmethod(CodingHostedSessionV1)
    _load_live_type = staticmethod(_live_session_type)
    _load_work = staticmethod(_load_scoped_work)
    _load_execution = staticmethod(_load_execution_publisher)

    def admits_composition(self, set_id: str) -> bool:
        if self._scoped_work is not None or self._session_factory_type is None:
            return False
        from loushang.coding.composition.sets import CODING_COMPOSITION_SET_CHOICES
        from loushang.coding.hosted.catalog import (
            CodingHostedSessionCatalogV1,
            _NativeResumeCatalog,
        )
        from loushang.coding.hosted.session import CodingRealHostedSessionFactoryV1

        return (
            self._session_factory_type is CodingRealHostedSessionFactoryV1
            and type(self._sessions) in (
                CodingHostedSessionCatalogV1, _NativeResumeCatalog,
                _managed_catalog_type(), _workspace_catalog_type(),
            )
            and set_id in CODING_COMPOSITION_SET_CHOICES
        )


CodingAppHostHostedSessionResolverV1._managed_resolver_type = CodingAppHostHostedSessionResolverV1


class CodingHostedProfileFactoryV1(_ForegroundProfileFactory):
    """Bind the borrowed foreground Session view to one AppHost profile lease."""

    __slots__ = ("_profile_id",)
    _product_label = "Coding"
    _invalid_binding_code = "coding_hosted_profile_invalid"
    _execution_claimed = staticmethod(CodingAppHostHostedSessionResolverV1.execution_claimed)

    def __init__(self, profile_id: str = CODING_HOSTED_APPLICATION_PROFILE_ID) -> None:
        self._profile_id = self._validated_profile_id(profile_id)


_FOREGROUND_BINDING: _ForegroundApplicationBinding[CodingForegroundHostedApplicationRequestV1] = _ForegroundApplicationBinding(
    product_id=CODING_PRODUCT_ID,
    product_label="Coding",
    request_type=CodingForegroundHostedApplicationRequestV1,
    load_sessions=_MANAGED_CATALOG.load,
    product_factory_type=CodingForegroundProductFactoryV1,
    make_profile=CodingHostedProfileFactoryV1,
    resolver_type=CodingAppHostHostedSessionResolverV1,
    cleanup_failure="coding_foreground_cleanup_incomplete",
)

async def create_coding_foreground_hosted_application(
    request: CodingForegroundHostedApplicationRequestV1,
) -> HostedApplicationRuntimeV1:
    """Compose one explicit Coding/AppHost/AppService foreground application."""
    return await _FOREGROUND_BINDING.open(request)


__all__ = [
    "CodingHostedSessionOwnerV1",
    "CODING_HOSTED_APPLICATION_MAX_CANDIDATES",
    "CODING_HOSTED_APPLICATION_PROFILE_ID",
    "CODING_HOSTED_APPLICATION_PROFILE_VERSION",
    "CODING_MANAGED_APPLICATION_PROFILE_ID",
    "CodingAppHostHostedSessionResolverV1",
    "CodingForegroundHostedApplicationRequestV1",
    "CodingForegroundProductFactoryV1",
    "CodingForegroundSessionFactoryV1",
    "CodingHostedProfileFactoryV1",
    "create_coding_foreground_hosted_application",
]
