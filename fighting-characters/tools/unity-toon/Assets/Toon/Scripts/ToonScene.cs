using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

/// <summary>등장과 승리의 장면: 담배, 불, 연기, 대사, FIGHT, 임시 조직원. 대기의 담배 연기도 그린다.
/// 때와 자리는 scenes/이름.json에서 온다(Blender의 export_scene.py가 미리 계산한다). 그리는 것은 시간만으로 정해져 되감아도 같다. 브라우저 보기(viewer.html)와 같은 수치를 쓴다</summary>
[ExecuteAlways]
public class ToonScene : MonoBehaviour
{
    [Serializable] public class Puff { public float f, life, s0, s1, w, k; public Vector3 p, v; }
    [Serializable] public class Chip { public float f, life; public Vector3 p, v; }
    [Serializable] public class Place { public Vector3 p; public Quaternion q; }
    [Serializable] public class Man { public Vector3[] p; public float yaw, lit; }
    [Serializable] public class Shift { public Vector3 p, d; }
    [Serializable] public class Play
    {
        public string clip, say; public int end, loose_from, spark, flick, land, fight, turn, leave, man_from; [Tooltip("끝 자세에서 머무는 시간(초)")] public float hold;
        public int[] lips, flame, puffs, line; public Place[] loose; public Vector3[] tip; public Puff[] smoke; public Chip[] chips; public Man[] man; [NonSerialized] public Shift[] calm; public Texture2D words;
    }

    public List<Play> plays = new(); public ToonImpact impact; public bool man = true;
    public Renderer cigarette, loose, air, body, fight, brush, say; public SkinnedMeshRenderer face;
    [Tooltip("담배가 레이에 대해 놓인 처음 자리")] public Matrix4x4 rest = Matrix4x4.identity;

    static readonly int Cut = Shader.PropertyToID("_Cut"), Map = Shader.PropertyToID("_Map");
    static readonly (float a, float b, int m)[] Rods = { (.125f, .15f, 0), (.085f, .085f, 0), (.055f, .055f, 1), (.088f, .068f, 0), (.068f, .05f, 0), (.048f, .04f, 0), (.062f, .052f, 0), (.052f, .042f, 0), (.088f, .068f, 0), (.068f, .05f, 0), (.048f, .04f, 0), (.062f, .052f, 0), (.052f, .042f, 0) };
    static readonly Color Line = C(0x8E9A9D), White = C(0xFBFBF7), Red = C(0xF2542D), Amber = C(0xF59A32), Hot = C(0xD5572B), Core = C(0xFFF0B0), Glow = C(0xFF9A3C);
    MaterialPropertyBlock block; Mesh manMesh, quad; Vector2[] drop;
    static Color C(int h) => ((Color)new Color32((byte)(h >> 16), (byte)(h >> 8), (byte)h, 255)).linear;
    static float Ease(float x) { x = Mathf.Clamp01(x); return x * x * (3 - 2 * x); }

    public Play Find(string clip) => plays.Find(p => p.clip == clip);
    public float Hold(string clip) => Find(clip)?.hold ?? 0;
    /// <summary>돌아서서 정면용 옷을 입을 때인지</summary>
    public bool Turned(string clip, float t) { var p = Find(clip); return p != null && p.turn > 0 && t * 60 + 1 >= p.turn - 1e-3f; }

    void OnDisable()
    {
        Hide(); foreach (var r in new[] { air, body, fight, brush, say }) if (r) { var f = r.GetComponent<MeshFilter>(); if (f && f.sharedMesh && (f.sharedMesh.hideFlags & HideFlags.DontSave) != 0) { var m = f.sharedMesh; f.sharedMesh = null; DestroyImmediate(m); } }
        manMesh = quad = null;
    }

    void Hide() { foreach (var r in new[] { loose, air, body, fight, brush, say }) if (r) r.enabled = false; if (cigarette) cigarette.enabled = true; Calm(0); }
    void Calm(float k) { if (face && face.sharedMesh && face.sharedMesh.blendShapeCount > 0) face.SetBlendShapeWeight(0, k * 100); }

