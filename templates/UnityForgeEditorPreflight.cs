#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

// Copy to Assets/Editor. Call in batch mode AFTER setting the target to iOS.
// This opens enabled scenes but never saves or changes scene assets.
public static class UnityForgeEditorPreflight
{
    public static void Run()
    {
        int failures = 0, checkedScenes = 0;
        if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.iOS)
        {
            Debug.LogError("UNITYFORGE_PREFLIGHT: active build target is not iOS.");
            failures++;
        }
        foreach (EditorBuildSettingsScene entry in EditorBuildSettings.scenes)
        {
            if (!entry.enabled) continue;
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(entry.path) == null)
            {
                Debug.LogError("UNITYFORGE_PREFLIGHT: enabled scene not found: " + entry.path);
                failures++;
                continue;
            }
            Scene scene = SceneManager.GetSceneByPath(entry.path);
            bool opened = !scene.IsValid() || !scene.isLoaded;
            try
            {
                if (opened) scene = EditorSceneManager.OpenScene(entry.path, OpenSceneMode.Additive);
                checkedScenes++;
                foreach (GameObject root in scene.GetRootGameObjects())
                {
                    foreach (Transform transform in root.GetComponentsInChildren<Transform>(true))
                    {
                        int missing = GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(transform.gameObject);
                        if (missing == 0) continue;
                        failures += missing;
                        Debug.LogError("UNITYFORGE_PREFLIGHT: missing scripts in " + entry.path +
                            " object " + transform.name + " (count " + missing + ")");
                    }
                }
            }
            finally
            {
                if (opened && scene.IsValid() && scene.isLoaded)
                    EditorSceneManager.CloseScene(scene, true);
            }
        }
        if (checkedScenes == 0)
        {
            Debug.LogError("UNITYFORGE_PREFLIGHT: no enabled scenes checked.");
            failures++;
        }
        Debug.Log("UNITYFORGE_PREFLIGHT: scenes=" + checkedScenes + " failures=" + failures);
        if (failures != 0)
            throw new System.InvalidOperationException("UnityForge editor preflight failed.");
    }
}
#endif
