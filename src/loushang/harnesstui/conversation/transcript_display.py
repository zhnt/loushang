"""Profile-driven display transforms for neutral transcript records."""

from __future__ import annotations

import os
import re
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Generic, Protocol, TypeVar

from loushang.harness.tools.output_preview import (
    drop_tool_timing_tail_line,
    prefers_tail_tool_output,
)
from loushang.tui.cell_width import (
    TAB_WIDTH,
    strip_control_sequences,
    truncate_to_width,
    wrap_cells,
)
from loushang.tui.transcript import DisplayRecord, ToolExecutionRecord

ContextT = TypeVar("ContextT")
ContextT_contra = TypeVar("ContextT_contra", contravariant=True)


class ToolDisplayNameProjector(Protocol[ContextT_contra]):
    """Project a tool heading using product-prepared display context."""

    def __call__(
        self,
        record: ToolExecutionRecord,
        *,
        context: ContextT_contra,
        width: int,
    ) -> str: ...


class ToolDisplayCommandProjector(Protocol[ContextT_contra]):
    """Project a command preview without replacing its expanded source."""

    def __call__(
        self,
        record: ToolExecutionRecord,
        *,
        projected_name: str,
        context: ContextT_contra,
        width: int,
    ) -> str: ...


class ToolDisplayOutputProjector(Protocol[ContextT_contra]):
    """Apply product-selected output policy after the heading is projected."""

    def __call__(
        self,
        record: ToolExecutionRecord,
        *,
        projected_name: str,
        context: ContextT_contra,
        width: int,
    ) -> str: ...


@dataclass(frozen=True, slots=True)
class TranscriptDisplayProjectionProfile(Generic[ContextT]):
    """Project tool records while keeping product display policy injectable."""

    project_tool_name: ToolDisplayNameProjector[ContextT]
    project_tool_output: ToolDisplayOutputProjector[ContextT]
    suppress_duplicate_tool_command: bool
    tool_record_width_inset: int
    project_tool_command: ToolDisplayCommandProjector[ContextT] | None = None

    def __post_init__(self) -> None:
        if self.tool_record_width_inset < 0:
            raise ValueError("tool_record_width_inset must be non-negative")

    def project_record(
        self,
        record: DisplayRecord,
        *,
        context: ContextT,
        width: int,
    ) -> DisplayRecord:
        if not isinstance(record, ToolExecutionRecord):
            return record
        name = self.project_tool_name(record, context=context, width=width)
        command = (
            self.project_tool_command(
                record,
                projected_name=name,
                context=context,
                width=width,
            )
            if self.project_tool_command is not None
            else record.command
        )
        projected = replace(record, name=name, command=command)
        duplicate_candidate = (
            projected if self.project_tool_command is not None else record
        )
        if self.suppress_duplicate_tool_command and _command_duplicates_heading(
            duplicate_candidate
        ):
            command = ""
        output = self.project_tool_output(
            record,
            projected_name=name,
            context=context,
            width=width,
        )
        if (
            name == record.name
            and command == record.command
            and output == record.output
        ):
            return record
        return replace(record, name=name, command=command, output=output)

    def record_render_width(self, record: DisplayRecord, *, width: int) -> int:
        if isinstance(record, ToolExecutionRecord):
            return max(1, width - self.tool_record_width_inset)
        return width


@dataclass(frozen=True, slots=True)
class WrappedToolPreview:
    """Project bounded command and output previews in terminal screen rows."""

    max_rows: int
    command_inset: int
    output_inset: int
    omission_marker: Callable[[int], str]
    compact_marker: Callable[[int], str]

    def project_name(
        self,
        record: ToolExecutionRecord,
        *,
        context: str,
        width: int,
    ) -> str:
        name = (
            record.tool_name
            if self._command_needs_block(record, context=context, width=width)
            else record.name
        )
        return compact_absolute_display_paths(name or record.name, cwd=context)


    def project_command(
        self,
        record: ToolExecutionRecord,
        *,
        projected_name: str,
        context: str,
        width: int,
    ) -> str:
        del projected_name
        command = record.expanded_command
        if command is None:
            return record.command.replace("\t", " " * TAB_WIDTH)
        command = compact_absolute_display_paths(command, cwd=context)
        command = command.replace("\t", " " * TAB_WIDTH)
        if record.detail_expanded:
            return command
        if not self._command_needs_block(record, context=context, width=width):
            return record.command.replace("\t", " " * TAB_WIDTH)
        return self.collapse(
            command,
            width=max(1, width - self.command_inset),
            max_rows=self.max_rows,
            tail=True,
        )


    def project_output(
        self,
        record: ToolExecutionRecord,
        *,
        projected_name: str,
        context: str,
        width: int,
    ) -> str:
        del context
        if not record.output:
            return record.output
        output = drop_tool_timing_tail_line(
            record.expanded_output if record.expanded_output is not None else record.output
        )
        if record.detail_expanded:
            return output
        if record.output_kind == "text":
            output = self.collapse(
                output,
                width=max(1, width - self.output_inset),
                max_rows=self.max_rows,
                tail=prefers_tail_tool_output(projected_name),
            )
        return output


    def _command_needs_block(
        self,
        record: ToolExecutionRecord,
        *,
        context: str,
        width: int,
    ) -> bool:
        command = record.expanded_command
        if command is None:
            return False
        command = compact_absolute_display_paths(command, cwd=context)
        command = command.replace("\t", " " * TAB_WIDTH)
        return len(wrap_cells(command, width=max(1, width - self.command_inset))) > 1

    def collapse(
        self,
        text: str,
        *,
        width: int,
        max_rows: int,
        tail: bool,
    ) -> str:
        if max_rows < 1:
            return ""
        text = text.replace("\t", " " * TAB_WIDTH)
        row_count, head_rows, tail_rows = _preview_wrapped_rows(
            text, width=width, limit=max_rows
        )
        if row_count <= max_rows:
            return "\n".join(head_rows)

        marker_rows = 1
        while True:
            visible_budget = max(0, max_rows - marker_rows)
            head_budget = visible_budget if not tail else visible_budget // 2
            tail_budget = 0 if not tail else visible_budget - head_budget
            hidden_rows = max(0, row_count - head_budget - tail_budget)
            marker = self.omission_marker(hidden_rows)
            updated_marker_rows = len(wrap_cells(marker, width=width))
            if updated_marker_rows <= marker_rows:
                break
            marker_rows = updated_marker_rows

        if marker_rows > max_rows:
            compact_marker = truncate_to_width(
                self.compact_marker(row_count),
                max_width=width * max_rows,
                ellipsis="…",
            )
            return "\n".join(wrap_cells(compact_marker, width=width))
        if marker_rows == max_rows:
            return "\n".join(wrap_cells(marker, width=width))
        head = head_rows[:head_budget]
        tail_lines = tail_rows[-tail_budget:] if tail_budget else []
        return "\n".join([*head, *wrap_cells(marker, width=width), *tail_lines])