    /// <summary>t초의 장면을 그린다. posed: 끊어 재생할 때 몸이 멈춰 있는 때</summary>
    public void Show(string clip, float t, float posed, Camera cam, bool effects)
    {
        var P = Find(clip); if (P == null || P.end == 0) { Hide(); return; }
        float f = t * 60 + 1, still = Mathf.Min(posed * 60 + 1, P.end); bool full = P.tip != null && P.tip.Length > 0, close = Span(cam, out float depth) < 1.2f; if (!full && !effects) { Hide(); return; }
        var X = transform.InverseTransformVector(cam.transform.right).normalized; var Y = transform.InverseTransformVector(cam.transform.up).normalized; var s = new ToonImpact.Sheet(X, Y);
        if (!full) { Smoke(s, P, f); foreach (var r in new[] { loose, body, fight, brush, say }) if (r) r.enabled = false; cigarette.enabled = true; Calm(0); s.Write(air, transform); return; }

        // 담배: 입에 문 것과, 손에 들거나 던진 것
        cigarette.enabled = still >= P.lips[0] - 1e-3f && still < P.lips[1] - 1e-3f; int n = P.loose.Length; float at = still - P.loose_from; bool held = n > 0 && at > -1e-3f && (at < n || P.flick > 0); loose.enabled = held && !cigarette.enabled;
        if (loose.enabled)
        {
            float a = Mathf.Clamp(at, 0, n - 1); int i = Mathf.Min((int)a, n - 1), j = Mathf.Min(i + 1, n - 1); var m = Matrix4x4.TRS(Vector3.Lerp(P.loose[i].p, P.loose[j].p, a - i), Quaternion.Slerp(P.loose[i].q, P.loose[j].q, a - i), Vector3.one) * rest;
            loose.transform.localPosition = m.GetColumn(3); loose.transform.localRotation = m.rotation; loose.transform.localScale = m.lossyScale;
        }
        Calm(P.leave > 0 ? Ease((posed * 60 + 1 - P.leave) / 14) : 0);

        // 불과 연기. 뒤에 적은 것이 위에 그려진다
        var tip = Tip(P, f); bool burn = P.flame.Length > 0;
        if (P.flick > 0 && f < P.land + 4) for (int i = 6; i >= 0; i--) { float u = f - (i + 1) * .9f; if (u >= P.flick) s.Disc(Tip(P, u), (.015f * (1 - i / 7f) + .002f) / 2, Red); }
        float e = burn ? Ease((f - P.flame[0] - 6) / 8) * .4f : f >= P.flick ? 1.6f - 1.3f * Ease((f - P.land) / 70) : .4f; foreach (int p in P.puffs) e += .9f * Ease((f - p + 7) / 6) * (1 - Ease((f - p - 3) / 12)); if (e > .01f) s.Disc(tip, (.007f + .005f * e) / 2, Red);
        Smoke(s, P, f);
        for (int i = 0; i < P.chips.Length; i++) { var c = P.chips[i]; float a = f - c.f; if (a < 0 || a >= c.life) continue; float x = a / 60; var q = c.p + c.v * x; q.y = Mathf.Max(.005f, c.p.y + c.v.y * x - 4.9f * x * x); s.Disc(q, (.018f * (1 - a / c.life) + .004f) / 2, i % 3 > 0 ? Red : Amber); }
        if (man && burn && f >= P.flame[0] && f < P.flame[1])
        {
            float k = Ease((f - P.flame[0]) / 3) * (1 + .10f * Mathf.Sin(f * 1.7f) + .07f * Mathf.Sin(f * 2.9f)); s.Halo(tip, .15f * k, Glow, .34f); var o = tip + Vector3.up * .004f; drop ??= Drop();
            foreach (var (c, z) in new[] { (Hot, 1f), (Amber, .84f), (Core, .5f) }) s.Fan(o, drop.Select(p => new Vector2(p.x * z * .050f * k, (-.453f + (p.y + .453f) * z) * .062f * k)).ToArray(), new Vector2(0, (-.453f + .3f * z) * .062f * k), c);
        }
        if (man && P.spark > 0 && f >= P.spark && f < P.spark + 5)
        {
            float z = (.10f + .018f * (f - P.spark)) / 128; foreach (var (c, k) in new[] { (Hot, 1f), (C(0xFFF6D8), .68f) }) s.Fan(tip - Vector3.up * .012f, Enumerable.Range(0, 16).Select(i => { float a = i * Mathf.PI / 8, r = (i % 2 == 1 ? 20 : i % 4 == 2 ? 40 : 62) * k * z; return new Vector2(Mathf.Cos(a) * r, -Mathf.Sin(a) * r); }).ToArray(), Vector2.zero, c);
        }
        s.Write(air, transform); body.enabled = man && P.man.Length > 0 && f >= P.man_from && f < P.man_from + P.man.Length - 1e-3f; if (body.enabled) Body(P.man, f - P.man_from);

        // 글자
        float l = 2 * depth * Mathf.Tan(cam.fieldOfView * Mathf.Deg2Rad / 2), fit = Mathf.Min(1, cam.aspect / 1.25f), g = P.fight > 0 ? f - P.fight : -1; if (cam.orthographic) l = cam.orthographicSize * 2;
        var mid = cam.transform.position + cam.transform.forward * depth; bool on = !close && g >= 0 && g < 46; float from = Ease((g - 34) / 9), to = Ease((g + 1) / 7), big = (1 + 1.1f * Mathf.Pow(1 - Mathf.Min(1, g / 7), 2)) * (1 - Ease((g - 36) / 10) * .999f) * fit;
        Word(fight, on, mid + cam.transform.up * .30f * l, .326f * big * l, cam, 0, 1, 1); Word(brush, on && effects && to > from + .01f, mid + cam.transform.up * .17f * l, 1.25f * l * fit / 8, cam, from, to, 1);
        float show = P.line.Length > 1 ? Mathf.Min(Ease((f - P.line[0]) / 6), 1 - Ease((f - P.line[1] + 6) / 6)) : 0; Word(say, show > 0 && P.words, mid - cam.transform.up * .39f * l, .046f * l, cam, 0, 1, show, P.words);
    }

