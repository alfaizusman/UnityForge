# Diagnostic reference

The tools accept local paths. Run them from the UnityForge repository root.

## Compatibility scanner

```sh
python3 tools/scan_compatibility.py /path/to/project
python3 tools/scan_compatibility.py /path/to/project --json --strict
python3 tools/scan_compatibility.py /path/to/project --define MY_FEATURE
```

The scanner evaluates common C# preprocessor directives for two profiles: macOS Unity Editor with iOS as target and an iOS IL2CPP player. It compares likely serializable class-level field declarations, not initial values. It also inventories active iOS references to Android JNI, Windows APIs, desktop screen modes, legacy input and desktop integrations.

A conditional initializer is acceptable when both branches declare the same field and type. A field present only in the player or only in the Editor is a layout risk. In your actual project, verify whether the type is serialized before making a change. Custom scripting defines can be passed repeatedly with `--define`. Editor-only folders are skipped.

Limitations: simple C# lexical and field patterns, no complete AST, assembly constraint resolution, namespace-aware type identity across files, Unity serialization reflection, or compiler. Complex declarations and newer syntax may be missed or misclassified. The scanner does not change project files.

## Log analyzer

```sh
python3 tools/analyze_build_log.py UnityBuild.log
python3 tools/analyze_build_log.py UnityBuild.log --json
cat UnityBuild.log | python3 tools/analyze_build_log.py -
```

Specific patterns such as Editor/player field mismatch, C# compilation errors, missing localization, package-manager corruption, native link failures, checkout, signing, storage and billing problems are ranked above generic exit codes. Each finding includes the first matching line, occurrence count and a recommended next diagnostic step. Colored GitHub script echoes are ignored to reduce false alarms. The analyzer emits no raw log lines; inspect the original log around the reported locations.

A recognized category is not a conclusive diagnosis without context. The lack of a recognized pattern is not a success signal. `--fail-on-findings` returns 1 for any detected failure pattern.

## Combined doctor

```sh
python3 tools/doctor.py --project ./UnityProject --log build.log --strict
python3 tools/doctor.py --input ./LocalUnityBuild --ipa ./Output.ipa
```

The doctor accepts any combination of project, local input, IPA and log. Failed inspections and selected diagnostic issues appear under `review_required`. With `--strict`, a nonempty review list returns 1. Without strict it returns 0 after emitting the report, so automation can decide how to handle findings. No paths or files are uploaded. Inspect individual tools for their full output and caveats.

## Typical order

1. Inspect the complete matching input and identify its backend.
2. Audit a reconstructed project and scan target-specific source.
3. Compile using the actual intended editor and target.
4. Diagnose logs before changing multiple systems at once.
5. Verify the IPA and signatures.
6. Test on device; capture sanitized logs for any remaining failures.

For input metadata, serialization and IPA format boundaries, see [Porting guide](PORTING.md).

## Workflow preflight (optional)

```sh
python3 -m pip install -r requirements-workflow.txt
python3 tools/check_workflow.py .github/workflows/build-ios.yml --strict
```

Add `--assume-posix` if a dynamic `runs-on` input only selects Linux/macOS. The checker validates YAML, rejects duplicate keys, parses Bash/POSIX shell in syntax-only mode and parses Python heredocs with AST. Runs, downloads, actions and GitHub expressions are not executed. Unsupported or unknown shells are listed as skipped. A clean report does not certify Unity or C# compilation.

## Unity text-asset reference audit

```sh
python3 tools/audit_asset_references.py /path/to/UnityProject --strict
```

Checks text-serialized assets against .meta GUIDs in Assets, Packages and ProjectSettings. Duplicate GUIDs and explicit `m_Script: {fileID: 0}` are structural issues; unresolved GUIDs are candidates because a package or binary source may be missing from the local scan. `--include-package-cache` includes existing Library/PackageCache, which can contain multiple cached package versions. `--fail-unresolved` is an opt-in stricter check only for projects with a complete reference inventory. Does not modify assets or resolve fileIDs inside binary assets. The combined doctor includes this audit.

The build log classifier also recognizes a conflicting local name (CS0136), HTTP 410 expired input downloads and reported AssetBundle platform incompatibility; it prints no raw log lines.

## Optional-content ZIP preflight

```sh
python3 tools/audit_content_zip.py /path/to/mod.zip --strict
python3 tools/audit_content_zip.py /path/to/mod.zip --verify-crc --strict
```

This read-only inspector does not extract, execute or convert content. It reports metadata and bounded header candidates: unsafe paths, normalized name collisions, symlinks, encryption, unsupported ZIP compression, size limits, probable Unity bundle headers, manifests and potential code/plugin files. Default limits are 512 MiB compressed archive and total declared data, 128 MiB per member, and 10,000 entries. Adjust with `--max-archive-mib`, `--max-total-mib`, `--max-member-mib` and `--max-entries` for a known input profile. Only stored/deflated ZIP members are accepted by default.

`--verify-crc` streams accepted members for CRC verification; it does not certify their contents, target platform, shader compatibility or runtime safety. Nested archives are not inspected. `--strict` exits 1 for structural findings; unreadable archives or archive-wide limit failures exit 2. Warnings require human review. See [optional content and native launchers](CONTENT_AND_LAUNCHERS.md) for the conversion boundary and acceptance checklist.
