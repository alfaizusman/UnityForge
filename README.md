<div align="center">
  <img src="docs/assets/unityforge-banner.svg" alt="UnityForge — Unity to iOS porting toolkit" width="100%">

  **Inspect. Diagnose. Adapt. Verify.**

  [![Toolkit tests](https://github.com/alfaizusman/UnityForge/actions/workflows/tests.yml/badge.svg)](https://github.com/alfaizusman/UnityForge/actions/workflows/tests.yml)
  [![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](#quick-start)
  [![Target](https://img.shields.io/badge/Target-iOS%20ARM64-177AC8?style=flat-square)](#porting-pipeline)
  [![License](https://img.shields.io/badge/License-MIT-35A879?style=flat-square)](LICENSE)

  [Quick start](#quick-start) · [Toolkit](#toolkit) · [Integration templates](#integration-templates) · [Porting guide](docs/PORTING.md) · [Testing](docs/TESTING.md)

</div>

## Overview

**UnityForge** is an open-source, evidence-driven toolkit for diagnosing Unity compatibility issues and adapting compatible Unity projects to native iOS. It combines local build inspection, source analysis, log diagnosis, packaging utilities, and reusable mobile integration templates.

It is built around lessons from real-world Unity porting work: incomplete serialized data, platform-specific input, broken references, desktop plugins, editor/player compilation differences, and the distinction between a successful build and a playable game.

UnityForge does not emulate Windows or automatically convert every game into an iOS app. It helps developers isolate the problems that make a particular project fail and verify each stage without wasting unnecessary build time.

## Highlights

- **Input validation:** distinguish Mono and IL2CPP candidates, inspect complete local game/project inputs, and identify missing build files.
- **Source compatibility:** locate Android-only APIs, desktop input assumptions, resolution pitfalls, and suspected serialized field mismatches.
- **Build diagnostics:** classify common Unity, Xcode, package-manager, Addressables and CI failures using local logs.
- **Reference recovery:** find duplicate GUIDs, explicit missing scripts and unresolved text-asset references before export.
- **Workflow preflight:** parse GitHub Actions YAML and syntax-check Bash and embedded Python without running the scripts.
- **Native iOS integration:** reusable examples for physical controllers, touch-overlay visibility, phone haptics, landscape orientation and safe-area content panels.
- **Optional content preflight:** inspect mod ZIP paths, size limits, candidate bundle headers and plugins before conversion; avoid extracting input archives.
- **IPA verification:** inspect ZIP integrity, binary architecture, framework presence, and application metadata without modifying the input.
- **Automation-ready:** standard-library Python command-line utilities, structured JSON output, optional strict exit statuses, synthetic fixtures, and public source-only CI.

## Quick start

**Requirements:** Python 3.11 or newer. Most diagnostic tools use only the Python standard library. The optional workflow checker uses PyYAML; install it with `python3 -m pip install -r requirements-workflow.txt`. Tests need no Unity installation, game files or Mac runner. Exporting an actual Unity project requires a compatible Unity editor, iOS Build Support and Xcode on macOS.

```sh
git clone https://github.com/alfaizusman/UnityForge.git
cd UnityForge
python3 -m unittest discover -s tests -v
```

Inspect local inputs without modifying them:

```sh
python3 tools/inspect_unity_build.py /path/to/UnityGame
python3 tools/audit_asset_references.py /path/to/UnityProject --strict
python3 tools/scan_compatibility.py /path/to/UnityProject
python3 tools/analyze_build_log.py /path/to/build.log
python3 tools/inspect_ipa.py /path/to/test.ipa
python3 tools/audit_content_zip.py /path/to/mod.zip --verify-crc --strict
```

Before spending Mac runner time, check the real workflow (use `--assume-posix` only if dynamic runner inputs select Linux/macOS):

```sh
python3 -m pip install -r requirements-workflow.txt
python3 tools/check_workflow.py .github/workflows/build-ios.yml --strict --assume-posix
```

Combine the diagnostics in one structured report:

```sh
python3 tools/doctor.py \
  --project /path/to/UnityProject \
  --log /path/to/build.log \
  --ipa /path/to/test.ipa
```

Supply only the arguments you need. Add `--strict` to flag recognized diagnostic failures with a nonzero exit code. A project scan is a heuristic review aid, not a substitute for the Unity compiler.

## Toolkit

| Tool | Use it when you need to |
| --- | --- |
| [doctor.py](tools/doctor.py) | Combine project, local build, reference, log and IPA reports |
| [audit_asset_references.py](tools/audit_asset_references.py) | Audit text assets for duplicate GUIDs, null scripts and unresolved references |
| [check_workflow.py](tools/check_workflow.py) | Parse workflow YAML and syntax-check embedded scripts without running them |
| [scan_compatibility.py](tools/scan_compatibility.py) | Compare Editor/iOS field declarations and identify mobile compatibility candidates |
| [analyze_build_log.py](tools/analyze_build_log.py) | Separate root-cause candidates from downstream build failures |
| [inspect_unity_build.py](tools/inspect_unity_build.py) | Inspect a local Unity folder or ZIP for backend, required inputs and version hints |
| [inspect_serialized_file.py](tools/inspect_serialized_file.py) | Read Unity v22 metadata, class counts and object identities without extracting object bodies |
| [audit_unity_project.py](tools/audit_unity_project.py) | Inventory project APIs, rendering dependencies and plugin candidates |
| [audit_content_zip.py](tools/audit_content_zip.py) | Preflight optional content ZIPs without extraction; inventory bundle and plugin candidates |
| [inspect_ipa.py](tools/inspect_ipa.py) | Validate IPA structure, CRC, metadata and ARM64 Mach-O headers |
| [package_ipa.py](tools/package_ipa.py) | Package a locally compiled app into an IPA and validate its archive |

All inspectors work locally and are read-only. The explicit packaging utility writes a new IPA; it does not sign, upload, or distribute it. The log analyzer reports categories and line numbers rather than exposing raw log content.

### Diagnostic example

A Unity build might fail with:

```text
Type 'Controls' has an extra field 'autoHide' in the player
Addressable content build failure
Unity process exited with code 1
```

UnityForge identifies the serialized field layout as the candidate root cause rather than treating the last exit code as the cause. The compatibility scanner can flag a field declared only under `UNITY_IOS && !UNITY_EDITOR` before a full build.

Read the [diagnostics reference](docs/DIAGNOSTICS.md) for command-line options, output behavior, and limitations.

## Porting pipeline

| Stage | Primary checks |
| --- | --- |
| **1. Identify** | Engine version, Mono/IL2CPP, complete matching input |
| **2. Reconstruct** | Scene inventory, script references, prefab links, package versions |
| **3. Adapt** | Platform APIs, serialization, controller mapping, native dependencies |
| **4. Export** | Unity iOS IL2CPP export, Xcode ARM64 device build |
| **5. Verify** | IPA structure, application metadata, framework and device signing |
| **6. Test** | Launch, menus, movement, gameplay, saving, memory and frame pacing |

See the [porting field guide](docs/PORTING.md) for a detailed walkthrough, [preflight guide](docs/PREFLIGHT.md) for the cheap validation stages and [device acceptance checklist](docs/TESTING.md) for practical testing.

## Integration templates

| Template | Description |
| --- | --- |
| [BuildIOS.cs](templates/BuildIOS.cs) | Unity Editor entry point for exporting an existing compatible project to Xcode |
| [iOS device services](templates/ios) | Original C# / Objective-C++ examples for gamepad input, touch visibility, haptics, landscape and safe-area layout |
| [UnityForgeEditorPreflight.cs](templates/UnityForgeEditorPreflight.cs) | Batch-mode iOS editor check of enabled scenes and missing scripts before export |
| [Source audit workflow](templates/workflows/project-audit.yml) | Optional source-only GitHub Actions compatibility audit |

The templates are starting points. They must be integrated with your own game's input, settings and scenes. Native examples target iOS 15+ and need Xcode/Unity compilation and real-device validation in the intended project. They are not universal drop-in fixes.

See [Device integration](docs/IOS_INTEGRATION.md) for setup and field-by-field testing, and [optional content and native launchers](docs/CONTENT_AND_LAUNCHERS.md) for reusable conversion, metadata, performance and device-validation practices.

## Testing and limitations

Toolkit CI runs generated fixtures with Python and the optional PyYAML workflow parser. Tests cover valid and invalid Unity inputs, IPA structure and packaging, serialized metadata, preprocessor conditions, Editor/player field mismatch detection, build log classification, combined diagnostic reports, duplicate/missing Unity references, workflow parsing and script syntax, plus content ZIP path/size/CRC checks with synthetic fixtures.

```sh
python3 -m unittest discover -s tests -v
```

The C# scan is intentionally conservative: it does not replace compilation, resolve every `.asmdef` define constraint, decode native binaries, or fully parse C#. Serialized file inspection currently targets supported version 22 metadata; it does not recover object bodies. IPA architecture checks cannot certify signing, performance, or playability.

## Repository layout

```text
UnityForge/
├── tools/       # Local Python diagnostics and IPA utilities
├── templates/   # Unity Editor, iOS device and source CI examples
├── tests/       # Synthetic regression tests
├── docs/        # Porting, diagnostic and integration guides
└── .github/     # Public source-only toolkit CI
```

## Roadmap

- [x] Local Unity input and serialized metadata inspection
- [x] IPA archive verification and packaging
- [x] Platform-aware source compatibility scanning
- [x] Build failure classification and combined report
- [x] Reusable native device-service examples
- [ ] Validate templates across additional Unity versions and original projects
- [x] Add text-asset GUID and null-script reference audit
- [x] Add workflow YAML, Bash and Python heredoc preflight
- [x] Add iOS editor scene preflight and safe-area template
- [ ] Expand serialized-file metadata support and deeper fileID reference validation
- [x] Add optional-content ZIP preflight and native launcher field guide
- [ ] Add multi-scene editor smoke-test examples and more regression fixtures

## Contributing

Reproducible, focused improvements are welcome. Include a minimal source-only example, the exact error or limitation, and a regression test when possible. Do not attach commercial game assets, credentials or proprietary executable files to issues or pull requests. Keep test fixtures small and synthetic.

## Credits

- **[Alfaiz Usman](https://github.com/alfaizusman)** — project author and maintainer; UnityForge's practical direction grew from [Megabonk iOS](https://github.com/alfaizusman/megabonk-ios).
- **[Whitehead / Unity-games](https://github.com/whitehead313/Unity-games)** — independent Unity porting guide and HuniePop case study informing legacy Unity, native lifecycle, shader and data-recovery diagnostics.
- **[OpenBonk](https://github.com/martin2844/OpenBonk)** — original reconstruction and Android groundwork used in the Megabonk case study.
- **[AssetRipper](https://github.com/AssetRipper/AssetRipper)** and Unity — reconstruction and engine ecosystem.

UnityForge contains original tooling and summarized engineering lessons, not game content or copied proprietary assets. Third-party projects retain their own licenses.

## License

MIT — see [LICENSE](LICENSE). Use the toolkit with software and files you are authorized to work with. UnityForge is unofficial and is not affiliated with Unity Technologies or any game developer.
