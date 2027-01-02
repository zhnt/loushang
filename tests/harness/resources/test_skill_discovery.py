from pathlib import Path

import pytest

from loushang.harness.resources.skill_discovery import (
    SkillDiscoveryPolicy,
    discover_skill_roots,
)


def test_default_depth_and_invalid_overrides() -> None:
    assert SkillDiscoveryPolicy().max_depth == 6
    assert SkillDiscoveryPolicy(max_depth=0).max_depth == 0
    for value in (True, -1, 33, 1.5, "6"):
        with pytest.raises((TypeError, ValueError)):
            SkillDiscoveryPolicy(max_depth=value)  # type: ignore[arg-type]


def test_git_roots_are_near_first_and_skill_only(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    cwd = repo / "中文 app"
    cwd.mkdir(parents=True)
    (repo / ".git").mkdir()
    home = tmp_path / "home"
    platform = tmp_path / "custom"
    roots = discover_skill_roots(cwd, user_home=home, platform_home=platform)
    assert [
        (root.path, root.distance) for root in roots if root.scope == "project"
    ] == [
        (cwd / ".agents/skills", 0),
        (cwd / ".loushang/skills", 0),
        (repo / ".agents/skills", 1),
        (repo / ".loushang/skills", 1),
    ]
    assert [root.path for root in roots if root.scope == "user"] == [
        home / ".agents/skills",
        platform / "skills",
    ]
    assert not any(root.path == repo / "skills" for root in roots)
    assert not home.exists()


def test_non_git_explicit_boundary_and_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The pytest scratch directory can live under the developer workspace.
    original_exists = Path.exists

    def fixture_git_markers(path: Path) -> bool:
        if path.name == ".git" and not path.is_relative_to(tmp_path):
            return False
        return original_exists(path)

    monkeypatch.setattr(Path, "exists", fixture_git_markers)
    cwd = tmp_path / "workspace/sub"
    cwd.mkdir(parents=True)
    options = {"user_home": tmp_path / "home", "platform_home": tmp_path / "platform"}
    roots = discover_skill_roots(cwd, **options)
    assert len([root for root in roots if root.scope == "project"]) == 2
    roots = discover_skill_roots(cwd, explicit_boundary=cwd.parent, **options)
    assert len([root for root in roots if root.scope == "project"]) == 4
    with pytest.raises(ValueError, match="boundary"):
        discover_skill_roots(cwd, explicit_boundary=tmp_path / "elsewhere", **options)
    (cwd / ".git").write_text("gitdir: /must/not/follow\n")
    roots = discover_skill_roots(cwd, explicit_boundary=cwd.parent, **options)
    assert len([root for root in roots if root.scope == "project"]) == 2


def _write_skill(root: Path, name: str = "review") -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: Test\n---\nMARKER-{name}\n"
    )


async def _shadow(roots, policy=None, **kwargs):  # type: ignore[no-untyped-def]
    from loushang.harness.resource_catalog.shadow import (
        run_first_party_resource_catalog_shadow,
    )
    from loushang.harness.resources._catalog_native_source import (
        mint_native_resource_root_handle,
    )

    handles = tuple(
        mint_native_resource_root_handle(
            handle_id=f"root-{index}",
            root=path,
            source_class=scope,
            source_root_order=distance,
            root_kind="skills",
        )
        for index, (path, scope, distance) in enumerate(roots)
    )
    return await run_first_party_resource_catalog_shadow(
        product_id="coding",
        scope_id="skills:test",
        runtime_id="skills:test",
        product_policy_revision="skills-test",
        root_handles=handles,
        issued_at=10,
        expires_at=100,
        now=20,
        projection_cwd=roots[0][0],
        skill_discovery_policy=policy or SkillDiscoveryPolicy(),
        **kwargs,
    )


def test_bounded_breadth_first_depth_and_skill_boundary(tmp_path: Path) -> None:
    import asyncio

    from loushang.harness.resources._skill_discovery_evidence import (
        source_skill_coverage,
    )

    root = tmp_path / "skills"
    _write_skill(root / "root-skill", "first")
    _write_skill(root / "root-skill/references/nested", "nested")
    _write_skill(root / "a/b/c/d/e/f", "six")
    _write_skill(root / "a/b/c/d/e/g/h", "seven")
    _write_skill(root / ".hidden", "hidden")
    _write_skill(root / "node_modules/ignored", "modules")

    async def scenario():  # type: ignore[no-untyped-def]
        shadow = await _shadow([(root, "project_local", 0)])
        try:
            assert shadow.catalog_snapshot.complete
            assert {
                binding.descriptor.name
                for binding in shadow.catalog_projection.selected_bindings
            } == {"first", "six"}
            coverage = source_skill_coverage(shadow.source_snapshots[0])
            assert coverage[0].pruned == 1
            assert coverage[0].frontier == ("a/b/c/d/e/g/h",)
        finally:
            await shadow.dispose()

    asyncio.run(scenario())


