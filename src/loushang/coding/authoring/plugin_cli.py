"""Installed author command. Keep the existing SDK verbs callable on their own."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn, cast

_VERBS = ("keygen", "sign", "verify", "publish", "release")
_GUIDE = """
Signed document releases on POSIX (add --json for automation)
  keygen KEY_FILE                           create a private Ed25519 key
  sign KEY_FILE PUBLISHER WHEEL             create a detached proof
  verify WHEEL                              require trusted signature
  publish NEW_DIR WHEEL...                  copy signed Wheels into a local snapshot
  release PROJECT NEW_DIR --key-file KEY_FILE --publisher NAME
      Build once, prove use in a disposable workspace, sign and publish locally.
      Keep private key files outside projects and repositories. Pass paths only.
      Configure publisher trust separately. No command uploads artifacts.
"""


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        self.print_usage(sys.stderr)
        self.exit(2, "Invalid arguments. See loushang-plugin --help.\n")


def _arguments(argv: Sequence[str]) -> argparse.Namespace:
    verb = argv[0]
    parser = _Parser(prog=f"loushang-plugin {verb}", allow_abbrev=False)
    if verb == "release":
        parser.add_argument("project", type=Path)
        parser.add_argument("directory", type=Path)
        parser.add_argument("--key-file", type=Path, required=True)
        parser.add_argument("--publisher", required=True)
    elif verb == "publish":
        parser.add_argument("directory", type=Path)
        parser.add_argument("wheels", nargs="+", type=Path)
    else:
        if verb in ("keygen", "sign"):
            parser.add_argument("key_file", type=Path)
        if verb == "sign":
            parser.add_argument("publisher")
        if verb != "keygen":
            parser.add_argument("wheel", type=Path)
    parser.add_argument("--json", action="store_true", help="emit one versioned report")
    return parser.parse_args(argv[1:])


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] not in _VERBS:
        from loushang.plugin.__main__ import main as offline

        if args and args[0] in ("--help", "-h"):
            print(_GUIDE)
        return offline(args)
    verb = args[0]
    options = _arguments(args)
    result: dict[str, object] = {"schemaVersion": 1, "command": verb}
    try:
        from loushang.coding.authoring.release import run

        run(verb, options, result)
    except Exception:
        result.update(status="failed", failedStage="environment", hint="Check the installed POSIX author tools.")
    failed = result["status"] != "passed"
    if options.json:
        print(json.dumps(result, sort_keys=True))
    elif failed:
        print(f"{verb} failed at {result['failedStage']}. {result['hint']}", file=sys.stderr)
    elif verb == "keygen":
        print(f"publicKey {result['publicKey']}\nkid {result['kid']}")
    else:
        print(f"{verb} passed · {result['evidence']}")
        for row in cast(list[dict[str, str]], result["artifacts"]):
            print(f"{row['pluginId']} {row['version']} SHA256 {row['sha256']}")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
