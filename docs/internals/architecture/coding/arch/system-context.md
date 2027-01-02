# Coding Arch System Context

[Coding Arch Architecture](README.md)

## Status

- Authority: descriptive — Current black-box context
- Design status: proposed
- Implementation status: implemented
- Owner: Coding Product

## Logical Context

```mermaid
flowchart LR
    USER["CLI user"]
    MODEL["Coding model / agent"]
    CODING["Coding Product composition"]
    WORKSPACE[("Repository source tree")]
    POLICY["Harness tool policy and workspace authorization"]
    LSP["coding.lsp optional semantic provider"]

    ARCH[["coding.arch"]]

    USER -->|bounded query / boundary gate| ARCH
    MODEL -->|inspect_import_graph| ARCH
    CODING -->|activation and tool binding| ARCH
    ARCH -->|read-only source scan| WORKSPACE
    ARCH -->|authorized model tool execution| POLICY
    ARCH -.->|future optional semantic-fact port| LSP
```

The optional LSP edge is Target-only and is not part of the initial Current
Capability graph.

## External Actors And Systems

- CLI users request deterministic JSON queries and optional boundary-gate exit
  behavior.
- The Coding model requests bounded architecture observations through one
  policy-governed tool.
- Coding Product composition selects activation mode, tool pack and runtime.
- The repository source tree supplies read-only facts; observed imports do not
  become normative architecture automatically.
- Harness supplies the import graph engine, authorization, workspace
  containment and tool hosting.
- The engine's language-specific providers adapt source syntax and layout.

## Physical Context

```text
python -m loushang.coding.arch
  -> coding.arch.cli
  -> ImportGraphAnalyzer
  -> PythonImportGraphProvider
  -> repository files
  -> optional versioned cache
  -> bounded JSON result

Coding Agent tool call
  -> Harness tool gateway / policy
  -> ImportGraphToolRuntime
  -> ImportGraphAnalyzer
  -> bounded JSON-compatible result
```

The CLI and model tool share graph/query owners but have separate boundary
adapters. Cache storage is an optimization and not an authoritative source.

## Parent And Sibling Boundary

Coding owns Capability activation, configuration and final tool exposure.
Harness Workspace Tools owns the shared analysis contract. A future LSP
relationship is approved and modeled by the Coding parent. Arch owns that
consumer port and LSP owns its adapter.