    float Span(Camera cam, out float depth) { depth = Mathf.Max(.1f, Vector3.Dot(transform.position + Vector3.up * .92f - cam.transform.position, cam.transform.forward)); return cam.orthographic ? cam.orthographicSize * 2 : 2 * depth * Mathf.Tan(cam.fieldOfView * Mathf.Deg2Rad / 2); }
    static Vector3 Tip(Play P, float f) { float a = Mathf.Clamp(f - 1, 0, P.tip.Length - 1); int i = (int)a; return Vector3.Lerp(P.tip[i], P.tip[Mathf.Min(i + 1, P.tip.Length - 1)], a - i); }

    static void Smoke(ToonImpact.Sheet s, Play P, float f)
    {
        var live = new List<(Vector3 p, float r)>();
        foreach (var q in P.smoke)
        {
            float a = f - q.f; if (a < 0 || a >= q.life) continue;
            bool thin = q.life == 62; float x = a / 60, u = a / q.life, d = q.v.magnitude > .3f ? (1 - Mathf.Exp(-2.6f * x)) / 2.6f : x, r = (q.s0 + (q.s1 - q.s0) * Mathf.Pow(u, .6f)) * Mathf.Min(1, a / 2 + .3f) * (1 - Ease((u - .45f) / .55f)); var p = q.p + q.v * d; p.y += .05f * x * x * q.k + .03f * x;      // 가는 연기(62)는 한 줄로 물결치고, 뱉은 연기는 저마다 흔들린다
            if (thin) { p.z += .030f * u * Mathf.Sin(q.f * .10f - a * .05f); p.x -= .012f * u * Mathf.Sin(q.f * .07f); } else { p.x -= .016f * u * Mathf.Sin(a * .09f + q.w); p.z += .020f * u * Mathf.Sin(a * .07f + q.w * 2); }
            p.z += .02f * x * u; live.Add((p, r));
        }
        foreach (var (p, r) in live) s.Disc(p, r + Mathf.Min(.004f, r / 2), Line); foreach (var (p, r) in live) s.Disc(p, r, White);      // 테두리를 먼저 모두 그려 한 덩어리로 보인다
    }

    /// <summary>불꽃 모양. 128칸 그림에서 잰 윤곽을 1로 줄인 것</summary>
    static Vector2[] Drop()
    {
        const float b = 122, h = 116, r = 36; var a = new[] { new Vector2(64, b - h), new(64 + r * .5f, b - h * .62f), new(64 + r * 1.25f, b - h * .42f), new(64 + r, b - h * .22f), new(64 + r * .7f, b + 2), new(64 - r * .7f, b + 2), new(64 - r, b - h * .22f), new(64 - r * 1.25f, b - h * .42f), new(64 - r * .5f, b - h * .62f), new(64, b - h) }; var o = new List<Vector2>();
        for (int i = 0; i < 9; i += 3) for (int k = 0; k < 8; k++) { float t = k / 8f, u = 1 - t; var p = u * u * u * a[i] + 3 * u * u * t * a[i + 1] + 3 * u * t * t * a[i + 2] + t * t * t * a[i + 3]; o.Add(new Vector2((p.x - 64) / 128, (64 - p.y) / 128)); }
        return o.ToArray();
    }

    void Word(Renderer r, bool on, Vector3 at, float height, Camera cam, float from, float to, float amount, Texture2D map = null)
    {
        if (!r) return;
        r.enabled = on; if (!on) return;
        block ??= new MaterialPropertyBlock(); r.GetPropertyBlock(block); block.SetVector(Cut, new Vector4(from, to, amount)); if (map) block.SetTexture(Map, map); r.SetPropertyBlock(block);
        if (!quad) { quad = new Mesh { name = "Word", hideFlags = HideFlags.DontSave, vertices = new Vector3[] { new(-.5f, -.5f), new(.5f, -.5f), new(-.5f, .5f), new(.5f, .5f) }, uv = new Vector2[] { new(0, 0), new(1, 0), new(0, 1), new(1, 1) }, triangles = new[] { 0, 2, 1, 1, 2, 3 } }; }
        r.GetComponent<MeshFilter>().sharedMesh = quad; var x = map ? map : r.sharedMaterial.GetTexture(Map); var o = r.transform; o.SetPositionAndRotation(at, cam.transform.rotation); var w = o.parent.lossyScale; o.localScale = new Vector3(height * x.width / x.height / w.x, height / w.y, 1);      // 뒤집어 세운 캐릭터에서도 글자는 바로 선다
    }

