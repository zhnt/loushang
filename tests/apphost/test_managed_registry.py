from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from loushang.apphost.managed import _database
from loushang.apphost.managed._database import DATABASE_NAME
from loushang.apphost.managed._files import ManagedStorageError
from loushang.apphost.managed.contracts import (
    ManagedContractError,
    ManagedNamespaceV1,
    ManagedServiceKeyV1,
)
from loushang.apphost.managed.registry import ManagedMuxReservationV1, ManagedRegistryV1
from loushang.apphost.managed.workspaces import WorkspaceRegistry
from loushang.apphost.workspace_registry import (
    HostWorkspaceRegistryPort,
    WorkspaceRegistrationError,
)

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux managed registry")


@pytest.fixture
def namespace(tmp_path):
    return ManagedNamespaceV1(str(tmp_path / "platform"), os.geteuid(), "a" * 32)


@pytest.fixture
def registry(tmp_path, namespace):
    owner = ManagedRegistryV1(tmp_path / "registry", namespace, create=True)
    try:
        yield owner
    finally:
        owner.close()


def intent(name="dev", operation="b" * 32, workspace="/workspace"):
    return ManagedMuxReservationV1(name, ManagedServiceKeyV1("coding", workspace), operation)


def test_missing_lookup_does_not_create_root(tmp_path, namespace):
    with pytest.raises(ManagedStorageError, match="not_found"):
        ManagedRegistryV1(tmp_path / "missing", namespace)
    assert not (tmp_path / "missing").exists()


def test_reopen_from_other_cwd_retains_global_intent(registry, tmp_path, namespace, monkeypatch):
    request = intent()
    assert registry.reserve_mux(request) == request
    registry.close()
    other = tmp_path / "other-workspace"
    other.mkdir()
    monkeypatch.chdir(other)
    reopened = ManagedRegistryV1(tmp_path / "registry", namespace)
    try:
        assert reopened.resolve("dev") == request
        assert reopened.list_muxes() == (request,)
        assert not hasattr(reopened.resolve("dev"), "pid")
    finally:
        reopened.close()


def test_darwin_registry_uses_the_verified_private_path(tmp_path, namespace, monkeypatch):
    root = tmp_path / "registry #1"
    monkeypatch.setattr(_database, "sys", SimpleNamespace(platform="darwin", exception=sys.exception))
    connect = sqlite3.connect

    def check_uri(target, **options):
        assert target.startswith((root / DATABASE_NAME).as_uri() + "?mode=")
        return connect(target, **options)

    monkeypatch.setattr(_database.sqlite3, "connect", check_uri)
    request = intent()
    registry = ManagedRegistryV1(root, namespace, create=True)
    try:
        assert registry.reserve_mux(request) == request
    finally:
        registry.close()
    reopened = ManagedRegistryV1(root, namespace)
    try:
        assert reopened.resolve(request.name) == request
    finally:
        reopened.close()


def test_reservations_reuse_service_but_not_names_or_operations(registry, tmp_path):
    first = intent()
    assert registry.reserve_mux(first) == first
    assert registry.reserve_mux(first) == first
    second = intent("review", "c" * 32)
    registry.reserve_mux(second)
    with pytest.raises(ManagedStorageError, match="conflict"):
        registry.reserve_mux(intent(operation="d" * 32))
    with pytest.raises(ManagedStorageError, match="conflict"):
        registry.reserve_mux(intent("other"))
    with pytest.raises(ManagedStorageError, match="conflict"):
        registry.reserve_mux(intent(workspace="/different"))
    with sqlite3.connect(tmp_path / "registry" / DATABASE_NAME) as connection:
        assert connection.execute("SELECT count(*) FROM services").fetchone() == (1,)
        assert connection.execute("SELECT count(*) FROM muxes").fetchone() == (2,)


