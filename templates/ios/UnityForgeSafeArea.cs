using UnityEngine;

// Place on a dedicated safe-content panel directly under a fullscreen,
// Screen Space - Overlay canvas. Leave the game's background outside it.
[DisallowMultipleComponent]
[RequireComponent(typeof(RectTransform))]
public sealed class UnityForgeSafeArea : MonoBehaviour
{
    private RectTransform panel;
    private Rect lastArea;
    private int lastWidth = -1, lastHeight = -1;

    private void OnEnable()
    {
        panel = GetComponent<RectTransform>();
        lastWidth = -1;
        Apply();
    }

    private void LateUpdate() { Apply(); }

    private void Apply()
    {
        if (panel == null) return;
        int width = Screen.width, height = Screen.height;
        Rect area = Screen.safeArea;
        if (width <= 0 || height <= 0 || area.width <= 0 || area.height <= 0) return;
        if (lastWidth == width && lastHeight == height && lastArea == area) return;
        lastWidth = width;
        lastHeight = height;
        lastArea = area;
        panel.anchorMin = new Vector2(Mathf.Clamp01(area.xMin / width), Mathf.Clamp01(area.yMin / height));
        panel.anchorMax = new Vector2(Mathf.Clamp01(area.xMax / width), Mathf.Clamp01(area.yMax / height));
        panel.offsetMin = Vector2.zero;
        panel.offsetMax = Vector2.zero;
    }
}
