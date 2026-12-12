"""Frozen original root routes; persistent identities remain unchanged."""

NAMES = {
    'loushang.coding._base_plugin': 'loushang.coding.composition.base_plugin',
    'loushang.coding._capability_plugin_composition': 'loushang.coding.composition.capability_plugins',
    'loushang.coding._product_capability_plugin_composition': 'loushang.coding.composition.product_capability_plugins',
    'loushang.coding.bootstrap': 'loushang.coding.composition.bootstrap',
    'loushang.coding.capabilities': 'loushang.coding.composition.capabilities',
    'loushang.coding.composition_provenance': 'loushang.coding.composition.provenance',
    'loushang.coding.composition_sets': 'loushang.coding.composition.sets',
    'loushang.coding.continuity_bootstrap': 'loushang.coding.composition.continuity',
    'loushang.coding.hosted_bootstrap': 'loushang.coding.hosted.bootstrap',
    'loushang.coding.hosted_catalog': 'loushang.coding.hosted.catalog',
    'loushang.coding.hosted_continuity': 'loushang.coding.hosted.continuity',
    'loushang.coding.hosted_session': 'loushang.coding.hosted.session',
    'loushang.coding.managed_catalog': 'loushang.coding.hosted.managed.catalog',
    'loushang.coding.managed_local': 'loushang.coding.hosted.managed.local',
    'loushang.coding.plugin_dependency_grants': 'loushang.coding.composition.dependency_grants',
    'loushang.coding.package_builtin_wheel': 'loushang.coding.package.builtin_wheel',
    'loushang.coding.package_product_preview': 'loushang.coding.package.product_preview',
    'loushang.coding.package_product_runtime': 'loushang.coding.package.product_runtime',
    'loushang.coding.package_product_worker_session_composition': 'loushang.coding.package.product_worker_session_composition',
    'loushang.coding.resource_runtime': 'loushang.coding.resources.runtime',
    'loushang.coding.session_manager': 'loushang.coding.session.manager',
    'loushang.coding.tool_pack': 'loushang.coding.resources.tool_pack',
}

# Published component paths remain aliases; nominal IDs stay at original roots.
_PACKAGE_ALIASES = {
    'product_worker_no_effect_archive_v2': 'loushang.harness.worker.history._preparation',
    'product_worker_history_stream_snapshot': 'loushang.harness.package_product._posix_worker_snapshots',
    'product_worker_history_cutover_v2': 'loushang.harness.worker.history._cutover',
    'product_worker_activation_base_v2': 'loushang.harness.worker.history._activation_base',
    'product_worker_history_checkpoint_anchor': 'loushang.harness.worker.history._anchor',
    'product_worker_history_deletion_v2': 'loushang.harness.worker.history._deletion',
    'product_worker_history_read_v2': 'loushang.harness.worker.history._read_v2',
    'product_worker_history_retirement_preview': 'loushang.harness.worker.history._preview',
    'product_backup_types': 'loushang.harness.package_product._coding_backup_topology',
    'private_data_backup_records': 'loushang.harness.package_product._coding_private_backup_records',
    'private_data_backup_expiry_records': 'loushang.harness.package_product._coding_private_retention',
    'private_data_restore': 'loushang.harness.package_product._coding_posix_private_restore',
    'private_data_backup_expiry': 'loushang.harness.package_product._coding_posix_private_expiry',
    'private_data_deletion_journal': 'loushang.harness.package_product._coding_posix_private_deletion_journal',
    'product_worker_installed_native': 'loushang.harness.package_product._coding_worker_installed_native',
    'product_worker_native_approval': 'loushang.harness.package_product._coding_worker_native_approval',
    'product_worker_native_release': 'loushang.harness.package_product._coding_worker_native_release',
    'product_worker_windows_backend_release': 'loushang.harness.package_product._coding_worker_windows_backend_release',
    'product_worker_windows_installed_backend': 'loushang.harness.package_product._coding_worker_windows_installed_backend',
    'product_worker_windows_native_approval_journal': 'loushang.harness.package_product._coding_worker_windows_native_approval_journal',
    'product_worker_windows_native_approval_owner': 'loushang.harness.package_product._coding_worker_windows_native_approval_owner',
    'cutover_backup': 'loushang.harness.package_product._coding_cutover_backup',
    'epoch_layout': 'loushang.harness.package_product._coding_package_layout',
    'installation_private_data': 'loushang.harness.package_product._coding_private_installation',
    'private_data_deletion_preview': 'loushang.harness.package_product._coding_private_snapshot',
    'private_data_windows_preview': 'loushang.harness.package_product._coding_windows_private_target',
    'private_data_windows_confirmation': 'loushang.harness.package_product._coding_windows_private_confirmation',
    'private_data_windows_deletion_journal': 'loushang.harness.package_product._coding_windows_private_deletion_journal',
    'private_data_windows_deletion_owner': 'loushang.harness.package_product._coding_windows_private_deletion',
    'private_data_windows_restore_journal': 'loushang.harness.package_product._coding_windows_private_restore_journal',
    'private_data_windows_restore_preview': 'loushang.harness.package_product._coding_windows_private_restore_preview',
    'private_data_windows_restore_owner': 'loushang.harness.package_product._coding_windows_private_restore',
    'private_data_windows_backup_expiry_journal': 'loushang.harness.package_product._coding_windows_private_expiry_journal',
    'private_data_windows_backup_expiry_preview': 'loushang.harness.package_product._coding_windows_private_expiry_preview',
    'private_data_windows_backup_expiry_owner': 'loushang.harness.package_product._coding_windows_private_expiry',
    'product_worker_history_retention': 'loushang.harness.package_product._linux_worker_history',
    'product_worker_history_checkpoint': 'loushang.harness.package_product._linux_worker_history',
    'product_worker_crash_c5_settlement': 'loushang.harness.package_product._linux_worker_recovery',
    'product_worker_registered_c5_settlement': 'loushang.harness.package_product._linux_worker_recovery',
    'product_worker_windows_launch_intent': 'loushang.harness.package_product._coding_windows_worker_launch_intent',
    'product_worker_windows_activation_state_journal': 'loushang.harness.package_product._coding_windows_worker_activation_state_journal',
    'product_worker_windows_supervisor_journal': 'loushang.harness.package_product._coding_windows_worker_supervisor_journal',
    'product_worker_windows_payload_inventory': 'loushang.harness.package_product._coding_windows_worker_payload_inventory',
    'legacy_windows_receipt': 'loushang.harness.resources.packages.plugin_lifecycle._windows_product_receipt',
}

