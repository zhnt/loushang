# PPT-002 — Structured documents, layout and themes (9B)

- Authority — normative PPT-local architecture, components and detailed contract
- Design status — accepted, see [review](../../structured-review.md)
- Implementation status — implemented locally, see [evidence](../../structured-verification.md)
- Owner — PPT
- Parent [ARD-037](../../../decisions/accepted/ARD-037-ppt-product.md) · [8B–8E](../../design.md) · [PPT-001](../accepted/PPT-001-component-boundaries.md)

[PPT-003](PPT-003-authoring.md) adds a reviewable authoring path to the
target diagram. Existing rendering and host ownership are unchanged.

## Author outcome

Present a library pilot's measures, compare two opening schedules and
list next steps. Change the emphasis by placing short points side by side.
Change the look without reauthoring any facts. A contrast must retain both
sides and an indicator must keep its value and label together. Every
text item remains editable. The caller owns content, approval and publication.

At 03425f0b4 the [outline](../../../../../../src/loushang/ppt/document/__init__.py)
has one kind of section. The [writer](../../../../../../src/loushang/ppt/presentation/native.py)
owns both coordinates and palette. Markers in the outline grammar would
leak into exact workspace edits and delegated answers. Prescribing raw
shapes in the model would give every author responsibility for fit and
reading order. Choose a bounded typed document, pure placement and named
themes. Reuse the existing list path. This is an additive Python API.
No serialized document version, arbitrary PPTX input, Markdown syntax,
new dependencies, registry, new host Protocol or default activation.

## Component decision

Direct dependencies for the Product (arrows point to suppliers)

    programming ──> document <── delegation
                       ↑
                     layout
                       ↑
                  presentation ──> document
                       └──> optional python-pptx at render time

External programming and delegation edges in PPT-001 remain unchanged.
On acceptance replace its four-package decision, internal dependency
diagram and the body-coordinate part of the native writer's responsibilities.
For both entry points, layout alone owns all body positions, including
LIST markers. Both consume the same LIST placement function. Presentation
keeps cover, header, footer and divider coordinates, styling, native shapes
and serialization. Preserve all other PPT-001 responsibilities, independent
readback, host lifetimes and the entire Phase 8 contract.

| Need | Owner | Boundary and why |
| --- | --- | --- |
| Represent content | document.structured | Reuse existing Section and line rules. Keep data independent of style, slide coordinates, IO and optional imports. |
| Count and split point groups | document.layout | Share the existing width and single-section pagination functions between legacy pagination and structured planning. The authorized count-only preflight stays specific to Outline. |
| Choose body positions | layout | New pure subpackage for planning mixed sections and placing multiple bodies, including two distinct policies for the same Section. It imports document only within the Product. Return immutable plans and in-memory placements. No fonts, colors or pptx types. |
| Select appearance | presentation.theme | One consumer. Keep immutable named palettes, typefaces and emphasis with the renderer. No theme package, template loading or shared mutable selection. |
| Encode and check | presentation | One writer and independent reader for both APIs. The writer retains common cover, header, footer, style resolution and native shapes. The verifier consumes the original plan, never writer traversal or placement output. |

Keep the PPT root inert. The decision to separate layout is driven by
independent variation of geometry and semantic content. A second writer or
external layout provider would justify revisiting a Protocol. For now use
typed values and functions. No adapter imports, discovery, workspace access,
indexes, model calls or product sessions in this path.

## Data contract

Use frozen slotted Python values in document.structured. All collection
fields require tuples, with exact supported item types. Reject invalid
values with ValueError during construction. Reuse the Outline single-line
rules (trimmed nonempty strings, maximum 160 characters, same character
exclusions). No numeric parsing or inferred units.

| Value | Contract |
| --- | --- |
| Document(title, sections) | One to twelve entries in order, each an existing Section, Comparison or Metrics. Bound the sum of UTF-8 bytes of all text occurrences to 16 KiB, including headings and repeated values, excluding separators. |
| Section(heading, points) | Existing one to twelve points. An Outline can supply its title and sections directly. |
| Comparison(heading, left, right) | Exactly two existing Sections with one to three points each. Their headings identify the alternatives. |
| Metrics(heading, items) | Two or three Metric(label, value) pairs. Both fields are author text, including any units. |

