# 7C review

Three isolated reviewers independently assessed [the detail](slide-consumer-detail.md)
at `f247329fbb9173a2aae40bc3ce72ce2ba0134319` under the [profile](../governance-profile.md)
and local master `e3eee9793c5eb572191bbf88a777b464b7eeb649` before synthesis.

- c7_owner passed. Explicitly close the process host in addition to the graph.
- c7_dep passed. Pass only edit operations and the launch lease to the respective
  tasks. Independent use does not imply separately granted filesystem facets.
- c7_compat passed. Use tampered source on retry and count actual launches.

Rechecked the workspace provider, both consumers and ProcessHost. They support
the reviewed flow with fixture-owned cleanup. No blockers or semantic changes.
Codex root accepts the validation detail for Harness capability verification.

## Local evidence

The explicit scripts/arch/slide_consumer.py run passed on Linux with the
managed pytest wrapper. A workspace-only graph checked a generated SVG,
edited its title and checked the result after denial, simulated cancellation
at the handle boundary and changed-source rejection. The host accepted three
plans including the cancelled check. After graph disposal the stale launch
failed. No Coding Product, programming adapter namespace, import graph or
LSP runtime module was loaded. The standard workspace provider retains its
normal authority requirements. This proves separate consumption only.
