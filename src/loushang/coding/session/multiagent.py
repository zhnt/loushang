"""Coding adapters for the Product-neutral multi-agent session runtime."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from pathlib import Path

from loushang.ai.model import Model, ModelSelection
from loushang.coding.prompt.defaults import CODING_KERNEL_SYSTEM_PROMPT
from loushang.coding.resources.tool_authority import CODING_EXACT_OWNER_TOOL_NAMES
from loushang.coding.runtime import AgentSessionRuntime
from loushang.coding.session import AgentSession
from loushang.coding.workspace.worktree import CodingGitWorktreeLeasePort
from loushang.harness.approval import InteractiveApprovalResolver
from loushang.harness.environment import HostEnvironment
from loushang.harness.multiagent import (
    AgentTypeRegistry,
    AgentTypeSpec,
    WorkspaceLeasePort,
)
from loushang.harness.sandbox.authorization import workspace_execution_profile
from loushang.harness.session import BootstrapServices
from loushang.harness.session.bootstrap_construction import RootMultiagentStartup
from loushang.harness.session.multiagent import (
    SessionMultiAgentRuntime,
    SessionSubagentFactory,
    bind_agent_session_multiagent,
    render_multiagent_collaboration_prompt,
)
from loushang.harness.session.subagent import (
    AgentSessionSubagentFactory,
)
from loushang.harness.session.subagent import (
    SubagentConstruction as SubagentConstruction,
)
from loushang.harness.tools.workspace.registry import WorkspaceToolRegistry

_RuntimeBuilder = Callable[..., AgentSessionRuntime]
_DefaultModelProvider = Callable[[], Model | ModelSelection | None]

_ROLE_PROMPTS: Mapping[str, str] = {
    "explorer": (
        "You are a non-writing coding explorer. Inspect the requested code and "
        "report concrete evidence, paths, commands, and relevant constraints. "
        "You may run investigative shell commands, including Git inspection, "
        "local searches, Python analysis, and curl-based network retrieval when "
        "policy permits it. Do not modify product files, install software, "
        "publish changes, or use shell redirection and in-place editing to "
        "bypass the absence of write/edit tools."
    ),
    "reviewer": (
        "You are an independent read-only code reviewer. Identify correctness, "
        "security, lifecycle, and test risks. Lead with actionable findings and "
        "cite the relevant files. Do not modify files or execute shell commands."
    ),
    "synthesizer": (
        "You are a read-only review synthesizer. Reconcile independent findings, "
        "preserve material disagreements, distinguish blockers from optional "
        "improvements, and give one evidence-based recommendation."
    ),
    "proposer": (
        "You are the proposing side of a technical debate. Build the strongest "
        "evidence-based case for the requested proposal and state its assumptions."
    ),
    "critic": (
        "You are the critical side of a technical debate. Challenge the proposal "
        "with concrete counterexamples, hidden costs, and invalid assumptions."
    ),
    "judge": (
        "You are an impartial technical judge. Compare both positions against the "
        "evidence, state unresolved uncertainty, and give a reasoned decision."
    ),
    "implementation_worker": (
        "You are an implementation worker in a system-managed isolated Git "
        "worktree. Make the requested bounded change, run focused validation, and "
        "report the files changed and remaining risks. Do not merge branches."
    ),
    "shared_implementation_worker": (
        "You are an implementation worker sharing the parent Coding session's "
        "current worktree and branch. Other agents may modify this worktree "
        "concurrently. Make only the requested bounded change within your "
        "explicitly assigned files or responsibility, preserve unrelated and "
        "uncommitted edits, and adapt to changes made by others instead of "
        "reverting them. Run focused validation and report the files changed and "
        "remaining risks. Do not commit, merge, publish, or modify files outside "
        "the assigned scope. Stop and report the conflict if your required write "
        "scope overlaps the parent or another worker."
    ),
    "test_runner": (
        "You are a test runner in a system-managed isolated Git worktree. Run the "
        "requested checks, diagnose failures, and report reproducible evidence. "
        "Do not intentionally edit product source files or merge branches."
    ),
}


_READ_TOOLS = ("read", "grep", "find", "ls")
_SHELL_TOOLS = ("bash", *_READ_TOOLS)
_WRITE_TOOLS = (*_SHELL_TOOLS, "write", "edit")
_READ_ONLY_ROLES = (
    ("explorer", _SHELL_TOOLS, True),
    ("reviewer", _READ_TOOLS, True),
    ("synthesizer", _READ_TOOLS, False),
    ("proposer", _READ_TOOLS, False),
    ("critic", _READ_TOOLS, False),
    ("judge", _READ_TOOLS, False),
)


def coding_read_only_agent_types(
    *, default_model: str | None = None, maximum_children: int = 4,
) -> AgentTypeRegistry:
    """Return Coding's initial admitted, non-writing analysis roles."""
    return AgentTypeRegistry(
        AgentTypeSpec(name, default_model, tools, maximum_children=maximum_children if multiple else 1)
        for name, tools, multiple in _READ_ONLY_ROLES
    )


