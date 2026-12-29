# PPT-003 — From a brief to a reviewable document (9C)

- Authority — normative PPT-local architecture, component and detailed contract
- Design status — accepted, see [review](../../authoring-review.md)
- Implementation status — local offline library and host probe, see [verification](../../authoring-verification.md)
- Owner — PPT
- Parent [ARD-037](../../../decisions/accepted/ARD-037-ppt-product.md) · [PPT-002](../accepted/PPT-002-structured-presentations.md)

## Outcome and options

An author asks in natural language for a presentation for a particular
audience. A single bounded request proposes the narrative in section order
and the content of every section. The author inspects or replaces the
proposal before choosing a layout and publishing. Example input could be
a request to help librarians decide on a four-Friday pilot with 30 seats.
The result may compare schedules and list checks. It must not be treated
as evidence that any attendance actually occurred.

At 2b966bbae the [existing suggestion](../../../../../../src/loushang/ppt/delegation/outline.py)
requests plain text from a separate Coding Product. Requiring that path
would couple basic authorship to Coding and lose mixed groups. Direct
provider calls inside PPT would duplicate host policy and bypass Session
model preparation. Separate model calls per page add retries, mutable
intermediate state and extra approvals before we have a use case for them.
Choose one optional authoring component behind an injected text completion
port. No changes to any other Product or platform contract.

## Components and ownership

Internal dependencies, extending the PPT-002 diagram by one edge

    authoring ────> document <──── programming
                       ↑   ↑
                       │   └────── delegation
                     layout
                       ↑
                  presentation ──> document

- The caller supplies an explicit host capability and owns the decision
  to send the brief. It owns presentation review, layout, theme, publication
  and any subsequent revision request. A prompt or model response grants
  no authority. There is no default model or automatic handoff.
- ppt.authoring owns brief validation, one request, response grammar and
  conversion. Keep the source Protocol and orchestration with this caller.
  A private codec handles syntax. No session, retry, queue or tool runtime.
- [document](../../../../../../src/loushang/ppt/document/structured.py)
  remains the sole owner of semantic value invariants. Reuse its frozen
  types directly. No parallel document schema for storage.
- Existing layout and presentation own fit, repair and serialization.
  Authoring returns a candidate Document. It does not plan, render, write,
  confirm or automatically repair it. An explicit render_document after
  review plans once. Content may pass grammar and still need shortening.
  The old outline and workspace paths remain independent.

The single new source edge is authoring to document. No eager root imports,
plugins, directory scans or new indexes. No AI, Agent, Harness, AppServer,
Coding, pptx, theme or renderer import in authoring. Host composition and
manual integration probes can know both sides. All PPT-001 and PPT-002
clauses survive. Their earlier diagrams omit this additive edge.

## Caller and host contract

    class DraftSource(Protocol):
        async def complete(self, prompt: str, /) -> str: ...

    async def draft(brief: str, *, source: DraftSource) -> Document: ...

The borrowed port represents a trusted host operation, never a raw stream
or an authority inferred from text. It returns only a confirmed final
answer or raises. Provide no global configuration, hidden provider selection
or service locator. No factory object is required in PPT. Scope creation
and cleanup belong inside the host call. Offline deterministic sources can
implement the same contract without any Session.

For a Session-backed source, the host must provide the following guarantees.
These are eligibility conditions for injection, with no new Harness API.

1. Explicitly admit the selected destination, exact complete prompt and
   bounded generation budget before dispatch. Reject denied or stale
   permission. No external request or automatic alternate route on denial.
   Use a fresh isolated text-only Product turn, no history, tool access,
   extension commands, queued work, automatic retries or background turns.
   A host unable to enforce these conditions must decline.
2. Reuse the standard [AgentProductSession](../../../../../../src/loushang/harness/session/agent_product.py)
   path. Harness owns admission, the single capability graph, model input,
   context budget and transcript. Agent owns loop and cancellation.
   AI owns provider transport. Keep the
   [model call boundary](../../../harness/session-model-call-closure-boundary.md).
   Never issue a second direct AI call in parallel. No workspace, plugin
   catalog, delegated Coding or Tools are required to draft.
