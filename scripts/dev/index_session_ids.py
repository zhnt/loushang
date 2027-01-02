"""Build disposable ID hints for a large private local transcript directory."""

from __future__ import annotations

import argparse
from pathlib import Path

from loushang.harness.transcript.session_catalog import AgentTranscriptSessionCatalog


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-dir", type=Path, required=True)
    parser.add_argument(
        "--incremental",
        action="store_true",
        help="Reuse verified unchanged headers, rebuilding fully if the hints are unavailable",
    )
    args = parser.parse_args()
    try:
        count = AgentTranscriptSessionCatalog(args.session_dir).rebuild_large_id_index(
            incremental=args.incremental
        )
    except (OSError, RuntimeError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Indexed {count} session headers")


if __name__ == "__main__":
    main()
