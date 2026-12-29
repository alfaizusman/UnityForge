# Acceptance checklist

## Before a build

- [ ] Original game source privately supplied and version verified.
- [ ] Full input inventory and backend detection pass.
- [ ] Project opens with the matching Unity editor.
- [ ] Required scenes, catalogs, asset references and plugins audited.
- [ ] Targeted patch reviewed, fixture tests and workflow syntax pass.
- [ ] Private repository, no plaintext credentials or third-party public upload.

## Build result

- [ ] Unity export and Xcode compilation complete without hiding errors.
- [ ] Required bundle resources and framework present.
- [ ] IPA archive integrity and ARM64 device target verified.
- [ ] Framework/app signatures verified by the actual signing method.
- [ ] Original known-good build remains backed up.

## On iPhone/iPad

- [ ] Fresh launch, main menu, language and first-run warnings.
- [ ] Character/level selection and actual map startup.
- [ ] Touch, physical-controller mappings and layout editing.
- [ ] Both landscape orientations if supported; no HUD clipping.
- [ ] Camera, shaders, lighting, particles and readable UI.
- [ ] Audio, effects, frame pacing and memory under load.
- [ ] Background/resume, save persistence and repeated launches.
- [ ] Longer sessions, additional levels and progression.
- [ ] Sanitized logs reviewed for repeating exceptions.

Record only results actually observed. A green CI run does not certify playability.
