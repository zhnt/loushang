"""Build once, verify private bytes and optionally release the same bytes."""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal, Protocol

from loushang.plugin.artifacts.wheels.archive import AuthoredWheel
from loushang.plugin.artifacts.wheels.validation import DataWheelFacts
from loushang.plugin.authoring.coding.bundle import DocumentGroup
from loushang.plugin.authoring.coding.project import (
    DataProject,
    ProjectError,
    read_metadata,
)
from loushang.plugin.authoring.coding.validation import inspect_coding_data_wheel

PRODUCT_STAGES = ("productAdmission", "productSelection", "productUse")
_STAGES = ("source", "build", "validation", "verification", *PRODUCT_STAGES, "export")
CLEANUP_HINT = "Check temporary storage permissions and remove any abandoned check directory."


@dataclass(frozen=True, slots=True)
class ProductFailure:
    stage: Literal["productAdmission", "productSelection", "productUse"]
    code: str
    hint: str
    proven: int = 0


class ProductCheck(Protocol):
    def __call__(self, wheel: Path, facts: DataWheelFacts, /) -> ProductFailure | None:
        """Return the first proven failure or None on proven use. Raise on missing evidence."""
        ...


@dataclass(slots=True)
class CheckReport:
    project: DataProject | DocumentGroup | None = None
    proven: int = 0
    digest: str | None = None
    output: Path | None = None
    stages: dict[str, str] = field(default_factory=lambda: dict.fromkeys(_STAGES, "not_checked"))
    failed_stage: str | None = None
    error_code: str | None = None
    hint: str | None = None
    cleanup_failed: bool = False

    def fail(self, stage: str, code: str, hint: str) -> None:
        if self.failed_stage is None:
            self.failed_stage, self.error_code, self.hint = stage, code, hint
            if stage in self.stages:
                self.stages[stage] = "failed"

    def item_reports(self) -> list[dict[str, str]]:
        if not isinstance(self.project, DocumentGroup):
            return []
        return [
            {**item.report(), "productUse": "passed" if i < self.proven else
             "failed" if i == self.proven and self.failed_stage == "productUse" else "not_checked",
             "productSelection": "passed" if self.stages["productSelection"] == "passed" else "not_checked"}
            for i, item in enumerate(self.project.resources)
        ]

    def to_dict(self) -> dict[str, object]:
        return {
            **({"schemaVersion": 2, "resources": self.item_reports()} if isinstance(self.project, DocumentGroup) else {"schemaVersion": 1}),
            "status": "failed" if self.failed_stage else "passed",
            "project": self.project.metadata() if self.project else None,
            "artifactSha256": self.digest, "artifactPath": str(self.output) if self.output else None,
            "stages": self.stages, "failedStage": self.failed_stage,
            "errorCode": self.error_code, "hint": self.hint,
            "cleanupFailed": self.cleanup_failed, "workspace": "disposable",
        }


def _verify(
    project: DataProject | DocumentGroup, source: bytes | tuple[bytes, ...], directory: Path, check: ProductCheck, report: CheckReport,
) -> AuthoredWheel | None:
    stage = "build"
    try:
        if isinstance(project, DocumentGroup):
            assert isinstance(source, tuple)
            wheel, body = project.publish(directory, source)
        else:
            assert isinstance(source, bytes)
            wheel, body = project.profile.publish(
                directory, project.plugin_id, project.version, project.contribution_id,
                project.resource_name, source,
            )
        report.digest = sha256(body).hexdigest()
        report.stages[stage] = "passed"
        stage = "validation"
        facts = inspect_coding_data_wheel(wheel)
        if not isinstance(facts, DataWheelFacts):
            raise ProjectError("invalid_wheel", "Check Markdown encoding and the data Wheel limits.")
        if (
            facts.identity.digest != report.digest or facts.identity.plugin_id != project.plugin_id
            or facts.identity.version != project.version or facts.kind != project.kind
            or (facts.resources != project.resources if isinstance(project, DocumentGroup) else
                facts.resource_name != project.resource_name or facts.contribution_id != project.contribution_id)
        ):
            raise ProjectError("artifact_mismatch", "Check temporary storage and rebuild from the source.")
        report.stages[stage] = "passed"
        stage = "verification"
        failure = check(wheel, facts)
        report.proven = failure.proven if failure else len(facts.resources)
        report.stages[stage] = "passed"
        for step in PRODUCT_STAGES:
            if failure and failure.stage == step:
                report.fail(step, failure.code, failure.hint)
                return None
            report.stages[step] = "passed"
        return AuthoredWheel(wheel.name, body)
    except ProjectError as exc:
        report.fail(stage, exc.code, str(exc))
    except (ValueError, OSError) as exc:
        if isinstance(exc, OSError):
            report.fail(stage, "artifact_io", "Check temporary directory space and permissions.")
        else:
            report.fail(stage, "invalid_document", "Check UTF-8 Markdown, resource name and package size.")
    return None


def check_project(root: Path, check: ProductCheck, output: Path | None = None) -> CheckReport:
    report = CheckReport()
    try:
        data = read_metadata(root)
        project = report.project = DocumentGroup.parse(data) if data["schemaVersion"] == 2 else DataProject.parse(data)
        source = project.read_source(root)
    except ProjectError as exc:
        report.fail("source", exc.code, str(exc))
        return report
    report.stages["source"] = "passed"
    try:
        scratch = TemporaryDirectory(prefix="loushang-plugin-check-")
    except OSError:
        report.fail("build", "scratch_unavailable", "Check the temporary directory permissions.")
        return report
    try:
        artifact = _verify(project, source, Path(scratch.name).absolute(), check, report)
    finally:
        try:
            scratch.cleanup()
        except OSError:
            report.cleanup_failed = True
            report.fail("cleanup", "cleanup_failed", CLEANUP_HINT)
    if output is not None and artifact is not None and report.failed_stage is None:
        try:
            report.output = artifact.write(output.absolute())
            report.stages["export"] = "passed"
        except FileExistsError:
            report.fail("export", "output_exists", "Choose a fresh output directory or increment version.")
        except OSError:
            report.fail("export", "output_failed", "Check permissions and inspect any partial output.")
    return report
