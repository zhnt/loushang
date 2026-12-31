"""Frozen pre-A168 Source custody and installed Wheel artifact observations.

Explicit local probe, excluded from default discovery. Actual source/revision/
ZIP IO with controlled fault ports; cancellation is a port raise, not Task.cancel.
Canonical artifacts use frozen fingerprints, and the retained variants use bytes.
"""

import asyncio
import gzip
import json
import os
import shutil
import zipfile
from base64 import b64decode
from contextlib import closing, contextmanager
from functools import partial
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pytest

import loushang.harness.package_product._coding_wheel_sources as module
from loushang.coding.composition.bootstrap import create_agent_session, create_services
from loushang.coding.composition.product_capability_plugins import _SELECTED_REVISIONS
from loushang.coding.composition.sets import resolve_coding_composition_set
from loushang.coding.package import builtin_wheel as wheel
from loushang.coding.package.product_runtime import (
    _FRESH_BOOTSTRAP,
    CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    open_coding_fenced_product_application_owner,
)
from loushang.coding.session.manager import SessionManager
from loushang.harness.config.agent import ControlConfig, SettingsManager
from loushang.harness.package_product._coding_package_layout import (
    resolve_coding_plugin_lifecycle_state_layout,
)
from loushang.harness.package_product.product_runtime import (
    PackageProductRuntimeRequestV1,
)
from loushang.harness.resources.packages._wheel_archive import pack_distribution_wheel
from loushang.harness.resources.packages.product_legacy_source_wheel import (
    _reacquire_legacy_local_plugin_wheel,
)
from loushang.harness.resources.plugins.manifest import PluginManifestParser
from loushang.harness.resources.plugins.revisions import PluginRevisionStore
from loushang.harness.session.composition_evidence import (
    CODING_COMPOSITION_STARTUP_EVIDENCE,
)
from tests.coding.test_package_legacy_local_wheel import _evidence, _source

pytestmark = pytest.mark.skipif(
    os.name != "posix", reason="POSIX pre-A168 observations"
)

SOURCE_EXPECTED = (
    Path(__file__).parent / "fixtures" / "legacy_source_custody_v1.json.gz"
)
INSTALLED_EXPECTED = (
    Path(__file__).parent / "fixtures" / "installed_product_wheels_v1.json.gz"
)
CASES = (
    "ok",
    "executable",
    "root-git",
    "verify-1",
    "verify-2",
    "verify-3",
    "open",
    "read",
    "parse-file-set",
    "zip",
    "cancel",
    "constructor",
    "close-before",
    "close-after",
    "remove-before",
    "remove-after",
    "zip+close-before",
    "constructor+close-after",
    "verify-2+remove-before",
    "parse-file-set+close-before",
)


def exception_value(exc, root):
    if exc is None:
        return None
    return {
        "type": f"{type(exc).__module__}.{type(exc).__qualname__}",
        "message": str(exc).replace(str(root), "$CASE"),
        "notes": [
            str(note).replace(str(root), "$CASE")
            for note in getattr(exc, "__notes__", ())
        ],
        "cause": exception_value(exc.__cause__, root),
        "context": exception_value(exc.__context__, root),
        "suppress": exc.__suppress_context__,
    }


