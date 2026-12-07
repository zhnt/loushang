"""Historical Package export sets from the existing Harness owners."""

from loushang.harness.sdk_surface import SdkModuleFacade

_WORKER_HISTORY = "loushang.harness.worker.history."
_PACKAGE_PRODUCT = "loushang.harness.package_product."
_LINUX_WORKER_HISTORY = _PACKAGE_PRODUCT + '_linux_worker_history'
_LINUX_WORKER_RECOVERY = _PACKAGE_PRODUCT + '_linux_worker_recovery'
_WINDOWS_WORKER_INVENTORY = _PACKAGE_PRODUCT + '_coding_windows_worker_recovery_inventory'
_WINDOWS_WORKER_RETIREMENT = _PACKAGE_PRODUCT + '_coding_windows_worker_retirement'
_WHEEL_SOURCES = _PACKAGE_PRODUCT + '_coding_wheel_sources'
_PRIVATE_DATA_RECORDS = 'loushang.harness.plugin_management._arch_private_data_records'

def _from_owner(
    docstring: str, owner: str, names: tuple[str | tuple[str, str], ...],
    *, compatibility_names: tuple[str | tuple[str, str], ...] = (),
    exports: tuple[str, ...] | None = None, postponed_annotations: bool = False,
) -> SdkModuleFacade:
    if compatibility_names and exports is None:
        exports = tuple(name if isinstance(name, str) else name[1] for name in names)
    return SdkModuleFacade(docstring, ((owner, names + compatibility_names),), exports, postponed_annotations)


