"""Manual offline PLC1B preflight counts and recovery. No automatic CI route."""

import json
from contextlib import closing
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from loushang.harness.package_product._selected_plugin_revisions import (
    ProductSelectedRevisionHandle,
)
from loushang.harness.resources.packages.materializer import PackageMaterializer
from loushang.harness.resources.plugins import revisions, selection
from loushang.harness.resources.plugins.authority import PluginResolutionAuthority
from loushang.harness.resources.plugins.types import PluginSource
from tests.harness.resources.plugins.test_selection import (
    _DecisionLookup,
    _plan,
    _runtime,
)


def _preflight(resolver, runtime, plan, lookup):
    return resolver.preflight(
        runtime.packages, bindings=runtime.bindings, plan=plan, decision_lookup=lookup
    )


def _observe_work(package, monkeypatch):
    capture = (
        "_capture_tree"
        if package.revision_handle._descriptor_backed
        else "_capture_tree_portable"
    )
    trees = Mock(wraps=getattr(revisions, capture))
    project = Mock(wraps=selection._effective_configuration_projection)
    monkeypatch.setattr(revisions, capture, trees)
    monkeypatch.setattr(selection, "_effective_configuration_projection", project)
    return trees, project


@pytest.mark.parametrize(
    "document,sibling,select_peer,disjoint,groups,scans,decisions",
    [
        (True, False, False, False, 1, 1, 0),
        (True, True, False, False, 1, 1, 0),  # unselected executable
        (True, True, True, False, 2, 2, 1),
        (False, False, False, False, 1, 2, 1),
        (False, True, False, False, 1, 2, 1),  # full closure for a subset
        (False, True, True, False, 1, 2, 1),
        (False, True, True, True, 2, 2, 2),
    ],
)
def test_preflight_work(
    tmp_path,
    monkeypatch,
    document,
    sibling,
    select_peer,
    disjoint,
    groups,
    scans,
    decisions,
):
    options = dict(include_source_sibling=sibling, include_disjoint_source=disjoint)
    with closing(_runtime(tmp_path, document_source=document, **options)) as runtime:
        plan = _plan(
            runtime.bindings[0].source_identity,
            select_source_sibling=select_peer,
            include_source_sibling=sibling and (not document or select_peer),
            include_disjoint_source=disjoint,
        )
        package = runtime.packages[0]
        trees, project = _observe_work(package, monkeypatch)
        resolver = selection.PluginSelectionResolver()
        lookup = _DecisionLookup()
        outcome = _preflight(resolver, runtime, plan, lookup)
        assert (trees.call_count, project.call_count) == (scans, groups)
        assert len(lookup.subject_digests) == decisions
        if not decisions:
            assert isinstance(outcome, selection.PluginPreflightAcceptedOutcome)
            resolver._abort(outcome.accepted)
            return
        assert isinstance(outcome, selection.PluginPreflightPendingApprovalOutcome)
        assert not resolver._active
        # The independent single-subject entry still verifies its own handle.
        expected = {}
        for ref in plan.selected_contributions:
            item = next(
                i
                for i in package.contribution_index.items
                if i.contribution_id == ref.contribution_id
            )
            if item.declaration_source.kind == "in_process":
                expected[item.source_descriptor_fingerprint] = (
                    selection._build_execution_approval_subject(
                        package, item, plan=plan, binding=runtime.bindings[0]
                    )
                )
        assert lookup.subject_digests == [
            expected[key].digest for key in sorted(expected)
        ]
        assert set(lookup.subject_digests) == {s.digest for s in outcome.subjects}


