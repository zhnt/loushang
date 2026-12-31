"""Compatibility exports for execution.source_catalog."""

from .execution.source_catalog import (
    _DEPENDENCY_WHEEL_FILENAME as _DEPENDENCY_WHEEL_FILENAME,
)
from .execution.source_catalog import DependencyRecordT as DependencyRecordT
from .execution.source_catalog import WindowsRecordT as WindowsRecordT
from .execution.source_catalog import _DataWheelSourceCatalog as _DataWheelSourceCatalog
from .execution.source_catalog import _DependencySourceRecord as _DependencySourceRecord
from .execution.source_catalog import (
    _DependencyWheelBindingMethods as _DependencyWheelBindingMethods,
)
from .execution.source_catalog import (
    _DependencyWheelSourceCatalog as _DependencyWheelSourceCatalog,
)
from .execution.source_catalog import (
    _LegacyLocalSourceCatalog as _LegacyLocalSourceCatalog,
)
from .execution.source_catalog import _PluginSourcePolicy as _PluginSourcePolicy
from .execution.source_catalog import (
    _PluginWheelSourceCatalog as _PluginWheelSourceCatalog,
)
from .execution.source_catalog import _PosixSourceCatalog as _PosixSourceCatalog
from .execution.source_catalog import (
    _PosixWorkerSourceCatalog as _PosixWorkerSourceCatalog,
)
from .execution.source_catalog import (
    _SourceCatalogReadScopes as _SourceCatalogReadScopes,
)
from .execution.source_catalog import _StableWheelSource as _StableWheelSource
from .execution.source_catalog import _WheelSourceCatalog as _WheelSourceCatalog
from .execution.source_catalog import (
    _WindowsWorkerSourceCatalog as _WindowsWorkerSourceCatalog,
)
from .execution.source_catalog import _WorkerSourceRecord as _WorkerSourceRecord
from .execution.source_catalog import (
    dependency_wheel_identity as dependency_wheel_identity,
)
from .sources.wheel import _SOURCE_RECORD_DIGEST as _SOURCE_RECORD_DIGEST
from .sources.wheel import CatalogRecordT as CatalogRecordT
from .sources.wheel import LegacyAcceptanceT as LegacyAcceptanceT
from .sources.wheel import LegacyCandidateT as LegacyCandidateT
from .sources.wheel import LegacyRecordT as LegacyRecordT
from .sources.wheel import PluginRecordT as PluginRecordT
from .sources.wheel import RecordT as RecordT
from .sources.wheel import _CatalogRecord as _CatalogRecord
from .sources.wheel import _DataWheelBindingMethods as _DataWheelBindingMethods
from .sources.wheel import _ExternalWheelBindingMethods as _ExternalWheelBindingMethods
from .sources.wheel import _LegacyRecord as _LegacyRecord
from .sources.wheel import _PluginSourceRecord as _PluginSourceRecord
from .sources.wheel import (
    _source_binding_scope_matches as _source_binding_scope_matches,
)
from .sources.wheel import _SourceRecord as _SourceRecord
from .sources.wheel import _WheelSourceBindingMethods as _WheelSourceBindingMethods
from .sources.wheel import _WorkerWheelBindingMethods as _WorkerWheelBindingMethods
from .sources.wheel import plugin_wheel_identity_fields as plugin_wheel_identity_fields
from .sources.wheel import (
    plugin_wheel_source_fields_match as plugin_wheel_source_fields_match,
)
from .sources.wheel import (
    project_local_source_policy_group as project_local_source_policy_group,
)
from .sources.wheel import project_plugin_wheel_binding as project_plugin_wheel_binding
from .sources.wheel import wheel_source_binding_digest as wheel_source_binding_digest

__all__: list[str] = []