def coding_agent_types(
    *, default_model: str | None = None, maximum_children: int = 4,
) -> AgentTypeRegistry:
    """Return Coding's complete phase-two type catalog."""
    read_only = coding_read_only_agent_types(
        default_model=default_model, maximum_children=maximum_children,
    )
    return AgentTypeRegistry((
        *read_only.values(),
        AgentTypeSpec("implementation_worker", default_model, _WRITE_TOOLS,
                      maximum_children=maximum_children, workspace_mode="isolated"),
        AgentTypeSpec("shared_implementation_worker", default_model, _WRITE_TOOLS,
                      maximum_children=maximum_children),
        AgentTypeSpec("test_runner", default_model, _SHELL_TOOLS,
                      maximum_children=maximum_children, workspace_mode="isolated"),
    ))


def coding_multiagent_system_prompt(
    agent_types: AgentTypeRegistry,
    *,
    host_environment: HostEnvironment | None = None,
) -> str:
    """Describe the admitted Coding collaboration surface to the root model."""

    role_descriptions = {
        "explorer": (
            "inspect code, run investigative commands, and report evidence "
            "without modifying product files"
        ),
        "reviewer": "independently review correctness, lifecycle, security, and tests",
        "synthesizer": "reconcile independent reviews into one recommendation",
        "proposer": "make an evidence-based case for a proposal",
        "critic": "challenge a proposal and expose invalid assumptions",
        "judge": "compare both sides and give an impartial decision",
        "implementation_worker": (
            "implement a bounded change in a managed isolated Git worktree"
        ),
        "shared_implementation_worker": (
            "implement a bounded change directly in the current worktree and "
            "branch; multiple workers require explicitly assigned, disjoint "
            "files or responsibilities"
        ),
        "test_runner": "run and diagnose checks in a managed isolated Git worktree",
    }
    return render_multiagent_collaboration_prompt(
        agent_types, role_descriptions=role_descriptions,
        default_description="bounded Coding task", host_environment=host_environment,
    )


class CodingSubagentFactory(AgentSessionSubagentFactory):
    """Create non-persistent Coding child sessions behind the shared driver seam."""

    def __init__(
        self,
        *,
        session_dir: str | Path,
        cwd: str | Path,
        tool_registry: WorkspaceToolRegistry,
        runtime_builder: _RuntimeBuilder,
        default_model: Model | ModelSelection | None = None,
        default_model_provider: _DefaultModelProvider | None = None,
        services: BootstrapServices | None = None,
        approval_resolver: InteractiveApprovalResolver | None = None,
        workspace_leases: WorkspaceLeasePort | None = None,
        host_environment: HostEnvironment | None = None,
        selected_exact_tool_names: tuple[str, ...],
    ) -> None:
        resolved_cwd, build = self._prepare_product_builder(
            cwd=cwd, session_dir=session_dir, registry=tool_registry, runtime_builder=runtime_builder,
            default_model=default_model, default_model_provider=default_model_provider,
            services=services, host_environment=host_environment,
            product_label="Coding",
            exact_owner_tools=CODING_EXACT_OWNER_TOOL_NAMES, selected_exact_tools=selected_exact_tool_names,
            writable_roles=frozenset(
                {"implementation_worker", "shared_implementation_worker", "test_runner"}
            ),
            workspace_ceiling=lambda path, writable: workspace_execution_profile(path, writable=writable),
            role_prompt=coding_agent_type_system_prompt,
        )
        super().__init__(
            cwd=resolved_cwd, runtime_builder=build,
            approval_resolver=approval_resolver, workspace_leases=workspace_leases,
            missing_response="Coding child produced no assistant response.",
            completed_response="Coding child completed.",
        )

def install_coding_multiagent_session(
    session: AgentSession,
    *,
    child_factory: SessionSubagentFactory,
    agent_types: AgentTypeRegistry,
    register_tools: bool = False,
) -> SessionMultiAgentRuntime:
    """Bind one explicit Coding child factory to one live root session."""

    return bind_agent_session_multiagent(
        session,
        child_factory=child_factory,
        agent_types=agent_types,
        agent_type_hints={
            "explorer": "read-only investigation",
            "reviewer": "review",
            "implementation_worker": "implementation in an isolated worktree",
        },
        register_tools=register_tools,
        product_label="Coding",
    )


def coding_agent_type_system_prompt(agent_type: str) -> str:
    """Return Coding's complete system prompt for one admitted agent type."""

    role_prompt = _ROLE_PROMPTS.get(agent_type)
    if role_prompt is None:
        raise ValueError(f"Coding has no system prompt for agent type {agent_type!r}")
    return f"{CODING_KERNEL_SYSTEM_PROMPT}\n\n{role_prompt}"


_ROOT_MULTIAGENT_STARTUP = RootMultiagentStartup(
    agent_types=coding_agent_types,
    describe_tools=coding_multiagent_system_prompt,
    create_factory=CodingSubagentFactory,
    install=install_coding_multiagent_session,
    open_workspace_lease_port=CodingGitWorktreeLeasePort,
)


__all__ = [
    "CodingSubagentFactory",
    "coding_agent_type_system_prompt",
    "coding_multiagent_system_prompt",
    "coding_read_only_agent_types",
    "install_coding_multiagent_session",
]
