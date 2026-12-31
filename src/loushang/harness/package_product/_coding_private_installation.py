"""Compatibility exports for private_data.installation."""

from .private_data.installation import _ARCH_PLUGIN_ID as _ARCH_PLUGIN_ID
from .private_data.installation import _ROOTS as _ROOTS
from .private_data.installation import (
    _WINDOWS_ROOT_RECEIPT_MAX_BYTES as _WINDOWS_ROOT_RECEIPT_MAX_BYTES,
)
from .private_data.installation import (
    _validate_windows_root_generation_names as _validate_windows_root_generation_names,
)
from .private_data.installation import (
    _windows_arch_current_root_generation as _windows_arch_current_root_generation,
)
from .private_data.installation import (
    _windows_arch_generation_intent_payload as _windows_arch_generation_intent_payload,
)
from .private_data.installation import (
    _windows_arch_generation_paths as _windows_arch_generation_paths,
)
from .private_data.installation import (
    _windows_arch_generation_receipt_payload as _windows_arch_generation_receipt_payload,
)
from .private_data.installation import (
    _windows_deletion_records_type as _windows_deletion_records_type,
)
from .private_data.installation import _windows_root_lineage as _windows_root_lineage
from .private_data.installation import (
    _WindowsArchRootGeneration as _WindowsArchRootGeneration,
)
from .private_data.installation import (
    coding_arch_installation_private_data_root as coding_arch_installation_private_data_root,
)
from .private_data.installation import (
    coding_arch_session_private_data_root as coding_arch_session_private_data_root,
)
from .private_data.installation import (
    coding_arch_workspace_installation_key as coding_arch_workspace_installation_key,
)
from .private_data.installation import (
    inspect_coding_windows_arch_installation_root as inspect_coding_windows_arch_installation_root,
)
from .private_data.installation import (
    prepare_coding_product_arch_private_data_root as prepare_coding_product_arch_private_data_root,
)
from .private_data.installation import (
    resolve_coding_package_epoch_layout as resolve_coding_package_epoch_layout,
)

__all__ = [
    "coding_arch_installation_private_data_root",
    "coding_arch_session_private_data_root",
    "inspect_coding_windows_arch_installation_root",
    "prepare_coding_product_arch_private_data_root",
]