def test_released_intent_is_retained_but_never_reactivated(registry):
    first = intent()
    registry.reserve_mux(first)
    # Storage-level fixture only: actual release requires manager closed CAS.
    with registry._database.transaction(write=True) as connection:
        connection.execute("INSERT INTO mux_authorities VALUES (?, ?, ?, ?, ?, ?)",
                           (first.operation_id, "c" * 32, "c" * 32, "d" * 64, "c" * 32, "mux-old"))
        connection.execute("DELETE FROM muxes WHERE operation_id=?", (first.operation_id,))
    assert registry.resolve(first.name) is None and not registry.list_muxes()
    for request in (first, intent("other")):
        with pytest.raises(ManagedStorageError, match="conflict"):
            registry.reserve_mux(request)
    second = intent(operation="e" * 32, workspace="/new-workspace")
    registry.reserve_mux(second)
    with pytest.raises(ManagedStorageError, match="conflict"):
        registry.reserve_mux(first)
    assert registry.resolve("dev") == second and registry.list_muxes() == (second,)
    with registry._database.transaction() as connection:
        assert connection.execute("SELECT count(*) FROM mux_intents").fetchone() == (2,)
        assert connection.execute("SELECT mux_space_id FROM mux_authorities WHERE operation_id=?",
                                  (first.operation_id,)).fetchone() == ("mux-old",)


def test_history_capacity_does_not_reopen_after_active_reference_is_released(registry, monkeypatch):
    first = intent()
    registry.reserve_mux(first)
    monkeypatch.setattr("loushang.apphost.managed.registry.MAX_MUXES", 1)
    assert registry.reserve_mux(first) == first  # Exact active retry at capacity.
    with registry._database.transaction(write=True) as connection:
        connection.execute("DELETE FROM muxes WHERE operation_id=?", (first.operation_id,))
    with pytest.raises(ManagedStorageError, match="capacity"):
        registry.reserve_mux(intent(operation="e" * 32, workspace="/new-workspace"))
    assert registry.list_muxes() == ()
    with registry._database.transaction() as connection:
        assert connection.execute("SELECT count(*) FROM mux_intents").fetchone() == (1,)
        assert connection.execute("SELECT count(*) FROM services").fetchone() == (1,)


@pytest.mark.parametrize("field", ["name", "service_id", "operation_id"])
def test_active_reference_must_match_full_historical_intent(registry, tmp_path, field):
    first, other = intent(), intent("other", "e" * 32, "/other")
    registry.reserve_mux(first)
    registry.reserve_mux(other)
    replacement = {"name": "renamed", "service_id": other.service.service_id, "operation_id": "f" * 32}[field]
    with sqlite3.connect(tmp_path / "registry" / DATABASE_NAME) as connection:
        connection.execute("PRAGMA foreign_keys=ON")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(f"UPDATE muxes SET {field}=? WHERE name=?", (replacement, first.name))
    # Deliberate disk corruption must be detected by public reads, not hidden by joins.
    with sqlite3.connect(tmp_path / "registry" / DATABASE_NAME) as connection:
        connection.execute(f"UPDATE muxes SET {field}=? WHERE name=?", (replacement, first.name))
    with pytest.raises(ManagedStorageError, match="invalid_record"):
        registry.list_muxes()


@pytest.mark.parametrize("version", [6, 7, 8, 9, 10, 11, 12, 13])
def test_previous_schema_is_rejected_without_migration(registry, tmp_path, namespace, version):
    registry.reserve_mux(intent())
    registry.close()
    path = tmp_path / "registry" / DATABASE_NAME
    with sqlite3.connect(path) as connection:
        connection.execute(f"PRAGMA user_version={version}")
    before = (path.read_bytes(), path.stat().st_mtime_ns)
    with pytest.raises(ManagedStorageError, match="invalid_record"):
        ManagedRegistryV1(path.parent, namespace, create=True)
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before


def test_pagination_is_bounded_and_case_sensitive(registry):
    for index, name in enumerate(("dev", "Dev", "review")):
        registry.reserve_mux(intent(name, f"{index:032x}"))
    assert [r.name for r in registry.list_muxes(limit=2)] == ["Dev", "dev"]
    assert [r.name for r in registry.list_muxes(after="dev", limit=2)] == ["review"]
    for invalid in (0, 65, True, "2"):
        with pytest.raises(ManagedContractError):
            registry.list_muxes(limit=invalid)


