# Unity-to-iOS porting field guide

This is a diagnostic workflow, not a list of patches to apply blindly. Each layer should pass before changing the next. Record the exact engine version, source game version, source hashes, compiler, runner architecture, and device OS.

## 1. Identify and reconstruct

Use the local input inspector. Distinguish older Mono builds with managed assemblies from IL2CPP builds with native assembly plus metadata. For Windows IL2CPP, preserve the complete matching game directory; exporting only the data folder can lose script and component references. Confirm export logs identify the expected scripting backend.

AssetRipper output is a starting point. Confirm Unity project settings, scene inventory, prefab/component references, asset GUIDs, localization and package manifests. Use the original user's authorized source files, never guessed data or public game archives.

## 2. Compile under the target Unity version

Bring up a compatible Unity editor and install its iOS build module on a Mac. Verify the target version/revision and host architecture, then compile an editor build before consuming a Mac runner when possible.

Review decompiler artifacts and legacy APIs under the actual compiler. For older Mono-era projects, inspect assembly attributes, removed component shortcuts, obsolete WebPlayer facilities and unsupported language constructs. Avoid global string replacements: a field called `camera` need not be Unity's old component property. For mobile platforms, isolate JNI/Android plugins and incompatible Windows native code behind appropriate guards. Do not replace functioning gameplay logic with broad stubs.

Use the project audit and [compatibility scanner](DIAGNOSTICS.md) for candidate patterns, not as automatic patchers. Keep serialized field declarations identical between Editor and player; a platform-specific initializer may differ, but a field must not disappear from the serialized layout. The log analyzer can distinguish these failures from secondary Addressables errors.

## 3. Export and package

The supplied [Editor export template](../templates/BuildIOS.cs) is a starting point for a compatible reconstructed project. Verify the enabled scene list and player settings first. Put it in `Assets/Editor`, then use your installed editor's command-line application:

```sh
"$UNITY_EDITOR" -batchmode -nographics -quit -projectPath "$PROJECT" \
  -buildTarget iOS -executeMethod UnityForgeBuild.ExportIOS \
  -unityForgeOutput "$OUTPUT" -logFile "$LOG"
```

Compile the generated Xcode project for the iOS device SDK with ARM64 as target. Host Intel versus Apple Silicon does not determine the phone binary architecture. Keep the Unity version and package dependencies pinned. Return the Unity license when the job ends. Use inside-out signing where required, followed by final app signing with your authorized signing tool. Verify the framework signatures on macOS rather than assuming a ZIP check proves signing correctness.

After compilation, package a local app with `tools/package_ipa.py` or an equivalent correct IPA ZIP. It changes no signatures. Verify the archive before signing/sideloading. Distribute only content you have the rights to share; keep credentials and third-party source material out of public project history and artifacts.

## 4. Separate native launch, engine startup and gameplay

An instant terminate before managed code calls for native crash and framework/lifecycle diagnostics. Verify Mach-O architecture, framework signing, deployment targets, and UIKit scene lifecycle requirements for the actual Unity and iOS SDK versions. Whitehead's older Unity case study is a useful example of an app failing before game logic began.

A scene that renders but never presents its menus is a different class of failure. Inspect startup callbacks and null references, missing settings or localization assets before changing shaders.

## 5. Diagnose graphics by layer

- Confirm the intended camera, render target, clear flags and presentation pass.
- Inspect active canvases and overlays; only remove a confirmed obstruction.
- Check imported shader names, properties and GUID bindings. AssetRipper placeholder shaders can lose alpha/depth behavior; repair the precise material/shader family and preserve references. Do not globally replace every shader or guess gamma first.
- For screen fitting, account for aspect ratio separately from HUD scale. Cover-fill genuine backgrounds without stretching characters and UI. Check portrait/landscape declarations and game runtime orientation behavior on device.
- Compare screenshots at the same location, settings, and camera view when evaluating brightness.

## 6. Recover missing serialized data

An empty ScriptableObject, missing component or missing locale catalog often indicates incomplete export. Audit object counts, IDs, type hashes and references using serialized metadata, then inspect the original supplied data. Older Mono builds may allow type-tree generation from managed DLLs; IL2CPP requires a compatible strategy. Verify the recovered object's fields and references before writing YAML. Preserve an original copy and fail if required assets remain empty.

UnityForge's v22 metadata inspector does not decode object bodies and is not a general asset converter.

Megabonk's missing terrain prefab references and Whitehead's missing dialog definitions illustrate the same discipline: locate the exact missing references or fields, restore from the correct source, then test gameplay.

## 7. Input and device testing

Desktop mouse, keyboard, controller and touch systems differ. Test both sticks, face buttons, triggers, menus, disconnect/reconnect, and orientation changes. Legacy joystick indices are platform-dependent. Do not suppress all controller input for a game that needs physical controllers. Provide an explicit option for any overlay auto-hide or vibration behavior.

See the [native iOS integration examples](IOS_INTEGRATION.md) for standard logical controller inputs, haptics, overlay behavior and both landscape orientations.

Automate editor-side map startup, scene transitions and runtime error checks where practical. Real-device memory, Metal rendering, touch/controller mapping, backgrounding and long sessions still need an iPhone test.

## References and provenance

- [Megabonk iOS case study and private builder instructions](https://github.com/alfaizusman/megabonk-ios)
- [Whitehead's Unity-games and shareable porting guide](https://github.com/whitehead313/Unity-games) — original independently documented legacy API, launch, render-chain and ScriptableObject recovery techniques; see the ZIP guide in that repo.
- [OpenBonk](https://github.com/martin2844/OpenBonk) — original reconstruction and Android groundwork.
- [Unity iOS build documentation](https://docs.unity3d.com/Manual/iphone-BuildProcess.html)
- [AssetRipper](https://github.com/AssetRipper/AssetRipper)

Specific fixes and binary offsets belong to their tested game/version. The tool code here is generic and does not contain extracted game data.

## Reusable preflight gates

See [the preflight guide](PREFLIGHT.md) for a cheap workflow/reference/Unity-editor validation sequence, safe-area layout notes and compatible AssetBundle conversion principles.