def test_aggregate_budget_drops_partial_root_and_suppresses_lower_rank(
    tmp_path: Path, monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    import asyncio
    import os

    from loushang.harness.resources._catalog_projection import (
        ResourceCatalogProjectionError,
        project_resource_catalog,
    )
    from loushang.harness.resources._skill_discovery_evidence import (
        source_skill_coverage,
    )

    near, far, user = (tmp_path / name for name in ("near", "far", "user"))
    _write_skill(near, "near")
    for index in range(10):
        _write_skill(far / str(index), f"far-{index}")
    _write_skill(user, "user")
    original = os.scandir
    yielded = []

    class Counting:
        def __init__(self, path):
            self.iterator = original(path)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.iterator.close()

        def __iter__(self):
            return self

        def __next__(self):
            entry = next(self.iterator)
            yielded.append(entry.path)
            return entry

    monkeypatch.setattr(os, "scandir", Counting)

    async def scenario():  # type: ignore[no-untyped-def]
        shadow = await _shadow(
            [
                (near, "project_local", 0),
                (far, "project_local", 1),
                (user, "user_global", 0),
            ],
            SkillDiscoveryPolicy(maximum_entries=4),
        )
        try:
            assert not shadow.catalog_snapshot.complete
            assert [
                binding.descriptor.name
                for binding in shadow.catalog_projection.selected_bindings
            ] == ["near"]
            coverage = source_skill_coverage(shadow.source_snapshots[0])
            assert [item.status for item in coverage] == [
                "complete_within_policy",
                "incomplete",
                "not_scanned",
            ]
            assert len(yielded) == 5
            assert not any(str(user) in item for item in yielded)
            with pytest.raises(
                ResourceCatalogProjectionError, match="incomplete_catalog_snapshot"
            ):
                project_resource_catalog(
                    catalog_snapshot=shadow.catalog_snapshot,
                    cwd=near,
                    descriptor_bindings=(),
                )
        finally:
            await shadow.dispose()

    asyncio.run(scenario())


@pytest.mark.parametrize("same_rank", [True, False])
def test_same_rank_conflict_and_nearer_precedence(
    tmp_path: Path, same_rank: bool
) -> None:
    import asyncio

    roots = [tmp_path / "a", tmp_path / "b"]
    for root in roots:
        _write_skill(root)

    async def scenario():  # type: ignore[no-untyped-def]
        shadow = await _shadow(
            [
                (roots[0], "project_local", 0),
                (roots[1], "project_local", 0 if same_rank else 1),
            ]
        )
        try:
            decisions = shadow.catalog_snapshot.merge_decisions
            assert decisions[0].rejected is same_rank
            assert len(shadow.catalog_snapshot.effective_entries) == (
                0 if same_rank else 1
            )
        finally:
            await shadow.dispose()

    asyncio.run(scenario())


def test_root_identity_checked_on_open_descriptor_before_read(
    tmp_path: Path, monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    import os

    from loushang.harness.resources._safe_files import (
        ContainedFileCaptureError,
        capture_contained_regular_file,
    )

    root = tmp_path / "root"
    other = tmp_path / "other"
    _write_skill(root)
    _write_skill(other)
    identity = root.stat()
    original = os.open
    reads = []

    def swapped(path, flags, **kwargs):
        return original(other if path == root else path, flags, **kwargs)

    monkeypatch.setattr(os, "open", swapped)
    monkeypatch.setattr(os, "supports_dir_fd", {swapped})
    monkeypatch.setattr(os, "read", lambda *args: reads.append(args))
    with pytest.raises(ContainedFileCaptureError, match="root identity changed"):
        capture_contained_regular_file(
            root,
            "SKILL.md",
            max_bytes=1000,
            expected_root_identity=(identity.st_dev, identity.st_ino),
        )
    assert reads == []


def test_depth_settings_are_typed_layered_and_sdk_policy_wins(tmp_path: Path) -> None:
    import json

    from loushang.harness.config.agent import SettingsManager
    from loushang.harness.resources.loader import ResourceLoader

    global_path, project_path = tmp_path / "global.json", tmp_path / "project.json"
    global_path.write_text(json.dumps({"skills": {"discovery": {"max_depth": 4}}}))
    project_path.write_text(json.dumps({"skills": {"discovery": {"max_depth": None}}}))
    settings = SettingsManager(
        global_settings_path=global_path, project_settings_path=project_path
    )
    assert settings.get_settings().skills.discovery.max_depth == 4
    settings.update_settings(scope="session", skills={"discovery": {"max_depth": 0}})
    assert settings.get_skill_discovery_max_depth() == 0
    loader = ResourceLoader(
        user_resource_roots=(), skill_discovery_policy=SkillDiscoveryPolicy(max_depth=2)
    )
    loader.configure_skill_discovery(settings.get_skill_discovery_max_depth())
    assert loader.prepare_catalog_input_receipt(tmp_path).skill_policy.max_depth == 2
    with pytest.raises(ValueError, match="max_depth"):
        settings.update_settings(
            scope="session", skills={"discovery": {"max_depth": True}}
        )
    loader.close()


@pytest.mark.parametrize(
    "failure", ["permission", "missing", "link", "cancel", "deadline"]
)
def test_directory_failures_only_degrade_permission(
    tmp_path: Path, monkeypatch, failure: str
) -> None:  # type: ignore[no-untyped-def]
    import asyncio
    import os

    from loushang.harness.resources._catalog_native_source import (
        NativeResourceSourceError,
    )

    root = tmp_path / "skills"
    _write_skill(root / "review")
    original = os.scandir

    def failing(path):
        if Path(path) == root:
            if failure == "permission":
                raise PermissionError("denied")
            if failure == "missing":
                raise FileNotFoundError("vanished")
            if failure == "link":
                from loushang.harness.resources._catalog_native_source import (
                    _raise_discovery,
                )

                _raise_discovery("symlink_not_allowed")
        return original(path)

    monkeypatch.setattr(os, "scandir", failing)

    async def scenario():  # type: ignore[no-untyped-def]
        options = (
            {"discovery_cancellation_probe": lambda: True}
            if failure == "cancel"
            else (
                {"discovery_deadline_monotonic_ns": 1} if failure == "deadline" else {}
            )
        )
        if failure == "permission":
            shadow = await _shadow([(root, "project_local", 0)], **options)
            try:
                assert not shadow.catalog_snapshot.complete
                assert shadow.catalog_snapshot.candidate_summaries == ()
            finally:
                await shadow.dispose()
        else:
            with pytest.raises(
                asyncio.CancelledError
                if failure == "cancel"
                else NativeResourceSourceError
            ):
                await _shadow([(root, "project_local", 0)], **options)

    asyncio.run(scenario())


def test_failed_read_is_charged_and_later_root_not_touched(
    tmp_path: Path, monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    import asyncio
    import os

    from loushang.harness.resources._skill_discovery_evidence import (
        source_skill_coverage,
    )

    first, second = tmp_path / "first", tmp_path / "second"
    _write_skill(first)
    _write_skill(second)
    (first / "SKILL.md").write_bytes(b"x" * 100)
    original = os.read
    read_count = 0

    def denied_after_chunk(fd, size):
        nonlocal read_count
        read_count += 1
        if read_count == 1:
            return original(fd, 50)
        if read_count == 2:
            raise PermissionError("denied after partial read")
        return original(fd, size)

    monkeypatch.setattr(os, "read", denied_after_chunk)

    async def scenario():  # type: ignore[no-untyped-def]
        shadow = await _shadow(
            [(first, "project_local", 0), (second, "project_local", 1)],
            SkillDiscoveryPolicy(maximum_bytes=60),
        )
        try:
            coverage = source_skill_coverage(shadow.source_snapshots[0])
            assert coverage[0].captured_bytes == 50
            assert coverage[1].captured_bytes <= 11
            assert sum(item.captured_bytes for item in coverage) <= 61
            assert not shadow.catalog_snapshot.complete
        finally:
            await shadow.dispose()

    asyncio.run(scenario())


def test_ignore_cpu_budget_and_diagnostic_storm_are_bounded(tmp_path: Path) -> None:
    import asyncio

    from loushang.harness.resources._skill_discovery_evidence import (
        source_skill_coverage,
    )

    root = tmp_path / "skills"
    root.mkdir()
    (root / ".gitignore").write_text("\n".join(f"none-{index}" for index in range(40)))
    (root / "child").mkdir()

    async def scenario():  # type: ignore[no-untyped-def]
        shadow = await _shadow(
            [(root, "project_local", 0)], SkillDiscoveryPolicy(maximum_ignore_work=10)
        )
        try:
            assert not shadow.catalog_snapshot.complete
            assert (
                source_skill_coverage(shadow.source_snapshots[0])[0].reason
                == "ignore_work_exceeded"
            )
        finally:
            await shadow.dispose()
        (root / ".gitignore").unlink()
        for index in range(200):
            (root / f"unknown-{index}").touch()
        shadow = await _shadow([(root, "project_local", 0)])
        try:
            diagnostics = shadow.source_snapshots[0].diagnostics
            assert len(diagnostics) <= 130
            suppressed = next(
                item for item in diagnostics if item.reason == "diagnostic_limit"
            )
            assert int(dict(suppressed.details)["count"]) >= 72
        finally:
            await shadow.dispose()

    asyncio.run(scenario())


def test_equivalent_directory_alias_deduplicates_but_hardlinked_body_does_not(
    tmp_path: Path,
) -> None:
    import asyncio
    import os

    root = tmp_path / "review"
    _write_skill(root)
    sibling = tmp_path / "sibling"
    sibling.mkdir()
    alias = sibling / "../review"
    other = tmp_path / "other"
    other.mkdir()
    os.link(root / "SKILL.md", other / "SKILL.md")

    async def scenario():  # type: ignore[no-untyped-def]
        shadow = await _shadow([(root, "temporary", 0), (alias, "temporary", 0)])
        try:
            assert len(shadow.catalog_snapshot.candidate_summaries) == 1
            assert len(shadow.catalog_snapshot.effective_entries) == 1
        finally:
            await shadow.dispose()
        shadow = await _shadow([(root, "temporary", 0), (other, "temporary", 0)])
        try:
            assert len(shadow.catalog_snapshot.candidate_summaries) == 2
            assert shadow.catalog_snapshot.merge_decisions[0].rejected
        finally:
            await shadow.dispose()

    asyncio.run(scenario())


def test_namespace_replacement_is_rejected_and_mint_permission_is_refusal(
    tmp_path: Path, monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    import loushang.harness.resources._catalog_native_source as native

    project = tmp_path / "project"
    root = project / ".agents/skills"
    _write_skill(root)
    outside = tmp_path / "outside"
    _write_skill(outside / "skills")
    original = native.capture_contained_directory_identity

    def swapped(base, relative):
        namespace = project / ".agents"
        namespace.rename(project / ".saved-agents")
        namespace.symlink_to(outside, target_is_directory=True)
        return original(base, relative)

    monkeypatch.setattr(native, "capture_contained_directory_identity", swapped)
    with pytest.raises(ValueError, match="without links"):
        native.mint_native_resource_root_handle(
            handle_id="race",
            root=root,
            source_class="project_local",
            root_kind="skills",
            admission_base=project,
        )
    (project / ".agents").unlink()
    (project / ".saved-agents").rename(project / ".agents")

    def denied(*args):
        raise PermissionError("mint denied")

    monkeypatch.setattr(native, "capture_contained_directory_identity", denied)
    handle = native.mint_native_resource_root_handle(
        handle_id="denied",
        root=root,
        source_class="project_local",
        root_kind="skills",
        admission_base=project,
    )
    assert handle._unavailable


@pytest.mark.parametrize("replacement", ["skill_to_directory", "directory_to_file"])
def test_observed_type_replacement_is_not_complete(
    tmp_path: Path, monkeypatch, replacement: str
) -> None:  # type: ignore[no-untyped-def]
    import asyncio

    import loushang.harness.resources._catalog_native_source as native

    root = tmp_path / "skills"
    _write_skill(root / "review")
    original = native._probe_metadata
    replaced = False

    def changed(path, **kwargs):
        nonlocal replaced
        target = (
            root / "review/SKILL.md"
            if replacement == "skill_to_directory"
            else root / "review"
        )
        if path == target and not replaced and kwargs.get("expected_present"):
            replaced = True
            if replacement == "skill_to_directory":
                target.unlink()
                target.mkdir()
            else:
                (target / "SKILL.md").unlink()
                target.rmdir()
                target.touch()
        return original(path, **kwargs)

    monkeypatch.setattr(native, "_probe_metadata", changed)

    async def scenario():  # type: ignore[no-untyped-def]
        with pytest.raises(native.NativeResourceSourceError):
            await _shadow([(root, "project_local", 0)])

    asyncio.run(scenario())


def test_candidate_warning_quota_is_global_and_policy_roundtrips(
    tmp_path: Path,
) -> None:
    import asyncio

    from loushang.harness.resources._skill_discovery_evidence import (
        source_skill_coverage,
    )

    root = tmp_path / "skills"
    for index in range(200):
        skill = root / f"skill-{index}"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(f"---\nname: skill-{index}\n---\nbody\n")

    async def scenario():  # type: ignore[no-untyped-def]
        shadow = await _shadow(
            [(root, "project_local", 0)], SkillDiscoveryPolicy(maximum_ignore_work=42)
        )
        try:
            assert (
                source_skill_coverage(shadow.source_snapshots[0])[
                    0
                ].policy.maximum_ignore_work
                == 42
            )
            assert len(shadow.catalog_snapshot.diagnostics) <= 130
            assert any(
                item.reason == "diagnostic_limit"
                for item in shadow.catalog_snapshot.diagnostics
            )
        finally:
            await shadow.dispose()

    asyncio.run(scenario())


@pytest.mark.parametrize("target_kind", ["child", "ignore", "action"])
def test_all_observed_filters_validate_before_skipping(
    tmp_path: Path, monkeypatch, target_kind: str
) -> None:  # type: ignore[no-untyped-def]
    import asyncio

    import loushang.harness.resources._catalog_native_source as native

    root = tmp_path / "skills"
    _write_skill(root / "review")
    if target_kind == "ignore":
        target = root / ".gitignore"
        target.write_text("ignored\n")
    elif target_kind == "action":
        target = root / "review/actions.json"
        target.write_text('{"actions":[]}')
    else:
        target = root / "review"
    original = native._verified_skill_metadata
    replaced = False

    def changed(path, **kwargs):
        nonlocal replaced
        if path == target and not replaced and path in kwargs["control"].observed:
            replaced = True
            if target_kind == "child":
                (target / "SKILL.md").unlink()
                target.rmdir()
                target.touch()
            else:
                target.unlink()
                target.mkdir()
        return original(path, **kwargs)

    monkeypatch.setattr(native, "_verified_skill_metadata", changed)

    async def scenario():  # type: ignore[no-untyped-def]
        with pytest.raises(
            native.NativeResourceSourceError, match="observed_entry_identity_changed"
        ):
            await _shadow([(root, "project_local", 0)])

    asyncio.run(scenario())


def test_portable_skill_namespace_rejects_reparse_points(
    tmp_path: Path, monkeypatch
) -> None:  # type: ignore[no-untyped-def]
    import os
    import stat
    from types import SimpleNamespace

    from loushang.harness.resources._safe_files import (
        capture_contained_directory_identity,
    )

    root = tmp_path / ".agents/skills"
    root.mkdir(parents=True)
    original = Path.lstat
    monkeypatch.setattr(os, "supports_dir_fd", set())
    monkeypatch.setattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400, raising=False)

    def reparse(path, *args, **kwargs):
        metadata = original(path, *args, **kwargs)
        if path == root.parent:
            return SimpleNamespace(
                st_mode=metadata.st_mode,
                st_dev=metadata.st_dev,
                st_ino=metadata.st_ino,
                st_file_attributes=0x400,
            )
        return metadata

    monkeypatch.setattr(Path, "lstat", reparse)
    with pytest.raises(ValueError, match="without links"):
        capture_contained_directory_identity(tmp_path, Path(".agents/skills"))


def test_same_directory_with_different_authorization_is_not_an_alias(
    tmp_path: Path,
) -> None:
    import asyncio

    from loushang.harness.resource_catalog.shadow import (
        run_first_party_resource_catalog_shadow,
    )
    from loushang.harness.resources._catalog_native_source import (
        mint_native_resource_root_handle,
    )

    root = tmp_path / "skills"
    _write_skill(root / "review")
    handles = tuple(
        mint_native_resource_root_handle(
            handle_id=f"grant-{index}",
            root=root,
            source_class="project_local",
            root_kind="skills",
            denied_roots=denied,
        )
        for index, denied in enumerate(((), (root / "secret",)))
    )

    async def scenario():  # type: ignore[no-untyped-def]
        shadow = await run_first_party_resource_catalog_shadow(
            product_id="coding",
            scope_id="skills:test",
            runtime_id="skills:authorization",
            product_policy_revision="skills-test",
            root_handles=handles,
            issued_at=10,
            expires_at=100,
            now=20,
            projection_cwd=root,
            skill_discovery_policy=SkillDiscoveryPolicy(),
        )
        try:
            assert len(shadow.catalog_snapshot.candidate_summaries) == 2
            assert shadow.catalog_snapshot.merge_decisions[0].rejected
        finally:
            await shadow.dispose()

    asyncio.run(scenario())
