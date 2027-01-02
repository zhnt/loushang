# 9C feasibility checks on existing runtime contracts

[Accepted design](decisions/accepted/PPT-003-authoring.md) · [Review](authoring-review.md)

## Scope

These Linux experiments tested existing dependencies at 2b966bbae. No
authoring library or production transport is present in this design change.
An isolated manual probe exercised the real AgentProductSession execution
pipeline, a disposable memory transcript and a local prepared test adapter.
No credentials, live model, external transport, host runtime or Coding
session were used. The probe is outside automatic test discovery.

## Session experiment

Use the fixtures in the [Harness contract suite](../../../../tests/harness/session/test_agent_product_contract.py)
with an empty in-memory transcript rather than the helper with seeded
history. Use the existing text-only test model, disabled retry, no active
tools, no initial catalog and one standard capability runtime per case.
Count graph binding, calls at the prepared adapter and local emissions.
At the adapter, require the first invocation, an admitted request, one
user input matching the fixed prompt and no tools before emitting text.
Use one valid point-section JSON sample. Only the normal case should
qualify. Inspect original agent.message entries, role and part types,
identity, full text, stop reason and error alongside input disposition.
Settle interrupted work and dispose each binding.

| Scenario | Attempts at adapter | Local emissions | Observation |
| --- | ---: | ---: | --- |
| Normal stop | 1 | 1 | Matching authoritative user and assistant text qualified |
| Length stop | 1 | 1 | Valid JSON was insufficient |
| JSON plus an absent tool call | 2 | 1 | The host's single-use guard refused further transport. No qualifying transcript |
| Denied at adapter | 1 | 0 | No response emitted |
| Different prompt submitted | 1 | 0 | Prompt equality failed before emission |
| Cancelled during streaming | 1 | 1 | Aborted, joined and settled, generator closed |
| Fault after text delta | 1 | 1 | No committed final assistant answer |
| Wrong expected identity | 1 | 1 | Otherwise valid messages were refused |

Eight scenarios passed in two runs of the managed non-live wrapper. Each
bound once and released the transcript. Harness warned that the default
tool selection denies all tools. No attempt was made to enable them.
The changed-prompt case simulated a mismatch at the adapter. It did not
exercise a real extension or a remote provider. A local emission means
the first output of this fake adapter, never a network call.

## Parser experiment

With a mapping requiring a title and forbidding other properties, the
existing [AI parser](../../../../src/loushang/ai/structured.py) returned an
object with a different field. A repeated title left only the last value.
A length-stopped message with parseable text also yielded data. These
observations explain why the authoring contract separates host completion
evidence, strict raw-text decoding and document validation.

## Remaining work at design time

See [9C verification](authoring-verification.md) for subsequent results.

Implement the small caller and decoder, exercise the full data contract,
and validate explicit review through render with the 9B regression cases.
Test the actual preflight mutation path, deadlines and cancellation combined
with failed cleanup before qualifying any Session adapter. The experiments
do not certify a production adapter, an actual provider payload, or model
quality. The generic Agent and Harness require no changes for this design.
