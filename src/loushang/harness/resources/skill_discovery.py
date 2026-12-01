"""Product-neutral Skill roots, bounded policy, and body-free discovery reports."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from loushang.harness.resources._catalog_records import fingerprint_catalog_value


@dataclass(frozen=True, slots=True)
class SkillDiscoveryPolicy:
    max_depth: int = 6
    maximum_entries: int = 4096
    maximum_bytes: int = 8 * 1024 * 1024
    maximum_ignore_work: int = 65536

    def __post_init__(self) -> None:
        if type(self.max_depth) is not int:
            raise TypeError("skills.discovery.max_depth must be an integer")
        if not 0 <= self.max_depth <= 32:
            raise ValueError("skills.discovery.max_depth must be between 0 and 32")
        for value in (
            self.maximum_entries,
            self.maximum_bytes,
            self.maximum_ignore_work,
        ):
            if type(value) is not int or value < 1:
                raise ValueError("Skill discovery budgets must be positive integers")

    def to_payload(self) -> dict[str, int]:
        return {
            "maxDepth": self.max_depth,
            "maximumEntries": self.maximum_entries,
            "maximumBytes": self.maximum_bytes,
            "maximumIgnoreWork": self.maximum_ignore_work,
        }

    @property
    def fingerprint(self) -> str:
        return fingerprint_catalog_value(
            "loushang.skill-discovery-policy/v1", self.to_payload()
        )


@dataclass(frozen=True, slots=True)
class SkillDiscoveryRoot:
    path: Path
    scope: Literal["project", "user", "temporary"]
    distance: int = 0

    def to_payload(self) -> dict[str, object]:
        return {"path": str(self.path), "scope": self.scope, "distance": self.distance}


@dataclass(frozen=True, slots=True)
class SkillDiscoveryCoverage:
    root_id: str
    path: str
    source_class: str
    distance: int
    policy: SkillDiscoveryPolicy
    status: Literal["complete_within_policy", "incomplete", "not_scanned"]
    reason: str = ""
    entries: int = 0
    captured_bytes: int = 0
    pruned: int = 0
    frontier: tuple[str, ...] = ()
    observations: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.policy, SkillDiscoveryPolicy):
            raise TypeError("Skill coverage requires an exact discovery policy")
        if self.status not in {"complete_within_policy", "incomplete", "not_scanned"}:
            raise ValueError("Skill coverage status is invalid")
        if self.source_class not in {"temporary", "project_local", "user_global"}:
            raise ValueError("Skill coverage source class is invalid")
        for value in (self.distance, self.entries, self.captured_bytes, self.pruned):
            if type(value) is not int or value < 0:
                raise ValueError("Skill coverage counts must be non-negative integers")
        if not self.root_id or not Path(self.path).is_absolute():
            raise ValueError("Skill coverage root identity is invalid")
        if len(self.frontier) > 64 or any(
            Path(item).is_absolute() or ".." in Path(item).parts
            for item in self.frontier
        ):
            raise ValueError("Skill coverage frontier must be bounded and relative")
        if self.status != "complete_within_policy" and not self.reason:
            raise ValueError("Incomplete Skill coverage requires a reason")
        if (
            self.entries > self.policy.maximum_entries + 1
            or self.captured_bytes > self.policy.maximum_bytes + 1
        ):
            raise ValueError("Skill coverage exceeds its bounded proof allowance")

    @property
    def rank(self) -> tuple[int, int]:
        return skill_rank(self.source_class, self.distance)

    def to_payload(self) -> dict[str, object]:
        return {
            "rootId": self.root_id,
            "path": self.path,
            "sourceClass": self.source_class,
            "distance": self.distance,
            "policy": self.policy.to_payload(),
            "status": self.status,
            "reason": self.reason,
            "entries": self.entries,
            "capturedBytes": self.captured_bytes,
            "pruned": self.pruned,
            "frontier": list(self.frontier),
            "observations": [
                {"name": name, "path": path} for name, path in self.observations
            ],
        }


def skill_rank(source_class: str, distance: int = 0) -> tuple[int, int]:
    priority = {
        "temporary": 0,
        "project_local": 1,
        "user_global": 2,
        "external_package": 3,
        "built_in": 4,
    }
    return priority[source_class], distance if source_class == "project_local" else 0


def discover_skill_roots(
    cwd: Path,
    *,
    user_home: Path,
    platform_home: Path,
    explicit_boundary: Path | None = None,
    additional_user_roots: tuple[Path, ...] = (),
    include_project: bool = True,
) -> tuple[SkillDiscoveryRoot, ...]:
    """Resolve only Skill directories; never follow a worktree gitdir or write files."""

    cwd = Path(cwd).expanduser().resolve()
    boundary = (
        Path(explicit_boundary).expanduser().resolve()
        if explicit_boundary is not None
        else None
    )
    if boundary is not None and (
        not boundary.is_dir() or not cwd.is_relative_to(boundary)
    ):
        raise ValueError("Skill workspace boundary must contain cwd")
    projects: list[Path] = []
    current = cwd
    git_found = False
    while include_project:
        projects.append(current)
        if (current / ".git").exists():
            git_found = True
            break
        if current == boundary or current.parent == current:
            break
        current = current.parent
    if include_project and not git_found and boundary is None:
        projects = [cwd]
    if not include_project:
        projects = []
    roots = [
        SkillDiscoveryRoot(project / namespace / "skills", "project", distance)
        for distance, project in enumerate(projects)
        for namespace in (".agents", ".loushang")
    ]
    roots.extend(
        SkillDiscoveryRoot(path, "user")
        for path in dict.fromkeys(
            (
                Path(user_home).expanduser().resolve() / ".agents/skills",
                Path(platform_home).expanduser().resolve() / "skills",
                *(
                    Path(path).expanduser().resolve() / "skills"
                    for path in additional_user_roots
                ),
            )
        )
    )
    return tuple(roots)