def test_private_files_and_read_only_queries(registry, tmp_path, namespace):
    registry.reserve_mux(intent())
    root = tmp_path / "registry"
    before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in root.iterdir()}
    observer = ManagedRegistryV1(root, namespace)
    try:
        assert observer.resolve("absent") is None
        assert observer.resolve("dev") == intent()
        observer.list_muxes()
    finally:
        observer.close()
    assert before == {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in root.iterdir()}
    assert set(before) == {"registry.lock", DATABASE_NAME}
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in root.iterdir())


def test_namespace_mismatch_and_unknown_schema_are_not_migrated(registry, tmp_path, namespace):
    root = tmp_path / "registry"
    other = ManagedNamespaceV1(namespace.platform_home, namespace.user_id, "c" * 32)
    with pytest.raises(ManagedStorageError, match="conflict"):
        ManagedRegistryV1(root, other)
    with sqlite3.connect(root / DATABASE_NAME) as connection:
        connection.execute("PRAGMA user_version=42")
    before = (root / DATABASE_NAME).read_bytes()
    with pytest.raises(ManagedStorageError, match="invalid_record"):
        ManagedRegistryV1(root, namespace, create=True)
    assert (root / DATABASE_NAME).read_bytes() == before


def test_deployment_nonce_is_persistent_and_cannot_be_rebound(tmp_path, namespace):
    root = tmp_path / "registry"
    owner = ManagedRegistryV1(root, namespace, create=True, exclusive_create=True,
                              deployment_id="d" * 32)
    try:
        assert owner._database.deployment_id == "d" * 32
        owner.reserve_mux(intent())
    finally:
        owner.close()
    before = {path.name: path.read_bytes() for path in root.iterdir()}
    reopened = ManagedRegistryV1(root, namespace, deployment_id="d" * 32)
    try:
        assert reopened.resolve("dev") == intent()
    finally:
        reopened.close()
    with pytest.raises(ManagedStorageError, match="conflict"):
        ManagedRegistryV1(root, namespace, deployment_id="e" * 32)
    assert before == {path.name: path.read_bytes() for path in root.iterdir()}


def test_exclusive_registry_creation_does_not_adopt_empty_directory(tmp_path, namespace):
    root = tmp_path / "registry"
    root.mkdir(mode=0o700)
    with pytest.raises(ManagedStorageError, match="conflict"):
        ManagedRegistryV1(root, namespace, create=True, exclusive_create=True)
    assert not tuple(root.iterdir())


def test_nonce_mutation_is_rejected_by_original_registry(registry, tmp_path):
    with sqlite3.connect(tmp_path / "registry" / DATABASE_NAME) as connection:
        connection.execute("UPDATE identity SET deployment=?", ("f" * 32,))
    with pytest.raises(ManagedStorageError, match="conflict"):
        registry.list_muxes()


@pytest.mark.parametrize("name", [DATABASE_NAME, "registry.lock"])
def test_open_registry_rejects_identical_bytes_with_new_file_identity(registry, tmp_path, name):
    target = tmp_path / "registry" / name
    replacement = tmp_path / "replacement"
    shutil.copy2(target, replacement)
    replacement.replace(target)
    before = target.read_bytes()
    with pytest.raises(ManagedStorageError, match="conflict"):
        registry.list_muxes()
    assert target.read_bytes() == before


@pytest.mark.parametrize("change", ["CREATE TABLE unknown (x)", "CREATE INDEX extra ON muxes(service_id)"])
def test_unexpected_schema_is_rejected(registry, tmp_path, change):
    with sqlite3.connect(tmp_path / "registry" / DATABASE_NAME) as connection:
        connection.execute(change)
    with pytest.raises(ManagedStorageError, match="invalid_record"):
        registry.list_muxes()


def test_unadmitted_sidecar_never_touched(registry, tmp_path):
    outside = tmp_path / "outside"
    outside.write_bytes(b"do not alter")
    (tmp_path / "registry" / (DATABASE_NAME + "-journal")).symlink_to(outside)
    with pytest.raises(ManagedStorageError):
        registry.reserve_mux(intent())
    assert outside.read_bytes() == b"do not alter"


def test_capacity_failure_keeps_existing_names_resolvable(registry, monkeypatch):
    registry.reserve_mux(intent())
    monkeypatch.setattr(os, "fstatvfs", lambda fd: SimpleNamespace(f_bavail=0, f_frsize=4096))
    assert registry.reserve_mux(intent()) == intent()
    with pytest.raises(ManagedStorageError, match="capacity"):
        registry.reserve_mux(intent("new", "c" * 32))
    assert registry.resolve("dev") == intent()
    assert registry.resolve("new") is None


