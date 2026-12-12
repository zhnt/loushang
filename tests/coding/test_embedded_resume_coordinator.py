from __future__ import annotations

import asyncio
import hashlib
import sys
from datetime import UTC, datetime
from functools import partial

import pytest

from loushang.ai.types import ImagePart, UserMessage
from loushang.coding.composition import bootstrap
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.coding.package.product_runtime import (
    CodingFencedProductApplicationSelection,
)
from loushang.coding.resume.activation_plan import build_session_activation_plan
from loushang.coding.resume.continuation import prepare_first_input
from loushang.coding.runtime.agent_session_runtime import AgentSessionRuntime
from loushang.coding.session.manager import SessionManager
from loushang.harness.approval import DenyApprovalResolver, InteractiveApprovalResolver
from loushang.harness.config.agent import ControlConfig, SettingsManager
from loushang.harness.session.approval_interaction import (
    _RootResumeApprovalPresentation,
)
from loushang.harness.tools.workspace.factory import workspace_tool_runtime_settings
from loushang.harness.transcript._coding_resume_attempt_v2 import (
    CodingActivationAttemptV2,
    CodingResumeEffectOwnerV1,
)
from loushang.harness.worker.product_activation import (
    ProductWorkerActivationCoordinator,
)
from loushang.harnesstui.conversation.agent_binding import (
    agent_image_parts_from_prompt_attachments,
)
from loushang.harnesstui.conversation.attachments import PromptImageAttachment

pytestmark = pytest.mark.skipif(
    sys.platform != "linux", reason="Linux owned Resume Root"
)


def test_embedded_permission_default_also_applies_to_current_root(tmp_path):
    settings = SettingsManager(
        global_settings_path=tmp_path / "user.json",
        project_settings_path=tmp_path / "project.json",
    )
    settings.set_permission_profile("cautious", scope="project")
    settings.set_permission_profile("standard", scope="session")
    approval = InteractiveApprovalResolver(fallback=DenyApprovalResolver())
    interaction = _RootResumeApprovalPresentation(approval, settings)
    assert asyncio.run(interaction.apply_permission_action("set-profile:user:full_access"))
    assert interaction.permission_profile_snapshot().effective_profile.profile_id == "full_access"
    assert SettingsManager(global_settings_path=tmp_path / "user.json").get_permission_profile_id() == "full_access"