Repeated content is meaningful. No uniqueness or coercion. Do not add
implicit conversion from structured data back to text or silently flatten
structured content for edit, check or delegation. Those APIs keep their
Outline inputs and results. At the shared paginate entrance used by
render and check_pages, reject non-Outline inputs with ValueError before
any optional load or launch, including a Document with only Sections.
Keep Outline subclasses and the existing Section subclass allowance in
Outline. Use exact Section values in a new Document. The new API accepts
explicitly constructed Document values only. No file or URL resolution from strings.

## Placement and style contract

The public entry is presentation.render_document(document, *,
point_layout=PointLayout.LIST, theme=Theme.LAGOON, repair=False) returning
bytes. PointLayout lives in layout, Theme in presentation.theme. Reject
wrong document or option types (including bare strings for enum members
and non-boolean repair) with ValueError before loading the renderer.
Keep the signatures and supported-input behavior of render, native.build
and paginate. The explicit type error above applies to unsupported input.

1. Validate options, then plan once before loading pptx. Use the existing
   display width measure. Limit the title to 28 units and top-level section
   headings to 38. Number sections from one, retaining that number across
   continuations. A cover precedes all body pages. At most 37 slides.
2. LIST retains four positions and the existing 58-unit point limit.
   COLUMNS uses two equal columns, filling each row left to right, then
   top to bottom. Allow up to four points, each up to 26 units. Use the
   same ordered chunks for both policies. Keep a lone last point in the
   left slot. A fifth point requires explicit repair to start another
   slide. Reject excess width even with repair. No fallback or truncation.
3. Comparison has two fixed equal columns. In each, place its heading
   (up to 22 units) above up to three points (26 each). Metrics has two
   or three equal slots in author order. Put each large value (up to 9
   units) above its label (up to 18). Each compound group occupies exactly
   one slide. PointLayout affects plain Section only.
4. Use the existing 16:9 canvas, cover motif, reserve for header and
   footer, and non-overlapping, single-line, native text boxes. Place
   body content between 2.2 and 6.5 inches vertically. Preserve the
   original LIST geometry. The legacy look is LAGOON (teal, light paper,
   dark ink). INDIGO uses a different dark cover, light background,
   accent and display typeface. Both use the same size hierarchy and
   geometry. Theme maps semantic roles to explicit shape and run styling.
   No PowerPoint master editing or dependence on locally installed fonts
   at generation. Display width checks remain estimates.
5. Encode once in memory. Reopen those bytes once. Only return after
   successful verification. Scope all plans, options and resources to
   this call. Missing extra retains the existing RuntimeError. Propagate
   writer and reader failures, refuse structural mismatches with ValueError.
   No partial publication or automatic retry. A subsequent call is independent.

The planned body retains section number, content and arrangement. Check
the exact ordered native text independently of geometry production using
the original plan. Keep PPT-001 dimensions, box bounds, non-overlap,
slide count, section number, heading, title and exact folio checks.
Between heading and footer require points in order for either point policy,
left heading and points then right heading and points for Comparison, and
value then label for each Metric. Do not use a writer-provided expectation.
Placement and style fidelity are verified separately by manual examples.
Structural readback cannot prove glyph fit or actual screen appearance.

## Migration and verification

Ship together or revert together. Existing Outline identities, imports,
grammar, workspace grants, examples, commands, storage and session behavior
survive either way. After rollback callers of the new API must use the
9B version to regenerate mixed documents. Existing PPTX files remain
standalone. No automatic migration or additional gate.

| Need | Local evidence required from PPT |
| --- | --- |
| Legacy stability | Run the 9A probes and compare every slide XML part of the library example. Check equivalent LIST coordinates at both entry points, legacy subclasses and rejection of Document before any preflight launch. Exercise independent edit, preflight, delegation and hosted probes. |
| Data integrity | Invalid kinds and counts, nested line rejection, byte budget, immutable values and repeated strings. Exercise width limits, continuation, optional dependency absence and failure precedence. |
| Interchangeable layout and theme | Use one mixed document in all four combinations. Independently read presentation relationships, text, position, color and typeface. Compare two- and three-metric cases. Preserve ordered content and pagination across supported switches. |
| Faults and isolation | Inject omission or reordering within a compound body and require rejection then successful recovery. Measure one planning, encoding and readback pass. Check optional imports, package edges and cycles. |

No decision here on image sourcing, chart data, visual repair, persistent
authoring identities or Session orchestration. These require separate use
cases and design review. This decision concerns a library-first author.
