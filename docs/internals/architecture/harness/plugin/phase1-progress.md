# Plugin SDK independence delivery evidence

- Authority: descriptive evidence for the [Phase 1 goal](phase1-goal.md)
- Source baseline: `5d249b08a` (Product source identical to `d908ba786`)
- Status: in progress, 2026-12-24

## 1A observations before moving symbols

With repository Python 3.11, run `PYTHONPATH=src python scripts/arch/plugin_sdk_snapshot.py`
using the project environment. Two fresh processes produced identical
[observations](evidence/phase1-v2-sdk.json). The file contains root and
PLC8 exports, call shapes and type aliases, per-file imported symbols,
artifact hashes and CLI validate results. Importing the root alone loaded
218 Harness modules in this environment. The count is diagnostic only.
There were 36 direct Harness import statements across 12 Plugin files.
The script writes only to a temporary directory. Compare symbol identity
within each interpreter as well as call shapes across revisions. Internal
module names in type alias repr may change when canonical values move.

Local managed non-live baseline on Linux with the workspace disk runtime:
`tests/harness/plugin_authoring`, `tests/harness/capabilities/test_component_host.py`,
`tests/harness/capabilities/test_graph_binding.py`, `tests/harness/worker/test_protocol.py`,
`tests/harness/resources/plugins/test_selection_records_v2.py`,
`tests/architecture/test_plugin_lifecycle_plc8_contract.py` and
`tests/architecture/test_plugin_sdk_purity.py`: 220 passed, 3 skipped, 1 failed.
The pre-existing PLC8 managed action source assertion expects two assignments
in agent_product.py. One now resides in session_graph_lifecycle.py. Keep this
visible separately from ABI checks. The three purity skips provide no evidence
of independence. Selection record tests cover stored format only. Full
workspace replay, rollback, and CLI coverage remain pending.