def test_service_capacity_is_atomic(registry, monkeypatch, tmp_path):
    monkeypatch.setattr("loushang.apphost.managed.registry.MAX_SERVICES", 1)
    registry.reserve_mux(intent())
    with pytest.raises(ManagedStorageError, match="capacity"):
        registry.reserve_mux(intent("other", "c" * 32, "/other"))
    registry.reserve_mux(intent("same-service", "d" * 32))
    assert [r.name for r in registry.list_muxes()] == ["dev", "same-service"]


def test_native_transaction_rollback_preserves_database(registry):
    with pytest.raises(KeyboardInterrupt):
        with registry._database.transaction(write=True) as connection:
            connection.execute("INSERT INTO services VALUES (?, ?, ?, ?)",
                               ("orphan", "coding", "/orphan", "local-managed/v1"))
            raise KeyboardInterrupt
    with registry._database.transaction() as connection:
        assert connection.execute("SELECT count(*) FROM services").fetchone() == (0,)


@pytest.mark.parametrize("fail_after", ["mux_intents", "muxes"])
def test_process_exit_between_reservation_writes_does_not_leave_partial_intent(
    registry, tmp_path, namespace, fail_after,
):
    registry.reserve_mux(intent())
    script = """
import os, sqlite3, sys
from pathlib import Path
from loushang.apphost.managed.registry import ManagedRegistryV1, ManagedMuxReservationV1
from loushang.apphost.managed.contracts import ManagedNamespaceV1, ManagedServiceKeyV1
root, platform, stage = sys.argv[1:]
owner = ManagedRegistryV1(Path(root), ManagedNamespaceV1(platform, os.geteuid(), 'a'*32))
original = sqlite3.connect
class CrashAfterInsert(sqlite3.Connection):
    def execute(self, sql, parameters=()):
        result = super().execute(sql, parameters)
        if sql.startswith('INSERT INTO ' + stage + ' '):
            os._exit(23)
        return result
def connect(*args, **kwargs):
    return original(*args, factory=CrashAfterInsert, **kwargs)
sqlite3.connect = connect
owner.reserve_mux(ManagedMuxReservationV1('new', ManagedServiceKeyV1('coding', '/new'), 'c'*32))
os._exit(24)
"""
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[2] / "src"))
    root = tmp_path / "registry"
    process = subprocess.run([sys.executable, "-c", script, str(root), namespace.platform_home, fail_after],
                             env=env, capture_output=True, timeout=10)
    assert process.returncode == 23, process.stderr
    registry.close()
    # Explicit writable recovery, not an implicit mutation by discovery.
    recovered = ManagedRegistryV1(root, namespace, create=True)
    try:
        assert recovered.list_muxes() == (intent(),)
        with recovered._database.transaction() as connection:
            assert connection.execute("SELECT count(*) FROM services").fetchone() == (1,)
            assert connection.execute("SELECT count(*) FROM mux_intents").fetchone() == (1,)
            assert connection.execute("SELECT count(*) FROM muxes").fetchone() == (1,)
    finally:
        recovered.close()