_RESUME_ALIASES = {
    'model_outcome': 'loushang.harness.session._coding_resume_model_outcome',
    'activation_attempt': 'loushang.harness.transcript._coding_resume_attempt',
    'activation_attempt_v2': 'loushang.harness.transcript._coding_resume_attempt_v2',
    'binding': 'loushang.harness.transcript._coding_resume_binding',
    'binding_v2': 'loushang.harness.transcript._coding_resume_binding_v2',
    'activation_projection_v2': 'loushang.harness.transcript._coding_resume_projection',
    'input_lookup': 'loushang.harness.transcript._coding_resume_input_lookup',
}

ALIASES = {
    **{
        f"loushang.coding.{component}{separator}{name}": target
        for component, routes in (("package", _PACKAGE_ALIASES), ("resume", _RESUME_ALIASES))
        for name, target in routes.items()
        for separator in (".", "_")
    },
    # Retain the original serialized identity for these Windows records.
    **{
        f"loushang.coding.package_product_worker_windows_{record}":
        f"loushang.harness.package_product._coding_windows_worker_{record}"
        for record in (
            "checkpoint", "persisted_bases", "c5_base", "launch_intent_base",
            "opt_in_base", "provisioning_base", "receipt_base", "supervisor_base",
            "desired_references", "package_references",
        )
    },
    'loushang.coding.continuity': 'loushang.harness.session._coding_continuity_lifetime',
    'loushang.coding.session.continuity': 'loushang.harness.session._coding_continuity_lifetime',
    'loushang.coding.resume_history': 'loushang.harness.session._coding_resume_history',
    'loushang.coding.resume.history': 'loushang.harness.session._coding_resume_history',
    'loushang.coding.plugin_manager.enablement_compatibility': 'loushang.harness.package_product._coding_plugin_enablement',
    'loushang.coding.plugin_enablement_compatibility': 'loushang.harness.package_product._coding_plugin_enablement',
    'loushang.coding.apphost_product': 'loushang.apphost.integrations._coding_explicit_product',
    'loushang.coding.hosted.product': 'loushang.apphost.integrations._coding_explicit_product',
    'loushang.coding.apphost_composition': 'loushang.apphost.integrations._coding_explicit_composition',
    'loushang.coding.hosted.composition': 'loushang.apphost.integrations._coding_explicit_composition',
    'loushang.coding.plugin_manager.owner_generations': 'loushang.harness.session.plugin_lifecycle._coding_owner_generations',
    'loushang.coding._plugin_owner_generations': 'loushang.harness.session.plugin_lifecycle._coding_owner_generations',
    'loushang.coding.package_product_worker_history_segments': 'loushang.harness.worker._segmented_history',
    'loushang.coding.package_product_worker_opt_in': 'loushang.harness.worker.history._opt_in',
}
