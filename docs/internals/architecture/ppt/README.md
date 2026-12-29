# PPT Product

- Authority: normative scope index
- Design status: accepted
- Implementation status: local prototype, see [8E](verification.md), [9A](component-verification.md), [9B](structured-verification.md) and [9C](authoring-verification.md)
- Owner: PPT

[Architecture](../decisions/accepted/ARD-037-ppt-product.md) ·
[8B–8E design](design.md) · [Reviews](review.md)

## Accepted PPT decisions

- [PPT-003](decisions/accepted/PPT-003-authoring.md) governs optional drafting and the host completion boundary. [Acceptance and limits](authoring-review.md) · [9C evidence](authoring-verification.md).
- [PPT-002](decisions/accepted/PPT-002-structured-presentations.md) governs structured content, the rendering dependency diagram, shared body positions and themes. [Acceptance](structured-review.md).
- [PPT-001](decisions/accepted/PPT-001-component-boundaries.md) retains legacy pagination, encoding and independent readback. Its package count, diagram and body coordinates are superseded by PPT-002. All 8B–8E clauses survive. [Acceptance](component-review.md) · [9A evidence](component-verification.md).

Inherit [system principles](../loushang-architecture-principles.md)
and [system terminology](../README.md). PPT owns editable documents,
layout and quality. The host supplies optional grants and publication.

## Using the prototype

Install the optional dependency with `uv sync --extra ppt`. Run
`uv run --extra ppt python examples/ppt/create.py report.pptx`
in the checkout with a new output path. The sample needs no model,
server, network service or workspace grants.

```python
from loushang.ppt.document import parse_outline
from loushang.ppt.presentation import render

outline = parse_outline("Library hours\n\nFriday pilot\nOpen until 9 PM\nKeep 30 seats")
data = render(outline, repair=True)
```

Supply UTF-8 plain text up to 16 KiB. Separate the title and each section
with a blank line. The first line in each section is the heading. The
remaining 1–12 lines are points. The renderer accepts 1–12 sections.
Use short lines (28, 38 and 58 display units for title, heading and point).
With repair enabled, a fifth point starts another page. Without it, an
overcrowded page raises ValueError. The caller owns the returned bytes.
Existing presentation files are never opened for modification.

## Structured documents

[Run the library pilot](../../../../examples/ppt/structured.py) with a new destination.

```sh
uv run --extra ppt python examples/ppt/structured.py pilot.pptx --layout columns --theme indigo
```

```python
from loushang.ppt.document import Section
from loushang.ppt.document.structured import Comparison, Document, Metric, Metrics
from loushang.ppt.layout import PointLayout
from loushang.ppt.presentation import render_document
from loushang.ppt.presentation.theme import Theme

pilot = Document("Library pilot", (
    Metrics("First month", (Metric("Seats", "30"), Metric("Hours", "2"))),
    Comparison("Hours", Section("Now", ("Close at 7",)),
               Section("Trial", ("Close at 9",))),
    Section("Before Friday", ("Confirm staffing", "Check lights", "Open bookings")),
))
data = render_document(pilot, point_layout=PointLayout.COLUMNS, theme=Theme.INDIGO)
```

Switch between LIST and COLUMNS for point sections. For the same content
the latter needs shorter lines (26 units). Comparison and Metrics keep
their own layouts. LAGOON and INDIGO style native shapes and text runs.
Fonts available in the viewing application affect actual glyphs. See
[PPT-002](decisions/accepted/PPT-002-structured-presentations.md) for all
field limits. Use Document(outline.title, outline.sections) for ordinary
parsed outlines. Workspace edits, preflight and hosted suggestions still
use the original plain-text outline only.

## Drafting for review

Run the [offline example](../../../../examples/ppt/author.py) with
`uv run python examples/ppt/author.py` to inspect a fixed library proposal.
To review and optionally export it, use a new path with
`uv run --extra ppt python examples/ppt/author.py pilot.pptx`. Only
typing `yes` exports the proposal. The example replays one fixed answer.

```python
from loushang.ppt.authoring import DraftSource, draft
from loushang.ppt.document.structured import Document

async def propose(brief: str, source: DraftSource) -> Document:
    return await draft(brief, source=source)
```

The caller supplies an explicitly authorized source. Its single completion
must return confirmed final text after cleanup or raise. There is no
default provider. See the [host contract](decisions/accepted/PPT-003-authoring.md#caller-and-host-contract)
for admission, cancellation and transcript checks. Review the facts and
edit the candidate before separately calling `render_document`. A valid
proposal may still need shorter text for the selected layout.

## Optional host integration

- [Editing](../../../../src/loushang/ppt/programming/edit.py) uses a private
  workspace and `runtime.capture(EDIT)`. Keep the EditAttempt even on
  cancellation. Read back an unknown outcome with a newly captured lease
  before deciding what to do. Serialize edits for each outline.
- [Page checking](../../../../src/loushang/ppt/programming/check.py) accepts
  an authorized launcher. The host admits the exact preflight request.
  [Workspace example](../../../../scripts/arch/ppt_workspace.py) shows the
  existing graph binding, revocation and close paths.
- [Delegation](../../../../src/loushang/ppt/delegation/outline.py) requires an
  explicitly selected scope factory. It returns a suggested outline for
  inspection. The host must verify original messages and a normal stop
  in the independent Session. Never approve from the projected text alone.
  See the [offline host composition](../../../../scripts/arch/ppt_hosted.py).
