"""Seed unused enable/disable generations in an isolated lifecycle trace."""

import json


def pending_fixture(root, count, *, installed=None):
    from benchmark_session_lifecycle import measure

    from loushang.harness.package_product._coding_package_layout import (
        resolve_ephemeral_coding_plugin_lifecycle_state_layout,
    )
    from loushang.harness.plugin_management.ledger import _apply_mutation
    from loushang.harness.plugin_management.records import (
        PluginDesiredStateMutationV1,
        PluginDesiredStateTransitionV1,
        PluginInstallationStateV1,
    )
    from loushang.harness.plugin_management.retirement import (
        PluginRetirementIntentRecordV1,
        retirement_intent_for_transition,
    )
    from loushang.harness.session.plugin_lifecycle._coding_lifecycle import (
        build_coding_plugin_lifecycle,
        package_revision_ref,
    )

    if installed is None:
        measure(root, 1, 0, 0)
    layout = installed or resolve_ephemeral_coding_plugin_lifecycle_state_layout(
        root / "state", cwd=root / "workspace"
    )
    lifecycle = build_coding_plugin_lifecycle(layout)
    try:
        revision = lifecycle.desired.snapshot().inventory_revision
        key = lifecycle.installation_key("coding.lsp.default")
        package = package_revision_ref(
            plugin_id=key.plugin_id,
            plugin_version="1.0.0",
            package_content_digest="c" * 64,
            dependency_lock_digest="d" * 64,
            package_source_identity="embedded:coding.lsp.default",
        )
        state = PluginInstallationStateV1.initial(key)
        # No runtime ever acquired these generations. The desired and intent
        # ledgers carry real records, without synthesizing management requests.
        with (
            lifecycle.desired.path.open("a") as desired,
            layout.retirement_intents.open("a") as intents,
        ):
            for i in range(count * 2):
                label = f"pending-{i}"
                mutation = PluginDesiredStateMutationV1(
                    operation_id=label,
                    idempotency_key=label,
                    expected_inventory_revision=revision,
                    installation_key=key,
                    desired_state="installed_disabled"
                    if i % 2
                    else "installed_enabled",
                    package_revision=None if i else package,
                    actor_id="fixture",
                    policy_revision="trace-v1",
                    approval_reference="fixture",
                )
                kind, current, _ = _apply_mutation(
                    state, mutation, fresh_instance_id="fixture-lsp"
                )
                revision += 1
                transition = PluginDesiredStateTransitionV1(
                    revision, kind, mutation, state, current
                )
                desired.write(json.dumps(transition.to_dict()) + "\n")
                state = current
                intent = retirement_intent_for_transition(transition)
                if intent is not None:
                    record = PluginRetirementIntentRecordV1(i // 2 + 1, intent)
                    intents.write(json.dumps(record.to_dict()) + "\n")
        if (
            lifecycle.desired.snapshot().inventory_revision != revision
            or len(lifecycle.management_retirement_intents()) != count
        ):
            raise ValueError("Invalid pending fixture")
        lifecycle.instances.prepare_session_index()
        lifecycle.desired.session_selection((key,))
    finally:
        lifecycle.release_owned_process_startup_lease()
    return layout
