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

PACKAGE_FACADES = {
    'pre_b_snapshot': SdkModuleFacade.with_compatibility_imports(
        'Compatibility imports for Package snapshot and first-fence setup.',
        (
            (_PACKAGE_PRODUCT + '_coding_legacy_snapshot_member', (
                'CodingPackagePreBCutover', 'CodingPreBSnapshotPreparation',
            ), (
                'PackageProductPosixCutoverAttemptV1', 'PackageProductPreBSnapshotOwner',
                'PackageProductWindowsCutoverAttemptV1', 'PackageProductWindowsPreBSnapshotOwner',
            )),
            (_PACKAGE_PRODUCT + '_coding_legacy_classification', (), (
                'CodingLegacyWorkspaceClassificationV1', 'classify_coding_legacy_workspace',
            )),
            (_PACKAGE_PRODUCT + '_coding_package_layout', (), (
                'resolve_coding_lifecycle_pre_b_members', 'resolve_coding_package_pre_b_store_members',
                'resolve_coding_package_epoch_layout', 'resolve_coding_plugin_lifecycle_state_layout',
            )),
            ('loushang.coding.package.product_runtime', (), (
                '_SNAPSHOT_CUTOVER', '_FRESH_BOOTSTRAP', 'bind_disposable_coding_product_bootstrap',
            )),
        ),
        postponed_annotations=True,
    ),
    'legacy_local_installation': SdkModuleFacade.with_compatibility_imports(
        'Compatibility imports for reviewed legacy Package installation.',
        (
            (_PACKAGE_PRODUCT + '_coding_legacy_source_consumption', (
                'CodingLegacyLocalInstallationError', 'CodingLegacyLocalInstallReceiptV1',
                'CodingLegacyLocalEnablementReceiptV1',
            ), ()),
            ('loushang.harness.plugin_management.records', (), ('PluginPackageRevisionRefV1',)),
            ('loushang.coding.package.legacy_local_adoption', (), ('_LOCAL_ADOPTIONS',)),
        ),
        postponed_annotations=True,
    ),
    'external_data_wheel': SdkModuleFacade.from_owner(
        'Compatibility imports for data Wheel Sources.',
        _WHEEL_SOURCES, (
            'CodingExternalDataWheelBindingV1', 'CodingExternalDataWheelCatalog', 'CodingExternalDataWheelError',
        ),
        postponed_annotations=True,
    ),
    'external_worker_wheel': SdkModuleFacade.from_owner(
        'Compatibility imports for Worker Wheel Sources.',
        _WHEEL_SOURCES, (
            'CodingExternalWorkerWheelBindingV1', 'CodingExternalWorkerWheelCatalog',
            'CodingWindowsExternalWorkerWheelCatalog', 'CodingExternalWorkerWheelError',
        ),
        compatibility_names=(
            '_CodingWorkerWheelSource', 'PackageProductLocalWorkerAdmissionV1',
        ),
        postponed_annotations=True,
    ),
    'legacy_binding_catalog': SdkModuleFacade.from_owner(
        'Durable Source grants for reviewed legacy local Packages.',
        _WHEEL_SOURCES, ('CodingLegacyBindingError', 'CodingLegacyLocalBindingCatalog', 'CodingLegacyLocalBindingV1'),
        compatibility_names=(
            'CodingLegacyLocalWheelCandidateV1', 'CodingLegacyLocalAcceptanceV1',
            'LEGACY_SOURCE_WHEEL_FILENAME', 'trust_class_for_legacy_data_resource',
        ),
        postponed_annotations=True,
    ),
    'legacy_local_wheel': SdkModuleFacade.from_owner(
        'Exact bytes reacquired from a legacy local Package.',
        _WHEEL_SOURCES, ('CodingLegacyLocalWheelCandidateV1',),
        postponed_annotations=True,
    ),
    'product_worker_registered_recovery': SdkModuleFacade(
        'Review and recover a Linux Worker registered before effect start.',
        (
            (_LINUX_WORKER_RECOVERY, (
                '_recovery_bindings',
                'review_coding_product_worker_registered_orphan',
                'repair_coding_product_worker_registered_orphan',
                'recover_coding_product_worker_registered_no_effect',
            )),
            (_PACKAGE_PRODUCT + '_worker_payload_records', (
                'CodingWorkerRegisteredOrphanReviewV1', 'CodingWorkerRegisteredRecoveryError',
                'CodingWorkerPayloadDebtPlanV1',
            )),
            (_WORKER_HISTORY + '_receipts', ('CodingWorkerReceiptRecordV1',)),
            (_WORKER_HISTORY + '_start_gate', ('CodingWorkerStartGateRecordV1',)),
            ('loushang.harness.worker.journal', ('WorkerAttemptRecordV1',)),
        ),
        exports=(
            'CodingWorkerRegisteredOrphanReviewV1', 'CodingWorkerRegisteredRecoveryError',
            'repair_coding_product_worker_registered_orphan',
            'recover_coding_product_worker_registered_no_effect',
            'review_coding_product_worker_registered_orphan',
        ),
        postponed_annotations=True,
    ),
    'product_worker_history_stream_snapshot': SdkModuleFacade.with_compatibility_imports(
        'Authenticated Linux Product Worker snapshots for retention checkpoints.',
        (
            (_WORKER_HISTORY + '_snapshot', (
                'CODING_WORKER_HISTORY_STREAM_STEMS', 'CodingWorkerHistoryStreamSnapshotV1',
            ), ()),
            (_PACKAGE_PRODUCT + '_posix_worker_snapshots', (
                'capture_coding_worker_history_streams_under_gc_guard',
                'read_coding_worker_histories_under_gc_guard',
                'verify_coding_worker_history_stream_extensions_under_gc_guard',
            ), ()),
        ),
        postponed_annotations=True,
    ),
    'product_worker_windows_crash_recovery': SdkModuleFacade.from_owner(
        'Recover a retained Windows Worker crash attempt.',
        _WINDOWS_WORKER_RETIREMENT, ('recover_coding_windows_product_worker_crash_attempt',),
        postponed_annotations=True,
    ),
    'product_worker_windows_crash_cleanup_review': SdkModuleFacade(
        'Review retained Windows Worker crash cleanup evidence.',
        (
            (_WINDOWS_WORKER_INVENTORY, (
                'CodingWindowsWorkerCrashCleanupReviewError', 'CodingWindowsWorkerCrashCleanupReviewV1',
            )),
            (_WINDOWS_WORKER_RETIREMENT, ('review_coding_windows_product_worker_crash_cleanup',)),
        ),
        postponed_annotations=True,
    ),
    'product_worker_windows_crash_lease_repair': SdkModuleFacade(
        'Review and repair a settled Windows Worker crash lease.',
        (
            (_WINDOWS_WORKER_INVENTORY, (
                'CodingWindowsWorkerCrashLeaseRepairReviewV1',
            )),
            (_WINDOWS_WORKER_RETIREMENT, (
                'repair_coding_windows_product_worker_crash_orphan_runtime',
                'review_coding_windows_product_worker_crash_lease_repair',
            )),
        ),
        postponed_annotations=True,
    ),
    'product_worker_windows_crash_native_settlement': SdkModuleFacade.from_owner(
        'Settle native cleanup for a retained Windows Worker crash.',
        _WINDOWS_WORKER_RETIREMENT, (
            'CodingWindowsWorkerCrashNativeSettlementV1', 'settle_coding_windows_product_worker_crash_native',
        ),
        compatibility_names=('CodingWindowsWorkerCrashCleanupReviewV1',),
        postponed_annotations=True,
    ),
    'product_worker_windows_partial_stage_review': SdkModuleFacade.from_owner(
        'Review an unlaunched Windows Worker stage.',
        _WINDOWS_WORKER_RETIREMENT, (
            'CodingWindowsWorkerPartialStageReviewError', 'CodingWindowsWorkerPartialStageReviewV1',
            'review_coding_windows_product_worker_partial_stage',
        ),
        postponed_annotations=True,
    ),
    'product_worker_windows_reserved_review': SdkModuleFacade.from_owner(
        'Review a Windows Worker attempt with no native effect.',
        _WINDOWS_WORKER_RETIREMENT, (
            'CodingWindowsWorkerReservedNoEffectReviewV1', 'CodingWindowsWorkerReservedReviewError',
            'review_coding_windows_product_worker_reserved_no_effect',
            'review_coding_windows_product_worker_settled_unlaunched',
        ),
        compatibility_names=(
            'CodingWindowsWorkerReservedSettlementError',
        ),
        postponed_annotations=True,
    ),
    'legacy_skill_cutover_admission': SdkModuleFacade.from_owner(
        'Pre-fence admission for old local Skills under the frozen B snapshot.',
        _PACKAGE_PRODUCT + '_coding_legacy_source_evidence',
        (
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
                'CodingWorkerReceiptRecordV1',
                'require_coding_windows_worker_current_attempt',
                'require_coding_windows_worker_native_release_attempt',
                'require_coding_windows_worker_terminal_cleanup_attempt',
            )),
            (_WINDOWS_WORKER_RETIREMENT, (
                'inspect_coding_windows_product_worker_offline_recovery',
                'inspect_coding_windows_product_worker_attempt_references',
                'inspect_coding_windows_product_worker_attempt_gc_observations',
                'inspect_coding_windows_product_worker_recovery_inventory',
                '_HISTORY_INVENTORY',
            )),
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
    'product_worker_windows_gc_history': SdkModuleFacade.from_owner(
        'Coding-owned proof that retained Windows Worker history has no GC debt.',
        _WINDOWS_WORKER_RETIREMENT,
        ('CodingWindowsWorkerGcHistoryAuthority',),
        postponed_annotations=True,
    ),
    'product_worker_windows_history_sources': SdkModuleFacade.from_owner(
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
            '_HISTORY_SOURCES',
        ),
    ),
    'product_worker_windows_checkpoint': SdkModuleFacade.from_owner(
        'Coding inputs to the shared Windows Worker checkpoint operation.',
        _PACKAGE_PRODUCT + '_coding_windows_worker_checkpoint',
        ('CodingWindowsWorkerHistoryCheckpointV1',),
        compatibility_names=('CodingWindowsWorkerHistorySourceSnapshotV1',),
    ),
    'product_worker_windows_persisted_bases': SdkModuleFacade.from_owner(
        'Coding entry for the shared Windows Worker retained history reader.',
        _PACKAGE_PRODUCT + '_coding_windows_worker_persisted_bases',
        ('CodingWindowsWorkerPersistedBasesV1',),
        compatibility_names=(
            'CodingWindowsWorkerC5SemanticBaseV1', 'CodingWindowsWorkerHistoryCheckpointV1',
            'CodingWindowsWorkerLaunchIntentSemanticBaseV1',
            'CodingWindowsWorkerOptInSemanticBaseV1', 'CodingWindowsWorkerNativeProvisioningSemanticBaseV1',
            'CodingWindowsWorkerReceiptSemanticBaseV1', 'CodingWindowsWorkerSupervisorSemanticBaseV1',
            '_PERSISTED_HISTORY',
        ),
    ),
    'product_worker_cleanup_evidence': SdkModuleFacade.with_compatibility_imports(
        'Product-owned Linux cleanup evidence for a C5 Worker attempt.',
        (
            (_PACKAGE_PRODUCT + '_linux_worker_recovery', (
                'CodingPosixWorkerCleanupEvidenceAuthority',
            ), (
                ('_POSIX_CLEANUP_AUTHORITY_ID', '_AUTHORITY_ID'),
                ('_POSIX_CLEANUP_AUTHORITY_FINGERPRINT', '_AUTHORITY_FINGERPRINT'),
            )),
        ),
        postponed_annotations=True,
    ),
    'product_worker_history_retention': SdkModuleFacade.from_owner(
        'Read-only Product evidence for one Linux Worker history-retention decision.',
        _LINUX_WORKER_HISTORY,
        (
            'CodingWorkerAttemptReferenceV1', 'CodingWorkerHistoryRetentionReviewV1',
            'review_coding_product_worker_history_retention',
            'CodingWorkerBackupReferenceObservationV1', 'CodingProductWorkerRetainedAttemptV1',
            'CodingWorkerOptInDecisionV1', 'CodingWorkerReceiptRecordV1', 'GatedGroupStatus',
            'CodingWorkerHistoryStreamSnapshotV1', 'CodingWorkerStartGateRecordV1',
            'WorkerAttemptRecordV1', 'PosixLocalWheelProductSessionOwner',
            'PluginPackageRevisionRefV1',
        ),
        exports=(
            'CodingWorkerAttemptReferenceV1', 'CodingWorkerHistoryRetentionReviewV1',
            'review_coding_product_worker_history_retention',
        ),
        postponed_annotations=True,
    ),
    'product_worker_posix_gc_history': SdkModuleFacade.from_owner(
        'Read-only Linux Worker history proof for Product Package GC.',
        _LINUX_WORKER_HISTORY,
        ('CodingPosixWorkerGcHistoryAuthority',),
        postponed_annotations=True,
    ),
    'product_worker_history_checkpoint': SdkModuleFacade.from_owner(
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
        compatibility_names=('CodingWorkerHistoryStreamSnapshotV1',),
        postponed_annotations=True,
    ),
    'product_worker_history_preflight_v2': SdkModuleFacade.from_owner(
        'Read-only Product custody check before Worker history V2 publication.',
        _LINUX_WORKER_HISTORY,
        (
            'PosixProductHistoryCommands', 'WorkerOperationError',
            'CodingWorkerProductCutoverIndexV2', 'CodingWorkerV2PreparationIntent',
            'CodingWorkerPreparedProductCutoverV2', 'HistoryPublication',
            'CodingWorkerHistoryRetentionReviewV1',
            'CodingWorkerCutoverPreflightError', 'CodingWorkerV2OwnerCommitError',
            'CodingWorkerV2RetirementError', 'CodingWorkerV2SealError',
        ),
        postponed_annotations=True,
    ),
    'private_data_backup': SdkModuleFacade.with_compatibility_imports(
        "Supply Coding's writer admission to the POSIX backup owner.",
        (
            (_PACKAGE_PRODUCT + '_coding_posix_private_archive', (
                'CodingArchPrivateDataBackupOwner', 'CodingArchPrivateDataBackupReadSource',
                'CodingArchPrivateDataBackupReceiptV1',
            ), (
                '_private_io', 'PackageProductPosixFencedRuntimeOwner',
                'CodingPluginLifecycleStateLayout', 'PosixLocalWheelProductSessionOwner',
                'require_coding_arch_backup_writer',
            )),
            (_PACKAGE_PRODUCT + '_coding_private_backup_records', (), (
                ('backup_parent', '_backup_parent'),
            )),
        ),
        postponed_annotations=True,
    ),
    'private_data_windows_backup': SdkModuleFacade.from_owner(
        'Product-bound Windows candidate backup for the current Coding Arch shape.\n\n'
        'This owner retains and verifies bytes. It grants no deletion, restore, expiry,\n'
        'nor ordinary Session routing authority. An incomplete stage stays as debt.\n',
        _PACKAGE_PRODUCT + '_coding_windows_private_archive',
        ('CodingWindowsArchPrivateDataBackupOwner',),
        compatibility_names=(
            '_native_io', '_archive_io', 'CodingPluginLifecycleStateLayout',
            'WindowsLocalWheelProductSessionOwner', 'CodingArchPrivateDataTargetSnapshotV1',
            'CodingArchPrivateDataBackupReceiptV1', 'WindowsProductBackup',
            'require_coding_arch_backup_writer',
            '_ARCH_TARGET_ACCESS',
        ),
        postponed_annotations=True,
    ),
    'private_data_backup_expiry_journal': SdkModuleFacade.from_owner(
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
    'private_data_restore_confirmation': SdkModuleFacade.from_owner(
        'Durable confirmation of one verified Coding Arch private-data restore.',
        _PRIVATE_DATA_RECORDS,
        (
            'CodingArchPrivateDataRestoreConfirmationJournal',
            'CodingArchPrivateDataRestoreConfirmationV1',
        ),
        postponed_annotations=True,
    ),
    'private_data_restore_journal': SdkModuleFacade.from_owner(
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
    'private_data_restore_records': SdkModuleFacade.from_owner(
        'Platform-neutral plan and result records for Coding Arch backup restore.',
        _PRIVATE_DATA_RECORDS,
        ('CodingArchPrivateDataRestorePlanV1', 'CodingArchPrivateDataRestoreResultV1'),
        postponed_annotations=True,
    ),
    'product_worker_activation_base_v2': SdkModuleFacade.from_owner(
        'Compatibility exports for the Worker history types.',
        _WORKER_HISTORY + '_activation_base',
        ('CodingWorkerActivationReplayV2', 'CodingWorkerActivationSemanticBaseV2'),
    ),
    'product_worker_activation_history': SdkModuleFacade.from_owner(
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
    'product_worker_history_checkpoint_anchor': SdkModuleFacade.from_owner(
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
    'product_worker_history_cutover_v2': SdkModuleFacade.with_compatibility_imports(
        'Compatibility exports for the shared Worker history owner.',
        (
            ('loushang.harness.worker._segmented_history', (), ('CodingWorkerSealedSegmentV1',)),
            (_WORKER_HISTORY + '_cutover', (
                'CodingWorkerProductCutoverIndexV2', 'CodingWorkerStreamCutoverV2',
            ), ()),
        ),
    ),
    'product_worker_history_deletion_v2': SdkModuleFacade.from_owner(
        'Compatibility exports for the shared Worker history owner.',
        _WORKER_HISTORY + '_deletion',
        ('CodingWorkerV2DeletionLedger',),
    ),
    'product_worker_history_prepared_v2': SdkModuleFacade.with_compatibility_imports(
        'Compatibility exports for the shared Worker history owner.',
        (
            (_WORKER_HISTORY + '_cutover', (), (
                'CodingWorkerProductCutoverIndexV2', 'CodingWorkerStreamCutoverV2',
            )),
            (_WORKER_HISTORY + '_no_effect', (), ('CodingWorkerNoEffectArchiveV2',)),
            (_WORKER_HISTORY + '_preparation', (), (
                'CodingWorkerV2PreparationError', 'CodingWorkerV2PreparationIntent',
            )),
            (_WORKER_HISTORY + '_prepared', (
                'CodingWorkerPreparedProductCutoverV2', 'CodingWorkerTypedBasesV2',
                'require_coding_worker_v2_retained_reference_closure',
            ), ()),
        ),
    ),
    'product_worker_history_read_v2': SdkModuleFacade(
        'Compatibility exports for the shared Worker history owner.',
        (
            (_WORKER_HISTORY + '_read_v2', (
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
    'product_worker_history_retirement_preview': SdkModuleFacade.with_compatibility_imports(
        'Compatibility exports for the shared Worker history owner.',
        (
            (_WORKER_HISTORY + '_preview', (
                'CodingWorkerRetirementPreviewError', 'CodingWorkerStreamRetirementPreviewV2',
                'preview_first_coding_worker_stream_retirement_v2',
            ), ()),
        ),
    ),
    'product_worker_no_effect_archive_v2': SdkModuleFacade.with_compatibility_imports(
        'Compatibility exports for the shared Worker history owner.',
        (
            (_WORKER_HISTORY + '_activation', (), ('CodingProductWorkerRetainedAttemptV1',)),
            (
                _WORKER_HISTORY + '_no_effect',
                ('CodingWorkerNoEffectArchiveV2', 'CodingWorkerNoEffectProofV2'),
                (),
            ),
            (_WORKER_HISTORY + '_opt_in', (), ('CodingWorkerOptInDecisionV1',)),
            (
                _WORKER_HISTORY + '_preparation',
                ('read_bound_coding_worker_no_effect_archive_v2',),
                (),
            ),
            (_WORKER_HISTORY + '_receipts', (), ('CodingWorkerReceiptRecordV1',)),
            (_WORKER_HISTORY + '_start_gate', (), ('CodingWorkerStartGateRecordV1',)),
        ),
    ),
    'product_worker_opt_in_base_v2': SdkModuleFacade.from_owner(
        'Compatibility exports for the Worker opt-in V2 history types.',
        _WORKER_HISTORY + '_opt_in',
        (
            'CodingWorkerOptInDecisionV1',
            'CodingWorkerOptInReplayV2',
            'CodingWorkerOptInSemanticBaseV2',
        ),
        exports=('CodingWorkerOptInReplayV2', 'CodingWorkerOptInSemanticBaseV2'),
    ),
    'product_worker_opt_in_owner': SdkModuleFacade.from_owner(
        'Compatibility exports for the shared POSIX Worker opt-in owner.',
        _PACKAGE_PRODUCT + '_worker_product_authority',
        ('CodingWorkerProductOptInError', 'CodingWorkerProductOptInOwner'),
        compatibility_names=('_CodingWorkerOptInPolicy',),
    ),
    'product_worker_receipt_base_v2': SdkModuleFacade.from_owner(
        'Compatibility exports for the Worker history types.',
        _WORKER_HISTORY + '_receipts',
        (
            'CodingWorkerReceiptRecordV1',
            'CodingWorkerReceiptReplayV2',
            'CodingWorkerReceiptSemanticBaseV2',
        ),
        exports=('CodingWorkerReceiptReplayV2', 'CodingWorkerReceiptSemanticBaseV2'),
    ),
    'product_worker_resume': SdkModuleFacade.from_owner(
        'Compatibility exports for Worker Resume settlement.',
        'loushang.harness.session._worker_provider',
        ('CodingWorkerResumeParentError', 'CodingWorkerResumeSettlementBinding'),
        compatibility_names=('_parent_failure', '_require_coding_worker_resume_settlement'),
    ),
    'product_worker_start_gate_base_v2': SdkModuleFacade.from_owner(
        'Compatibility exports for the Worker history types.',
        _WORKER_HISTORY + '_start_gate',
        (
            'CodingWorkerStartGateRecordV1',
            'CodingWorkerStartGateReplayV2',
            'CodingWorkerStartGateSemanticBaseV2',
        ),
        exports=('CodingWorkerStartGateReplayV2', 'CodingWorkerStartGateSemanticBaseV2'),
    ),
    'product_worker_supervisor_base_v2': SdkModuleFacade.with_compatibility_imports(
        'Compatibility exports for the Worker history types.',
        (
            (
                _WORKER_HISTORY + '_supervisor',
                (
                    'CodingWorkerSupervisorKeyBaseV2',
                    'CodingWorkerSupervisorReplayV2',
                    'CodingWorkerSupervisorSemanticBaseV2',
                ),
                (),
            ),
            ('loushang.harness.worker.journal', (), ('WorkerAttemptRecordV1',)),
        ),
    ),
    'product_worker_supervisor_journal': SdkModuleFacade.from_owner(
        'Compatibility names for the shared Worker journal.\n\nCoding policy and access binding for the shared rooted Worker Supervisor.\n',
        _PACKAGE_PRODUCT + '_posix_worker_journals',
        ('CodingProductWorkerSupervisorJournal',),
    ),
    'product_worker_windows_crash_stage_review': SdkModuleFacade.from_owner(
        'Published Windows Worker crash-stage review contract.',
        _PACKAGE_PRODUCT + '_coding_windows_worker_retirement',
        ('CodingWindowsWorkerCrashStageReviewV1',),
    ),
    'product_worker_windows_opt_in_journal': SdkModuleFacade(
        'Compatibility names for the shared Worker journal.\n\nNative Windows custody for inert Coding Worker opt-in decisions.\n',
        (
            (_WORKER_HISTORY + '_windows_record_journals', ('CodingWindowsWorkerOptInJournal',)),
        ),
    ),
    'product_worker_windows_opt_in_owner': SdkModuleFacade.from_owner(
        'Compatibility export for the shared Windows Worker opt-in owner.',
        _PACKAGE_PRODUCT + '_worker_product_authority',
        ('CodingWindowsWorkerProductOptInOwner',),
    ),
    'product_worker_windows_orphan_review': SdkModuleFacade.with_compatibility_imports(
        'Published Windows Worker orphan review identity.',
        (
            (_PACKAGE_PRODUCT + '_coding_windows_worker_recovery_inventory', (
                'CodingWindowsWorkerOrphanRuntimeReviewV1',
            ), ('CodingWindowsWorkerRecoveryAttemptV1',)),
            (_WORKER_HISTORY + '_receipts', (), ('CodingWorkerReceiptRecordV1',)),
        ),
    ),
    'product_worker_windows_receipt_journal': SdkModuleFacade(
        'Compatibility names for the shared Worker journal.\n\nWindows-private append-only custody for Product Worker receipts.\n',
        (
            (_WORKER_HISTORY + '_windows_record_journals', (
                'CodingWindowsWorkerReceiptJournal',
            )),
        ),
    ),
    'external_dependency_wheel': SdkModuleFacade.from_owner(
        'Compatibility imports for the dependency Wheel Source contracts.',
        _WHEEL_SOURCES, (
            'CodingExternalDependencyWheelBindingV1',
            'CodingExternalDependencyWheelCatalog',
            'CodingExternalDependencyWheelError',
        ),
        postponed_annotations=True,
    ),
    'private_data_windows_archive_snapshot': SdkModuleFacade.from_owner(
        'Bounded metadata for one immutable Windows Arch backup archive.',
        _PRIVATE_DATA_RECORDS, (
            'CodingArchPrivateDataMemberV1',
            'CodingArchPrivateDataTargetSnapshotV1',
            'CodingWindowsArchBackupArchiveSnapshotV1',
        ),
        exports=('CodingWindowsArchBackupArchiveSnapshotV1',),
        postponed_annotations=True,
    ),
    'product_worker_opt_in': SdkModuleFacade(
        docstring='Compatibility names for the shared Worker journal.\n\nDurable, default-dark Coding Product decisions for local Worker candidates.\n',
        imports=(
            (
                'loushang.harness.worker.history._opt_in',
                (
                    'CodingWorkerOptInDecisionV1',
                    'CodingWorkerOptInJournalError',
                    'CodingWorkerOptInRetentionProjectionV1',
                ),
            ),
            ('loushang.harness.worker.history._opt_in_store', ('CodingWorkerOptInJournal',)),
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
        'Compatibility names for the shared Worker journal.\n\nProduct-fixed intent and native-identity history for gated Linux Workers.\n',
        (
            (_PACKAGE_PRODUCT + '_posix_worker_journals', (
                'CodingWorkerStartGateJournal',
                'CodingWorkerStartGateJournalError',
            )),
            (_WORKER_HISTORY + '_start_gate', ('CodingWorkerStartGateRecordV1',)),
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
                '_PARTIAL_STAGE', '_CRASH_STAGE',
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
            (_LINUX_WORKER_RECOVERY, ('settle_coding_product_worker_crash_c5',)),
        ),
        postponed_annotations=True,
    ),
    'product_worker_registered_c5_settlement': SdkModuleFacade(
        'Settle one registered Linux Worker only after its no-effect repair closes.',
        (
            ('loushang.harness.package_product._linux_worker_recovery', ('CodingWorkerRegisteredC5SettlementError',)),
            (_LINUX_WORKER_RECOVERY, ('settle_coding_product_worker_registered_c5',)),
        ),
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
            ('loushang.harness.worker.payload._storage', (('registered_payload_repair_names', '_names'),)),
            (_PACKAGE_PRODUCT + '_worker_payload_records', ('CodingWorkerPayloadDebtPlanV1',)),
            (_LINUX_WORKER_RECOVERY, ('read_coding_product_worker_registered_payload_repair_intent', 'repair_coding_product_worker_registered_payload_debt')),
        ),
        exports=('CodingWorkerRegisteredPayloadRepairError', 'CodingWorkerRegisteredPayloadRepairIntentV1', 'read_coding_product_worker_registered_payload_repair_intent', 'registered_payload_repair_matches_no_effect_closure', 'repair_coding_product_worker_registered_payload_debt'),
        postponed_annotations=True,
    ),
    'product_worker_payload': SdkModuleFacade.with_compatibility_imports(
        'Linux Product Worker payload preparation and offline recovery.',
        (
            (_PACKAGE_PRODUCT + '_posix_worker_journals', (
                'open_coding_product_worker_supervisor_journal',
                'repair_coding_product_worker_unmarked_payload_debt',
                'repair_coding_product_worker_payload_debt',
                'repair_coding_product_worker_empty_payload_debt',
                'review_coding_product_worker_payload_recovery',
                'preview_coding_product_worker_payload_debt',
                'preview_coding_product_worker_empty_payload_debt',
                'review_coding_product_worker_unmarked_payload_debt',
                'reopen_coding_product_worker_unmarked_payload_repair',
                'reopen_coding_product_worker_empty_payload_repair',
                'list_coding_product_worker_payload_debts',
                'reopen_coding_product_worker_payload_repair',
            ), ('CodingProductWorkerSupervisorJournal', ('_CODING_GATED_RECOVERY', '_GATED_RECOVERY'))),
            (_PACKAGE_PRODUCT + '_worker_payload_records', (
                'CodingProductWorkerPayloadLeaseV1', 'CodingProductWorkerPendingLaunchV1',
                'CodingWorkerEmptyPayloadDebtPlanV1', 'CodingWorkerPayloadDebtPlanV1',
                'CodingWorkerPayloadMaterializationError', 'CodingWorkerPayloadRecoveryReviewV1',
                'CodingWorkerUnmarkedPayloadDebtReviewV1', 'CodingWorkerUnmarkedPayloadMemberV1',
            ), ()),
            (_PACKAGE_PRODUCT + '_coding_worker_installed_native', ('CodingWorkerNativeLaunchMaterialV1',), ()),
            ('loushang.harness.worker.contracts', ('WorkerLaunchIdentityV1', 'WorkerRuntimeBindingV1'), ()),
            ('loushang.harness.worker.journal', ('WorkerAttemptRecordV1',), ()),
            ('loushang.coding.package.product_worker_receipt', ('CodingWorkerProductReceiptOwner',), ()),
            ('loushang.coding.package.product_worker_start_gate', ('CodingProductWorkerStartGate',), (
                '_PAYLOAD_CUSTODY', '_POSIX_PREPARATION',
            )),
        ),
        postponed_annotations=True,
    ),
    'product_worker_operator_query': SdkModuleFacade.with_compatibility_imports(
        'Explicit Linux Product query through one installed, selected Worker.',
        (
            ('loushang.harness.session._worker_operator_query', ('CodingWorkerOperatorQueryError',), ()),
            ('loushang.coding.package.product_worker_session_composition', (
                'query_coding_product_worker',
            ), ('_OPERATOR_QUERY',)),
        ),
        postponed_annotations=True,
    ),
    'product_worker_ordinary_bootstrap': SdkModuleFacade.with_compatibility_imports(
        'Explicit Product selection of one Worker for an ordinary Coding Session.',
        (
            ('loushang.coding.package.product_worker_ordinary_error', ('CodingWorkerOrdinaryBootstrapError',), ()),
            ('loushang.coding.package.product_worker_session_composition', (), ('_ORDINARY_WORKER',)),
        ),
        postponed_annotations=True,
    ),
    'product_worker_pending_host': SdkModuleFacade.with_compatibility_imports(
        'Start a selected Linux Worker only during async graph preparation.',
        (
            ('loushang.harness.session._worker_provider', ('CodingWorkerPendingHostError',), ()),
            ('loushang.coding.package.product_worker_session_composition', (
                'prepare_coding_product_worker_pending_session_inputs',
            ), (('_POSIX_PENDING', '_PENDING_INPUTS'),)),
        ),
        postponed_annotations=True,
    ),
    'product_worker_windows_pending_host': SdkModuleFacade.with_compatibility_imports(
        'Start a selected Windows Worker during async graph preparation.',
        (
            ('loushang.harness.session._worker_provider', ('CodingWindowsWorkerPendingHostError',), ()),
            ('loushang.coding.package.product_worker_session_composition', (
                'prepare_coding_windows_product_worker_pending_session_inputs',
            ), (('_WINDOWS_PENDING', '_PENDING_INPUTS'), ('_windows_recovery_required', '_recovery_required'))),
        ),
        postponed_annotations=True,
    ),
    'product_worker_start_gate': SdkModuleFacade.with_compatibility_imports(
        'Historical import for the Linux Worker start gate.',
        (
            (_PACKAGE_PRODUCT + '_posix_worker_journals', ('CodingWorkerStartGateError',), ('CodingWorkerStartGateJournal',)),
            (_PACKAGE_PRODUCT + '_worker_product_authority', (), ('PosixProductWorkerStartGate',)),
            ('loushang.harness.worker.contracts', (), ('ManagedWorkerLaunchRequestV1',)),
            ('loushang.harness.worker.product_activation', (), ('ProductWorkerActivationReceiptV1',)),
            ('loushang.coding.package.product_worker_receipt', ('CodingProductWorkerStartGate',), (
                'CodingWorkerProductReceiptOwner', '_PAYLOAD_CUSTODY', '_POSIX_PREPARATION',
            )),
        ),
        postponed_annotations=True,
    ),
    'product_worker_start_gate_recovery': SdkModuleFacade(
        'Read-only Product recovery review for one gated Linux Worker attempt.\n\nThe review correlates durable Product and Supervisor histories with the exact\ninstalled native closure and a fresh Hosting group observation. It never\nchanges attempt state or grants payload-deletion authority.\n',
        (
            ('loushang.harness.package_product._linux_worker_history', ('CodingWorkerGatedRecoveryError', 'CodingWorkerGatedRecoveryReviewV1')),
            ('loushang.harness.package_product._linux_worker_recovery', ('CodingWorkerOrphanRuntimeReviewV1',)),
            ('loushang.harness.package_product._worker_payload_records', ('CodingWorkerPayloadDebtPlanV1',)),
            ('loushang.harness.worker.history._receipts', ('CodingWorkerReceiptRecordV1',)),
            ('loushang.harness.worker.history._retention', (('GroupStatus', 'GatedGroupStatus'),)),
            ('loushang.harness.worker.history._start_gate', ('CodingWorkerStartGateRecordV1',)),
            (_PACKAGE_PRODUCT + '_posix_worker_journals', (('_CODING_GATED_RECOVERY', '_GATED_RECOVERY'),)),
        ),
        exports=('CodingWorkerGatedRecoveryError', 'CodingWorkerGatedRecoveryReviewV1', 'CodingWorkerOrphanRuntimeReviewV1'),
        postponed_annotations=True,
    ),
}
