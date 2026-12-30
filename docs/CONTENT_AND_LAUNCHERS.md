# Optional content and native launchers

These practices apply to a Unity iOS port that is already playable. They are distilled from porting and device testing, not universal patches. Keep the underlying game's startup and saves working before introducing optional content.

## 1. Inspect before converting

Run the local preflight before spending runner time:

```sh
python3 tools/audit_content_zip.py original-mod.zip --verify-crc --strict
```

The tool rejects unsafe archive paths, duplicate normalized names, non-regular entries, encrypted or unsupported compressed members, and excessive declared sizes. It inventories candidate manifests, plugin/code files and recognized Unity bundle headers without extracting anything. A recognizable UnityFS header is **not** proof of the bundle's target platform, dependency completeness or compatibility with the game's engine version. A clean archive is not a malware scan or a guarantee that its content is safe to execute.

Classify packages before adapting them:

| Input | Adaptation approach |
| --- | --- |
| Images, text and simple data | Validate file format, dimensions and schema; import only through a bounded API. |
| Unity asset bundle | Recover authorized source assets and rebuild with the matching Unity version and iOS target. Validate dependencies and shader/material references. |
| Managed DLL or native plugin | Inspect the API contract first. Windows binaries do not become iOS IL2CPP plugins by changing their extension. Reimplement authorized behavior through a narrow, compiled host interface if feasible. |
| Script/data-driven content | Require a versioned schema and explicitly allowed operations; do not load arbitrary code as an automatic substitute for unavailable PC APIs. |

Use only assets and code you have permission to adapt. Keep the converter independent from the full game build, so a content-only change can be tested using the already working IPA.

## 2. Keep the runtime contract narrow

Separate appearance-only replacements from gameplay changes. Give content stable IDs, declare the target character or host object and preserve the original asset when an override is disabled. Do not silently substitute unrelated weapon behavior or pretend an unsupported script has been ported. If a cosmetic approximation is all that can be supported, label it as such.

Use the matching authored rig, material, animation hierarchy and scale. Test idle, movement, jumping, falling, death and custom visual effects individually. Confirm that projectile visuals do not replace collision, damage or pooling logic accidentally. Never infer full compatibility from a single working skin.

## 3. Native launcher without disturbing Unity

- Put the launcher over a stable startup/menu state. Do not change Unity pause/time scale or suspend the engine just to reduce launcher heat without testing lifecycle and saves.
- Separate artwork from interactive layout. Fill or blend background edges, constrain buttons and text to the real iOS safe area, and test both landscape orientations plus iPad. Avoid decorating the physical screen with a border that crosses the notch or clips the title.
- Use bounded, decoded image caches and reusable list rows. Refresh installed-package metadata on a real change (import, delete, label edit), not every render. Release launcher-only image references when transitioning to play. Treat smoother frame pacing and lower heat as device-test hypotheses, not guaranteed outcomes.
- Separate installation identity (stable package ID or original validated filename) from a user-editable display name and note. Store those labels separately with atomic writes. A rename should never rename the actual package or rewrite gameplay selection keys.
- Filter and sort using cached display metadata; persist user preferences independently of game data. For temporary status messages, use a nonblocking toast that does not shift list geometry.
- Keep deletion scoped to an installed, validated package. Disable before deleting, and remove its associated labels only after successful deletion. Exporting a package should copy the original ZIP, not regenerate it.
- Provide a clean-launch option that does not erase user selections. If gameplay overrides must apply on a cold start, communicate that clearly and preserve previous saves.

For iOS native integration basics, see [device integration](IOS_INTEGRATION.md).

## 4. Cheap checks before the expensive build

1. Run source and package preflight with synthetic fixtures; do not upload game content or credentials.
2. For Objective-C++ launcher code that targets UIKit, run a real iPhone SDK syntax check on a Mac runner before Unity or Xcode export. Example for a standalone source file, using its actual minimum OS and needed include paths:

   ```sh
   SDK="$(xcrun --sdk iphoneos --show-sdk-path)"
   xcrun --sdk iphoneos clang++ -fobjc-arc -fsyntax-only -std=c++17 \
     -target arm64-apple-ios15.0 -isysroot "$SDK" NativeLauncher.mm
   ```

   This validates compiler syntax and declarations, not link symbols, Unity integration or device behavior.
3. Keep known-good source and IPA checkpoints. Test experimental changes on an isolated branch, and avoid rebuilding if replacing only a compatible external content package.
4. Validate the generated IPA and test on a physical device. A successful CI build is not proof that your launcher, saves, input or gameplay work.

## Device acceptance checklist

- Launch and return from settings on a small notched phone and a tablet; confirm text fields, keyboard, scrolling and tap targets.
- Import a test package, enable it, edit a label, search, filter, sort and export it. Restart and confirm persistence; delete the test package and verify only that package is removed.
- Verify normal gameplay, existing progress and a clean launch with no overrides. Compare modified character visuals and animations with the original host behavior.
- Compare launcher responsiveness and heat under similar device conditions before drawing performance conclusions. Test original and changed builds separately.
