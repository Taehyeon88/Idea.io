using System;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

/// <summary>창 없이 그림을 뽑는다. 두 배로 그려 저장하므로 쓸 때 반으로 줄인다.
/// Unity -batchmode -projectPath . -executeMethod ToonShots.Run -shots "파일|동작|초|방위각|높이|세로 범위(m)|가로|세로|원근 각도(0이면 직교)|옆으로 옮길 거리|숨길 부품(쉼표)|내려다보는 각도;..."
/// -char 폴더이름 을 붙이면 그 캐릭터를 켜고 찍는다
/// -plain 을 붙이면 샌드백과 타격 연출을 끈다
/// 초 자리에 "0-3.5@12"를 쓰면 1초에 12장씩 이어서 뽑는다. 방위각 0은 정면, 90은 캐릭터가 화면 오른쪽을 본다</summary>
public static class ToonShots
{
    public static void Run()
    {
        try
        {
            var a = Environment.GetCommandLineArgs(); string list = a[Array.IndexOf(a, "-shots") + 1]; if (File.Exists(list)) list = File.ReadAllText(list); if (Array.IndexOf(a, "-build") > 0) ToonSetup.Build();
            EditorSceneManager.OpenScene("Assets/Scenes/ToonTest.unity"); int ci = Array.IndexOf(a, "-char"); if (ci > 0) foreach (var x in UnityEngine.Object.FindObjectsByType<ToonCharacter>(FindObjectsInactive.Include, FindObjectsSortMode.None)) x.gameObject.SetActive(x.name == a[ci + 1]);
            var t = UnityEngine.Object.FindFirstObjectByType<ToonCharacter>(); var cam = Camera.main; t.drawingsPerSecond = 0; if (t.impact && Array.IndexOf(a, "-plain") > 0) t.impact.bag = false; foreach (var r in t.GetComponentsInChildren<SkinnedMeshRenderer>(true)) { r.forceMatrixRecalculationPerRender = true; var k = r.sharedMesh.colors; if (k.Length == 0) Debug.LogWarning("SHOTS no vertex colours: " + r.name); } Directory.CreateDirectory("Shots");
            foreach (var s in list.Split(new[] { ';', '\n' }, StringSplitOptions.RemoveEmptyEntries).Select(x => x.Trim()).Where(x => x != ""))
            {
                var p = s.Split('|'); float F(int i) => float.Parse(p[i], CultureInfo.InvariantCulture); t.clip = t.clips.FindIndex(c => c.name == p[1]); if (t.clip < 0) throw new Exception("no clip " + p[1]);
                if (p[2].Contains('@')) { var q = p[2].Split('-', '@').Select(x => float.Parse(x, CultureInfo.InvariantCulture)).ToArray(); int n = Mathf.RoundToInt((q[1] - q[0]) * q[2]); for (int i = 0; i < n; i++) Shot($"{p[0]}_{i:0000}", q[0] + i / q[2]); }
                else Shot(p[0], F(2));
                void Shot(string file, float sec)
                {
                    t.time = sec; t.Pose(sec); t.ApplyLight(); int w = (int)F(6) * 2, h = (int)F(7) * 2; float fov = F(8), size = F(5); var rot = Quaternion.Euler(2, F(3) + 180, 0); if (p.Length > 11) rot = Quaternion.Euler(F(11), F(3) + 180, 0); else if (fov == 0) rot = Quaternion.Euler(0, F(3) + 180, 0);
                    cam.orthographic = fov == 0; cam.orthographicSize = size / 2; if (fov > 0) cam.fieldOfView = fov; float d = fov > 0 ? size / 2 / Mathf.Tan(fov * Mathf.Deg2Rad / 2) : 8; float side = p.Length > 9 ? F(9) : 0;
                    cam.transform.SetPositionAndRotation(Vector3.up * F(4) + rot * new Vector3(side, 0, -d), rot); t.PickView(cam.transform); if (p.Length > 10) foreach (var r in t.GetComponentsInChildren<Renderer>(true)) if (p[10].Split(',').Contains(r.name)) r.enabled = false;
                    var rt = new RenderTexture(w, h, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 }; cam.targetTexture = rt; if (t.impact) { t.impact.Show(t.Wrapped, cam); t.ApplyLight(); } cam.Render(); RenderTexture.active = rt;
                    var o = new Texture2D(w, h, TextureFormat.RGB24, false); o.ReadPixels(new Rect(0, 0, w, h), 0, 0); File.WriteAllBytes($"Shots/{file}.png", o.EncodeToPNG()); RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(o); rt.Release();
                }
            }
            Debug.Log("SHOTS done"); UnityEditor.EditorApplication.Exit(0);
        }
        catch (Exception e) { Debug.LogError("SHOTS failed " + e); UnityEditor.EditorApplication.Exit(1); }
    }
}