def _two_packages(root):
    # Publish distinct packages with the same contribution ID and source.
    authority = PluginResolutionAuthority()
    sources = []
    with closing(_runtime(root)):
        original = root / "review-pack"
        for name in ("z-pack", "a-pack"):
            path = root / name
            path.mkdir()
            manifest = json.loads(
                (original / "plugin.json").read_text(encoding="utf-8")
            )
            manifest["name"] = name
            (path / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
            (path / "provider.py").write_bytes((original / "provider.py").read_bytes())
            sources.append(authority.inspect(PluginSource(path=path)))
    return authority.publish_runtime(
        tuple(sources), binding_store=PackageMaterializer(install_root=root / "two")
    )


def _combined_plan(runtime):
    base = _plan(runtime.bindings[0].source_identity)
    bindings = sorted(runtime.bindings, key=lambda b: b.plugin_id)
    ids = tuple(b.plugin_id for b in bindings)
    return replace(
        base,
        selected_plugin_ids=ids,
        context=replace(
            base.context,
            instance_revision_refs=tuple(
                selection.PluginInstanceRevisionRef(name + "@product", name, 1)
                for name in ids
            ),
        ),
        selected_contributions=tuple(
            replace(base.selected_contributions[0], plugin_id=name) for name in ids
        ),
        source_trust_snapshots=tuple(
            replace(
                base.source_trust_snapshots[0],
                plugin_id=b.plugin_id,
                package_source_identity=b.source_identity,
            )
            for b in bindings
        ),
        effective_configuration_set=selection.PluginEffectiveConfigurationSetV1(
            tuple(
                replace(base.effective_configuration_set.entries[0], plugin_id=name)
                for name in ids
            )
        ),
    )


@pytest.mark.parametrize("fault", ["replace", "close"])
def test_last_package_failure_precedes_all_lookups(tmp_path, monkeypatch, fault):
    resolver = selection.PluginSelectionResolver()
    lookup = _DecisionLookup()
    with closing(_two_packages(tmp_path)) as runtime:
        plan = _combined_plan(runtime)
        first, last = sorted(runtime.packages, key=lambda p: p.manifest.name)
        calls = []
        original = selection._verify_package

        def verify(package):
            calls.append(package.manifest.name)
            if package is last and calls.count("z-pack") == 2:
                if fault == "close":
                    last.revision_handle.close()
                else:
                    moved = last.root.with_name("displaced")
                    last.root.rename(moved)
                    try:
                        return original(package)
                    finally:
                        moved.rename(last.root)
            return original(package)

        monkeypatch.setattr(selection, "_verify_package", verify)
        with pytest.raises(revisions.PluginRevisionError) as exc:
            _preflight(resolver, runtime, plan, lookup)
        assert exc.value.code == (
            "plugin_revision_handle_closed"
            if fault == "close"
            else "plugin_revision_changed"
        )
        assert exc.value.path == last.root
        assert calls[-2:] == ["a-pack", "z-pack"]
        assert not lookup.subject_digests and not resolver._active
        assert not first.revision_handle.closed
        if fault == "close":
            with pytest.raises(revisions.PluginRevisionError):
                selection._build_execution_approval_subject(
                    last,
                    last.contribution_index.items[0],
                    plan=plan,
                    binding=next(
                        b for b in runtime.bindings if b.plugin_id == "z-pack"
                    ),
                )
            return
        outcome = _preflight(resolver, runtime, plan, lookup)
        assert isinstance(outcome, selection.PluginPreflightPendingApprovalOutcome)
        assert calls[:4] == calls[4:]
        assert {s.plugin_id for s in outcome.subjects} == {"a-pack", "z-pack"}
        assert len({s.source_descriptor_fingerprint for s in outcome.subjects}) == 1
        assert len(set(lookup.subject_digests)) == 2


def test_selection_invalidated_before_lookup(tmp_path):
    with closing(_runtime(tmp_path)) as runtime:
        package = runtime.packages[0]
        snapshot = SimpleNamespace(
            root_ref=SimpleNamespace(artifact_digest=package.content_digest),
            installation_key=SimpleNamespace(plugin_id=package.manifest.name),
            files=(),
        )
        selected = SimpleNamespace(
            snapshot=snapshot,
            manifest=SimpleNamespace(root_relative_path=package.package_root_relative),
            verified_manifest=lambda: package.manifest,
        )
        witness = Mock(
            spec=[
                "assert_selected_plugin_manifest_current",
                "capture_selected_plugin_manifest_for",
            ]
        )
        witness.assert_selected_plugin_manifest_current.side_effect = [
            None,
            ValueError("stale"),
        ]
        with closing(ProductSelectedRevisionHandle(witness, selected)) as handle:
            pinned = replace(
                package,
                root=handle.root,
                package_root=handle.root / package.package_root_relative,
                manifest=replace(package.manifest, root=handle.root),
                revision_handle=handle,
            )
            resolver = selection.PluginSelectionResolver()
            lookup = _DecisionLookup()
            with pytest.raises(revisions.PluginRevisionError) as exc:
                _preflight(
                    resolver,
                    replace(runtime, packages=(pinned,)),
                    _plan(runtime.bindings[0].source_identity),
                    lookup,
                )
            assert exc.value.code == "plugin_revision_changed"
            assert not lookup.subject_digests and not resolver._active
            assert witness.assert_selected_plugin_manifest_current.call_count == 2
            witness.capture_selected_plugin_manifest_for.assert_not_called()


@pytest.mark.parametrize(
    "fault,code",
    [
        ("ceiling", "plugin_authority_ceiling_exceeded"),
        ("incomplete", "invalid_plugin_effective_configuration"),
        ("unknown", "unknown_plugin_contribution"),
        ("omitted_and_unknown", "required_plugin_contribution_unselected"),
    ],
)
def test_rejection_before_lookup(tmp_path, fault, code):
    with closing(_runtime(tmp_path, include_source_sibling=True)) as runtime:
        plan = _plan(runtime.bindings[0].source_identity, include_source_sibling=True)
        if fault == "ceiling":
            plan = replace(plan, allowed_authority_ceiling=("process",))
        elif fault == "incomplete":
            plan = _plan(runtime.bindings[0].source_identity)
        else:
            extra = selection.PluginEffectiveConfigurationEntry(
                "review-pack", "unknown", {}
            )
            refs = () if fault == "omitted_and_unknown" else plan.selected_contributions
            plan = replace(
                plan,
                selected_contributions=(*refs, extra.ref),
                effective_configuration_set=selection.PluginEffectiveConfigurationSetV1(
                    (*plan.effective_configuration_set.entries, extra)
                ),
            )
        resolver = selection.PluginSelectionResolver()
        lookup = _DecisionLookup()
        outcome = _preflight(resolver, runtime, plan, lookup)
        assert isinstance(outcome, selection.PluginPreflightRejectedOutcome)
        assert [item.code for item in outcome.diagnostics] == [code]
        assert not lookup.subject_digests and not resolver._active


@pytest.mark.parametrize("count", [8, 32])
def test_distinct_execution_sources(tmp_path, monkeypatch, count):
    with closing(_runtime(tmp_path)):
        root = tmp_path / "review-pack"
        path = root / "plugin.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        items = manifest["contributionIndex"]["items"]
        template = items.pop()
        for i in range(count):
            filename = f"definition{i:03}.py"
            (root / filename).write_text("def declare(): pass\n", encoding="utf-8")
            items.append(
                {
                    **template,
                    "id": f"review-{i:03}",
                    "declarationSource": {
                        **template["declarationSource"],
                        "entrypoint": filename + ":declare",
                    },
                }
            )
        path.write_text(json.dumps(manifest), encoding="utf-8")
    authority = PluginResolutionAuthority()
    inspection = authority.inspect(PluginSource(path=root))
    runtime = authority.publish_runtime(
        (inspection,),
        binding_store=PackageMaterializer(install_root=tmp_path / "sample"),
    )
    with closing(runtime):
        base = _plan(runtime.bindings[0].source_identity)
        entries = tuple(
            replace(
                base.effective_configuration_set.entries[0], contribution_id=item["id"]
            )
            for item in items
        )
        plan = replace(
            base,
            selected_contributions=tuple(e.ref for e in entries),
            effective_configuration_set=selection.PluginEffectiveConfigurationSetV1(
                entries
            ),
        )
        trees, project = _observe_work(runtime.packages[0], monkeypatch)
        lookup = _DecisionLookup()
        outcome = _preflight(selection.PluginSelectionResolver(), runtime, plan, lookup)
        assert isinstance(outcome, selection.PluginPreflightPendingApprovalOutcome)
        assert len(lookup.subject_digests) == len(outcome.subjects) == count
        assert (trees.call_count, project.call_count) == (2, count)
