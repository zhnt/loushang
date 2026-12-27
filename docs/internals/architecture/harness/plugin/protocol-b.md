# B · One directory validation

Detailed refinement of [stage A](protocol-a.md) and [offline parsing](phase1-offline-package-design.md)
under [PA1](protocol-artifacts.md). [Review and delivery](protocol-evidence.md).
Only the internal handoff and reuse within validate_package change. No external
contract or diagram changes.

## Manifest

The validation caller needs all prerequisite errors and partial report fields.
Host parsing needs the first failure with its own path and message. Keep these
adapters. In packages.manifest bind a capture to its decoded object and tuple
of prerequisite diagnostics in one private operation-local value constructed
directly from the capture. No caller-provided payload or flag that skips
validation. Keep the JSON tree private to this synchronous pipeline and use
read-only access without rewriting lists or canonical bytes. Validation maps
JSON and type errors and projects partial fields as today. Only after no
prerequisite errors pass this value through a private directory path to the
same resolution routine as host parse. Replace the internal capture argument.
Retain A's identity check, source and root checks, digest of original bytes,
single index construction and indexed engine check. Host parse, logical files,
approved conformance and later revalidation retain independent evidence.

## Documents

Keep A's path groups and lazy reservation-order reads. Store exactly one
DeclarationComparison or immutable failure (code and text only) per document
path in a call-local map. On first access capture and decode with unchanged
bounds. Convert read or codec failure once. Replay it with each item's ID,
owner and path in original order. Successful documents retain one comparison
and local counts, one envelope comparison per common key, constant expected
lookup per reservation and a final exact-set pass over successes in first
access order. Resource, Definition and action checks keep their original
responsibilities and precedence. No grouping across separate roots, calls,
aliases beyond existing path equality, or trust contexts. No filesystem
enumeration or build. Drop the map on return or error. If a file changes
between items, use the first bounded observation, including failure, for
that document. This does not promise atomicity across different files.

## Proof

Count capture, decode, prerequisite check, index and indexed check once per
valid manifest. Check early invalid engine before missing files. Count one
document read and decode for valid and malformed shared inputs with 1, 4,
8 items, one attempted read and zero decodes on read failure, ordered item
diagnostics and fresh results after repair or replacement. Compare real
single and composite inputs and unrelated file access. Maintain existing
Wheel build count and independent host checks. Roll back to A without
storage changes.