@pytest.mark.parametrize("scenario", CASES)
def test_reacquire(monkeypatch, tmp_path, scenario):
    flags = set(scenario.split("+"))
    source = _source(tmp_path)
    if scenario == "executable":
        (source / "resources/prompts/review.md").chmod(0o755)
    if scenario == "root-git":
        (source / ".git").mkdir()
        (source / ".git/ignored").write_text("ignored")
    digest, manifest_digest, lock = _evidence(tmp_path, source)
    old_package = tmp_path / "old-package"
    old_package.mkdir(mode=0o700)
    staging = tmp_path / "private-stage"
    staging.mkdir(mode=0o700)
    trace = []
    handles = []
    counts = {"verify": 0, "open": 0, "zip": 0}

    def fail(name):
        if name in flags:
            raise RuntimeError(f"controlled {name} failure")

    real_publish = PluginRevisionStore.publish

    class Handle:
        def __init__(self, inner):
            self.inner = inner

        def __getattr__(self, name):
            return getattr(self.inner, name)

        def verify(self):
            counts["verify"] += 1
            trace.append(["verify", counts["verify"]])
            fail(f"verify-{counts['verify']}")
            self.inner.verify()

        @contextmanager
        def open_file(self, relative):
            counts["open"] += 1
            trace.append(["open", relative])
            fail("open")
            with self.inner.open_file(relative) as stream:

                class Stream:
                    def read(self, limit):
                        trace.append(["read", relative, limit])
                        fail("read")
                        return stream.read(limit)

                yield Stream()

        def close(self):
            trace.append(["close", self.inner.closed])
            fail("close-before")
            self.inner.close()
            fail("close-after")

    def publish(store, package):
        trace.append(
            [
                "publish",
                str(store.root)
                .replace(str(tmp_path), "$CASE")
                .replace(next((p.name for p in staging.iterdir()), "!none"), "$STAGE"),
            ]
        )
        published = real_publish(store, package)
        handles.append(published.revision_handle)
        object.__setattr__(
            published, "revision_handle", Handle(published.revision_handle)
        )
        return published

    monkeypatch.setattr(PluginRevisionStore, "publish", publish)
    real_parse = PluginManifestParser.parse_file_set

    def parse(parser, files, **kwargs):
        trace.append(["parse-file-set", kwargs["manifest_logical_path"], sorted(files)])
        fail("parse-file-set")
        return real_parse(parser, files, **kwargs)

    monkeypatch.setattr(PluginManifestParser, "parse_file_set", parse)
    real_write = zipfile.ZipFile.writestr

    def write(archive, member, body):
        counts["zip"] += 1
        trace.append(["zip", member.filename, member.external_attr, len(body)])
        if "cancel" in flags:
            raise asyncio.CancelledError("controlled cancellation")
        fail("zip")
        return real_write(archive, member, body)

    monkeypatch.setattr(zipfile.ZipFile, "writestr", write)
    real_remove = shutil.rmtree

    def remove(path, *args, **kwargs):
        if Path(path).name.startswith("legacy-local-source-"):
            trace.append(["remove", Path(path).exists()])
            fail("remove-before")
            result = real_remove(path, *args, **kwargs)
            fail("remove-after")
            return result
        return real_remove(path, *args, **kwargs)

    monkeypatch.setattr(shutil, "rmtree", remove)
    real_candidate = module.CodingLegacyLocalWheelCandidateV1

    def candidate(*args, **kwargs):
        trace.append(
            [
                "constructor",
                [handle.closed for handle in handles],
                bool(list(staging.iterdir())),
            ]
        )
        fail("constructor")
        return real_candidate(*args, **kwargs)

    monkeypatch.setattr(module, "CodingLegacyLocalWheelCandidateV1", candidate)
    reacquire = getattr(module, "reacquire_coding_legacy_local_plugin_wheel", None)
    if reacquire is None:
        reacquire = partial(_reacquire_legacy_local_plugin_wheel, record_type=candidate)
    try:
        try:
            result = reacquire(
                source,
                legacy_package_root=old_package,
                staging_parent=staging,
                plugin_id="review-pack",
                expected_source_identity=f"local:{source}",
                expected_content_digest=digest,
                expected_manifest_digest=manifest_digest,
                expected_dependency_lock=lock,
            )
            value = {
                key: getattr(result, key)
                for key in result.__dataclass_fields__
                if key != "wheel_bytes"
            }
            value["original_source_identity"] = value[
                "original_source_identity"
            ].replace(str(tmp_path), "$CASE")
            value["wheel_size"] = len(result.wheel_bytes)
            assert sha256(result.wheel_bytes).hexdigest() == value["artifact_digest"]
            observed = {"result": value, "error": None}
        except BaseException as exc:
            observed = {"result": None, "error": exception_value(exc, tmp_path)}
        observed.update(
            trace=trace,
            handles_closed=[h.closed for h in handles],
            stage_exists=bool(list(staging.iterdir())),
        )
        if scenario in {"ok", "executable", "root-git"}:
            assert observed["error"] is None, observed
            assert counts["verify"] == 3 and counts["open"] == 2 and counts["zip"] == 5
            assert observed["handles_closed"] == [True] and not observed["stage_exists"]
        else:
            assert observed["error"] is not None, observed
        expected = json.loads(gzip.decompress(SOURCE_EXPECTED.read_bytes()))
        assert observed == expected[scenario]
    finally:
        # Own injected pre-close/pre-remove failures can leave resources; settle after observation.
        for handle in handles:
            handle.close()
        for path in staging.iterdir():
            real_remove(path)


