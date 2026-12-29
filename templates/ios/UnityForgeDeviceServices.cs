// Example integration. Copy to Assets/Scripts and wire the public methods
// to your own input, settings and UI. No game-specific dependencies.
using System;
using UnityEngine;
#if UNITY_IOS && !UNITY_EDITOR
using System.Runtime.InteropServices;
#endif

public static class UnityForgeDeviceServices
{
#if UNITY_IOS && !UNITY_EDITOR
    [DllImport("__Internal")] private static extern int UFReadController([Out] float[] axes, out uint buttons);
    [DllImport("__Internal")] private static extern void UFImpact(float strength);
#endif
    [Flags]
    public enum PadButton : uint
    {
        A = 1, B = 2, X = 4, Y = 8, LeftShoulder = 16, RightShoulder = 32,
        LeftTrigger = 64, RightTrigger = 128, Menu = 256, Options = 512
    }

    private static readonly float[] axes = new float[8];
    private static int lastFrame = -1;
    private static uint held, previous;
    private static bool connected, controllerUnavailable, hapticUnavailable;
    private static float lastImpact = -100f;

    private static void Sample()
    {
        if (lastFrame == Time.frameCount) return;
        lastFrame = Time.frameCount;
        bool wasConnected = connected;
        previous = held;
        held = 0;
        connected = false;
        Array.Clear(axes, 0, axes.Length);
#if UNITY_IOS && !UNITY_EDITOR
        if (!controllerUnavailable && Application.isFocused)
        {
            try { connected = UFReadController(axes, out held) != 0; }
            catch (Exception e) { controllerUnavailable = true; Debug.LogWarning(e.GetType().Name); }
        }
#endif
        if (!connected) { held = 0; Array.Clear(axes, 0, axes.Length); }
        else if (!wasConnected) previous = held; // Ignore buttons held when connecting.
    }

    public static bool Connected { get { Sample(); return connected; } }
    public static Vector2 Move { get { Sample(); return new Vector2(axes[0], axes[1]); } }
    public static Vector2 Look { get { Sample(); return new Vector2(axes[2], axes[3]); } }
    public static Vector2 Dpad { get { Sample(); return new Vector2(axes[4], axes[5]); } }
    public static float LeftTrigger { get { Sample(); return axes[6]; } }
    public static float RightTrigger { get { Sample(); return axes[7]; } }
    public static bool Held(PadButton button) { Sample(); return (held & (uint)button) != 0; }
    public static bool Down(PadButton button) { Sample(); return (held & ~previous & (uint)button) != 0; }
    public static bool Up(PadButton button) { Sample(); return (previous & ~held & (uint)button) != 0; }

    // Only hide an overlay when a usable extended controller is connected.
    public static bool ShowTouchControls(bool enabled, bool autoHide)
        => enabled && (!autoHide || !Connected);

    public static void Impact(float strength)
    {
#if UNITY_IOS && !UNITY_EDITOR
        if (hapticUnavailable || !Application.isFocused || strength <= 0f ||
            Time.realtimeSinceStartup - lastImpact < .10f) return;
        try { UFImpact(Mathf.Clamp01(strength)); lastImpact = Time.realtimeSinceStartup; }
        catch (Exception e) { hapticUnavailable = true; Debug.LogWarning(e.GetType().Name); }
#endif
    }

    public static void AllowBothLandscapeOrientations()
    {
        Screen.autorotateToPortrait = false;
        Screen.autorotateToPortraitUpsideDown = false;
        Screen.autorotateToLandscapeLeft = true;
        Screen.autorotateToLandscapeRight = true;
        Screen.orientation = ScreenOrientation.AutoRotation;
    }
}
