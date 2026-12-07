"""Historical Plugin lifecycle imports from the Harness owners."""

from loushang.harness.sdk_surface import SdkModuleFacade

PLUGIN_LIFECYCLE_FACADE = SdkModuleFacade(
    docstring='Original Coding import surface for the Harness Plugin lifecycle binding.',
    imports=(
        ('importlib.metadata', ('version',)),
        ('typing', ('Literal',)),
        ('loushang.coding', (('_CODING_PRODUCT_ID', 'CODING_PRODUCT_ID'),)),
        (
            'loushang.harness.package_product._coding_package_layout',
            (
                'CodingPluginLifecycleError',
                'CodingPluginLifecycleStateLayout',
                '_lifecycle_error',
                '_prepare_private_tree',
                '_workspace_scope_id',
                'matches_coding_workspace_layout',
                'resolve_coding_plugin_lifecycle_state_layout',
                'resolve_ephemeral_coding_plugin_lifecycle_state_layout',
            ),
        ),
        (
            'loushang.harness.package_product._coding_plugin_enablement',
            (
                '_capture_existing_plugin_enablement_state',
                '_private_state_read_error',
                'project_coding_plugin_enablement_compatibility',
            ),
        ),
        (
            'loushang.harness.plugin_management',
            (
                'PluginInstallationKeyV1',
                'PluginManagementApplicationPorts',
                'PluginPackageRevisionRefV1',
                'PluginSourceProjectionSourcePort',
            ),
        ),
        (
            'loushang.harness.plugin_management.security_acceptance',
            (
                'PluginInstanceSecurityRetirementJournal',
            ),
        ),
        ('loushang.harness.resources.plugins.selection', ('PluginInstanceRevisionRef',)),
        (
            'loushang.harness.session.plugin_lifecycle._coding_lifecycle',
            (
                'CodingPluginLifecycle',
                'CodingPluginManagementChange',
                'CodingPluginSessionLease',
                'build_coding_plugin_lifecycle',
                'build_coding_plugin_management_application',
                'package_revision_ref',
            ),
        ),
        (
            'loushang.harness.session.plugin_lifecycle._coding_owner_generations',
            (
                '_CODING_PLUGIN_RUNTIME_BOOT_ID',
                '_MANAGEMENT_STARTUP',
                '_MEMBERSHIP_POLICY',
                '_SETTLED_HOST_POLICY',
                'CodingOwnerGenerationEvidenceEventV1',
                'CodingOwnerGenerationEvidenceLedger',
                'CodingOwnerGenerationFamilyEvidence',
                '_ProcessSessionOwnerLease',
            ),
        ),
    ),
    exports=(
        'build_coding_plugin_management_application',
        'CodingPluginLifecycle',
        'CodingPluginLifecycleError',
        'CodingPluginLifecycleStateLayout',
        'CodingPluginManagementChange',
        'CodingPluginSessionLease',
        'build_coding_plugin_lifecycle',
        'package_revision_ref',
        'project_coding_plugin_enablement_compatibility',
        'resolve_coding_plugin_lifecycle_state_layout',
        'resolve_ephemeral_coding_plugin_lifecycle_state_layout',
    ),
    postponed_annotations=True,
)