_NON_PLAIN_PREVIEW_CHAR = re.compile(r"[^\x20-\x7e\n]")


def _preview_wrapped_rows(
    text: str, *, width: int, limit: int
) -> tuple[int, list[str], list[str]]:
    """Count wrapped rows while retaining only the rows a preview can show."""

    if width <= 0:
        raise ValueError("width must be positive")
    # Most command output consists of short printable lines. Count those in C
    # and retain only the visible ends instead of visiting every line in Python.
    if (
        limit > 0
        and re.search(rf"[^\n]{{{width + 1}}}", text) is None
        and _NON_PLAIN_PREVIEW_CHAR.search(text) is None
    ):
        count = text.count("\n") + 1
        return (
            count,
            text.split("\n", limit)[:limit],
            text.rsplit("\n", limit)[-limit:],
        )
    head: list[str] = []
    tail: deque[str] = deque(maxlen=limit)
    count = 0
    for line in strip_control_sequences(text).split("\n"):
        if line.isascii() and line.isprintable():
            rows = max(1, (len(line) + width - 1) // width)
            if rows == 1:
                if len(head) < limit:
                    head.append(line)
                tail.append(line)
            else:
                missing = max(0, limit - len(head))
                for index in range(min(rows, missing)):
                    head.append(line[index * width : (index + 1) * width])
                for index in range(max(0, rows - limit), rows):
                    tail.append(line[index * width : (index + 1) * width])
        else:
            wrapped = wrap_cells(line, width=width)
            rows = len(wrapped)
            head.extend(wrapped[: max(0, limit - len(head))])
            tail.extend(wrapped[-limit:])
        count += rows
    return count, head, list(tail)


_ABSOLUTE_PATH_RE = re.compile(r"(?P<prefix>^|[\s\"'=])(?P<path>/[^\s\"']+)")


def compact_absolute_display_paths(
    text: str,
    *,
    cwd: str = "",
    home: str | None = None,
) -> str:
    """Compact absolute paths under ``cwd`` first, then under ``home``."""

    normalized_cwd = _normalized_path(cwd)
    normalized_home = _normalized_path(
        os.path.expanduser("~") if home is None else home
    )

    def replace_path(match: re.Match[str]) -> str:
        prefix = match.group("prefix")
        path = match.group("path")
        return prefix + _compact_absolute_path(
            path,
            cwd=normalized_cwd,
            home=normalized_home,
        )

    return _ABSOLUTE_PATH_RE.sub(replace_path, text)


def _command_duplicates_heading(record: ToolExecutionRecord) -> bool:
    if not record.command:
        return False
    return _normalize_tool_text(record.command) == _normalize_tool_text(record.name)


def _normalize_tool_text(text: str) -> str:
    return " ".join(text.strip().split())


def _compact_absolute_path(path: str, *, cwd: str, home: str) -> str:
    if cwd and cwd != "/" and (path == cwd or path.startswith(f"{cwd}/")):
        relative = path[len(cwd) :].lstrip("/")
        return relative or "."
    if home and home != "/" and (path == home or path.startswith(f"{home}/")):
        return "~" + path[len(home) :]
    return path


def _normalized_path(path: str) -> str:
    normalized = path.rstrip("/")
    return normalized or path


__all__ = [
    "ToolDisplayNameProjector",
    "ToolDisplayCommandProjector",
    "ToolDisplayOutputProjector",
    "TranscriptDisplayProjectionProfile",
    "WrappedToolPreview",
    "compact_absolute_display_paths",
]
