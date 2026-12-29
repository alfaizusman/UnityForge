// Place in Assets/Editor of an already-reconstructed, compatible Unity project.
// No automatic game-specific patches. Tested by review only; validate in your Unity version.
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;

public static class UnityForgeBuild
{
    public static void ExportIOS()
    {
        var args = Environment.GetCommandLineArgs();
        var i = Array.IndexOf(args, "-unityForgeOutput");
        if (i < 0 || i + 1 >= args.Length || string.IsNullOrWhiteSpace(args[i + 1]))
            throw new ArgumentException("Supply -unityForgeOutput <new Xcode export directory>.");
        var output = Path.GetFullPath(args[i + 1]);
        if (Directory.Exists(output) || File.Exists(output))
            throw new InvalidOperationException("Export directory must be new.");
        var scenes = EditorBuildSettings.scenes.Where(s => s.enabled && File.Exists(s.path)).Select(s => s.path).ToArray();
        if (scenes.Length == 0)
            throw new InvalidOperationException("Verify the recovered scene list before export.");
        if (!BuildPipeline.IsBuildTargetSupported(BuildTargetGroup.iOS, BuildTarget.iOS))
            throw new InvalidOperationException("Install iOS Build Support for this Unity version.");
        PlayerSettings.SetScriptingBackend(BuildTargetGroup.iOS, ScriptingImplementation.IL2CPP);
        var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
            scenes = scenes,
            target = BuildTarget.iOS,
            targetGroup = BuildTargetGroup.iOS,
            locationPathName = output,
            options = BuildOptions.None
        });
        if (report.summary.result != BuildResult.Succeeded)
            throw new InvalidOperationException("Unity iOS export did not succeed: " + report.summary.result);
        UnityEngine.Debug.Log("UNITYFORGE_IOS_EXPORT_OK: " + output);
    }
}
