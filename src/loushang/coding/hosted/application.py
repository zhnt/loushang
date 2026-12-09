"""Coding-owned foreground Product edge for the G12 hosted application."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import field
from secrets import token_hex
from typing import TYPE_CHECKING, Literal, Protocol

from loushang.apphost import (
    AdmissionGenerationSourceV1,  # noqa: F401 (foreground request annotation)
    AppHostRuntimeV1,
    AppHostShutdownBudgetV1,  # noqa: F401 (foreground request annotation)
    ProductCandidateValidatorV1,  # noqa: F401 (foreground request annotation)
    SessionBindingKeyV1,
    SessionIdentityCatalogPortV1,
)
from loushang.apphost import (
    OpenedProductCandidateV1 as OpenedProductCandidateV1,
)
from loushang.apphost import (
    ScopedProductRuntimeV1 as ScopedProductRuntimeV1,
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
    _LeasedForegroundBindingMethods,
)
from loushang.apphost.integrations.session_product import (
    _ForegroundProductFactory,
    _ForegroundProfileFactory,
)
from loushang.appservice import HostedSessionPortV1
from loushang.appservice.discovery_ports import (
    HostedSessionDiscoveryBindingV1,  # noqa: F401 (foreground request annotation)
    HostedSessionDiscoveryScopeV1,
)
from loushang.appservice.managed_mux import ManagedMuxServiceBindingV1
from loushang.appservice.ports import HostedWorkspacePort as HostedWorkspacePort
from loushang.coding.composition.plan import CODING_PRODUCT_ID
from loushang.coding.hosted._goal_config import HostedGoalSetup
from loushang.coding.hosted._method_config import CodingHostedMethodV1
from loushang.foundation.dataclass_records import compatibility_record

if TYPE_CHECKING:
    from loushang.coding.hosted.managed.catalog import CodingManagedSessionCatalogV1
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
_require_managed_selection = _MANAGED_CATALOG.require_selection


def _load_managed_execution_selector() -> object:
    from loushang.coding.hosted.execution import _select_coding_execution_port

    return _select_coding_execution_port


class CodingForegroundSessionFactoryV1(Protocol):
    """Create one independently owned Coding Session from an opened candidate."""

    async def create_session(
        self,
        *,
        binding_key: SessionBindingKeyV1,
        opaque_session_binding: object,
    ) -> CodingHostedSessionBindingV1: ...


class CodingHostedSessionOwnerV1(Protocol):
    """Product-selected catalog resources, separate from delivered Sessions."""

    def fence(self) -> None: ...

    async def close(self) -> None: ...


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
            require_managed_selection=_require_managed_selection,
            load_managed_execution_selector=_load_managed_execution_selector,
        )


class CodingForegroundProductFactoryV1(_ForegroundProductFactory[CodingHostedSessionBindingV1]):
    """Create foreground Product Sessions without a Hosting/Worker owner."""

    __slots__ = ()
    _product_id = CODING_PRODUCT_ID
    _product_label = "Coding"

    def __init__(self, factory: CodingForegroundSessionFactoryV1, *, session_owner: CodingHostedSessionOwnerV1 | None = None) -> None:
        super().__init__(factory, session_owner=session_owner)


def _coding_execution_claimed(binding: object) -> bool:
    from loushang.coding.hosted.session import CodingRealHostedSessionV1

    return type(binding) is CodingRealHostedSessionV1 and binding.execution_claimed


class CodingHostedProfileFactoryV1(_ForegroundProfileFactory):
    """Bind the borrowed foreground Session view to one AppHost profile lease."""

    __slots__ = ("_profile_id",)
    _product_label = "Coding"
    _invalid_binding_code = "coding_hosted_profile_invalid"
    _execution_claimed = staticmethod(_coding_execution_claimed)

    def __init__(self, profile_id: str = CODING_HOSTED_APPLICATION_PROFILE_ID) -> None:
        self._profile_id = self._validated_profile_id(profile_id)


class _LeasedCodingHostedBinding(
    _LeasedForegroundBindingMethods[
        CodingHostedSnapshotProjectionV1, CodingHostedEventProjectionV1
    ]
):
    """Give AppService exact profile-detach and binding-close authority."""

    __slots__ = ()


def _load_scoped_work(
    kind: Literal["Goal", "Method"],
) -> tuple[type[object], Callable[..., HostedSessionPortV1]]:
    from loushang.coding.hosted.session import CodingRealHostedSessionV1

    if kind == "Goal":
        from loushang.coding.hosted.goal import CodingHostedGoalSessionV1

        return CodingRealHostedSessionV1, CodingHostedGoalSessionV1
    from loushang.coding.hosted.method import CodingHostedMethodSessionV1

    return CodingRealHostedSessionV1, CodingHostedMethodSessionV1


def _load_execution_publisher() -> _ForegroundExecutionPublication[_LeasedCodingHostedBinding]:
    from loushang.coding.hosted.execution import _EXECUTION_PUBLICATION

    return _EXECUTION_PUBLICATION


class CodingAppHostHostedSessionResolverV1(_ForegroundSessionResolver[_LeasedCodingHostedBinding]):
    """Resolve G11 Session requests exclusively through canonical AppHost routes."""

    __slots__ = ()

    _product_id = CODING_PRODUCT_ID
    _product_label = "Coding"
    _candidate_limit = CODING_HOSTED_APPLICATION_MAX_CANDIDATES
    _cleanup_error = "coding_foreground_cleanup_incomplete"
    _lease_owner_type = _LeasedCodingHostedBinding
    _select_workspace_catalog = staticmethod(_MANAGED_CATALOG.workspace_catalog)
    _require_managed_selection = staticmethod(_require_managed_selection)
    _method_type = CodingHostedMethodV1
    _publish_session = staticmethod(CodingHostedSessionV1)
    _load_scoped_work = staticmethod(_load_scoped_work)
    _load_execution = staticmethod(_load_execution_publisher)

    _execution_claimed = staticmethod(_coding_execution_claimed)

    def __init__(
        self,
        *,
        runtime: AppHostRuntimeV1,
        sessions: SessionIdentityCatalogPortV1,
        profile_id: str,
        operation_id_factory: Callable[[], str],
        admitted_scopes: tuple[HostedSessionDiscoveryScopeV1, ...] | None = None,
        execution: bool = False,
        method: CodingHostedMethodV1 | None = None,
        goal: HostedGoalSetup | None = None,
        managed_selection: bool = False,
    ) -> None:
        super().__init__(
            runtime=runtime, sessions=sessions, profile_id=profile_id,
            operation_id_factory=operation_id_factory, admitted_scopes=admitted_scopes,
            managed_selection=managed_selection, execution=execution, method=method, goal=goal,
        )


CodingAppHostHostedSessionResolverV1._managed_resolver_type = CodingAppHostHostedSessionResolverV1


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
