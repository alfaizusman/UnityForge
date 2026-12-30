# iOS device integration examples

The [device services templates](../templates/ios/) are original example code for Unity projects targeting iOS 15 or newer. They are not a game-specific input system and do not include third-party assets.

## Install into a compatible Unity project

| File | Destination |
| --- | --- |
| UnityForgeDeviceServices.cs | `Assets/Scripts/` |
| UnityForgeDeviceServices.mm | `Assets/Plugins/iOS/` |
| UnityForgeLinkFrameworks.cs | `Assets/Editor/` |

Export using Unity's iOS IL2CPP build target. The editor postprocessor adds GameController and UIKit to the generated UnityFramework target (modern Unity Xcode layout). Ensure the native source is imported for iOS and the exported project compiles it with compatible Objective-C++ settings, including ARC. For older Unity versions, adapt the target lookup and build configuration.

The example exposes standard logical button positions rather than legacy joystick indices. The right stick's vertical axis is not inverted automatically: adapt it to your project's convention.

## Wire the project input

```csharp
// Example only: integrate with the project's existing input and UI.
if (UnityForgeDeviceServices.Connected)
{
    Vector2 move = UnityForgeDeviceServices.Move;
    Vector2 look = UnityForgeDeviceServices.Look;
    if (UnityForgeDeviceServices.Down(UnityForgeDeviceServices.PadButton.A))
    {
        // Submit or jump through your existing input dispatcher.
    }
}
// Otherwise keep the original touch/keyboard path.
bool shouldShow = UnityForgeDeviceServices.ShowTouchControls(
    enabled: true, autoHide: userWantsAutoHide);
```

Feed the returned values into your own movement and camera functions; do not discard the existing touch path. The helper ignores button edges on first connection to avoid an accidental action and clears input when disconnected or unfocused. It only recognizes controllers with a usable extended gamepad profile.

Auto-hide should hide just the touch overlay, not the rest of the game HUD; provide a setting, restore the overlay on disconnect, and reset active touch pointers. Persist the setting using your project's existing save mechanism. Avoid creating serialized fields only in player builds.

## Haptic feedback

```csharp
UnityForgeDeviceServices.Impact(0.35f); // on a confirmed gameplay event
```

Use your own accessibility/vibration setting to gate calls. The example calls UIKit impact feedback on the foreground main thread, limits strength and pulse rate, and catches missing native entry points. It does not implement external-controller rumble, continuous patterns, or gameplay-specific event hooks.

## Orientation

Call `AllowBothLandscapeOrientations()` only if your game is designed for both orientations. Enable both landscape orientations in Unity Player Settings and verify their declarations in the final iOS Info.plist as well. Runtime screen orientation alone cannot override a locked app manifest or system rotation lock.

## Test matrix

- Face buttons, shoulders, triggers, both sticks, D-pad and menu/options; confirm platform mappings.
- Connect, disconnect and reconnect during gameplay and menus; overlay visibility and pointer reset.
- Haptics enabled, disabled, strength, and behavior with app backgrounded.
- Rotate landscape left/right while menus and gameplay are active.
- Missing native plugin: game should retain its original input fallback.
- Device and simulator are different targets. Verify the iPhone build on real hardware.

These source templates have been reviewed but are not compiled or device-tested by the Python fixture suite. Test them with your Unity and Xcode version before shipping.

## Safe-area content panels

Copy `templates/ios/UnityForgeSafeArea.cs` into your own Unity project's Assets folder. Place it on a dedicated RectTransform directly beneath a full-screen Screen Space - Overlay canvas, not on the background or an arbitrary nested canvas. The component converts Screen.safeArea to normalized anchors and only updates layout when the device geometry changes. Use a separate edge-to-edge background and keep buttons, HUD, and interactive controls inside the safe content panel. Do not draw an inset decorative frame across a title/logo just because it is inside the safe area.

This is a reusable template, not a device-validated universal fix. Inspect both landscape orientations, dynamic island/notch, rounded corners and an iPad before shipping.