def test_real_process_death_rolls_back_without_releasing_committed_name(registry, tmp_path, namespace):
    registry.reserve_mux(intent())
    for index in range(20):
        registry.reserve_mux(intent(f"seed-{index}", f"{index:032x}", "/" + str(index) + "x" * 1000))
    database = tmp_path / "registry" / DATABASE_NAME
    committed = database.read_bytes()
    script = """
import os, sys
from pathlib import Path
from loushang.apphost.managed.registry import ManagedRegistryV1
from loushang.apphost.managed.contracts import ManagedNamespaceV1
root = Path(sys.argv[1])
owner = ManagedRegistryV1(root, ManagedNamespaceV1(sys.argv[2], os.geteuid(), 'a'*32))
with owner._database.transaction(write=True) as connection:
    connection.execute('PRAGMA cache_size=1')
    connection.execute('PRAGMA cache_spill=1')
    connection.execute('DELETE FROM muxes')
    connection.execute('DELETE FROM mux_intents')
    connection.execute('DELETE FROM services')
    os._exit(23)
"""
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[2] / "src"))
    process = subprocess.run([sys.executable, "-c", script, str(tmp_path / "registry"),
                              namespace.platform_home], env=env, capture_output=True, timeout=10)
    assert process.returncode == 23, process.stderr
    journal = database.with_name(DATABASE_NAME + "-journal")
    journal_bytes = journal.read_bytes()
    assert len(journal_bytes) > 512
    assert journal_bytes[:8] != b"\0" * 8
    assert database.read_bytes() != committed  # Uncommitted pages really spilled.
    before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in database.parent.iterdir()}
    with pytest.raises(ManagedStorageError):
        ManagedRegistryV1(database.parent, namespace)
    with pytest.raises(ManagedStorageError):
        registry.resolve("dev")
    assert before == {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in database.parent.iterdir()}
    # An explicit writable owner can perform SQLite's journal recovery. A plain
    # lookup must not silently mutate a database that requires crash recovery.
    recovery = ManagedRegistryV1(tmp_path / "registry", namespace, create=True)
    try:
        assert recovery.resolve("dev") == intent()
        assert len(recovery.list_muxes()) == 21
        with recovery._database.transaction() as connection:
            assert connection.execute("SELECT count(*) FROM mux_intents").fetchone() == (21,)
        assert database.read_bytes() == committed
        assert not journal.exists()
    finally:
        recovery.close()


def test_real_process_contention_cannot_duplicate_name(registry, tmp_path, namespace):
    script = """
import os, sys
from pathlib import Path
from loushang.apphost.managed.registry import ManagedRegistryV1, ManagedMuxReservationV1
from loushang.apphost.managed.contracts import ManagedNamespaceV1, ManagedServiceKeyV1
from loushang.apphost.managed._files import ManagedStorageError
try:
    owner = ManagedRegistryV1(Path(sys.argv[1]), ManagedNamespaceV1(sys.argv[2], os.geteuid(), 'a'*32))
    try:
        owner.reserve_mux(ManagedMuxReservationV1('dev', ManagedServiceKeyV1('coding', '/workspace'), sys.argv[3]))
        print('reserved')
    finally:
        owner.close()
except ManagedStorageError as error:
    print(error.code)
"""
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[2] / "src"))
    with registry._database.transaction(write=True):
        child = subprocess.run([sys.executable, "-c", script, str(tmp_path / "registry"),
                                namespace.platform_home, "c" * 32], env=env,
                               capture_output=True, text=True, timeout=10)
        assert child.returncode == 0, child.stderr
        assert child.stdout.strip() == "busy"
    registry.reserve_mux(intent())
    child = subprocess.run([sys.executable, "-c", script, str(tmp_path / "registry"),
                            namespace.platform_home, "c" * 32], env=env,
                           capture_output=True, text=True, timeout=10)
    assert child.returncode == 0, child.stderr
    assert child.stdout.strip() == "conflict"
    assert registry.list_muxes() == (intent(),)


