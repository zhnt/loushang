"""Product-neutral Git metadata and read-only workspace inventory observation."""

from __future__ import annotations

import os
import re
import stat
import subprocess
import tempfile
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from loushang.harness.workspace.inspection import (
    WORKSPACE_CHANGE_LIMIT,
    WORKSPACE_PATCH_MAX_BYTES,
    read_workspace_preview_text,
    workspace_change_name_fits,
    workspace_digest,
)


@dataclass(frozen=True)
class CommandResult:
    ok: bool
    stdout: str = ""


@dataclass(frozen=True)
class GitPaths:
    repo_dir: Path
    common_git_dir: Path
    head_path: Path


CommandRunner = Callable[..., CommandResult]


def iter_git_numstat(output: str) -> Iterator[tuple[str, str, str] | None]:
    """Parse NUL-delimited, no-rename rows and expose malformed records."""
    for row in output.split("\0"):
        if row:
            fields = row.split("\t", 2)
            yield (fields[0], fields[1], fields[2]) if len(fields) == 3 else None


def get_git_branch(
    cwd: str | Path,
    *,
    runner: CommandRunner | None = None,
) -> str | None:
    git_paths = find_git_paths(cwd)
    if git_paths is None:
        return None
    try:
        content = git_paths.head_path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if content.startswith("ref: refs/heads/"):
        branch = content.removeprefix("ref: refs/heads/")
        if branch == ".invalid":
            return (
                _resolve_branch_with_git(git_paths.repo_dir, runner=runner)
                or "detached"
            )
        return branch
    return "detached"


def find_git_paths(cwd: str | Path) -> GitPaths | None:
    current = Path(cwd).resolve()
    while True:
        git_path = current / ".git"
        if git_path.exists():
            paths = _paths_from_git_path(current, git_path)
            if paths is not None:
                return paths
        parent = current.parent
        if parent == current:
            return None
        current = parent


def _paths_from_git_path(repo_dir: Path, git_path: Path) -> GitPaths | None:
    try:
        if git_path.is_file():
            content = git_path.read_text(encoding="utf-8").strip()
            if not content.startswith("gitdir: "):
                return None
            git_dir = (repo_dir / content[8:].strip()).resolve()
            head_path = git_dir / "HEAD"
            if not head_path.exists():
                return None
            common_dir_path = git_dir / "commondir"
            common_git_dir = (
                (
                    git_dir / common_dir_path.read_text(encoding="utf-8").strip()
                ).resolve()
                if common_dir_path.exists()
                else git_dir
            )
            return GitPaths(
                repo_dir=repo_dir,
                common_git_dir=common_git_dir,
                head_path=head_path,
            )
        if git_path.is_dir():
            head_path = git_path / "HEAD"
            if not head_path.exists():
                return None
            return GitPaths(
                repo_dir=repo_dir,
                common_git_dir=git_path,
                head_path=head_path,
            )
    except OSError:
        return None
    return None


def attached_process_read_roots(roots: tuple[Path, ...]) -> tuple[Path, ...]:
    """Include only reciprocal linked-worktree metadata for attached process reads."""
    readable = list(roots)
    for root in roots:
        pointer = root / ".git"
        try:
            marker = read_workspace_preview_text(pointer).strip()
            if not marker.startswith("gitdir: "):
                continue
            admin = (root / marker[8:]).resolve(strict=True)
            common = admin.parent.parent
            # A checkout can supply its own .git file. Never grant the target
            # unless the repository also registered this exact checkout.
            if common.name != ".git" or admin.parent.name != "worktrees":
                continue
            shared = read_workspace_preview_text(admin / "commondir").strip()
            backlink = read_workspace_preview_text(admin / "gitdir").strip()
            if not shared or (admin / shared).resolve(strict=True) != common:
                continue
            if not backlink or (admin / backlink).resolve(strict=True) != pointer:
                continue
            if (admin / "HEAD").is_file() and common not in readable:
                readable.append(common)
        except (OSError, ValueError, RuntimeError):
            # A missing or malformed registration never disables the workspace.
            continue
    return tuple(readable)


def git_workspace_access_roots(
    workspace_root: Path, writable: bool
) -> tuple[tuple[Path, ...], tuple[Path, ...]]:
    """Return workspace roots plus the repository and its Git metadata roots."""
    readable = [workspace_root]
    writable_roots = [workspace_root] if writable else []
    git_paths = find_git_paths(workspace_root)
    if git_paths is not None:
        _append_uncovered_root(readable, git_paths.repo_dir)
        for metadata_root in (git_paths.common_git_dir, git_paths.head_path.parent):
            _append_uncovered_root(readable, metadata_root)
            if writable:
                _append_uncovered_root(writable_roots, metadata_root)
    return tuple(readable), tuple(writable_roots)


def _append_uncovered_root(roots: list[Path], candidate: Path) -> None:
    candidate = candidate.resolve(strict=False)
    if any(
        candidate == existing or candidate.is_relative_to(existing)
        for existing in roots
    ):
        return
    roots[:] = [
        existing
        for existing in roots
        if not existing.is_relative_to(candidate)
    ]
    roots.append(candidate)


