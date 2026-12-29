# Acceptance checklist

## Before a build

- [ ] Authorized source/input and exact engine version verified.
- [ ] Full input inventory and backend detection pass.
- [ ] Project opens with the matching Unity editor.
- [ ] Required scenes, catalogs, asset references and plugins audited.
- [ ] Targeted patch reviewed, fixture tests and workflow syntax pass.
- [ ] Editor/player serialized field layout audited with the compatibility scanner.
- [ ] No plaintext credentials or unauthorized third-party content in the build output.

## Build result

- [ ] Unity export and Xcode compilation complete without hiding errors.
- [ ] Required bundle resources and framework present.
- [ ] IPA archive integrity and ARM64 device target verified.
- [ ] Framework/app signatures verified by the actual signing method.
- [ ] Original known-good build remains backed up.

## On iPhone/iPad

- [ ] Fresh launch, main menu, language and first-run warnings.
- [ ] Character/level selection and actual map startup.
- [ ] Touch, physical-controller mappings, disconnect and overlay visibility.
- [ ] Haptics respect the user setting and do not fire in the background.
- [ ] Both landscape orientations if supported; no HUD clipping.
- [ ] Camera, shaders, lighting, particles and readable UI.
- [ ] Audio, effects, frame pacing and memory under load.
- [ ] Background/resume, save persistence and repeated launches.
- [ ] Longer sessions, additional levels and progression.
- [ ] Sanitized logs reviewed for repeating exceptions.

Record only results actually observed. A green CI run does not certify playability.