PACKAGE_FACADES = {
    'pre_b_snapshot': SdkModuleFacade(
        'Compatibility imports for Package snapshot and first-fence setup.',
        (
            (_PACKAGE_PRODUCT + '_coding_legacy_snapshot_member', (
                'CodingPackagePreBCutover', 'CodingPreBSnapshotPreparation', 'Path',
                'PackageProductPosixCutoverAttemptV1', 'PackageProductPreBSnapshotOwner',
                'PackageProductWindowsCutoverAttemptV1', 'PackageProductWindowsPreBSnapshotOwner',
            )),
            (_PACKAGE_PRODUCT + '_coding_legacy_classification', (
                'CodingLegacyWorkspaceClassificationV1', 'classify_coding_legacy_workspace',
            )),
            (_PACKAGE_PRODUCT + '_coding_package_layout', (
                'resolve_coding_lifecycle_pre_b_members', 'resolve_coding_package_pre_b_store_members',
                'resolve_coding_package_epoch_layout', 'resolve_coding_plugin_lifecycle_state_layout',
            )),
            ('loushang.coding.package.product_runtime', (
                '_SNAPSHOT_CUTOVER', '_FRESH_BOOTSTRAP', 'bind_disposable_coding_product_bootstrap',
            )),
        ),
        exports=('CodingPackagePreBCutover', 'CodingPreBSnapshotPreparation'),
        postponed_annotations=True,
    ),
    'legacy_local_installation': SdkModuleFacade(
        'Compatibility imports for reviewed legacy Package installation.',
        (
            (_PACKAGE_PRODUCT + '_coding_legacy_source_consumption', (
                'CodingLegacyLocalInstallationError', 'CodingLegacyLocalInstallReceiptV1',
                'CodingLegacyLocalEnablementReceiptV1', '_INSTALL_POLICY',
            )),
            ('loushang.harness.plugin_management.records', ('PluginPackageRevisionRefV1',)),
            ('loushang.coding.package.legacy_local_adoption', ('_LOCAL_ADOPTIONS',)),
        ),
        exports=(
            'CodingLegacyLocalInstallationError', 'CodingLegacyLocalInstallReceiptV1',
            'CodingLegacyLocalEnablementReceiptV1',
        ),
        postponed_annotations=True,
    ),
    'external_data_wheel': _from_owner(
        'Compatibility imports for data Wheel Sources.',
        _WHEEL_SOURCES, (
            'CodingExternalDataWheelBindingV1', 'CodingExternalDataWheelCatalog', 'CodingExternalDataWheelError',
        ),
        compatibility_names=('_MAX_WHEEL_BYTES', '_MAX_WHEEL_FILENAME', 'ClassVar', 're'),
        postponed_annotations=True,
    ),
    'external_worker_wheel': _from_owner(
        'Compatibility imports for Worker Wheel Sources.',
        _WHEEL_SOURCES, (
            'CodingExternalWorkerWheelBindingV1', 'CodingExternalWorkerWheelCatalog',
            'CodingWindowsExternalWorkerWheelCatalog', 'CodingExternalWorkerWheelError',
        ),
        compatibility_names=(
            '_MAX_WHEEL_BYTES', '_MAX_WHEEL_FILENAME', '_MAX_WINDOWS_RECORD_BYTES',
            '_CodingWorkerWheelSource', '_CodingWindowsWorkerWheelSource',
            '_worker_receipt_io', '_worker_source_files', 'PackageProductLocalWorkerAdmissionV1', 'ClassVar', 're',
        ),
        postponed_annotations=True,
    ),
    'legacy_binding_catalog': _from_owner(
        'Durable Source grants for reviewed legacy local Packages.',
        _WHEEL_SOURCES, ('CodingLegacyBindingError', 'CodingLegacyLocalBindingCatalog', 'CodingLegacyLocalBindingV1'),
        compatibility_names=(
            'CodingLegacyLocalWheelCandidateV1', 'CodingLegacyLocalAcceptanceV1',
            'LEGACY_SOURCE_WHEEL_FILENAME', 'trust_class_for_legacy_data_resource',
            '_BINDINGS_JOURNAL', '_BUILTIN_PLUGIN_IDS', '_MAX_WHEEL_BYTES', 'Literal',
        ),
        postponed_annotations=True,
    ),
    'legacy_local_wheel': _from_owner(
        'Exact bytes reacquired from a legacy local Package.',
        _WHEEL_SOURCES, ('CodingLegacyLocalWheelCandidateV1',),
        postponed_annotations=True,
    ),
    'product_worker_registered_recovery': SdkModuleFacade(
        'Review and recover a Linux Worker registered before effect start.',
        (
            (_LINUX_WORKER_RECOVERY, (
                '_REGISTERED_RECOVERY', '_recovery_bindings',
                'review_coding_product_worker_registered_orphan',
                'repair_coding_product_worker_registered_orphan',
                'recover_coding_product_worker_registered_no_effect',
                'settle_coding_product_worker_crash_c5', 'settle_coding_product_worker_registered_c5',
                'read_coding_product_worker_registered_payload_repair_intent',
                'repair_coding_product_worker_registered_payload_debt',
            )),
            (_PACKAGE_PRODUCT + '_worker_payload_records', (
                'CodingWorkerRegisteredOrphanReviewV1', 'CodingWorkerRegisteredRecoveryError',
                'CodingWorkerPayloadDebtPlanV1',
            )),
            (_WORKER_HISTORY + '_receipts', ('CodingWorkerReceiptRecordV1',)),
            (_WORKER_HISTORY + '_start_gate', ('CodingWorkerStartGateRecordV1',)),
            ('loushang.harness.worker.journal', ('WorkerAttemptRecordV1',)),
            ('loushang.coding.package.product_worker_payload', ('_GATED_RECOVERY',)),
        ),
        exports=(
            'CodingWorkerRegisteredOrphanReviewV1', 'CodingWorkerRegisteredRecoveryError',
            'repair_coding_product_worker_registered_orphan',
            'recover_coding_product_worker_registered_no_effect',
            'review_coding_product_worker_registered_orphan',
        ),
        postponed_annotations=True,
    ),
    'product_worker_history_stream_snapshot': SdkModuleFacade(
        'Authenticated Linux Product Worker snapshots for retention checkpoints.',
        (
            (_WORKER_HISTORY + '_snapshot', (
                'CODING_WORKER_HISTORY_STREAM_STEMS', 'CodingWorkerHistoryStreamSnapshotV1', '_stream_fingerprint',
            )),
            (_PACKAGE_PRODUCT + '_posix_worker_snapshots', (
                ('_CODING_POSIX_WORKER_SNAPSHOTS', '_SNAPSHOT_HISTORY'),
                'capture_coding_worker_history_streams_under_gc_guard',
                'read_coding_worker_histories_under_gc_guard',
                'verify_coding_worker_history_stream_extensions_under_gc_guard',
            )),
        ),
        exports=(
            'CODING_WORKER_HISTORY_STREAM_STEMS', 'CodingWorkerHistoryStreamSnapshotV1',
            'capture_coding_worker_history_streams_under_gc_guard',
            'read_coding_worker_histories_under_gc_guard',
            'verify_coding_worker_history_stream_extensions_under_gc_guard',
        ),
        postponed_annotations=True,
    ),
    'product_worker_windows_crash_recovery': _from_owner(
        'Recover a retained Windows Worker crash attempt.',
        _WINDOWS_WORKER_RETIREMENT, ('recover_coding_windows_product_worker_crash_attempt',),
        compatibility_names=('_RECOVER_CRASH', '_recovery_program', ('_recovery_program', '_open_crash_recovery')),
        postponed_annotations=True,
    ),
    'product_worker_windows_crash_cleanup_review': SdkModuleFacade(
        'Review retained Windows Worker crash cleanup evidence.',
        (
            (_WINDOWS_WORKER_INVENTORY, (
                'CodingWindowsWorkerCrashCleanupReviewError', 'CodingWindowsWorkerCrashCleanupReviewV1',
                'CodingWindowsWorkerOrphanRuntimeReviewV1',
            )),
            (_WINDOWS_WORKER_RETIREMENT, ('review_coding_windows_product_worker_crash_cleanup',)),
        ),
        exports=(
            'CodingWindowsWorkerCrashCleanupReviewError', 'CodingWindowsWorkerCrashCleanupReviewV1',
            'review_coding_windows_product_worker_crash_cleanup',
        ),
        postponed_annotations=True,
    ),
    'product_worker_windows_crash_lease_repair': SdkModuleFacade(
        'Review and repair a settled Windows Worker crash lease.',
        (
            (_WINDOWS_WORKER_INVENTORY, (
                'CodingWindowsWorkerCrashLeaseRepairReviewV1', 'CodingWindowsWorkerOrphanRuntimeReviewV1',
            )),
            (_WINDOWS_WORKER_RETIREMENT, (
                'repair_coding_windows_product_worker_crash_orphan_runtime',
                'review_coding_windows_product_worker_crash_lease_repair',
            )),
        ),
        exports=(
            'CodingWindowsWorkerCrashLeaseRepairReviewV1',
            'repair_coding_windows_product_worker_crash_orphan_runtime',
            'review_coding_windows_product_worker_crash_lease_repair',
        ),
        postponed_annotations=True,
    ),
    'product_worker_windows_crash_native_settlement': _from_owner(
        'Settle native cleanup for a retained Windows Worker crash.',
        _WINDOWS_WORKER_RETIREMENT, (
            'CodingWindowsWorkerCrashNativeSettlementV1', 'settle_coding_windows_product_worker_crash_native',
        ),
        compatibility_names=('CodingWindowsWorkerCrashCleanupReviewV1',),
        postponed_annotations=True,
    ),
    'product_worker_windows_partial_stage_review': _from_owner(
        'Review an unlaunched Windows Worker stage.',
        _WINDOWS_WORKER_RETIREMENT, (
            'CodingWindowsWorkerPartialStageReviewError', 'CodingWindowsWorkerPartialStageReviewV1',
            'review_coding_windows_product_worker_partial_stage',
        ),
        compatibility_names=('_STAGE_REVIEWS',),
        postponed_annotations=True,
    ),
    'product_worker_windows_reserved_review': _from_owner(
        'Review a Windows Worker attempt with no native effect.',
        _WINDOWS_WORKER_RETIREMENT, (
            'CodingWindowsWorkerReservedNoEffectReviewV1', 'CodingWindowsWorkerReservedReviewError',
            'review_coding_windows_product_worker_reserved_no_effect',
            'review_coding_windows_product_worker_settled_unlaunched',
        ),
        compatibility_names=(
            'CodingWindowsWorkerLaunchIntentV1', 'CodingWindowsWorkerRecoveryAttemptV1',
            'CodingWindowsWorkerReservedSettlementError', '_STAGE_REVIEWS', '_review_no_effect',
        ),
        postponed_annotations=True,
    ),
    'legacy_skill_cutover_admission': _from_owner(
        'Pre-fence admission for old local Skills under the frozen B snapshot.',
        _PACKAGE_PRODUCT + '_coding_legacy_source_evidence',
        (
            'Literal', '_MAX_REMOVAL_BINDINGS', '_source_evidence',
            'CodingPluginLifecycleStateLayout', 'LegacyDataSnapshotAdmission',
            'PackageEpochCutoverSnapshotReceiptV1', 'CodingPreBSnapshotPreparation',
            '_DATA_ADMISSION', 'admit_coding_single_legacy_skill_snapshot',
        ),
        exports=('admit_coding_single_legacy_skill_snapshot',),
        postponed_annotations=True,
    ),
    'product_worker_windows_recovery_inventory': SdkModuleFacade(
        'Coding Product inputs and public entry points for Windows Worker recovery reads.',
        (
            (_WINDOWS_WORKER_INVENTORY, (
                'CodingWindowsWorkerRecoveryAdmissionError', 'CodingWindowsWorkerAttemptGcObservationV1',
                'CodingWindowsWorkerAttemptReferenceV1', 'CodingWindowsWorkerRecoveryAttemptV1',
                'CodingWindowsWorkerOfflineRecoverySnapshotV1', 'CodingWindowsWorkerLaunchIntentV1',
                'CodingProductWorkerRetainedAttemptV1', 'CodingWorkerOptInDecisionV1',
                'CodingWorkerReceiptRecordV1', 'Literal',
                'require_coding_windows_worker_current_attempt',
                'require_coding_windows_worker_native_release_attempt',
                'require_coding_windows_worker_terminal_cleanup_attempt',
            )),
            (_WINDOWS_WORKER_RETIREMENT, (
                'bind_windows_worker_stage_recovery', 'inspect_coding_windows_product_worker_offline_recovery',
                'inspect_coding_windows_product_worker_attempt_references',
                'inspect_coding_windows_product_worker_attempt_gc_observations',
                'inspect_coding_windows_product_worker_recovery_inventory',
                'retire_coding_windows_product_worker_complete_stage', '_HISTORY_INVENTORY',
                '_NORMAL_STAGE_RETIREMENT', '_STAGE_REVIEWS', '_PARTIAL_STAGE', '_CRASH_STAGE',
                '_UNLAUNCHED_STAGE', '_retirements',
            )),
            (_PACKAGE_PRODUCT + '_coding_backup_topology', (
                'CodingWorkerBackupReferenceObservationV1',
                'observe_coding_worker_backup_references_under_gc_guard',
            )),
            (_WINDOWS_WORKER_RETIREMENT, ('_RECOVER_CRASH',)),
        ),
        exports=(
            'CodingWindowsWorkerRecoveryAdmissionError', 'CodingWindowsWorkerAttemptGcObservationV1',
            'CodingWindowsWorkerAttemptReferenceV1', 'CodingWindowsWorkerRecoveryAttemptV1',
            'CodingWindowsWorkerOfflineRecoverySnapshotV1', 'inspect_coding_windows_product_worker_offline_recovery',
            'inspect_coding_windows_product_worker_attempt_references',
            'inspect_coding_windows_product_worker_attempt_gc_observations',
            'inspect_coding_windows_product_worker_recovery_inventory', 'require_coding_windows_worker_current_attempt',
        ),
        postponed_annotations=True,
    ),
    'product_worker_windows_gc_history': _from_owner(
        'Coding-owned proof that retained Windows Worker history has no GC debt.',
        _WINDOWS_WORKER_RETIREMENT,
        ('CodingWindowsWorkerGcHistoryAuthority', 'WindowsProductWorkerGcHistoryAuthority', '_HISTORY_INVENTORY'),
        exports=('CodingWindowsWorkerGcHistoryAuthority',),
        postponed_annotations=True,
    ),
    'product_worker_windows_history_sources': _from_owner(
        'Coding entry for guarded Windows Worker history source capture.',
        _PACKAGE_PRODUCT + '_coding_windows_worker_history_sources',
        (
            'CodingWindowsWorkerHistorySourceFileV1', 'CodingWindowsWorkerHistorySourceSnapshotV1',
            'CodingWindowsWorkerHistorySettlementReviewV1', 'CodingWindowsWorkerHistorySemanticReadV1',
            'capture_coding_windows_worker_history_sources', 'read_coding_windows_worker_history_semantics',
            'review_coding_windows_worker_settled_history_sources',
        ),
        compatibility_names=(
            'CodingWindowsWorkerOfflineRecoverySnapshotV1',
            'CodingWindowsWorkerGcHistoryAuthority', 'WINDOWS_WORKER_BASE_STAGE_NAMES',
            '_HISTORY_INVENTORY', '_HISTORY_SOURCES', 'bind_windows_worker_history_sources',
        ),
    ),
    'product_worker_windows_checkpoint': _from_owner(
        'Coding inputs to the shared Windows Worker checkpoint operation.',
        _PACKAGE_PRODUCT + '_coding_windows_worker_checkpoint',
        ('CodingWindowsWorkerHistoryCheckpointV1', 'CodingWindowsWorkerHistorySourceSnapshotV1',
         'bind_windows_worker_history_commands', 'observe_coding_worker_backup_references_under_gc_guard',
         '_HISTORY_COMMANDS', '_HISTORY_SOURCES'),
        exports=('CodingWindowsWorkerHistoryCheckpointV1',),
    ),
    'product_worker_windows_persisted_bases': _from_owner(
        'Coding entry for the shared Windows Worker retained history reader.',
        _PACKAGE_PRODUCT + '_coding_windows_worker_persisted_bases',
        (
            'CodingWindowsWorkerPersistedBasesV1', 'CodingWindowsWorkerC5SemanticBaseV1',
            'CodingWindowsWorkerHistoryCheckpointV1', 'CodingWindowsWorkerHistorySemanticJoinV1',
            'CodingWindowsWorkerLaunchIntentSemanticBaseV1', 'CodingWindowsWorkerOptInSemanticBaseV1',
            'CodingWindowsWorkerNativeProvisioningSemanticBaseV1', 'CodingWindowsWorkerReceiptSemanticBaseV1',
            'CodingWindowsWorkerSupervisorSemanticBaseV1', '_PERSISTED_HISTORY', '_HISTORY_COMMANDS',
            'bind_windows_worker_persisted_history',
        ),
        exports=('CodingWindowsWorkerPersistedBasesV1',),
    ),
    'product_worker_cleanup_evidence': SdkModuleFacade(
        'Product-owned Linux cleanup evidence for a C5 Worker attempt.',
        (
            (_PACKAGE_PRODUCT + '_linux_worker_recovery', (
                'CodingPosixWorkerCleanupEvidenceAuthority', 'CleanupEvidenceAuthority',
                ('_POSIX_CLEANUP_AUTHORITY_ID', '_AUTHORITY_ID'),
                ('_POSIX_CLEANUP_AUTHORITY_FINGERPRINT', '_AUTHORITY_FINGERPRINT'),
            )),
            (_LINUX_WORKER_HISTORY, (
                'PosixLocalWheelProductSessionOwner', 'CodingWorkerHistoryRetentionReviewV1',
            )),
        ),
        exports=('CodingPosixWorkerCleanupEvidenceAuthority',),
        postponed_annotations=True,
    ),
    'product_worker_history_retention': _from_owner(
        'Read-only Product evidence for one Linux Worker history-retention decision.',
        _LINUX_WORKER_HISTORY,
        (
            'Literal', 'CodingWorkerAttemptReferenceV1', 'CodingWorkerHistoryRetentionReviewV1',
            'review_coding_product_worker_history_retention', '_history_proof_bindings',
            'CodingWorkerBackupReferenceObservationV1', 'CodingProductWorkerRetainedAttemptV1',
            'CodingWorkerOptInDecisionV1', 'CodingWorkerReceiptRecordV1', 'GatedGroupStatus',
            'CodingWorkerHistoryStreamSnapshotV1', 'CodingWorkerStartGateRecordV1',
            'WorkerAttemptRecordV1', 'PosixLocalWheelProductSessionOwner', 'HistoryProofBindings',
            'observe_coding_worker_backup_references_under_gc_guard', 'review_history',
            'PluginPackageRevisionRefV1',
        ),
        exports=(
            'CodingWorkerAttemptReferenceV1', 'CodingWorkerHistoryRetentionReviewV1',
            'review_coding_product_worker_history_retention',
        ),
        postponed_annotations=True,
    ),
    'product_worker_posix_gc_history': _from_owner(
        'Read-only Linux Worker history proof for Product Package GC.',
        _LINUX_WORKER_HISTORY,
        ('CodingPosixWorkerGcHistoryAuthority', 'PosixProductWorkerGcHistoryAuthority',
         '_history_proof_bindings'),
        exports=('CodingPosixWorkerGcHistoryAuthority',),
        postponed_annotations=True,
    ),
    'product_worker_history_checkpoint': _from_owner(
        'Durable Linux Product Worker history checkpoint, without pruning authority.',
        _LINUX_WORKER_HISTORY,
        (
            'CodingWorkerHistoryCheckpointError', 'CodingWorkerHistoryCheckpointV1',
            'publish_coding_product_worker_history_checkpoint',
            'read_coding_product_worker_history_checkpoints_under_gc_guard',
            'read_coding_worker_checkpoint_writer_fence',
            'repair_coding_product_worker_history_checkpoint_append',
            'rollback_coding_product_worker_history_checkpoint_tail',
        ),
        compatibility_names=(
            'PosixProductWorkerCheckpoints', '_checkpoint_commands', 'CodingWorkerCheckpointAnchorV1',
            'CheckpointCommands', ('_CODING_CHECKPOINT_HISTORY', '_CHECKPOINT_HISTORY'),
            'CODING_WORKER_HISTORY_STREAM_STEMS', 'CodingWorkerHistoryStreamSnapshotV1',
            '_history_proof_bindings',
        ),
        postponed_annotations=True,
    ),
    'product_worker_history_preflight_v2': _from_owner(
        'Read-only Product custody check before Worker history V2 publication.',
        _LINUX_WORKER_HISTORY,
        (
            'PosixProductHistoryCommands', 'WorkerOperationError',
            'CodingWorkerProductCutoverIndexV2', 'CodingWorkerV2PreparationIntent',
            'CodingWorkerPreparedProductCutoverV2', 'HistoryPublication',
            ('_CODING_HISTORY_READER', '_HISTORY_READER'),
            'CodingWorkerHistoryRetentionReviewV1', '_history_proof_bindings',
            'CodingWorkerCutoverPreflightError', 'CodingWorkerV2OwnerCommitError',
            'CodingWorkerV2RetirementError', 'CodingWorkerV2SealError', '_PRODUCT_HISTORY_CUTOVER',
        ),
        postponed_annotations=True,
    ),
    'private_data_backup': SdkModuleFacade(
        "Supply Coding's writer admission to the POSIX backup owner.",
        (
            (_PACKAGE_PRODUCT + '_coding_posix_private_archive', (
                'CodingArchPrivateDataBackupOwner', 'CodingArchPrivateDataBackupReadSource',
                'CodingArchPrivateDataBackupReceiptV1', '_archive_codec',
                '_private_io', 'PackageProductPosixFencedRuntimeOwner',
                'CodingPluginLifecycleStateLayout', 'PosixLocalWheelProductSessionOwner',
                'require_coding_arch_backup_writer',
            )),
            (_PACKAGE_PRODUCT + '_coding_private_backup_records', (('backup_parent', '_backup_parent'),)),
        ),
        exports=(
            'CodingArchPrivateDataBackupOwner', 'CodingArchPrivateDataBackupReadSource',
            'CodingArchPrivateDataBackupReceiptV1',
        ),
        postponed_annotations=True,
    ),
    'private_data_windows_backup': _from_owner(
        'Product-bound Windows candidate backup for the current Coding Arch shape.\n\n'
        'This owner retains and verifies bytes. It grants no deletion, restore, expiry,\n'
        'nor ordinary Session routing authority. An incomplete stage stays as debt.\n',
        _PACKAGE_PRODUCT + '_coding_windows_private_archive',
        (
            'CodingWindowsArchPrivateDataBackupOwner', '_native_io', '_archive_io',
            'CodingPluginLifecycleStateLayout', 'WindowsLocalWheelProductSessionOwner',
            'CodingArchPrivateDataTargetSnapshotV1', 'CodingArchPrivateDataBackupReceiptV1',
            'WindowsProductBackup', 'require_coding_arch_backup_writer',
            '_RETENTION', '_read_expiry_history', '_ARCH_TARGET_ACCESS',
        ),
        exports=('CodingWindowsArchPrivateDataBackupOwner',),
        postponed_annotations=True,
    ),
    'private_data_backup_expiry_journal': _from_owner(
        'Private confirmation and crash-recovery history for one Arch backup expiry.\n\nOnly the archive owner may perform filesystem effects. This journal records\nthe exact reviewed plan, original archive tree, rename checkpoint, and receipt.\n',
        _PRIVATE_DATA_RECORDS,
        (
            'CodingArchPrivateDataBackupExpiryConfirmationV1',
            'CodingArchPrivateDataBackupExpiryEventV1',
            'CodingArchPrivateDataBackupExpiryJournal',
            'CodingArchPrivateDataBackupExpiryReceiptV1',
        ),
        compatibility_names=(
            'CodingArchPrivateDataBackupExpiryPlanV1',
            'CodingArchPrivateDataTargetSnapshotV1',
        ),
        postponed_annotations=True,
    ),
    'private_data_restore_confirmation': _from_owner(
        'Durable confirmation of one verified Coding Arch private-data restore.',
        _PRIVATE_DATA_RECORDS,
        (
            'CodingArchPrivateDataRestoreConfirmationJournal',
            'CodingArchPrivateDataRestoreConfirmationV1',
        ),
        postponed_annotations=True,
    ),
    'private_data_restore_journal': _from_owner(
        'Product-private start and completion evidence for Arch backup restoration.',
        _PRIVATE_DATA_RECORDS,
        (
            'CodingArchPrivateDataRestoreEventV1',
            'CodingArchPrivateDataRestoreJournal',
            'PluginInstallationKeyV1',
            'restore_id_for',
        ),
        exports=(
            'CodingArchPrivateDataRestoreEventV1',
            'CodingArchPrivateDataRestoreJournal',
            'restore_id_for',
        ),
        postponed_annotations=True,
    ),
    'private_data_restore_records': _from_owner(
        'Platform-neutral plan and result records for Coding Arch backup restore.',
        _PRIVATE_DATA_RECORDS,
        ('CodingArchPrivateDataRestorePlanV1', 'CodingArchPrivateDataRestoreResultV1'),
        postponed_annotations=True,
    ),
    'product_worker_activation_base_v2': _from_owner(
        'Compatibility exports for the Worker history types.',
        _WORKER_HISTORY + '_activation_base',
        ('CodingWorkerActivationReplayV2', 'CodingWorkerActivationSemanticBaseV2'),
    ),
    'product_worker_activation_history': _from_owner(
        'Compatibility exports for the Worker history types.',
        _WORKER_HISTORY + '_activation',
        (
            'CodingProductWorkerRetainedAttemptV1',
            'project_coding_worker_retained_attempts',
            ('decode_activation_history', 'decode_coding_worker_activation_history'),
            ('validate_activation_attempt_history', 'validate_coding_worker_activation_attempt_history'),
        ),
        exports=(
            'CodingProductWorkerRetainedAttemptV1',
            'decode_coding_worker_activation_history',
            'project_coding_worker_retained_attempts',
            'validate_coding_worker_activation_attempt_history',
        ),
    ),
    'product_worker_activation_state': SdkModuleFacade(
        'Compatibility entry points for the POSIX and Windows C5 CAS stores.',
        (
            (_PACKAGE_PRODUCT + '_coding_windows_worker_activation_state_journal', (
                'CodingWindowsWorkerActivationStateStore',
                'open_coding_windows_product_worker_activation_state_store',
            )),
            (_PACKAGE_PRODUCT + '_worker_history_access', (
                'CodingProductWorkerActivationStateStore',
                'open_coding_product_worker_activation_state_store',
            )),
        ),
        exports=(
            'CodingProductWorkerActivationStateStore',
            'CodingWindowsWorkerActivationStateStore',
            'open_coding_product_worker_activation_state_store',
            'open_coding_windows_product_worker_activation_state_store',
        ),
    ),
    'product_worker_activation_state_journal': SdkModuleFacade(
        'Compatibility names for the shared Worker journal.\n\nCoding-compatible entry point for shared segmented C5 state storage.\n',
        (
            (_WORKER_HISTORY + '_activation', ('CodingProductWorkerRetainedAttemptV1',)),
            (_WORKER_HISTORY + '_activation_store', (
                'CodingProductWorkerActivationStateJournal',
            )),
        ),
        exports=(
            'CodingProductWorkerActivationStateJournal',
            'CodingProductWorkerRetainedAttemptV1',
        ),
    ),
    'product_worker_history_checkpoint_anchor': _from_owner(
        'Compatibility exports for the Worker history types.',
        _WORKER_HISTORY + '_anchor',
        (
            'ANCHOR_NAME',
            'CodingWorkerCheckpointAnchorError',
            'CodingWorkerCheckpointAnchorV1',
            'read_coding_worker_checkpoint_anchor',
            'write_coding_worker_checkpoint_anchor',
        ),
    ),
    'product_worker_history_cutover_v2': SdkModuleFacade(
        'Compatibility exports for the shared Worker history owner.',
        (
            ('loushang.harness.worker._segmented_history', ('CodingWorkerSealedSegmentV1',)),
            (_WORKER_HISTORY + '_cutover', (
                'CodingWorkerProductCutoverIndexV2',
                'CodingWorkerStreamCutoverV2',
            )),
        ),
        exports=('CodingWorkerProductCutoverIndexV2', 'CodingWorkerStreamCutoverV2'),
    ),
    'product_worker_history_deletion_v2': _from_owner(
        'Compatibility exports for the shared Worker history owner.',
        _WORKER_HISTORY + '_deletion',
        ('CodingWorkerV2DeletionLedger',),
    ),
    'product_worker_history_prepared_v2': SdkModuleFacade(
        'Compatibility exports for the shared Worker history owner.',
        (
            ('loushang.harness.worker._segmented_history', ('CodingWorkerSegmentedHistoryV1',)),
            (_WORKER_HISTORY + '_cutover', (
                'CodingWorkerProductCutoverIndexV2',
                'CodingWorkerStreamCutoverV2',
            )),
            (_WORKER_HISTORY + '_no_effect', ('CodingWorkerNoEffectArchiveV2',)),
            (_WORKER_HISTORY + '_preparation', (
                'CodingWorkerV2PreparationError',
                'CodingWorkerV2PreparationIntent',
            )),
            (_WORKER_HISTORY + '_prepared', (
                'CodingWorkerPreparedProductCutoverV2',
                'CodingWorkerTypedBasesV2',
                'require_coding_worker_v2_retained_reference_closure',
                'require_coding_worker_no_effect_archive_sources',
            )),
            (_WORKER_HISTORY + '_receipts', ('CodingWorkerReceiptRecordV1',)),
        ),
        exports=(
            'CodingWorkerPreparedProductCutoverV2',
            'CodingWorkerTypedBasesV2',
            'require_coding_worker_v2_retained_reference_closure',
        ),
    ),
    'product_worker_history_read_v2': SdkModuleFacade(
        'Compatibility exports for the shared Worker history owner.',
        (
            (_WORKER_HISTORY + '_prepared', ('CodingWorkerPreparedProductCutoverV2',)),
            (_WORKER_HISTORY + '_read_v2', (
                ('_CODING_HISTORY_READER', '_HISTORY_READER'),
                'CodingWorkerV2ReadError',
                'CodingWorkerV2Replay',
                'CodingWorkerV2RetainedHistory',
                'read_coding_worker_v2_retained_history',
                'verify_coding_worker_v2_precommit_history',
            )),
        ),
        exports=(
            'CodingWorkerV2ReadError',
            'CodingWorkerV2Replay',
            'CodingWorkerV2RetainedHistory',
            'read_coding_worker_v2_retained_history',
            'verify_coding_worker_v2_precommit_history',
        ),
    ),
    'product_worker_history_retirement_preview': SdkModuleFacade(
        'Compatibility exports for the shared Worker history owner.',
        (
            ('loushang.harness.worker._segmented_history', ('CodingWorkerSegmentedHistoryV1',)),
            (_WORKER_HISTORY + '_preview', (
                'CodingWorkerRetirementPreviewError',
                'CodingWorkerStreamRetirementPreviewV2',
                'preview_first_coding_worker_stream_retirement_v2',
            )),
        ),
        exports=(
            'CodingWorkerRetirementPreviewError',
            'CodingWorkerStreamRetirementPreviewV2',
            'preview_first_coding_worker_stream_retirement_v2',
        ),
    ),
    'product_worker_no_effect_archive_v2': SdkModuleFacade(
        'Compatibility exports for the shared Worker history owner.',
        (
            (_WORKER_HISTORY + '_activation', ('CodingProductWorkerRetainedAttemptV1',)),
            (_WORKER_HISTORY + '_no_effect', (
                'CodingWorkerNoEffectArchiveV2',
                'CodingWorkerNoEffectProofV2',
            )),
            (_WORKER_HISTORY + '_opt_in', ('CodingWorkerOptInDecisionV1',)),
            (_WORKER_HISTORY + '_preparation', (
                'read_bound_coding_worker_no_effect_archive_v2',
            )),
            (_WORKER_HISTORY + '_receipts', ('CodingWorkerReceiptRecordV1',)),
            (_WORKER_HISTORY + '_start_gate', ('CodingWorkerStartGateRecordV1',)),
        ),
        exports=(
            'CodingWorkerNoEffectArchiveV2',
            'CodingWorkerNoEffectProofV2',
            'read_bound_coding_worker_no_effect_archive_v2',
        ),
    ),
    'product_worker_opt_in_base_v2': _from_owner(
        'Compatibility exports for the Worker opt-in V2 history types.',
        _WORKER_HISTORY + '_opt_in',
        (
            'CodingWorkerOptInDecisionV1',
            'CodingWorkerOptInJournalError',
            'CodingWorkerOptInReplayV2',
            'CodingWorkerOptInSemanticBaseV2',
        ),
        exports=('CodingWorkerOptInReplayV2', 'CodingWorkerOptInSemanticBaseV2'),
    ),
    'product_worker_opt_in_owner': _from_owner(
        'Compatibility exports for the shared POSIX Worker opt-in owner.',
        _PACKAGE_PRODUCT + '_worker_product_authority',
        (
            'CodingWorkerProductOptInError',
            'CodingWorkerProductOptInOwner',
            '_CodingWorkerOptInPolicy',
        ),
        exports=('CodingWorkerProductOptInError', 'CodingWorkerProductOptInOwner'),
    ),
    'product_worker_receipt_base_v2': _from_owner(
        'Compatibility exports for the Worker history types.',
        _WORKER_HISTORY + '_receipts',
        (
            'CodingWorkerReceiptRecordV1',
            'CodingWorkerReceiptReplayV2',
            'CodingWorkerReceiptSemanticBaseV2',
            ('_parse_coding_receipt_segment', '_parse_receipt_segment'),
        ),
        exports=('CodingWorkerReceiptReplayV2', 'CodingWorkerReceiptSemanticBaseV2'),
    ),
    'product_worker_resume': _from_owner(
        'Compatibility exports for Worker Resume settlement.',
        'loushang.harness.session._worker_provider',
        (
            'CodingWorkerResumeParentError',
            'CodingWorkerResumeSettlementBinding',
            '_parent_failure',
            '_require_coding_worker_resume_settlement',
        ),
        exports=('CodingWorkerResumeParentError', 'CodingWorkerResumeSettlementBinding'),
    ),
    'product_worker_start_gate_base_v2': _from_owner(
        'Compatibility exports for the Worker history types.',
        _WORKER_HISTORY + '_start_gate',
        (
            'CodingWorkerStartGateRecordV1',
            'CodingWorkerStartGateReplayV2',
            'CodingWorkerStartGateSemanticBaseV2',
        ),
        exports=('CodingWorkerStartGateReplayV2', 'CodingWorkerStartGateSemanticBaseV2'),
    ),
    'product_worker_supervisor_base_v2': SdkModuleFacade(
        'Compatibility exports for the Worker history types.',
        (
            (_WORKER_HISTORY + '_supervisor', (
                'CodingWorkerSupervisorKeyBaseV2',
                'CodingWorkerSupervisorReplayV2',
                'CodingWorkerSupervisorSemanticBaseV2',
            )),
            ('loushang.harness.worker.journal', ('WorkerAttemptRecordV1',)),
        ),
        exports=(
            'CodingWorkerSupervisorKeyBaseV2',
            'CodingWorkerSupervisorReplayV2',
            'CodingWorkerSupervisorSemanticBaseV2',
        ),
    ),
    'product_worker_supervisor_journal': _from_owner(
        'Compatibility names for the shared Worker journal.\n\nCoding policy and access binding for the shared rooted Worker Supervisor.\n',
        _PACKAGE_PRODUCT + '_posix_worker_journals',
        ('CodingProductWorkerSupervisorJournal',),
    ),
    'product_worker_windows_crash_stage_review': _from_owner(
        'Published Windows Worker crash-stage review contract.',
        _PACKAGE_PRODUCT + '_coding_windows_worker_retirement',
        ('CodingWindowsWorkerCrashStageReviewV1',),
    ),
    'product_worker_windows_opt_in_journal': SdkModuleFacade(
        'Compatibility names for the shared Worker journal.\n\nNative Windows custody for inert Coding Worker opt-in decisions.\n',
        (
            (_WORKER_HISTORY + '_opt_in', (('_CODING_OPT_IN_CODEC', '_CODEC'),)),
            (_WORKER_HISTORY + '_windows_record_journals', ('CodingWindowsWorkerOptInJournal',)),
        ),
        exports=('CodingWindowsWorkerOptInJournal',),
    ),
    'product_worker_windows_opt_in_owner': _from_owner(
        'Compatibility export for the shared Windows Worker opt-in owner.',
        _PACKAGE_PRODUCT + '_worker_product_authority',
        ('CodingWindowsWorkerProductOptInOwner',),
    ),
    'product_worker_windows_orphan_review': SdkModuleFacade(
        'Published Windows Worker orphan review identity.',
        (
            (_PACKAGE_PRODUCT + '_coding_windows_worker_recovery_inventory', (
                'CodingWindowsWorkerOrphanRuntimeReviewV1',
                'CodingWindowsWorkerRecoveryAttemptV1',
            )),
            (_WORKER_HISTORY + '_receipts', ('CodingWorkerReceiptRecordV1',)),
        ),
        exports=('CodingWindowsWorkerOrphanRuntimeReviewV1',),
    ),
    'product_worker_windows_receipt_journal': SdkModuleFacade(
        'Compatibility names for the shared Worker journal.\n\nWindows-private append-only custody for Product Worker receipts.\n',
        (
            (_WORKER_HISTORY + '_receipts', (('_CODING_RECEIPT_CODEC', '_CODEC'),)),
            (_WORKER_HISTORY + '_windows_record_journals', (
                'CodingWindowsWorkerReceiptJournal',
            )),
        ),
        exports=('CodingWindowsWorkerReceiptJournal',),
    ),
    'external_dependency_wheel': SdkModuleFacade(
        docstring='Compatibility imports for the dependency Wheel Source contracts.',
        imports=(
            ('typing', ('ClassVar',)),
            (
                'loushang.harness.package_product._coding_wheel_sources',
                (
                    '_DIRECTORY',
                    '_MAX_WHEEL_BYTES',
                    '_MAX_WHEEL_FILENAME',
                    'CodingExternalDependencyWheelBindingV1',
                    'CodingExternalDependencyWheelCatalog',
                    'CodingExternalDependencyWheelError',
                ),
            ),
        ),
        exports=(
            'CodingExternalDependencyWheelBindingV1',
            'CodingExternalDependencyWheelCatalog',
            'CodingExternalDependencyWheelError',
        ),
        postponed_annotations=True,
    ),
    'private_data_windows_archive_snapshot': SdkModuleFacade(
        docstring='Bounded metadata for one immutable Windows Arch backup archive.',
        imports=(
            ('typing', ('ClassVar',)),
            (
                'loushang.harness.plugin_management._arch_private_data_records',
                (
                    'CodingArchPrivateDataMemberV1',
                    'CodingArchPrivateDataTargetSnapshotV1',
                    'CodingWindowsArchBackupArchiveSnapshotV1',
                ),
            ),
        ),
        exports=('CodingWindowsArchBackupArchiveSnapshotV1',),
        postponed_annotations=True,
    ),
    'product_worker_opt_in': SdkModuleFacade(
        docstring='Compatibility names for the shared Worker journal.\n\nDurable, default-dark Coding Product decisions for local Worker candidates.\n',
        imports=(
            ('typing', ('Literal',)),
            ('loushang.harness.journal', ('SORTED_UNICODE_JSONL_FORMAT',)),
            (
                'loushang.harness.worker.history._opt_in',
                (
                    ('_CODING_OPT_IN_CODEC', '_CODEC'),
                    'CodingWorkerOptInDecisionV1',
                    'CodingWorkerOptInJournalError',
                    'CodingWorkerOptInRetentionProjectionV1',
                ),
            ),
            ('loushang.harness.worker.history._opt_in_store', ('_STEM', 'CodingWorkerOptInJournal')),
            ('loushang.harness.worker.product_facts', ('CodingWorkerOptInV1',)),
        ),
        exports=(
            'CodingWorkerOptInDecisionV1',
            'CodingWorkerOptInJournal',
            'CodingWorkerOptInJournalError',
            'CodingWorkerOptInRetentionProjectionV1',
        ),
    ),
    'product_worker_start_gate_journal': SdkModuleFacade(
        docstring='Compatibility names for the shared Worker journal.\n\nProduct-fixed intent and native-identity history for gated Linux Workers.\n',
        imports=(
            ('typing', ('Literal',)),
            (
                'loushang.harness.package_product._posix_worker_journals',
                (
                    ('_CODING_START_GATE_CODEC', '_CODEC'),
                    'CodingWorkerStartGateJournal',
                    'CodingWorkerStartGateJournalError',
                ),
            ),
            ('loushang.harness.worker.history._start_gate', ('CodingWorkerStartGateRecordV1',)),
        ),
        exports=(
            'CodingWorkerStartGateJournal',
            'CodingWorkerStartGateJournalError',
            'CodingWorkerStartGateRecordV1',
        ),
    ),
    'product_worker_windows_stage_retirement': SdkModuleFacade(
        'Coding entry for the shared Windows Worker stage retirement operations.',
        (
            ('loushang.harness.package_product._coding_windows_worker_retirement', (
                'CodingWindowsWorkerPartialStageRetirementError',
                'CodingWindowsWorkerStageRetirementError',
                'CodingWindowsWorkerStageRetirementReceiptV1',
                'CodingWindowsWorkerUnlaunchedRetirementError',
            )),
            (_WINDOWS_WORKER_RETIREMENT, (
                '_STAGE_REVIEWS', '_retirements', '_PARTIAL_STAGE', '_CRASH_STAGE',
                '_UNLAUNCHED_STAGE',
                ('_NORMAL_STAGE_RETIREMENT', '_operations'),
                'retire_coding_windows_product_worker_complete_stage',
            )),
        ),
        exports=(
            'CodingWindowsWorkerStageRetirementError',
            'CodingWindowsWorkerStageRetirementReceiptV1',
            'retire_coding_windows_product_worker_complete_stage',
        ),
    ),
    'product_worker_windows_stage_review': SdkModuleFacade(
        docstring='Coding entry for the shared Windows Worker stage reviews.',
        imports=(
            ('loushang.foundation.windows_private_acl', ('WindowsPrivateDirectoryAcl',)),
            (
                'loushang.harness.package_product._coding_windows_worker_retirement',
                (
                    'CodingWindowsWorkerStageReviewError',
                    'CodingWindowsWorkerStageReviewV1',
                ),
            ),
            (_WINDOWS_WORKER_RETIREMENT, ('_STAGE_REVIEWS',)),
        ),
        exports=('CodingWindowsWorkerStageReviewError', 'CodingWindowsWorkerStageReviewV1'),
    ),
    'product_worker_crash_c5_settlement': SdkModuleFacade(
        'Settle one Linux Worker C5 attempt after exact offline crash recovery.',
        (
            ('loushang.harness.package_product._linux_worker_recovery', ('CodingWorkerCrashC5SettlementError',)),
            (_LINUX_WORKER_RECOVERY, ('_REGISTERED_RECOVERY', 'settle_coding_product_worker_crash_c5')),
        ),
        exports=('CodingWorkerCrashC5SettlementError', 'settle_coding_product_worker_crash_c5'),
        postponed_annotations=True,
    ),
    'product_worker_registered_c5_settlement': SdkModuleFacade(
        'Settle one registered Linux Worker only after its no-effect repair closes.',
        (
            ('loushang.harness.package_product._linux_worker_recovery', ('CodingWorkerRegisteredC5SettlementError',)),
            (_LINUX_WORKER_RECOVERY, ('_REGISTERED_RECOVERY', 'settle_coding_product_worker_registered_c5')),
        ),
        exports=('CodingWorkerRegisteredC5SettlementError', 'settle_coding_product_worker_registered_c5'),
        postponed_annotations=True,
    ),
    'product_worker_registered_payload_repair': SdkModuleFacade(
        'Durable, offline payload repair for a Worker registered before effect start.\n\nThis is a separate authority from complete-stage repair: there can be no\nsettled Supervisor fingerprint when the start gate remains an intent.\n',
        (
            ('loushang.harness.package_product._worker_payload_records', ('CodingWorkerRegisteredPayloadRepairError', 'CodingWorkerRegisteredPayloadRepairIntentV1', 'registered_payload_repair_matches_no_effect_closure', ('decode_registered_payload_repair_record', '_decode_repair_record'))),
            ('loushang.harness.worker.history._activation', ('CodingProductWorkerRetainedAttemptV1',)),
            ('loushang.harness.worker.history._receipts', ('CodingWorkerReceiptRecordV1',)),
            ('loushang.harness.worker.history._start_gate', ('CodingWorkerStartGateRecordV1',)),
            ('loushang.harness.worker.journal', ('WorkerAttemptRecordV1',)),
            ('loushang.harness.worker.payload._storage', ('registered_payload_repair_names', ('registered_payload_repair_names', '_names'))),
            (_PACKAGE_PRODUCT + '_worker_payload_records', ('CodingWorkerPayloadDebtPlanV1',)),
            (_LINUX_WORKER_RECOVERY, ('_REGISTERED_RECOVERY', 'read_coding_product_worker_registered_payload_repair_intent', 'repair_coding_product_worker_registered_payload_debt')),
        ),
        exports=('CodingWorkerRegisteredPayloadRepairError', 'CodingWorkerRegisteredPayloadRepairIntentV1', 'read_coding_product_worker_registered_payload_repair_intent', 'registered_payload_repair_matches_no_effect_closure', 'repair_coding_product_worker_registered_payload_debt'),
        postponed_annotations=True,
    ),
    'product_worker_start_gate_recovery': SdkModuleFacade(
        'Read-only Product recovery review for one gated Linux Worker attempt.\n\nThe review correlates durable Product and Supervisor histories with the exact\ninstalled native closure and a fresh Hosting group observation. It never\nchanges attempt state or grants payload-deletion authority.\n',
        (
            ('loushang.harness.package_product._coding_worker_native_release', ('CodingWorkerNativeReleaseError',)),
            ('loushang.harness.package_product._linux_worker_history', ('CodingWorkerGatedRecoveryError', 'CodingWorkerGatedRecoveryReviewV1')),
            ('loushang.harness.package_product._linux_worker_recovery', ('CodingWorkerOrphanRuntimeReviewV1',)),
            ('loushang.harness.package_product._worker_payload_records', ('CodingWorkerPayloadDebtPlanV1',)),
            ('loushang.harness.worker.history._receipts', ('CodingWorkerReceiptRecordV1',)),
            ('loushang.harness.worker.history._retention', (('GroupStatus', 'GatedGroupStatus'),)),
            ('loushang.harness.worker.history._start_gate', ('CodingWorkerStartGateRecordV1',)),
            ('loushang.coding.package.product_worker_payload', ('_GATED_RECOVERY',)),
        ),
        exports=('CodingWorkerGatedRecoveryError', 'CodingWorkerGatedRecoveryReviewV1', 'CodingWorkerOrphanRuntimeReviewV1'),
        postponed_annotations=True,
    ),
}
