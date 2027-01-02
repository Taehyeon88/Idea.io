using System.Collections.Generic; using System.IO; using System.Linq; using UnityEngine; using UnityEngine.Rendering;
[DefaultExecutionOrder(200)] public class PlayProbe : MonoBehaviour
{
    public static string Out = "Shots/play"; ToonCharacter t; ToonImpact m; Camera cam; RenderTexture rt; Texture2D tex; int stage = -1, frame; float began; List<(string, float)> got = new(); List<string> log = new(); HashSet<string> seen = new(); string[] reel = { "torami-rei-combo-abd", "torami-rei-punch", "torami-rei-skill-e" };
    void Start() { t = FindFirstObjectByType<ToonCharacter>(); m = t.impact; cam = Camera.main; m.Played += (n, x) => got.Add((n, x)); rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB) { antiAliasing = 4 }; tex = new Texture2D(1280, 720, TextureFormat.RGB24, false); Application.targetFrameRate = 60; QualitySettings.vSyncCount = 0; log.Add($"dsp {AudioSettings.GetConfiguration().dspBufferSize} driver {AudioSettings.driverCapabilities} rate {AudioSettings.outputSampleRate} acts {m.acts.Count} sounds {string.Join(",", m.sounds.Select(s => s.name + s.takes.Length))}"); Next(); }
    void Next()
    {
        stage++; got.Clear(); seen.Clear(); frame = 0; int n = m.acts.Count;
        string clip = stage < n ? m.acts[stage].clip : stage == n ? "torami-rei-combo-abd" : stage - n - 1 < reel.Length ? reel[stage - n - 1] : null;
        if (clip == null) { File.WriteAllLines("Logs/play.txt", log); Debug.Log("TEST done"); UnityEditor.EditorApplication.Exit(0); return; }
        t.clip = t.clips.FindIndex(c => c.name == clip); t.drawingsPerSecond = stage == n ? 12 : 0; Time.captureFramerate = stage > n ? 60 : 0; t.time = stage > n ? -1 / 60f : 0; if (stage > n) Directory.CreateDirectory($"{Out}/{clip}"); m.Show(0, cam);
    }
    void LateUpdate()
    {
        int n = m.acts.Count; var a = m.Find(t.clips[t.clip].name); float len = m.Length(t.clips[t.clip]);
        if (stage > n)
        {
            if (frame == 0 && t.time > .001f) t.time = 0;
            cam.targetTexture = rt; cam.aspect = 1280f / 720; m.Show(t.Wrapped, cam); cam.Render(); RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, 1280, 720), 0, 0); cam.targetTexture = null; File.WriteAllBytes($"{Out}/{a.clip}/{frame:0000}.png", tex.EncodeToPNG());
        }
        else foreach (var b in a.blows) if (t.Wrapped > b.time + .02f && t.Wrapped < b.time + .2f && seen.Add(b.name + b.time))
        {
            var sack = a.bag.GetComponentsInChildren<SkinnedMeshRenderer>().First(r => r.sharedMesh.blendShapeCount > 0); float w = Enumerable.Range(0, sack.sharedMesh.blendShapeCount).Max(i => sack.GetBlendShapeWeight(i)); var at = m.transform.TransformPoint(b.path[^1]); float near = t.GetComponentsInChildren<Transform>().Where(x => !x.IsChildOf(m.transform)).Min(x => Vector3.Distance(x.position, at));
            log.Add($"  {b.name} L{b.level} t {t.Wrapped:0.000} blow {b.time:0.000} shape {w:0} limb {near * 100:0}cm flash/ink {m.under.enabled}/{m.over.enabled}");
        }
        frame++; if (stage > n ? frame >= Mathf.RoundToInt(len * 60) : t.time >= len - .03f)
        {
            var want = m.Score(a).OrderBy(x => x.time).ToList(); var miss = new List<string>(); float worst = 0; var left = new List<(string n, float t)>(got);
            foreach (var w in want) { int i = left.FindIndex(x => x.n.StartsWith(w.name) && Mathf.Abs(x.t - w.time) < .06f); if (i < 0) miss.Add($"{w.name}@{w.time:0.00}"); else { if (Mathf.Abs(left[i].t - w.time) > Mathf.Abs(worst)) worst = left[i].t - w.time; left.RemoveAt(i); } }
            log.Add($"{(stage == n ? "12장 " : stage > n ? "녹화 " : "")}{a.clip} len {len:0.00} frames {frame} want {want.Count} miss [{string.Join(" ", miss)}] extra {left.Count} worst {worst * 1000:0}ms"); if (stage > n) log.Add("REEL " + a.clip + " " + string.Join(" ", got.Select(x => $"{x.Item1}:{x.Item2:0.0000}"))); Next();
        }
    }
}