def list_git_worktree_paths(
    cwd: str | Path,
    *,
    runner: CommandRunner | None = None,
) -> tuple[Path, ...]:
    """List canonical worktree roots for the repository containing ``cwd``."""

    git_paths = find_git_paths(cwd)
    if git_paths is None:
        return ()
    command_runner = _run_command if runner is None else runner
    result = command_runner(
        "git",
        ("--no-optional-locks", "worktree", "list", "--porcelain"),
        cwd=git_paths.repo_dir,
    )
    if not result.ok:
        return (git_paths.repo_dir,)
    roots: list[Path] = []
    for line in result.stdout.splitlines():
        if not line.startswith("worktree "):
            continue
        root = Path(line.removeprefix("worktree ").strip()).resolve(strict=False)
        if root not in roots:
            roots.append(root)
    return tuple(roots) or (git_paths.repo_dir,)


def _resolve_branch_with_git(
    repo_dir: Path,
    *,
    runner: CommandRunner | None = None,
) -> str | None:
    command_runner = _run_command if runner is None else runner
    result = command_runner(
        "git",
        ("--no-optional-locks", "symbolic-ref", "--quiet", "--short", "HEAD"),
        cwd=repo_dir,
    )
    branch = result.stdout.strip() if result.ok else ""
    return branch or None


