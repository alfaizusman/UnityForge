# Preflight before an expensive iOS build

The hard-earned lesson from a real Unity port: a green syntax parser is not the same as a green C# compiler; a green compiler is not the same as a playable iPhone build.

## 1. Check the actual workflow without executing it

```sh
python3 -m pip install -r requirements-workflow.txt
python3 tools/check_workflow.py .github/workflows/build-ios.yml --strict --assume-posix
```

Only use `--assume-posix` when dynamic inputs select Linux/macOS. The check rejects malformed/duplicate-key YAML, shell syntax errors and Python heredoc syntax errors, without running commands or reading secrets. It cannot validate task permissions, URLs, credentials, Unity or runner availability.

Keep source-only checks on Linux. Verify direct private download links and matching input archives in a Linux preflight before scheduling costly Mac compilation. HTTP 410 is an input availability problem, not a Unity code error.

## 2. Audit a reconstructed Unity project

```sh
python3 tools/scan_compatibility.py /path/to/project --strict
python3 tools/audit_asset_references.py /path/to/project --strict
python3 tools/doctor.py --project /path/to/project
```

Resolve duplicate .meta GUIDs and null script references first. Investigate unresolved GUIDs after accounting for unscanned packages and binary assets. A matching GUID alone cannot prove the object fileID, prefab component or scene startup reference is correct. Do not invent missing references: use the authorized source project's actual identities and verify the targeted binding.

## 3. Compile and validate scenes before full export

Copy [UnityForgeEditorPreflight.cs](../templates/UnityForgeEditorPreflight.cs) into `Assets/Editor/` of an existing compatible, authorized Unity project. Install the correct Unity version with iOS Build Support. In a disposable checkout or CI workspace:

```sh
Unity -batchmode -nographics -quit -projectPath /path/to/project \
  -buildTarget iOS -executeMethod UnityForgeEditorPreflight.Run -logFile preflight.log
```

Use the actual editor executable path on your host. Unity must import and compile editor scripts before the entry point can run. The template checks that the active target is iOS, enabled scenes exist, and loaded scene objects contain no missing MonoBehaviour script references; it opens scenes additively and does not save them. Unity may execute editor lifecycle callbacks when loading a scene, so use an authorized disposable workspace. Projects with Addressables-only scenes should extend the check for their own catalog.

**Important:** editor-target checks still cannot guarantee player-only C# compilation under `UNITY_IOS && !UNITY_EDITOR`, native SDK linkage or IL2CPP. Compile exact changed C# blocks with a real compiler when possible and run the actual iOS build for the final verdict. The templates need validation with the project's Unity version and are not a substitute for device tests.

## 4. Keep reusable integration separate from game-specific logic

- Put edge-to-edge artwork in a background layer; constrain only interactive UI to the safe area. The [safe-area component](../templates/ios/UnityForgeSafeArea.cs) is for full-screen overlay canvases.
- Add native startup UI as a separate, removable layer. Test input, safe-area geometry and cold-restart behavior independently from gameplay.
- Store optional packages and user settings separately from game assets; validate archive paths/size, disable before removal, and never delete save data with a package.
- Windows AssetBundles are not iOS assets. Rebuild from authorized source materials using the matching Unity editor and iOS target, inspect mesh/rig/material/animation references, and use existing supported shaders. A visual-only fallback is not proof of the original script/weapon behavior.
- Do not use a particular game's arbitrary Windows DLLs as iOS plug-ins. Design bounded supported interfaces or preserve a known-good fallback.
- When upgrading a mod or data format, reconvert from the original input and verify the contents and metadata; an old ZIP may not contain assets expected by a new runtime. Separate runtime and converter tests to avoid rebuilding an IPA unnecessarily.

These principles are generalized from the Megabonk iOS case study, not game-specific patches. UnityForge contains original tooling and examples, no proprietary game content.
