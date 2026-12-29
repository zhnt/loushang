# Phase 9B verification

[Contract](decisions/accepted/PPT-002-structured-presentations.md) · [Design acceptance](structured-review.md) · [Usage](README.md#structured-documents)

## Current

The PPT-local gap at acceptance is closed in this branch.
[Structured values](../../../../src/loushang/ppt/document/structured.py)
preserve the author's groupings. [Planning](../../../../src/loushang/ppt/layout/planning.py)
uses the [shared point paginator](../../../../src/loushang/ppt/document/layout.py).
[Body placement](../../../../src/loushang/ppt/layout/body.py) supplies both
entries. Named [themes](../../../../src/loushang/ppt/presentation/theme.py)
are applied by one native encoder. The [reader](../../../../src/loushang/ppt/presentation/_verification.py)
derives expected text directly from the original plan.

The repository analyzer over src/loushang/ppt with all imports and subsystem
granularity found five edges and no cycles or diagnostics. The two new
edges are presentation to layout and layout to document. No new Product
dependencies or changes to programming or delegation adapters.

## Linux evidence

Use the [9A manual run procedure](component-verification.md) on each
probe. For [ppt_structured.py](../../../../scripts/arch/ppt_structured.py)
run test_without_extra in a fresh interpreter without the ppt extra and
exclude that one case in the process with the extra.

| Check | Result |
| --- | --- |
| 9B probes | 13 passed. Covered exact types, immutable data, repeated text, 16 KiB boundary, 37-slide bound in planning, width and repair rules, legacy subclasses and preflight refusal before launch. |
| Structure and fault injection | The same probes inspected ordered XML through slide relationships for both layouts and themes, checked positions, fonts and color, and rejected swapped comparison sides. Encoder and reader failures propagated. Fresh calls recovered. One planning, encoding and verification pass on success. |
| 9A and earlier | 18 document, 12 workspace, five delegation and four foreground AppHost cases passed. Synthetic model responses only. The legacy example matched all 46 uncompressed entries from 9A. |
| Static checks | Ruff passed on PPT, the new example and probe. Mypy passed on 19 Product and example files. The selected AI suite passed 949 cases with seven deselections and 90.50% coverage. |

The [new example](../../../../examples/ppt/structured.py) produced four
five-slide decks. Their slide text was present in the corresponding PDF
pages. An isolated LibreOffice preview initially showed boxes for Chinese
characters despite readable extracted text. Making the existing Noto Sans
CJK SC fonts available to that temporary profile restored the glyphs.
Checked rendered samples for both themes and all body layouts. The PDFs
use local font substitutions. This is manual evidence for these examples
only. There is no new runtime renderer, font installation or visual gate.

Other fonts, PowerPoint on other platforms, live models and the full PR
plan remain unverified here. Charts, images, automatic visual correction
and persistence are outside PPT-002.
