"""Run the local portion of the same check plan used by Actions."""

from __future__ import annotations

import argparse
import json
import sys

from run_checks import commands, run
from select_checks import ROOT, local_paths, select


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--pr-fast", action="store_true")
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    plan = select(local_paths(args.base), full=args.full, pr_fast=args.pr_fast)
    artifact = ROOT / ".artifacts/check-plan.json"
    artifact.parent.mkdir(exist_ok=True)
    artifact.write_text(json.dumps(plan, indent=2) + "\n")
    pending = []
    scopes = list(plan["checks"].items())
    # The local Coding regression includes the same offline inventory as its
    # PR unit route, with E2E smoke additionally eligible in the full route.
    scopes.extend(
        (f"unit_{package}", True)
        for package in plan["unit_packages"]
        if package != "coding" or not plan["checks"]["coding"]
    )
    scopes.append(("e2e_smoke", plan["e2e"]))
    apphost_already_checked = False
    for scope, selected in scopes:
        if not selected:
            continue
        reason = "; ".join(plan["reasons"].get(scope, ["PR fast route"]))
        print(f"{scope}: {reason}", flush=True)
        # The full Harness scope runs first and includes tests/harness.
        harness_already_checked = scope == "unit_harness" and plan["checks"]["harness"]
        prior_coverage = {
            "harness_already_checked": harness_already_checked,
            "apphost_already_checked": apphost_already_checked,
        }
        try:
            planned = commands(scope, **prior_coverage)
        except ValueError:
            pending.append(scope)
            continue
        if args.plan_only:
            for command in planned:
                print("  " + " ".join(command))
        else:
            run(scope, **prior_coverage)
        if scope == "apphost":
            apphost_already_checked = True
    if pending:
        print(
            "Platform/installation/real-LSP checks still required in Actions: "
            + ", ".join(pending)
        )
    print(f"Plan: {artifact}")
    if sys.platform == "win32" and not args.plan_only:
        print(
            "Legacy Make-based scopes currently require Make; plan generation is cross-platform."
        )


if __name__ == "__main__":
    main()