def _run_command(
    command: str,
    args: tuple[str, ...],
    *,
    cwd: Path,
) -> CommandResult:
    try:
        result = subprocess.run(
            [command, *args],
            cwd=cwd,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except OSError:
        return CommandResult(ok=False)
    return CommandResult(ok=result.returncode == 0, stdout=result.stdout)


def observe_plain_workspace_inventory(
    root: Path,
    *,
    max_depth: int,
    max_entries: int,
    max_file_bytes: int,
    max_bytes: int,
    limit_label: str,
    error_type: type[Exception],
    required_file: str | None = None,
) -> dict[str, object]:
    """Observe every file and directory in order, refusing links and special entries."""
    result: dict[str, object] = {}
    total = 0

    def visit(parent: Path, depth: int) -> None:
        nonlocal total
        if depth > max_depth:
            raise error_type(f"project nesting exceeds {limit_label}")
        with os.scandir(parent) as entries:
            for entry in sorted(entries, key=lambda item: item.name):
                if len(result) >= max_entries:
                    raise error_type(f"project inventory exceeds {limit_label}")
                path = Path(entry.path)
                relative = path.relative_to(root).as_posix()
                info = entry.stat(follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    result[relative] = {"type": "directory"}
                    visit(path, depth + 1)
                elif stat.S_ISREG(info.st_mode):
                    if info.st_size > max_file_bytes:
                        raise error_type(f"project file exceeds {limit_label}")
                    content = path.read_bytes()
                    total += len(content)
                    if total > max_bytes:
                        raise error_type(f"project bytes exceed {limit_label}")
                    result[relative] = {
                        "type": "file",
                        "bytes": len(content),
                        "sha256": workspace_digest(content),
                    }
                else:
                    raise error_type(f"unsupported project entry: {relative}")

    visit(root, 0)
    if required_file is not None:
        entry = result.get(required_file)
        if not isinstance(entry, dict) or entry.get("type") != "file":
            raise error_type(f"{required_file} must be a regular file")
    return result


def observe_workspace_inventory(
    root: Path,
    *,
    max_files: int,
    max_bytes: int,
    ignored_directories: frozenset[str],
    error_type: type[Exception],
    submodule_error: str,
    file_limit_error: str,
    external_link_error: str,
    byte_limit_error: str,
) -> dict[str, str]:
    """Observe bounded staged Git names or an ordered fallback tree, read-only.

    Git launch/timeout errors propagate. A nonzero Git result alone falls back;
    this is an observation, with the original path-based races, not a snapshot.
    """
    query = subprocess.run(
        [
            "git",
            "-c",
            "core.fsmonitor=false",
            "ls-files",
            "-z",
            "--stage",
            "--cached",
            "--others",
            "--exclude-standard",
        ],
        cwd=root,
        capture_output=True,
        timeout=2,
    )
    names: list[str]
    if query.returncode == 0:
        selected_names: set[str] = set()
        for entry in query.stdout.split(b"\0"):
            if not entry:
                continue
            header, separator, raw_name = entry.partition(b"\t")
            if separator and re.fullmatch(rb"[0-7]{6} [0-9a-f]{40,64} [0-3]", header):
                if header.startswith(b"160000 "):
                    raise error_type(submodule_error)
                selected_names.add(os.fsdecode(raw_name))
            else:
                selected_names.add(os.fsdecode(entry))
        names = sorted(selected_names)
    else:
        names = []
        for parent, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [d for d in dirs if d not in ignored_directories]
            names.extend(
                (Path(parent) / name).relative_to(root).as_posix() for name in files
            )
            if len(names) > max_files:
                raise error_type(file_limit_error)
    if len(names) > max_files:
        raise error_type(file_limit_error)
    return _observe_inventory_names(
        root, names, max_bytes=max_bytes, error_type=error_type,
        external_link_error=external_link_error, byte_limit_error=byte_limit_error,
    )


def _observe_inventory_names(
    root: Path,
    names: Iterable[str],
    *,
    max_bytes: int | None = None,
    error_type: type[Exception] = ValueError,
    external_link_error: str | None = None,
    byte_limit_error: str = "workspace inventory exceeds its byte budget",
) -> dict[str, str]:
    result, size = {}, 0
    for name in names:
        path = root / name
        if external_link_error is not None and not path.resolve().is_relative_to(root):
            raise error_type(external_link_error)
        if path.is_symlink():
            result[name] = "symlink:" + os.readlink(path)
        elif path.is_file():
            if max_bytes is not None:
                size += path.stat().st_size
                if size > max_bytes:
                    raise error_type(byte_limit_error)
            result[name] = workspace_digest(path.read_bytes())
        else:
            result[name] = "missing"
    return result


def observe_git_inventory(root: Path) -> dict[str, str]:
    """Include tracked and nonignored new files, preserving symlink identity."""
    names = (
        subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=root,
        )
        .decode()
        .split("\0")
    )
    return _observe_inventory_names(root, sorted(set(names) - {""}))


def _git(root: Path, deadline: float, *args: str) -> str | None:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return None
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    try:
        with tempfile.TemporaryFile() as output:
            subprocess.run(
                ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(root), *args],
                stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.DEVNULL,
                timeout=min(3, remaining), check=True, env=env,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            output.seek(0)
            data = output.read(256 * 1024 + 1)
    except (OSError, subprocess.SubprocessError):
        return None
    return data.decode("utf-8", errors="replace") if len(data) <= 256 * 1024 else None


def inspect_git_workspace(root: Path) -> dict[str, Any]:
    """Read bounded staged, unstaged and untracked changes in an admitted workspace."""
    report: dict[str, Any] = {"git": None, "changes": [], "limited": False}
    deadline = time.monotonic() + 5

    def git_branch_runner(_command: str, args: tuple[str, ...], *, cwd: Path) -> CommandResult:
        result = _git(cwd, deadline, *args)
        return CommandResult(result is not None, result or "")

    try:
        location = find_git_paths(root)
        if location is None:
            return report
        branch = get_git_branch(root, runner=git_branch_runner)
    except (OSError, UnicodeError, RuntimeError):
        report["limited"] = True
        return report
    report["git"] = {
        "root": str(location.repo_dir)[:4096],
        "branch": (branch or "")[:512] if branch != "detached" else "",
        "commit": (_git(root, deadline, "rev-parse", "--verify", "HEAD") or "").strip()[:64],
        "worktree": location.repo_dir.name[:256] if location.head_path.parent != location.common_git_dir else "",
    }
    for kind, args in (("staged", ("--cached",)), ("unstaged", ())):
        stats = _git(root, deadline, "diff", *args, "--no-ext-diff", "--no-textconv", "--no-renames", "--relative", "--numstat", "-z", "--", ".")
        if stats is None:
            report["limited"] = True
            continue
        for row in iter_git_numstat(stats):
            if row is None:
                report["limited"] = True
                continue
            added, removed, path = row
            _add_change(report, path, kind, added, removed)
        diff = _git(root, deadline, "diff", *args, "--no-ext-diff", "--no-textconv",
                    "--no-renames", "--relative", "--no-color", "--", ".")
        if diff is None:
            report["limited"] = True
        elif diff:
            patch = diff.encode()
            report[kind + "Diff"] = patch[:WORKSPACE_PATCH_MAX_BYTES].decode(errors="ignore")
            report["limited"] |= len(patch) > WORKSPACE_PATCH_MAX_BYTES
    untracked = _git(root, deadline, "ls-files", "--others", "--exclude-standard", "-z", "--", ".")
    if untracked is None:
        report["limited"] = True
    for path in (untracked or "").split("\0"):
        if not path:
            continue
        if len(report["changes"]) >= WORKSPACE_CHANGE_LIMIT:
            report["limited"] = True
            break
        candidate = root / path
        try:
            text = read_workspace_preview_text(candidate) if candidate.resolve().is_relative_to(root) else ""
        except (OSError, RuntimeError):
            text = ""
        _add_change(report, path, "untracked", str(len(text.splitlines())) if text else "-", "0")
    return report


def _add_change(report: dict[str, Any], path: str, kind: str, added: str, removed: str) -> None:
    if len(report["changes"]) >= WORKSPACE_CHANGE_LIMIT or not workspace_change_name_fits(path):
        report["limited"] = True
        return
    report["changes"].append({"path": path, "kind": kind,
                              "added": int(added) if added.isdecimal() else None,
                              "removed": int(removed) if removed.isdecimal() else None})


__all__ = [
    "CommandResult",
    "GitPaths",
    "find_git_paths",
    "get_git_branch",
    "attached_process_read_roots",
    "git_workspace_access_roots",
    "inspect_git_workspace",
    "list_git_worktree_paths",
    "observe_git_inventory",
    "observe_workspace_inventory",
    "read_workspace_preview_text",
]