@pytest.mark.parametrize("history_kind", ["legacy", "dormant", "empty"])
@pytest.mark.parametrize("lsp_mode", ["on_demand", "always", "disabled"])
@pytest.mark.parametrize(
    ("composition_id", "no_tools", "worker_plugin_id", "expected_owners"),
    [
        ("coding-minimal", None, None, ()),
        (
            "coding-standard",
            None,
            None,
            ("harness.plugin-activation", "harness.plugin-execution"),
        ),
        (
            "coding-standard",
            None,
            "worker.example",
            (
                "harness.plugin-activation",
                "harness.plugin-execution",
                "harness.worker-activation",
            ),
        ),
        ("coding-standard", True, None, ()),
    ],
)
def test_embedded_coordinator_prepares_exact_v2_input_from_current_root(
    tmp_path,
    monkeypatch,
    composition_id,
    no_tools,
    worker_plugin_id,
    expected_owners,
    history_kind,
    lsp_mode,
):
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    dormant_receipt = history_kind == "dormant"
    if lsp_mode == "disabled" or (dormant_receipt and lsp_mode == "on_demand"):
        expected_owners = tuple(
            owner for owner in expected_owners if owner == "harness.worker-activation"
        )

    async def scenario():
        manager = await SessionManager.new(
            session_dir=tmp_path / "sessions",
            cwd=str(tmp_path),
            defer_materialization=False,
        )
        if history_kind != "empty":
            await manager.append_message(
                UserMessage(role="user", content="history", timestamp=1.0)
            )
        if dormant_receipt:
            await manager.append_custom_entry(
                "coding.composition-startup/v1",
                {
                    "version": 1,
                    "setId": composition_id,
                    "planFingerprint": resolve_coding_composition_set(composition_id).fingerprint,
                    "productPolicyRevision": None,
                    "catalogSelectionFingerprint": None,
                    "selectedRevisions": [],
                    "ownerGenerations": [],
                },
            )
        path = manager.session_file
        assert path is not None
        await manager.dispose_runtime_profile()

        settings = SettingsManager(
            ControlConfig(capabilities={"coding.lsp": lsp_mode}),
            global_settings_path=tmp_path / "user.json",
            project_settings_path=tmp_path / "project.json",
        )
        services = bootstrap.create_services(settings_manager=settings)
        policy = workspace_tool_runtime_settings(settings).policy_engine
        selection = CodingFencedProductApplicationSelection()
        root = AgentSessionRuntime(
            session_dir=tmp_path / "sessions",
            session_factory=lambda *_args, **_kwargs: None,  # unused by this gate
            owned_transcripts=True,
            product_owner_selection=selection,
        )
        approval = InteractiveApprovalResolver(fallback=DenyApprovalResolver())
        root._bind_embedded_resume_approval_owner(approval)
        history = await root.preview_resume_history(path)
        plan = build_session_activation_plan(
            history,
            resolve_coding_composition_set(composition_id),
            workspace_root=tmp_path,
        )
        captured = {}
        plugin_settlements = []

        async def prepare_plan(observed):
            assert observed is history
            return plan

        async def prepare_continuation(**kwargs):
            captured.update(kwargs)
            return "prepared"

        monkeypatch.setattr(root, "prepare_configured_resume_plan", prepare_plan)
        monkeypatch.setattr(
            root,
            "prepare_embedded_resume_epoch",
            lambda workspace, **_kwargs: "e" * 64,
        )
        if worker_plugin_id is not None:
            monkeypatch.setattr(
                root,
                "embedded_resume_worker_effect_owner",
                lambda _workspace: ProductWorkerActivationCoordinator.resume_effect_owner(
                    owner_type=CodingResumeEffectOwnerV1,
                    product_id="coding",
                    product_scope_id="workspace:test",
                ),
            )
        monkeypatch.setattr(
            root, "prepare_resume_continuation", prepare_continuation
        )
        monkeypatch.setitem(
            prepare_first_input.keywords,
            "with_plugins",
            lambda *_args, **kwargs: plugin_settlements.append(kwargs),
        )

        interaction = _RootResumeApprovalPresentation(approval, settings)

        approval_prompts = []

        async def confirm(payload):
            approval_prompts.append(payload)

        presentation = interaction.bind_presenter(confirm)
        ids = iter(("a", "b", "c"))
        attachments = (
            PromptImageAttachment(
                bytes=b"png bytes", mime_type="image/png", path=None,
                display_path="input.png", marker="@input.png",
            ),
        ) if history_kind == "legacy" else ()
        try:
            with root.resume_history_view_scope(path, history):
                result = await root._prepare_embedded_first_input(
                    read_plan=partial(root.prepare_configured_resume_plan, history),
                    settings_manager=lambda: services.settings_manager,
                    history=history,
                    worker_candidate_plugin_id=worker_plugin_id,
                    id_factory=lambda: next(ids),
                    clock=lambda: 1_000,
                    now=lambda: datetime(2026, 10, 13, tzinfo=UTC),
                    prepare_first_input=prepare_first_input,
                    read_images=partial(agent_image_parts_from_prompt_attachments, attachments),
                    continuation_options={
                        "session_file": path,
                        "text": "continue",
                        "services": services,
                        "model": None,
                        "thinking_level": "high",
                        "no_tools": no_tools,
                        "tool_policy_evaluator": policy,
                        "observe_input_identity": lambda _query: None,
                    },
                )
            assert result == "prepared"
            attempt = captured["attempt"]
            assert type(attempt) is CodingActivationAttemptV2
            assert attempt.attempt_id == "resume-attempt:a"
            assert attempt.request_id == "resume-input:b"
            assert captured["input_record_id"] == "resume-record:c"
            assert tuple(owner.owner_id for owner in attempt.effect_owners) == (
                expected_owners
            )
            assert captured["current_owner_inputs"] == plan.owner_inputs
            assert captured["approval_resolver"] is approval
            assert captured["images"] == (
                [ImagePart(type="image", data="cG5nIGJ5dGVz", mime_type="image/png")]
                if attachments else None
            )
            assert captured["tool_policy_evaluator"] is policy
            assert captured["thinking_level"] == "high"
            assert captured["worker_candidates"] is (worker_plugin_id is not None)
            assert captured["worker_candidate_plugin_id"] == worker_plugin_id
            assert approval_prompts == []
            state_id = hashlib.sha256(
                b"loushang.coding-capability-plugin-state/v1\0"
                + plan.session_id.encode()
            ).hexdigest()
            assert not (
                tmp_path
                / "sessions"
                / "plugin-state"
                / "coding-capability-plugins"
                / state_id
            ).exists()
            captured["require_current_admission"](attempt)
            captured["require_current_epoch_settlement"](
                attempt,
                {"setId": composition_id, "selectedRevisions": []},
            )
            if "harness.plugin-activation" not in expected_owners:
                assert plugin_settlements == []
            else:
                [settlement] = plugin_settlements
                assert settlement["allowed_external_owner_ids"] == (
                    frozenset({"harness.worker-activation"})
                    if worker_plugin_id is not None
                    else frozenset()
                )
        finally:
            presentation.close()
            await root.dispose_session_runtime()
            approval.dispose()

    asyncio.run(scenario())


