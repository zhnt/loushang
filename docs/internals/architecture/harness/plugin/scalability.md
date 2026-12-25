# Plugin admission and lifecycle scalability

- Authority: delivery and verification record for Harness Plugin and Coding
- Design status: not-applicable
- Implementation status: in progress
- Method: e3eee9793c5eb572191bbf88a777b464b7eeb649

## Phase 3A baseline

Use [the manual scalability probe](../../../../../scripts/arch/plugin_scalability.py)
via the managed non-live wrapper outside PR routes. At 68d704bb9, lose only
the instance seal in a pre-fence Linux workspace, then automatically prepare,
acquire a local lease and close. Cap each import page at one record to expose
the cost of pagination independently of machine timing. Each disable and
enable pair is followed by acquisition of the new revision. Each fixture
also contains an initial cycle.

| Disable and enable pairs | Additional closed sessions | Import pages | Historical selection lookups | Warm pages and lookups |
| --- | ---: | ---: | ---: | ---: |
| 0 | 4 | 11 | 32 | 0 |
| 0 | 32 | 67 | 200 | 0 |
| 4 | 32 | 83 | 824 | 0 |

The continuous import already keeps the Desired capture and control state
across matching pages. Each page still validates every prior activation
and direct host against Desired, and traverses direct hosts again during
cleanup. This compounds cost as both histories grow. These are in-memory
validation calls, distinct from journal reads or index rebuilds.
The [earlier CLI replay](lifecycle-upgrade.md#cli-and-rollback) separates
first tool and close and remains a regression obligation.
