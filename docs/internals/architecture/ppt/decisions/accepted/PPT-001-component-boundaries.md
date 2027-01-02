# PPT-001 — Product components and independent PPTX verification

- Authority — normative PPT-local architecture and first detailed change (9A)
- Design status — accepted, see [review](../../component-review.md)
- Implementation status — implemented locally, see [9A evidence](../../component-verification.md)
- Owner — PPT
- Parent [ARD-037](../../../decisions/accepted/ARD-037-ppt-product.md) and [8B–8E](../../design.md)

[PPT-002](PPT-002-structured-presentations.md) replaces the four-package
decision, the dependency diagram and the native writer's ownership of
body positions for both entries. All other clauses survive, including
the independent readback requirement and the legacy text format.

[PPT-003](PPT-003-authoring.md) adds a reviewable authoring path to the
target diagram. Existing rendering and host ownership are unchanged.

## User outcome and decision

An author supplies a bounded outline, can explicitly allow pagination and
receives an editable presentation or an error before publication. Every
planned page matters, including the last page of a split section. The
caller chooses any workspace operation, delegation and destination. Keep
the library usable with none of those choices.

At ce518d2a9, [native.build](../../../../../../src/loushang/ppt/presentation/native.py)
builds the expected slide list inside the writer loop. A writer skipping
a page can omit it from both output and expectations. With five points in
one section and repair enabled, a local fault injection skipping the last
iteration returned two slides including the cover, with a total of three
in their folios. A missing point label alone was rejected. This is a
verification weakness demonstrated by a simulated regression.

Keep four packages. Improve the independence of verification within
presentation. Retaining the current writer-owned expectations cannot detect
the omitted iteration. A new top-level quality service would expose PPTX
details, add a lifetime and still need the same source of truth. A local
reader can compare against the original immutable plan at one existing
reopen. No new host, dependency, configuration or shared schema.

## Final component view for 9A

| Caller need | Decision owner and contract | Change boundary |
| --- | --- | --- |
| Express valid content | document owns Section, Outline, plain-text parsing and validation. Keep these public identities and entry points. | One bounded grammar across human edits and proposed text. Keep model and construction together while there is one grammar. |
| Fit the content | document.layout owns width checks, grouping, repair and ordered immutable Page values. | Render and optional count preflight share pagination. Keep this pure function below both callers. |
| Create editable bytes | presentation.render selects the optional renderer after pagination. Native writing owns styles, coordinates, shapes and serialization. | The installed extra varies independently of the grammar. No imports of pptx on document, preflight or render import alone. |
| Detect damaged output | A private presentation verifier owns structural readback, with the same format dependency as the writer. | Independent of writer traversal. No visual fidelity claim. |
| Revise a working outline | programming.edit owns revision and attempt settlement. The host owns storage, exclusive access and leases. | Retain edit-only selection and exact readback after uncertain settlement. |
| Cross-check the pagination count | programming.check owns the fixed request, bounded child interaction and handle close. The host supplies admission and launcher. | Independent of edit. A count does not certify the delivered slides. |
| Request a suggestion | delegation owns one explicit handoff, validation and scoped cleanup. The host owns the independent Coding application and final shutdown. | No implicit activation, authority transfer or automatic application of text. |

Historical 9A dependency diagram, retired by [PPT-002](PPT-002-structured-presentations.md)

    presentation ─┬─> document (including layout)
                  └─> python-pptx on render
    programming ──┬─> document (including layout)
                  └─> Harness workspace and capability contracts
    delegation ───┬─> document
                  └─> AppServer V1 values

Root stays inert. No sibling adapter imports. Keep programming as the
boundary to two independently authorized workspace operations. Merging it
into document would make core content depend on authority. Delegation uses
the existing CodingClient Protocol and the host's scope factory. Edit uses
the exact facet and EditOperations, checking uses AuthorizedProcessLauncher.
No second lease abstraction. Use immutable values and direct pure functions
inside the Product. A pluggable renderer Protocol would have no second
implementation or host selection today. No discovery, additional graph
construction, workspace enumeration or index.

## First change contract

Retain the signatures of render and native.build and the complete 8C
document contract. The following refines how its readback rule is met.

1. The caller supplies a validated Outline. Render paginates once using the
   existing repair flag, before loading the extra. Unfit content and missing
   dependencies retain their existing errors and precedence.
2. Native build keeps the original title and tuple of frozen Page values.
   A private writer produces bytes in memory. It cannot supply expected
   content, slide count or a collection of pages observed while writing.
3. Build invokes a private verifier with those bytes and the original
   title and pages before returning. The verifier imports no writer and
   receives no writer callbacks. It opens only these self-generated bytes
   once. Reject a slide count other than one cover plus the plan length.
   Compare nonempty native text in order, including repeated strings.
   The cover has title and folio. Each body has two-digit source section
   number, heading, all points in order, title and folio. Folios use
   one-based slide numbers and total slides, both padded to two digits
   with three ASCII spaces (U+0020) on each side of the slash. Derive the expected sequence
   from the plan independently of the writer, without repagination.
4. Retain text-box bounds and non-overlap checks and refusal on missing
   dimensions. Structural mismatches raise ValueError. Propagate encoder
   or reader failures without publishing, retrying or creating files.
   Objects live only for this call. Only the caller can publish returned
   bytes. A later explicit request starts afresh. No durable state changes.

The oracle covers writer errors relative to the supplied plan. Pagination
correctness still needs independent outline-to-page checks. It cannot
prove glyph fit, detect invisible text, or distinguish swapped pages
with identical observable content. The count-only process remains an
explicit independent request. No common cache or implicit process call.

## Compatibility and verification

Keep the entire [Phase 8 design](../../design.md), including edit settlement
and fresh lease recovery, cancellation, rejection and host confirmation.
No prior diagram or ownership rule is displaced. No changes to the AppHost
consumer inventory or to [ARD-036](../../../decisions/accepted/ARD-036-programming-selection.md).
No changes to Session, persistent data, commands, grant selection or
workspace format. Revert this internal writer and reader change together
if required. The old verifier then has the documented omission risk.

| Scenario | Evidence required before closing the 9A implementation gap |
| --- | --- |
| Offline caller and example | Existing manual ppt_document cases, missing extra in a separate interpreter, independent ZIP/XML inspection of ordered editable content and a split section. Check full ordered text, including repeats, section numbers and exact folios. Dense input must fail before a missing-extra error. |
| Writer fault | Substitute a writer that drops the continuation page, even with internally consistent folios. Refuse before return. Also reject an extra page, a same-count content change and folios with just two spaces on each side of the slash. A clean next invocation succeeds. |
| Isolation and cost | Verify one pagination, one encode and one readback for success. Check disabled imports, all-import package edges and cycles. No new automatic checks. |
| Adjacent callers | Recheck manual workspace, delegation and hosted probes against the same Product. Keep existing rejection, cancellation, cleanup and recovery obligations. No live model. |

## Later decisions outside this acceptance

- 9B should evaluate richer document values against a real second layout.
  Revisit a separate layout package when a second policy needs it. Preserve
  the outline API and avoid a document-to-layout reverse dependency.
- 9C should establish who accepts proposed content before introducing
  authoring. A suggestion remains untrusted data. Host composition and
  delegation stay explicit.
- 9D needs a separately reviewed visual check with a renderer, fonts,
  measured overflow and bounded repair. Reopening XML cannot establish it.
- Session persistence, product entry points, media and additional providers
  require their own use cases and reviews. No placeholder packages.