    // ---------------------------------------------------------------- 조직원의 모델이 생기기 전까지 박자를 보는 임시 인형
    void Body(Man[] L, float at)
    {
        int i = Mathf.Min((int)at, L.Length - 1), j = Mathf.Min(i + 1, L.Length - 1); float u = at - i; Vector3 P(int k) => Vector3.Lerp(L[i].p[k], L[j].p[k], u); float lit = Mathf.Lerp(L[i].lit, L[j].lit, u); var v = new List<Vector3>(); var n = new List<Vector3>(); var t = new[] { new List<int>(), new List<int>(), new List<int>() };
        void Ball(Vector3 c, Vector3 r, Quaternion q, int m)
        {
            int b = v.Count; for (int y = 0; y <= 10; y++) for (int x = 0; x <= 16; x++) { float p = y / 10f * Mathf.PI, a = x / 8f * Mathf.PI; var d = new Vector3(Mathf.Sin(p) * Mathf.Cos(a), Mathf.Cos(p), Mathf.Sin(p) * Mathf.Sin(a)); v.Add(c + q * Vector3.Scale(d, r)); n.Add((q * new Vector3(d.x / r.x, d.y / r.y, d.z / r.z)).normalized); }
            for (int y = 0; y < 10; y++) for (int x = 0; x < 16; x++) { int k = b + y * 17 + x; t[m].AddRange(new[] { k, k + 1, k + 17, k + 1, k + 18, k + 17 }); }
        }
        void Rod(Vector3 a, Vector3 b, float r0, float r1, int m)
        {
            Ball(a, Vector3.one * r0, Quaternion.identity, m); Ball(b, Vector3.one * r1, Quaternion.identity, m); var d = (b - a).normalized; var x = Vector3.Cross(d, Mathf.Abs(d.y) < .9f ? Vector3.up : Vector3.right).normalized; var z = Vector3.Cross(x, d); int s = v.Count;
            for (int k = 0; k <= 16; k++) { float p = k / 8f * Mathf.PI; var o = x * Mathf.Cos(p) + z * Mathf.Sin(p); v.Add(a + o * r0); v.Add(b + o * r1); n.Add(o); n.Add(o); if (k < 16) { int w = s + k * 2; t[m].AddRange(new[] { w, w + 1, w + 2, w + 1, w + 3, w + 2 }); } }
        }
        for (int k = 0; k < Rods.Length; k++) Rod(P(k * 2), P(k * 2 + 1), Rods[k].a, Rods[k].b, Rods[k].m);
        int h = Rods.Length * 2; Ball(P(h), .108f * new Vector3(.86f, 1.14f, .98f), Quaternion.Euler(0, Mathf.Lerp(L[i].yaw, L[j].yaw, u), 0), 1); Ball(P(h + 1), Vector3.one * .048f, Quaternion.identity, 1); Ball(P(h + 2), .048f * new Vector3(1 - .35f * lit, 1 + .25f * lit, 1 - .45f * lit), Quaternion.identity, 1);
        if (lit > .15f) foreach (var (a, x, y) in new[] { (Vector3.right, Vector3.up, Vector3.forward), (Vector3.left, Vector3.up, Vector3.back), (Vector3.up, Vector3.forward, Vector3.right), (Vector3.down, Vector3.back, Vector3.right), (Vector3.forward, Vector3.up, Vector3.left), (Vector3.back, Vector3.up, Vector3.right) })
        {
            int b = v.Count; var z = new Vector3(.008f, .031f, .018f); foreach (var (p, q) in new[] { (-1, -1), (1, -1), (-1, 1), (1, 1) }) { v.Add(P(h + 3) + Vector3.Scale(a + x * p + y * q, z)); n.Add(a); } t[2].AddRange(new[] { b, b + 1, b + 2, b + 1, b + 3, b + 2 });
        }
        if (!manMesh) { manMesh = new Mesh { name = "Man", hideFlags = HideFlags.DontSave }; manMesh.MarkDynamic(); }
        body.GetComponent<MeshFilter>().sharedMesh = manMesh; manMesh.Clear(); manMesh.SetVertices(v); manMesh.SetNormals(n); manMesh.SetColors(Enumerable.Repeat(new Color(.5f, 0, 0, 1), v.Count).ToArray()); manMesh.subMeshCount = 3; for (int k = 0; k < 3; k++) manMesh.SetTriangles(t[k], k, false); manMesh.bounds = new Bounds(Vector3.zero, Vector3.one * 50);
    }
}
