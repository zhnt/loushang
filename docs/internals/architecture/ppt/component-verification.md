# Phase 9A component verification

[Decision](decisions/accepted/PPT-001-component-boundaries.md) · [Acceptance](component-review.md) · [Phase 8 baseline](verification.md)

## Current and local delta

The PPT-owned readback gap is closed locally. At ce518d2a9 the writer
and its own list of expectations could skip the same slide. The
[writer](../../../../src/loushang/ppt/presentation/native.py) now returns
bytes to build. The [private verifier](../../../../src/loushang/ppt/presentation/_verification.py)
receives those bytes, the original title and the original tuple of pages.
It derives the cover, section numbers, ordered content and folios from
that input. The [pagination rules](../../../../src/loushang/ppt/document/layout.py)
and all public entry points are unchanged.

The all-import subsystem analysis of src/loushang/ppt with package prefix
loushang.ppt counted the root and four children, three edges, zero cycles
and zero diagnostics before and after. The three consumers still point
to document. A fresh render loaded no Harness, Coding, AppHost or AppServer.
Importing render alone loaded no pptx. The optional renderer was installed
in an isolated directory for these checks.

## Linux evidence

Run each [manual probe](../../../../scripts/arch/ppt_document.py) file in
a fresh process using the managed non-live runner as in Phase 8. Put the
worktree src and repository root on PYTHONPATH for the wrapper and
tests.conftest. Use the ppt extra for the positive document and hosted
probes. Run the missing-extra case separately.

| Probe | Result |
| --- | --- |
| ppt_document.py | 17 passed with the renderer, one passed separately without it. Dense content failed before dependency loading. The independent ZIP/XML reader followed presentation relationships and compared full ordered text, including a repeat and split section. |
| Writer faults in the document probe | Refused a missing continuation with recomputed folios, an extra slide, swapped pages and two-space folios. Rejected off-slide and overlapping labels. |
| Call counts in the document probe | Success used one pagination, one encoding and one reopen. Encoder failure skipped the reader. Read and encode errors propagated without retries and a fresh invocation succeeded. |
| ppt_workspace.py and ppt_delegation.py | 12 and 5 passed, including authorization, cancellation, uncertain edits and cleanup. |
| ppt_hosted.py | Four passed through real foreground AppHost and Coding sessions using synthetic model responses. |

A separate five-point omission probe failed before the caller created a
file. The next clean call succeeded. Generating the library example before
and after the change gave identical contents for all 46 ZIP entries, also
matching the saved Phase 8 five-slide sample. ZIP container timestamps
were excluded.

Ruff passed on PPT and the changed manual probe. Mypy passed on PPT and
the example (13 files). The selected AI check passed 949 cases with seven
deselections and 90.50% coverage. No automatic test route was added.
These are local checks. Full pre-PR validation and platform runs remain
separate. No live model or visual rendering was tested. The verification
covers observable slide structure and text. Glyph fit and clipping remain unverified.
