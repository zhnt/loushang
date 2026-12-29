# Phase 9C verification

[Contract](decisions/accepted/PPT-003-authoring.md) · [Independent reviews](authoring-review.md) · [Usage](README.md#drafting-for-review)

## Implementation

The [authoring entry](../../../../src/loushang/ppt/authoring/__init__.py)
borrows one DraftSource. Its [codec](../../../../src/loushang/ppt/authoring/_codec.py)
validates the brief before dispatch, decodes one bounded response and
constructs the existing structured values. The caller retains the draft
and controls any subsequent render. No new schema for saved documents,
tool selection, workspace discovery, index or provider binding.

The repository import analyzer over src/loushang/ppt with all imports
and subsystem granularity found seven nodes, six edges and zero cycles
or diagnostics. The one new edge goes from authoring to document.
In a fresh interpreter a complete draft left AI, Agent, Harness, AppHost,
Coding, layout, presentation and python-pptx unloaded.

## Manual Linux checks

Use the managed test runner from the checkout in separate processes.
Include the checkout root and src on PYTHONPATH for the test fixtures.
Run the first and third commands without the ppt extra. Enable it for
the render case only.

```sh
.venv/bin/python scripts/dev/run_pytest.py -c pyproject.toml -p tests.conftest --skip-host-runtime -m "not live and not tui_render_contract" scripts/arch/ppt_authoring.py -k 'not review_and_render'
.venv/bin/python scripts/dev/run_pytest.py -c pyproject.toml -p tests.conftest --skip-host-runtime -m "not live and not tui_render_contract" scripts/arch/ppt_authoring.py::test_review_and_render
.venv/bin/python scripts/dev/run_pytest.py -c pyproject.toml -p tests.conftest --skip-host-runtime -m "not live and not tui_render_contract" scripts/arch/ppt_authoring_session.py
```

| Scope | Evidence |
| --- | --- |
| [Draft contract](../../../../scripts/arch/ppt_authoring.py) | 46 passed without the renderer. Covered refusal before dispatch, command-like data, one call, all three section kinds, byte limits, Unicode, duplicate keys, malformed or unexpected fields, host failures and fresh requests. |
| Review and render | One passed. A valid wide title failed fit. Explicit replacement preserved the original and produced four slides in the expected relationship order. |
| [Host experiment](../../../../scripts/arch/ppt_authoring_session.py) | 15 passed using Harness Session fixtures, an in-memory transcript and a local prepared transport. Each emitted the expected warning that the default tool selection denies all tools. |
| Earlier PPT paths | 52 passed across structured documents (13), original documents (18), workspace (12), delegation (5) and hosted execution (4). |
| Static and adjacent checks | Ruff passed for PPT, examples and both new probes. Mypy passed for 22 Product and example files. The selected AI suite passed 949 cases with seven deselections and 90.50% coverage. The generated package dependency check passed. |

The host probe counted graph bindings and checked the admitted system
context, user message, model and absence of tools. It checked completion
against the transcript. Denial bound no graph. Revocation and a changed
preflight result produced no emission. Mixed text and a tool call never
produced a second emission. Length, error, transport failure, stale identity,
overflow and interrupted turns yielded no accepted draft.

An initial cancellation probe waited for an index publication absent
from the in-memory path. The corrected probe observes disposal directly.
Cancellation during streaming and during disposal both preserved the
primary cancellation when release also failed. The owner retained the
cleanup error and retried disposal without sending another prompt.

The [example](../../../../examples/ppt/author.py) printed a fixed proposal
without the extra. Declining export left the destination absent. Explicit
approval produced five slides. ZIP integrity and native text were checked
in presentation relationship order, including the metrics and both schedules.

## Limits

This closes the offline scope only. No production host adapter, live
provider payload, model quality, factual accuracy or cross-platform visual
fidelity was validated. The probes remain manual. No PR gate changed.
The full pre-PR check plan remains outstanding.
