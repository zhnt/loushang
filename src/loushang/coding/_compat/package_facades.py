"""Historical Package export sets from the existing Harness owners."""

from loushang.harness.sdk_surface import SdkModuleFacade

_WORKER_HISTORY = "loushang.harness.worker.history."
_PACKAGE_PRODUCT = "loushang.harness.package_product."
_LINUX_WORKER_HISTORY = _PACKAGE_PRODUCT + '_linux_worker_history'

PACKAGE_FACADES = {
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
            ('loushang.coding.package.product_worker_receipt', (
                'CodingWorkerProductReceiptOwner', 'CodingProductWorkerStartGate',
            ), ('_PAYLOAD_CUSTODY', '_POSIX_PREPARATION')),
        ),
        postponed_annotations=True,
    ),
}