def test_failed_connection_close_retains_cleanup_owner(registry, monkeypatch):
    original_connect = sqlite3.connect
    fail = True

    class FailingClose(sqlite3.Connection):
        def close(self):
            if fail:
                raise sqlite3.OperationalError("private cleanup details")
            super().close()

    def connect(*args, **kwargs):
        return original_connect(*args, factory=FailingClose, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", connect)
    with pytest.raises(ManagedStorageError, match="unavailable"):
        registry.resolve("dev")
    assert registry.cleanup_pending
    with pytest.raises(ManagedStorageError, match="busy"):
        registry.resolve("dev")
    with pytest.raises(ManagedStorageError, match="unavailable"):
        registry.close()
    assert registry.cleanup_pending
    fail = False
    registry.close()
    assert not registry.cleanup_pending


def test_concurrent_close_cannot_lose_new_connection_debt(registry, monkeypatch):
    original_connect = sqlite3.connect
    directory = registry._database._directory
    original_mutex = directory._mutex
    holding = threading.Event()
    release = threading.Event()
    close_waiting = threading.Event()
    fail_close = True
    failures = []

    class TrackedMutex:
        def acquire(self, *args, **kwargs):
            if threading.current_thread().name == "registry-closer":
                close_waiting.set()
            return original_mutex.acquire(*args, **kwargs)

        def release(self):
            original_mutex.release()

        def __enter__(self):
            if threading.current_thread().name == "registry-closer":
                close_waiting.set()
            original_mutex.acquire()
            return self

        def __exit__(self, *args):
            original_mutex.release()

    class FailingClose(sqlite3.Connection):
        def close(self):
            if fail_close:
                raise sqlite3.OperationalError("injected cleanup failure")
            super().close()

    def connect(*args, **kwargs):
        return original_connect(*args, factory=FailingClose, **kwargs)

    def transact():
        try:
            with registry._database.transaction():
                holding.set()
                assert release.wait(10)
        except BaseException as error:
            failures.append(error)

    def close():
        try:
            registry.close()
        except BaseException as error:
            failures.append(error)

    monkeypatch.setattr(sqlite3, "connect", connect)
    monkeypatch.setattr(directory, "_mutex", TrackedMutex())
    transaction = threading.Thread(target=transact)
    closer = threading.Thread(target=close, name="registry-closer")
    transaction.start()
    try:
        assert holding.wait(10)
        closer.start()
        assert close_waiting.wait(10)
    finally:
        release.set()
        transaction.join(10)
        if closer.ident is not None:
            closer.join(10)
    assert not transaction.is_alive() and not closer.is_alive()
    assert len(failures) == 2
    assert all(isinstance(error, ManagedStorageError) for error in failures)
    assert registry.cleanup_pending
    assert directory._fd is not None
    fail_close = False
    registry.close()  # Different thread from creation: still serialized and valid.
    assert not registry.cleanup_pending


@pytest.mark.parametrize("fail_after", ["mux_intents", "muxes"])
def test_name_insert_failure_rolls_back_new_service_too(registry, monkeypatch, fail_after):
    original_connect = sqlite3.connect

    class FailMuxInsert(sqlite3.Connection):
        def execute(self, sql, parameters=()):
            result = super().execute(sql, parameters)
            if sql.startswith(f"INSERT INTO {fail_after} "):
                raise sqlite3.OperationalError("injected insertion failure")
            return result

    def connect(*args, **kwargs):
        return original_connect(*args, factory=FailMuxInsert, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(sqlite3, "connect", connect)
        with pytest.raises(ManagedStorageError, match="unavailable"):
            registry.reserve_mux(intent())
    with registry._database.transaction() as connection:
        assert connection.execute("SELECT count(*) FROM services").fetchone() == (0,)
        assert connection.execute("SELECT count(*) FROM muxes").fetchone() == (0,)
        assert connection.execute("SELECT count(*) FROM mux_intents").fetchone() == (0,)


def test_corrupt_orphan_is_not_hidden_by_join(registry, tmp_path):
    with sqlite3.connect(tmp_path / "registry" / DATABASE_NAME) as connection:
        connection.execute("INSERT INTO muxes VALUES (?, ?, ?)", ("dev", "missing", "a" * 32))
    with pytest.raises(ManagedStorageError, match="invalid_record"):
        registry.resolve("dev")


def test_mux_capacity_failure_does_not_allocate_service(registry, monkeypatch):
    registry.reserve_mux(intent())
    monkeypatch.setattr("loushang.apphost.managed.registry.MAX_MUXES", 1)
    with pytest.raises(ManagedStorageError, match="capacity"):
        registry.reserve_mux(intent("other", "c" * 32, "/other"))
    with registry._database.transaction() as connection:
        assert connection.execute("SELECT count(*) FROM services").fetchone() == (1,)

def test_registry_is_host_owned_persistent_and_does_not_change_cwd(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(a, target_is_directory=True)
    before = Path.cwd()
    owner: HostWorkspaceRegistryPort = WorkspaceRegistry(tmp_path / "registry")
    try:
        owner.open()
        assert owner.list() == ()
        assert owner.register(str(alias)) == a
        owner.register(str(a))
        owner.register(str(b))
        assert owner.list() == (a, b)
        assert owner.select(str(alias)) == a
        with pytest.raises(ValueError):
            owner.register("relative")
        assert not list(a.iterdir()), "registration must not create Session or Runtime files"
        assert Path.cwd() == before
    finally:
        owner.close()
    reopened = WorkspaceRegistry(tmp_path / "registry")
    try:
        reopened.open()
        assert reopened.list() == (a, b)
        reopened.unregister(str(a))
        reopened.unregister(str(a))
        assert reopened.list() == (b,)
        with pytest.raises(ValueError, match="workspace_not_registered"):
            reopened.select(str(a))
    finally:
        reopened.close()


def test_registry_rejects_untrusted_store_permissions(tmp_path):
    root = tmp_path / "registry"
    root.mkdir(mode=0o777)
    root.chmod(0o777)
    owner = WorkspaceRegistry(root)
    try:
        with pytest.raises(Exception, match="managed_storage"):
            owner.open()
    finally:
        owner.close()


@pytest.mark.parametrize('document', ['{}', '["relative"]', '["/a", "/a"]', '["/b", "/a"]'])
def test_registry_refuses_corrupt_membership_instead_of_silently_starting_fresh(tmp_path, document):
    from loushang.apphost.managed._files import ManagedStorageError

    root = tmp_path / 'registry'
    owner = WorkspaceRegistry(root)
    try:
        owner.open()
        path = root / 'workspaces.json'
        path.write_text(document)
        path.chmod(0o600)
        with pytest.raises(ManagedStorageError, match='invalid_record'):
            owner.list()
    finally:
        owner.close()


def test_workspace_create_publishes_empty_directory_and_rejects_existing_target(tmp_path):
    owner = WorkspaceRegistry(tmp_path / "registry")
    target = tmp_path / "project"
    try:
        owner.open()
        assert owner.create(str(target)) == target
        assert owner.list() == (target,)
        assert owner.select(str(target)) == target
        assert list(target.iterdir()) == []
        sentinel = target / "keep"
        sentinel.write_text("original")
        with pytest.raises(FileExistsError):
            owner.create(str(target))
        assert sentinel.read_text() == "original"
    finally:
        owner.close()


def test_workspace_create_rejects_missing_and_linked_parents(tmp_path):
    owner = WorkspaceRegistry(tmp_path / "registry")
    alias = tmp_path / "alias"
    directory = tmp_path / "directory"
    directory.mkdir()
    alias.symlink_to(directory, target_is_directory=True)
    try:
        owner.open()
        with pytest.raises(FileNotFoundError):
            owner.create(str(tmp_path / "missing" / "leaf"))
        with pytest.raises(NotADirectoryError):
            owner.create(str(alias / "leaf"))
        with pytest.raises(ValueError):
            owner.create(str(directory / ".." / "leaf"))
        with pytest.raises(FileExistsError):
            owner.create(str(alias))
        with pytest.raises(ValueError):
            owner.create(str(tmp_path.anchor))
        with pytest.raises(ValueError):
            owner.create("relative")
        assert not (tmp_path / "missing").exists()
        assert not (tmp_path / "leaf").exists()
        assert list(directory.iterdir()) == []
        assert owner.list() == ()
    finally:
        owner.close()


def test_workspace_create_keeps_directory_when_registration_fails(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise ManagedStorageError("conflict")

    owner = WorkspaceRegistry(tmp_path / "registry")
    target = tmp_path / "project"
    try:
        owner.open()
        monkeypatch.setattr(owner, "_update", fail)
        with pytest.raises(WorkspaceRegistrationError):
            owner.create(str(target))
        assert target.is_dir() and list(target.iterdir()) == []
        assert owner.list() == ()
    finally:
        owner.close()



def test_workspace_create_does_not_register_a_directory_replaced_before_publication(tmp_path, monkeypatch):
    owner = WorkspaceRegistry(tmp_path / "registry")
    target = tmp_path / "project"
    original = tmp_path / "original"
    register = owner.register

    def replace_then_register(value, **kwargs):
        target.rename(original)
        target.mkdir()
        return register(value, **kwargs)

    try:
        owner.open()
        monkeypatch.setattr(owner, "register", replace_then_register)
        with pytest.raises(WorkspaceRegistrationError):
            owner.create(str(target))
        assert original.is_dir() and target.is_dir()
        assert owner.list() == ()
    finally:
        owner.close()
