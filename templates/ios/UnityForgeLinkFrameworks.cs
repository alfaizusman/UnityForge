// Copy to Assets/Editor. Unity 2019.3+ Xcode project layout.
#if UNITY_EDITOR && UNITY_IOS
using UnityEditor;
using UnityEditor.Callbacks;
using UnityEditor.iOS.Xcode;

internal static class UnityForgeLinkFrameworks
{
    [PostProcessBuild(900)]
    public static void Link(BuildTarget target, string path)
    {
        if (target != BuildTarget.iOS) return;
        string pbx = PBXProject.GetPBXProjectPath(path);
        var project = new PBXProject();
        project.ReadFromFile(pbx);
        string framework = project.GetUnityFrameworkTargetGuid();
        project.AddFrameworkToProject(framework, "GameController.framework", false);
        project.AddFrameworkToProject(framework, "UIKit.framework", false);
        project.WriteToFile(pbx);
    }
}
#endif