3. Require the exact prompt to survive preflight and check the prepared
   user input before transport. Host admission covers the fixed system
   context too. A successful [execution result](../../../../../../src/loushang/harness/session/prompt_execution.py)
   with accepted and model_started true and no failure code is necessary
   for execute_prompt. It only describes input disposition. The host also
   confirms the same binding and completed idle turn, exactly one matching
   user message and one final assistant message in the authoritative
   transcript. Require normal stop, no error, only text parts in order and
   no other interaction. Exclude projections, partial streams, length,
   errors, tool calls, stale identity and ambiguous completion. Bound
   aggregate output during collection. Never repair a partial stream.
4. The host enforces finite deadlines, bounds and revocation at use time.
   On abort or timeout stop the owned run, join it and dispose its scope
   including partial construction. On success finish cleanup before returning.
   Keep custody of incomplete cleanup and surface failure. Cancellation
   propagates after settlement, including when cleanup fails, with the host
   retaining the secondary diagnostic. PPT never retries an uncertain
   dispatch. The host owns transcript retention. No promise of remote undo.

## Data and failure contract

Validate a trimmed, nonblank plain string of up to 4,096 UTF-8 bytes.
Reject invalid Unicode, control and format characters except embedded LF.
Do this before calling the port. Use a fixed instruction prefix, then a
JSON-encoded brief as data. Never dispatch the brief as command text.
Include a concise grammar, grouping and PPT-002 width guidance. Ask for an
audience-oriented sequence, only supplied facts and figures, no invented
evidence and no Markdown. This is guidance. Only the author can confirm
factual accuracy and intent.

The response is one JSON object. This local exchange is versioned by the
literal string ppt.draft.v1. All listed fields are required and exhaustive.
Array order and repeated strings matter. Each item in sections uses exactly
one of these shapes.

    {"version":"ppt.draft.v1","title":"Pilot","sections":[
      {"kind":"points","heading":"Setup","points":["Check lighting"]},
      {"kind":"comparison","heading":"Hours",
       "left":{"heading":"Now","points":["Close at 7"]},
       "right":{"heading":"Trial","points":["Close at 9"]}},
      {"kind":"metrics","heading":"Limits","items":[
        {"label":"Seats","value":"30"},{"label":"Fridays","value":"4"}]}
    ]}

Bound raw response to 32,768 UTF-8 bytes including JSON syntax. Reject
non-string responses, unsupported versions, unknown fields, numbers,
nulls, booleans, nonfinite constants, duplicate keys at any depth,
invalid Unicode, excessive nesting and trailing non-whitespace. The bare
grammar admits at most five nested containers. One strict JSON decode,
no code evaluation, coercion, repair, links, file fetches or second parse.
Array elements map in order to tuples, with each kind constructed using
Section, Comparison or Metrics and Metric. Reuse Document's 16 KiB
aggregate text limit and nested checks. The AI
[structured parser](../../../../../../src/loushang/ai/structured.py) alone
cannot prove unique keys or full shape for mapping schemas. If using
provider format hints, keep the original confirmed text for PPT validation.

Use ValueError with bounded, content-free diagnostics for invalid brief or
response, suppressing raw parser context in displayed errors. Propagate
host refusal, cancellation, timeout and cleanup failures separately.
No prompt, answer or partial document in Product logs. An explicit new
request can include corrections chosen by the author. No implicit history,
resend, publication, tool activation or state migration.

## Verification, limits and rollback

| Scenario | Required local evidence before implementation closure |
| --- | --- |
| Brief and response | Zero dispatch on rejected input. One call on a valid brief including command-like text. Exercise every kind, duplicates, hidden fields, limits, Unicode, malformed and truncated input, and recovery in a fresh request. |
| Isolation | Import and draft without renderer or platform. Confirm no workspace scan, service bootstrap or graph build in the library. Verify one graph in a real offline Harness Session with synthetic or prepared test transport. |
| Completion and lifetime | Check authoritative success, denial before transport, valid JSON with length/error stop, changed identity or prompt, interruption, cancellation, failed cleanup and no retry. No accepted candidate on any unconfirmed path. |
| Author decision | Inspect native order after an explicit render of the reviewed result. Exercise a valid but overwide draft and manual correction. Neither fit failure nor refusal mutates the caller's existing document. Preserve the 9B probes. |

A host fixture is evidence for an adapter pattern only. Production Session
composition, live providers, automatic fact checking, partial-page revision,
durable history and visual correction need separate decisions. Keep probes
manual and non-live. No PR gate changes. Revert the new optional package,
probe and documentation as a unit. Existing commands, documents and
workspaces are unaffected.