IDS = ("coding.base", *sorted(wheel._CAPABILITY_SPECS))


@pytest.mark.parametrize("plugin_id", IDS)
def test_installed_wheel(plugin_id):
    body = (
        wheel.build_coding_base_product_wheel()
        if plugin_id == "coding.base"
        else wheel.build_coding_capability_product_wheel(plugin_id)
    )
    expected = json.loads(gzip.decompress(INSTALLED_EXPECTED.read_bytes()))
    if plugin_id == "coding.base":
        assert {"bytes": len(body), "sha256": sha256(body).hexdigest()} == expected[plugin_id]
    else:
        assert body == b64decode(expected["retained_provider_wheels"][plugin_id])


def _windows_provider_wheel(plugin_id: str, body: bytes) -> bytes:
    """Rebuild a frozen LF Wheel as shipped from a Windows CRLF checkout."""
    inventory = wheel._INSTALLED_WHEELS
    spec = inventory.capabilities[plugin_id]
    with zipfile.ZipFile(BytesIO(body)) as archive:
        # Only checked-out files change. Regenerate RECORD from the resulting bytes.
        files = {
            name: archive.read(name).replace(b"\n", b"\r\n")
            for name in archive.namelist() if name.startswith(f"{spec.package_name}/")
        }
    return pack_distribution_wheel(
        files, dist_info=spec.dist_info, distribution=spec.distribution_name,
        version=spec.version, metadata_version=inventory.recipe.metadata_version,
        metadata_encoding="utf-8", wheel_metadata=inventory.recipe.wheel_metadata,
    )