@pytest.mark.parametrize("state", ["current", "no_selection", "stale_product", "stale_subject"])
def test_embedded_worker_obligation_uses_original_product_and_rechecks_root(
    tmp_path, monkeypatch, state
):
    from types import SimpleNamespace

    workspace = tmp_path.resolve()
    selection = CodingFencedProductApplicationSelection(worker_candidates=True)
    observed = []

    def require_root_subject():
        observed.append("root")
        if state == "stale_subject" and "product" in observed:
            raise PermissionError("Root subject changed")
        return "root-digest"

    def require_product():
        observed.append("product")
        if state == "stale_product":
            raise RuntimeError("Product state changed")

    product = SimpleNamespace(
        policy=SimpleNamespace(product_id="coding", project_scope_id="workspace.test"),
        assert_root_gc_authority_current=require_product,
    )
    selection._owners[workspace] = SimpleNamespace(
        runtime_owner=SimpleNamespace(product_owner=product)
    )
    runtime = object.__new__(AgentSessionRuntime)
    runtime._product_owner_selection = None if state == "no_selection" else selection
    monkeypatch.setattr(runtime, "embedded_resume_subject_digest", require_root_subject)

    if state == "current":
        result = runtime.embedded_resume_worker_effect_owner(workspace)
        expected = ProductWorkerActivationCoordinator.resume_effect_owner(
            owner_type=CodingResumeEffectOwnerV1,
            product_id="coding", product_scope_id="workspace.test"
        )
        assert type(result) is type(expected)
        assert result.to_data() == expected.to_data()
        assert observed == ["root", "product", "root"]
    elif state == "no_selection":
        with pytest.raises(RuntimeError, match="Coding Resume Product owner is unavailable"):
            runtime.embedded_resume_worker_effect_owner(workspace)
        assert observed == ["root"]
    elif state == "stale_product":
        with pytest.raises(RuntimeError, match="Product state changed"):
            runtime.embedded_resume_worker_effect_owner(workspace)
        assert observed == ["root", "product"]
    else:
        with pytest.raises(PermissionError, match="Root subject changed"):
            runtime.embedded_resume_worker_effect_owner(workspace)
        assert observed == ["root", "product", "root"]
