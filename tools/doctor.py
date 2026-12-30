#!/usr/bin/env python3
"""Run selected UnityForge diagnostics as a single local JSON report."""
import argparse
import json
from pathlib import Path
import zipfile

from inspect_unity_build import classify
from audit_unity_project import audit
from scan_compatibility import scan
from inspect_ipa import inspect
from analyze_build_log import analyze
from audit_asset_references import audit as audit_references


def report(project=None, input_build=None, ipa=None, log=None, defines=None):
    results = {}
    blockers = []
    def run(name, fn):
        try:
            results[name] = fn()
        except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
            results[name] = {"error": str(error)}
            blockers.append(name)
    if input_build is not None:
        run("input", lambda: classify(input_build))
    if project is not None:
        run("project_inventory", lambda: audit(project))
        run("compatibility", lambda: scan(project, set(defines or ())))
        run("asset_references", lambda: audit_references(project))
        counts = results.get("asset_references", {}).get("counts", {})
        if counts.get("duplicate-guid") or counts.get("null-script"):
            blockers.append("asset_references")
        if any(x["severity"] == "error" for x in results.get("compatibility", {}).get("findings", [])):
            blockers.append("compatibility")
    if ipa is not None:
        run("ipa", lambda: inspect(ipa))
        architecture = results.get("ipa", {}).get("architecture")
        if architecture is not None and architecture not in ("arm64", "fat (arm64 present)"):
            blockers.append("ipa_architecture")
    if log is not None:
        def review():
            with Path(log).open(encoding="utf-8-sig", errors="replace") as entries:
                return analyze(entries)
        run("log", review)
        if results.get("log", {}).get("primary"):
            blockers.append("log")
    return {"results": results, "review_required": list(dict.fromkeys(blockers)),
            "note": "Diagnostics only; a clean report does not establish build, signing, or device compatibility."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path)
    parser.add_argument("--input", dest="input_build", type=Path, help="Local compatible Unity build folder or ZIP")
    parser.add_argument("--ipa", type=Path)
    parser.add_argument("--log", type=Path)
    parser.add_argument("--define", action="append")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    if not any((args.project, args.input_build, args.ipa, args.log)):
        parser.error("Select at least one input")
    output = report(args.project, args.input_build, args.ipa, args.log, args.define)
    print(json.dumps(output, indent=2))
    return int(args.strict and bool(output["review_required"]))


if __name__ == "__main__":
    raise SystemExit(main())
