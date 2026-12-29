<div align="center">

# UnityForge
**Unity → iOS porting toolkit**

![Status](https://img.shields.io/badge/status-development-238636?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square)
![Target](https://img.shields.io/badge/Target-iOS%20ARM64-1677C7?style=flat-square)

Evidence-driven utilities and field notes for reconstructing compatible Unity games and adapting them to native iOS builds.

[Quick start](#quick-start) · [Tools](#tools) · [Porting guide](docs/PORTING.md) · [Device checklist](docs/TESTING.md) · [Credits](#credits)

</div>

## What UnityForge is

UnityForge separates reusable diagnostics and build practices from individual game ports. It is based on lessons learned from real Unity iOS work, including Megabonk and the independently documented HuniePop port.

It is **not** a universal executable converter. A cooked Windows Unity game is not automatically an iOS project. Reconstruction quality, engine version, serialized data, scripts, plugins, graphics pipelines and platform input vary by title.

## Tools

| Utility | Purpose |
| --- | --- |
| `inspect_unity_build.py` | Inspect a local Windows build or ZIP; detect Mono/IL2CPP clues and input completeness |
| `inspect_serialized_file.py` | Audit Unity v22 metadata, class counts and object identities without extracting object bodies |
| `audit_unity_project.py` | Find candidate Android APIs, old component accesses, input and rendering dependencies |
| `inspect_ipa.py` | Verify IPA ZIP integrity, bundle metadata, ARM64 Mach-O headers and Unity framework presence |
| `package_ipa.py` | Package a local compiled .app and verify the resulting IPA without signing or uploading |
| `templates/BuildIOS.cs` | Starting point for exporting a prepared compatible Unity project to Xcode |

The Python tools are read-only except the explicit packaging command, use the standard library, and are tested with generated fixtures. The Unity Editor template is a reviewed starting point, not an independently verified build for arbitrary games.

## Quick start

Python 3.11 or newer:

```sh
python tools/inspect_unity_build.py /path/to/owned/UnityGame
python tools/audit_unity_project.py /path/to/reconstructed/project
python tools/inspect_serialized_file.py /path/to/globalgamemanagers.assets
python tools/inspect_ipa.py /path/to/private/test.ipa
python -m unittest discover -s tests -v
```

Keep the game, reconstructed project, and resulting app files outside this public repo. The last command uses synthetic fixtures and needs no game files.

## Porting approach

1. Identify the input type and exact Unity version.
2. Reconstruct a project locally; inspect scene and serialized references.
3. Resolve compile failures and platform-only APIs using logs.
4. Export IL2CPP for iOS, then compile Xcode for ARM64.
5. Verify the IPA and native launch, then test the real game on device.
6. Keep fixes scoped to the game and promote only proven reusable techniques.

See the [porting field guide](docs/PORTING.md) for the diagnostic order and the [device checklist](docs/TESTING.md) for acceptance tests.

## Roadmap

- [x] Local input and IPA validators.
- [x] Serialized metadata and compatibility inventories.
- [x] Document build, UI, shader, data-recovery and native-launch techniques.
- [ ] Validate reusable export helpers on additional Unity projects.
- [ ] Introduce version-specific compatibility modules with regression fixtures.
- [ ] Build a generic private-repository CI template after validating additional projects.

## Credits

- [Alfaiz Usman / Megabonk iOS](https://github.com/alfaizusman/megabonk-ios) — device-tested modern Unity IL2CPP adaptation, validated input gates and private runner pipeline.
- [Whitehead / Unity-games](https://github.com/whitehead313/Unity-games) — independent Unity porting guide and HuniePop case study, particularly legacy Unity API repair, native launch debugging, shader fallback, ScriptableObject recovery and screen fitting. See the original guide archive in that repository.
- [OpenBonk](https://github.com/martin2844/OpenBonk) contributors — original reconstruction tools and Android groundwork used in Megabonk iOS.
- [AssetRipper](https://github.com/AssetRipper/AssetRipper), Unity and their contributors — underlying reconstruction and build ecosystem.

This toolkit contains newly written diagnostics and summarized observations, not a copy of either game or Whitehead's guide. Upstream projects retain their respective rights and licensing terms.

## Responsible use

Use only files you are authorized to work with. Keep game-derived source, original game assets, credentials and personal IPAs private. UnityForge does not include game data, proprietary game executables, keys, or downloadable playable games. A green build is not a device compatibility guarantee.
