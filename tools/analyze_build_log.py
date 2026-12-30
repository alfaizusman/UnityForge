#!/usr/bin/env python3
"""Classify common Unity, Xcode and CI build failures without exposing raw log lines."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Specific root causes rank above generic downstream symptoms.
RULES = (
    ("serialized-layout", 100, r"extra field .*in the player|script class layout is incompatible between the editor and the player|fields serialized in editor",
     "Editor/player serialized fields differ. Inspect conditional compilation around fields, then rebuild Addressables and player."),
    ("billing", 99, r"recent account payments have failed|spending limit needs to be increased|billing.*(?:blocked|failed)|exceeded.*(?:actions|compute).*quota",
     "CI did not have available compute. Check billing/usage rather than modifying Unity source."),
    ("compiler-scope", 99, r"\berror CS0136\b",
     "C# local name conflicts with an enclosing scope. Compile the affected block with a real compiler; syntax-only parsing misses this."),
    ("input-download-gone", 97, r"curl: \(22\).*?(?:error:|HTTP)\s*410\b|HTTP (?:error )?410 Gone",
     "Input download is gone or expired. Identify the failing download step and renew only its authorized URL; do not retry the expensive build."),
    ("compiler", 98, r"\berror CS\d{4}\b",
     "C# compile error. Inspect the first compiler error, missing assembly, namespace, or API signature."),
    ("package-manager", 97, r"async hook stack has become corrupted|failed to resolve packages|error while resolving packages",
     "Unity Package Manager failed. Check the pinned package manifest, connectivity and editor log; retry only if transient."),
    ("native-linker", 95, r"undefined symbols for architecture|\bIL1005\b|unresolved external symbol|library not found for -l",
     "Native or IL2CPP link failure. Inspect the symbol and its providing library for the target architecture."),
    ("localization", 93, r"no location found for key\s*=\s*locale|no locales available",
     "Localization catalog or locale assets are missing. Rebuild Addressables for the target, verify catalog keys and startup references."),
    ("missing-reference", 91, r"missingreferenceexception|nullreferenceexception|missing (?:script|component) reference",
     "A runtime reference is missing. Locate the first stack frame and inspect serialized GUID/fileID links; later exceptions may be secondary."),
    ("unity-license", 90, r"no valid unity editor license|license activation failed|failed to activate license|no valid license found",
     "Unity licensing failed. Verify activation and return-license logs; do not retry game compilation blindly."),
    ("xcode-signing", 88, r"no profiles for .* were found|code signing .* failed|requires a provisioning profile|signing certificate.*not found",
     "Xcode signing or provisioning blocked the build. Verify signing configuration for the intended distribution."),
    ("xcode-architecture", 87, r"building for ios.*(?:built for|linking in object file)|wrong architecture|not a thin arm64 mach-o|mach-o.*incompatible architecture",
     "Check device ARM64 vs simulator/host architectures and native plugin slices."),
    ("checkout", 86, r"couldn't find remote ref|could not read from remote repository|fatal: repository .* not found",
     "Source checkout failed before compilation. Confirm the requested ref and repository access."),
    ("disk", 85, r"no space left on device|disk quota exceeded",
     "Runner storage is exhausted. Check workspace and intermediate build sizes."),
    ("ipa-zip", 84, r"badzipfile|bad crc|zipfile.*corrupt|zip64.*(?:invalid|error)|inappropriate file type or format",
     "IPA archive or extraction failed. Inspect archive structure, entries and CRC; rebuild from clean ZIP metadata if needed."),
    ("assetbundle-platform", 92, r"AssetBundle.*(?:not built for (?:this|the current) platform|wrong build target|different (?:build )?target platform|incompatible platform)",
     "The bundle may target a different platform. Rebuild from authorized source assets using BuildTarget.iOS and the matching Unity version; never rename a Windows bundle to pretend compatibility."),
    ("addressables", 70, r"addressable content build failure|failed to build addressables|sbp errorerror|addressables build failed",
     "Addressables failed. Read earlier serialization, script, catalog or packing errors before changing localization."),
    ("unity-exit", 20, r"unity process exited with code [1-9]\d*|error building player|buildfailedexception",
     "Unity returned a failure result. Inspect earlier specific errors; this line alone does not identify the cause."),
    ("generic-exit", 10, r"process completed with exit code [1-9]\d*|command phasescriptexecution failed",
     "A command failed; inspect the first meaningful error above the exit status."),
)
RULES = tuple((key, rank, re.compile(expr, re.I), advice) for key, rank, expr, advice in RULES)
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
# GitHub echoes workflow script source in color; don't confuse an echo of a
# future error string with actual runtime failure.
SCRIPT_ECHO = re.compile(r"\x1b\[36;1m|##\[group\]Run\b|^\s*(?:echo|printf)\s+[\'\"]?::error::")


def analyze(lines) -> dict:
    found = {}
    total = 0
    for total, raw in enumerate(lines, 1):
        if SCRIPT_ECHO.search(raw):
            continue
        line = ANSI.sub("", raw)
        for key, rank, pattern, advice in RULES:
            if pattern.search(line):
                if key not in found:
                    found[key] = {"rule": key, "priority": rank, "first_line": total, "occurrences": 0, "next_step": advice}
                found[key]["occurrences"] += 1
    findings = sorted(found.values(), key=lambda x: (-x["priority"], x["first_line"]))
    return {"lines_scanned": total, "primary": findings[0] if findings else None, "findings": findings,
            "note": "Pattern-based diagnosis; review the listed line numbers in the original log. No raw log lines or secret values are printed."}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("log", help="Local log path, or - for stdin")
    p.add_argument("--json", action="store_true")
    p.add_argument("--fail-on-findings", action="store_true")
    args = p.parse_args()
    try:
        if args.log == "-":
            result = analyze(sys.stdin)
        else:
            with Path(args.log).open(encoding="utf-8-sig", errors="replace") as stream:
                result = analyze(stream)
    except OSError as error:
        p.exit(2, f"error: {error}\n")
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        if not result["findings"]:
            print("No recognized failure patterns. This does not certify a successful build.")
        for item in result["findings"]:
            print(f"Line {item['first_line']} [{item['rule']}] ({item['occurrences']} matches): {item['next_step']}")
        print(result["note"])
    return int(args.fail_on_findings and bool(result["findings"]))


if __name__ == "__main__":
    raise SystemExit(main())
