# 11G+ Product Composition Selection verification

- Authority: local implementation evidence for [ARD-040](../decisions/accepted/ARD-040-product-composition-selection.md)
- Owner: Coding and Hosted integration
- Design status: [accepted after two independent review rounds](product-selection-review.md)
- Implementation status: local

## Scope

Baseline 37a6be233. [Components](product-selection-design.md) and
[example commands](../../../en/user-guide/lmux.md) describe the new choice.
No command, service role, or runtime policy grants installation, activation or
tool authority through this field. No workflow, merge checks or verification
routes were added. The existing create-field inventory names the additional
keyword-only input. The package budgets remain unchanged.

## Local exercises

- Run tests/coding/probe_product_selection.py explicitly using the managed
  non-live runner. It covers exact legacy and extended shapes, malformed
  values, resume overrides, unsupported injected owners, operation replay
  across catalog instances, canonical header and receipt, and real Hosted
  close, reopen and first turn with a synthetic model. Changed fingerprints
  and retired IDs refuse the detached writer and input, leave the binding
  inactive and preserve the transcript byte for byte.
- Embedded set, CLI, history and comparison selection checks covered explicit
  minimal with an Arch settings key, omitted inference, unknown keys and
  preserved fork evidence. A separate three-process replay created a workspace
  on 11G, appended on the candidate and read the accumulated transcript back
  on 11G. This exercises a compatible original workspace. Old binaries cannot
  enforce the new drift refusal on nonstandard histories.
- GUI local React exercises covered direct and workspace draft selection,
  model and reasoning retries without recreating a bound Session, and
  ambiguous publication without automatic submission. Five focused exercises
  and all 70 existing conversation and local host checks passed. TypeScript
  compilation and 36 Rust AppClient tests with the frontend feature passed.
  Linux lacks WebKitGTK 4.1 development packages. The native Tauri window
  and platform packaging were not built. No live model or remote host used.

## Cost and isolation

Fresh Linux processes observed one registered workspace, one synthetic turn
and ten catalog plus /plugins reads with coding.arch always and coding.lsp
disabled. Function calls were counted in the Python main and worker threads.
Audit counters measure this process, excluding child internals. They are
neither timing benchmarks nor claims of zero existing startup work.

| Creation | Snapshot verification and indexing | Contribution index decodes | scandir | Child starts |
| --- | ---: | ---: | ---: | ---: |
| 11G default | 1 | 8 | 90 | 6 |
| Candidate omitted | 1 | 8 | 90 | 6 |
| Explicit standard | 1 | 8 | 90 | 6 |
| Explicit minimal | 1 | 0 | 34 | 6 |
| 11G with architecture plan injected at the test header hook | 1 | 30 | 286 | 6 |
| Explicit architecture | 1 | 30 | 286 | 6 |

Default and explicit standard matched throughout. Six additional listdir
calls vs the control checkout all came from Python importlib.metadata looking
at python311.zip. The plugin directory checks were unchanged. Repeated
observation added zero contribution index builds, manifest decodes, directory
reads and child launches. Existing in-memory command and front matter parsing
continued. No import attempts for Arch implementations outside architecture
or disabled LSP implementations in any scenario. Architecture exposed
inspect_import_graph with the enabled provider. Minimal held no plugin revisions.

The architecture control used only an in-process fixture overriding the old
fixed header hook with the canonical architecture plan. 11G had no public
selector here. This isolates selection overhead from the existing cost of
admitting a larger set. Aggregate open listdir was 78 for that control and 85
on the candidate. These measurements do not claim to optimize the existing
activation work.

## Installed path

Built the wheel at 77fd2cbef. A first concurrent run stopped before the
terminal opened. On its own the terminal opened but creation refused the
mixed wheel plus editable distribution exposed by the fixture's shared
site-packages path. A diagnostic copy traced this to installed distribution
evidence, so the fixture was rebuilt with only the wheel and its dependencies.
The clean environment reported a single Loushang distribution and 41
compatible packages. No origin checks, deadlines or permissions were changed.

A private Linux PTY running installed lmux created a CWD Session using
/new-with cwd coding-architecture Work, displayed /plugins and /lsp,
detached, stopped and restarted the service and attached the same Work tab.
After detach a local probe called the production Rust frontend Backend with
that service's record root. The workspace bridge refused empty, null,
resume-with-choice and unexpected selection on the default action. It
created a temporary minimal Session and a default Session. The persisted
headers contained exactly the three expected IDs. The test stopped its
private service. The real bridge interaction and React exercises were
separate, without simultaneous controllers.

The first restart fixture omitted client/application close. Correcting its
ownership order released continuity. A concurrent architecture turn crossed
the existing ten-second bound. With other suites idle the same case passed
without changing its deadline.

## Final check groups

The initial AppServer code exceeded its existing G11 line limit by three.
Simplified codec shape validation and consolidated AppService open checks
in 77fd2cbef. With unchanged limits the combined rerun passed 176 checks
covering G11/G12 architecture, create-field inventory, AppServer protocol,
AppService runtime, HarnessTUI shell, Hosted application and catalog, both
opt-in Hosted probes and architecture documentation. Embedded CLI and set
selection passed 30 focused cases. Ruff passed on the modified Python files,
targeted mypy with silent imports passed on 14 source files, and rustfmt
passed on all modified Rust files. All Python test runs used the managed
runner with non-live and skip-host-runtime selectors. No full repository or
remote CI run is claimed.

A second clean installation run used the direct live create-composed action
on a GUI view after both workspace creations. The initial snapshot included
the two workspace IDs. The direct action added an architecture Session.
After closing the view, stopping and starting the private service again,
a fresh Rust client snapshot contained all three original GUI Session IDs.
The four headers including the lmux Session retained their original set IDs.
The GUI also describes each choice in English and Chinese, with a labelled
default that still omits the field. TypeScript and translation checks passed.
The five targeted React exercises passed again with accessible descriptions
for each option and the original omitted value on a fresh draft.
