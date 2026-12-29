"""Compatibility exports for private_data.records."""

from .private_data import records as _owner
from .private_data.records import M as M

ClassVar = _owner.ClassVar
Literal = _owner.Literal
PRIVATE_DATA_INSTALLATION_KEY_FIELD = _owner.PRIVATE_DATA_INSTALLATION_KEY_FIELD
PluginInstallationKeyV1 = _owner.PluginInstallationKeyV1
PrivateDataMemberV1 = _owner.PrivateDataMemberV1
PrivateDataRecordWire = _owner.PrivateDataRecordWire
PrivateDataRestorePlanWire = _owner.PrivateDataRestorePlanWire
PrivateDataRestoreRecordWire = _owner.PrivateDataRestoreRecordWire
PrivateDataTargetSnapshotV1 = _owner.PrivateDataTargetSnapshotV1
RecordSchema = _owner.RecordSchema
WindowsPrivateArchiveSnapshotRecord = _owner.WindowsPrivateArchiveSnapshotRecord
private_data_identity_digest = _owner.private_data_identity_digest
private_data_restore_id = _owner.private_data_restore_id
private_data_root_path_digest = _owner.private_data_root_path_digest
_matches_restore_source = _owner._matches_restore_source
_valid_digest = _owner._valid_digest
_valid_identity = _owner._valid_identity
