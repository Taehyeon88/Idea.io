using UnityEditor; using UnityEditor.SceneManagement; using UnityEngine; using System.Linq;
public static class PlayRun { public static void Run() { var p = AssetDatabase.FindAssets("ToonTest t:Scene").Select(AssetDatabase.GUIDToAssetPath).First(); EditorSceneManager.OpenScene(p); new GameObject("Probe").AddComponent<PlayProbe>(); EditorApplication.EnterPlaymode(); } }