@pytest.mark.parametrize("crlf", (False, True), ids=("lf", "crlf"))
@pytest.mark.parametrize("variant", ("original_provider_wheels", "retained_provider_wheels"))
def test_fenced_product_reopens_retained_provider_wheels(tmp_path, monkeypatch, variant, crlf):
    monkeypatch.setenv("LOUSHANG_HOME", str(tmp_path / "home"))
    saved = json.loads(gzip.decompress(INSTALLED_EXPECTED.read_bytes()))
    retained = {
        plugin_id: b64decode(body)
        for plugin_id, body in saved[variant].items()
    }
    if crlf:
        retained = {key: _windows_provider_wheel(key, body) for key, body in retained.items()}
    workspace = tmp_path / "workspace"
    workspace.mkdir(mode=0o700)
    layout = resolve_coding_plugin_lifecycle_state_layout(workspace)
    settings = SettingsManager(
        global_settings_path=tmp_path / "global.json",
        project_settings_path=workspace / ".loushang" / "settings.json",
    )
    runtime = {
        "workspace": workspace,
        "runtime_version": "2.0.0",
        "runtime_protocol_epoch": CODING_PACKAGE_PRODUCT_RUNTIME_PROTOCOL_EPOCH,
    }
    canonical = wheel._INSTALLED_WHEELS.files.build_installed_wheel

    def build_retained(spec, *, recipe):
        if spec.plugin_id in retained:
            return retained[spec.plugin_id]
        return canonical(spec, recipe=recipe)

    with monkeypatch.context() as seed:
        seed.setattr(wheel._INSTALLED_WHEELS.files, "build_installed_wheel", build_retained)
        _FRESH_BOOTSTRAP.first_cutover(
            layout, settings, namespace_id="8" * 64, **runtime,
            windows_candidate=False,
        )
        with closing(open_coding_fenced_product_application_owner(layout, **runtime)) as app:
            product = app.runtime_owner.product_owner
            source_root = product.policy.source_root
            before = product.desired_state.snapshot()

    inventory = wheel._INSTALLED_WHEELS
    for spec, artifact in inventory.access_capabilities(source_root, inventory.files.inspect_posix):
        assert artifact.path.read_bytes() == retained[spec.plugin_id]
        assert artifact.byte_count == len(retained[spec.plugin_id])
        assert artifact.artifact_digest == sha256(retained[spec.plugin_id]).hexdigest()
    with closing(open_coding_fenced_product_application_owner(layout, **runtime)) as app:
        product = app.runtime_owner.product_owner
        assert product.desired_state.snapshot() == before
        assert {
            binding.plugin_id: binding.artifact_digest
            for binding in product.policy.bindings
            if binding.plugin_id in retained
        } == {plugin_id: sha256(body).hexdigest() for plugin_id, body in retained.items()}
        manager = asyncio.run(
            SessionManager.new(
                session_dir=tmp_path / "sessions", cwd=str(workspace), persist=False
            )
        )
        session_binding = app.factory_for_session(manager).create(
            PackageProductRuntimeRequestV1(
                product_id="coding",
                session_id=manager.get_header().conversation_id,
                cwd=str(workspace),
            )
        )
        try:
            active = session_binding.activate()
            for plugin_id in retained:
                selected = active.capture_selected_plugin_manifest_for(
                    plugin_id, max_files=64, max_total_bytes=1024 * 1024
                )
                assert selected.verified_manifest().name == plugin_id
            with closing(_SELECTED_REVISIONS.open_composition(
                active, ("coding.arch.default", "coding.lsp.default"), include_base=True,
            )) as resolution:
                assert {
                    package.manifest.name: package.revision_handle.content_digest
                    for package in resolution.packages
                    if package.manifest.name in retained
                } == {plugin_id: sha256(body).hexdigest() for plugin_id, body in retained.items()}
        finally:
            session_binding.dispose_runtime()

        async def prepare_session() -> None:
            manager = await SessionManager.new(
                session_dir=tmp_path / "startup", cwd=str(workspace), persist=True
            )
            session = create_agent_session(
                session_manager=manager,
                composition_set="coding-architecture",
                package_product_runtime_factory=app.factory_for_session(manager),
                services=create_services(
                    settings_manager=SettingsManager(
                        ControlConfig(
                            capabilities={"coding.arch": "always", "coding.lsp": "always"}
                        )
                    )
                ),
            )
            try:
                await session.prepare_model_call_runtime()
                startup = CODING_COMPOSITION_STARTUP_EVIDENCE.read_current_receipt(manager.get_entries(), resolve=resolve_coding_composition_set)
                assert startup is not None
                assert {item["pluginId"] for item in startup["selectedRevisions"]} == set(IDS)
            finally:
                await session.dispose()

        asyncio.run(prepare_session())

    body = retained["coding.arch.default"]
    path = source_root / "coding_arch_default-1-py3-none-any.whl"
    tampered = bytes([body[0] ^ 1]) + body[1:]
    path.write_bytes(tampered)
    with pytest.raises(ValueError, match="Coding Capability Product Wheel changed on disk"):
        open_coding_fenced_product_application_owner(layout, **runtime)
    assert path.read_bytes() == tampered
