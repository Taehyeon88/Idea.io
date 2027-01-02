using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

/// <summary>타격 연출: 샌드백, 먹 조각, 번쩍임, 카메라, 소리. 세기는 등급(1 약하게, 2 강하게, 3 마무리)을 따른다. 방어와 발밑의 먼지는 marks/이름.json에서 온다(animation/marks.json).
/// 때와 자리는 bag/이름.json에서 온다(Blender의 bag.py가 남긴 값). 브라우저 보기(viewer.html)와 같은 수치를 쓴다</summary>
[ExecuteAlways, DefaultExecutionOrder(100)]
public class ToonImpact : MonoBehaviour
{
    [Serializable] public class Blow { public string name; public float time, first; public int level, stop, slow; public float[] land; public Vector3[] path; }
    [Serializable] public class Act { public string clip; public GameObject bag; public AnimationClip motion; [Tooltip("샌드백이 가장 멀리 간 거리(m)")] public float far; [Tooltip("뛰어오르는 높이(m)")] public float high; public Blow[] blows = Array.Empty<Blow>(); [Tooltip("먼지, 막기, 움직이는 소리")] public Spot[] spots = Array.Empty<Spot>(); [Tooltip("프레임마다 나아간 거리(m). 먼지가 그만큼 뒤로 흘러간다")] public float[] gone = Array.Empty<float>(); public bool loop; }
    [Serializable] public class Spot { public string kind, sound; public float time, size, shake, volume; public int stop, seed; public bool back, man; public Vector3 at; }
    [Serializable] public class Sound { public string name; public AudioClip[] takes; }
    [Serializable] public class Grade { public float ink, life, shake, zoom; public string hit; public float hitVolume, airVolume; }

    public ToonCharacter target; public List<Act> acts = new(); public List<Sound> sounds = new();
    [Tooltip("등장과 승리의 장면. 없어도 된다")] public ToonScene scene;
    public bool effects = true, bag = true, sound = true;
    [Tooltip("등급마다: 조각의 크기, 남는 프레임, 카메라 흔들림(세로 540줄 기준), 다가가는 정도, 소리")] public Grade[] grades =
    {
        new() { ink = .62f, life = 8, hit = "hit_light", hitVolume = .62f, airVolume = .16f },
        new() { ink = 1, life = 11, shake = 3, hit = "hit_heavy", hitVolume = .82f, airVolume = .30f },
        new() { ink = 1.75f, life = 24, shake = 11, zoom = .13f, hit = "hit_finish", hitVolume = 1, airVolume = .50f },
    };
    public Color coral = new Color32(0xD5, 0x57, 0x66, 255), ink = new Color32(0x14, 0x13, 0x18, 255), paper = new Color32(0xFA, 0xF6, 0xEE, 255);
    public Renderer under, over;      // under: 레이가 보이는 자리를 비워 둔다. 주먹의 윤곽이 먹에 묻히지 않는다

    const float Px = .01f / 2.6f, Fps = 60, Lead = .02f;      // Px: 시안의 한 픽셀이 몇 미터인지. Lead: 소리가 나오기까지 걸리는 시간
    static readonly int Flat = Shader.PropertyToID("_Flat");
    MaterialPropertyBlock block; Renderer[] hers; Color sky; bool skySaved; Camera moved; PlayableGraph graph; AnimationClipPlayable playing; AnimationClip shownClip;
    float was, heard; string wasClip; AudioSource[] voices; int voice; readonly Dictionary<string, int> last = new();
    /// <summary>실행 중에 낸 소리. 시험할 때 본다</summary>
    public event Action<string, float> Played;

    public Act Find(string clip) => acts.Find(a => a.clip == clip);
    Act Now => target && target.clip >= 0 && target.clip < target.clips.Count && target.clips[target.clip] ? Find(target.clips[target.clip].name) : null;

    /// <summary>레이가 먼저 끝나도 샌드백이 다 쓰러질 때까지 둔다</summary>
    public float Length(AnimationClip c) { var a = Find(c.name); float hold = scene ? scene.Hold(c.name) : 0; return hold + (a != null && a.motion ? Mathf.Max(c.length, a.motion.length) : c.length); }

    /// <summary>그림을 끊어 보여 줄 때 다시 세기 시작하는 때. 닿은 다음 프레임부터 세지 않으면 타격 그림이 연출보다 늦거나 빠지기도 한다</summary>
    public float Beat(AnimationClip c, float t) { float b = 0; var a = Find(c.name); if (a != null) foreach (float h in a.blows.Select(x => x.time).Concat(a.spots.Where(x => x.shake > 0).Select(x => x.time))) { float k = h + 1 / Fps; if (t >= k - 1e-4f) b = Mathf.Max(b, k); } return b; }

    /// <summary>화면의 가운데를 앞으로 얼마나 옮기고 위로 얼마나 옮기고, 세로로 몇 미터를 담을지</summary>
    public (float ahead, float up, float span) Room(float aspect, float span)
    {
        var a = Now; float h = a?.high ?? 0; span += h; return a == null || !a.bag || !bag ? (0, h / 2, span) : ((a.far - .35f) / 2, h / 2, Mathf.Max(span, (a.far + 1.35f) / aspect));
    }

    void OnEnable() { hers = null; wasClip = null; }
    void OnDisable()
    {
        Calm(); Hush(); wasClip = null; if (graph.IsValid()) graph.Destroy();
        foreach (var a in acts) if (a.bag && a.bag.activeSelf) a.bag.SetActive(false);
        foreach (var r in new[] { under, over }) if (r) { r.enabled = false; var f = r.GetComponent<MeshFilter>(); if (f.sharedMesh) DestroyImmediate(f.sharedMesh); }      // 저장하지 않는 메시라 직접 지운다
    }

    void LateUpdate()
    {
        if (!Application.isPlaying) return;      // 편집 중에는 레이도 움직이지 않는다
        if (!target || !Camera.main) { Calm(); Hush(); return; }
        float t = target.Wrapped; Show(t, Camera.main); Listen(t);
    }

    // ---------------------------------------------------------------- 그림
    /// <summary>t초의 샌드백, 먹, 번쩍임, 카메라를 놓는다. 카메라의 자리를 정한 뒤에 부른다</summary>
    public void Show(float t, Camera cam)
    {
        Calm(); var a = Now;
        foreach (var x in acts) if (x.bag && x.bag.activeSelf != (bag && x == a)) x.bag.SetActive(bag && x == a);
        if (scene && target.clip >= 0 && target.clips[target.clip]) scene.Show(target.clips[target.clip].name, t, target.Stepped(t), cam, effects);
        if (a != null && bag) PoseBag(a, target.Stepped(t)); if (a == null || !effects) { Clear(under); Clear(over); return; }

        var X = transform.InverseTransformVector(cam.transform.right).normalized; var Y = transform.InverseTransformVector(cam.transform.up).normalized; var low = new Sheet(X, Y); var high = new Sheet(X, Y); int f = Mathf.RoundToInt(t * Fps);
        for (int i = 0; bag && i < a.blows.Length; i++)
        {
            var b = a.blows[i]; var g = grades[b.level - 1]; int h = Mathf.RoundToInt(b.time * Fps), f0 = Mathf.RoundToInt(b.first * Fps), age = f - h, free = b.stop + 1; bool big = b.level == 3; var s = big ? high : low; var c = b.path[Mathf.Min(h + 1 - f0, b.path.Length - 1)];
            if (age >= -4 && age <= 0) s.Trail(b.path.Skip(Mathf.Max(0, f - 3 - f0)).Take(f - f0 + 1 - Mathf.Max(0, f - 3 - f0)).ToList(), 10 * g.ink * Px, coral.linear);      // 닿기 직전에 가장 굵다
            if (age < 1 || i + 1 < a.blows.Length && f >= Mathf.RoundToInt(a.blows[i + 1].time * Fps) + 1) continue;      // 다음 타격이 닿으면 앞의 것은 지운다
            if (age < g.life) s.Burst(c + Vector3.forward * (big ? .07f : .015f), g.ink, age - 1, g.life, (uint)(b.level * 31 + i), coral.linear, ink.linear, paper.linear);
            if (big && age <= 3) { sky = cam.backgroundColor; skySaved = true; moved = cam; cam.backgroundColor = coral; Paint(Hers(), ink, 1); Paint(a.bag.GetComponentsInChildren<Renderer>(), paper, 1); }
            else if (!big && age == 1) Paint(a.bag.GetComponentsInChildren<Renderer>(), paper, .8f);
            if (g.shake > 0) Move(cam, transform.TransformPoint(c), g.shake, g.zoom, age, b.stop + 8, age - free);
        }
        foreach (var m in a.spots)      // 맞히지 않는 동작. 산호색은 쓰지 않는다
        {
            int f0 = Mathf.RoundToInt(m.time * Fps), age = f - f0; float ran = Gone(a, f) - Gone(a, f0); if (age < 0 && a.loop) { int n = Mathf.RoundToInt(target.Length * Fps); age += n; ran += Gone(a, n); }      // 한 바퀴 앞의 먼지가 이어진다
            if (age < 1 || m.size <= 0) continue;
            if (m.kind == "dust") low.Dust(m.at + Vector3.back * ran, m.back, m.size, age - 1, (uint)m.seed, ink.linear, paper.linear); else if (m.kind == "block") high.Block(m.at, m.size, age - 1, (uint)m.seed, ink.linear, paper.linear);
            if (m.shake > 0 && age < m.stop + 8) Move(cam, transform.TransformPoint(m.at), m.shake, 0, age, m.stop + 8, age - m.stop - 1);
        }
        low.Write(under, transform); high.Write(over, transform);
    }

    static float Gone(Act a, int f) => a.gone.Length == 0 ? 0 : a.gone[Mathf.Clamp(f, 0, a.gone.Length - 1)];

    /// <summary>화면을 잘라 내는 방식으로 다가가고 흔든다. 카메라의 자리는 그대로라 어느 시점에서 봐도 같다</summary>
    void Move(Camera cam, Vector3 at, float shake, float zoom, int age, int n, int post)
    {
        float d = Vector3.Dot(at - cam.transform.position, cam.transform.forward), span = cam.orthographic ? cam.orthographicSize * 2 : 2 * d * Mathf.Tan(cam.fieldOfView * Mathf.Deg2Rad / 2); if (span < 1.2f) return;      // 얼굴을 가까이 볼 때는 흔들지 않는다
        float fade = Mathf.Pow(Mathf.Max(0, 1 - (float)age / n), 1.5f), k = fade * 2.15f / span / 540, near = zoom * Mathf.Clamp(span / 2.15f, 1, 2.2f) * Mathf.Min(1, age / 3f) * (post < 0 ? 1 : Mathf.Exp(-Mathf.Max(0, post - 8) / 9f)), z = (1 + near) * (1 + .028f * fade);
        float dx = shake * k * (age / 2 % 2 == 1 ? -.6f : 1) / cam.aspect, dy = shake * .35f * k * (age / 3 % 2 == 1 ? 1 : -1); var v = cam.WorldToViewportPoint(at);      // 세로 1, 가로 1로 잰 화면
        float x = (v.x * .8f + .1f) * (1 - 1 / z) - dx, y = ((1 - v.y) * .5f + .25f) * (1 - 1 / z) - dy; var m = Matrix4x4.identity; m.m00 = m.m11 = z; m.m03 = z - 1 - 2 * x * z; m.m13 = 1 - z + 2 * y * z;
        cam.projectionMatrix = m * cam.projectionMatrix; moved = cam;
    }

    /// <summary>카메라와 색을 되돌린다</summary>
    public void Calm()
    {
        if (moved) { moved.ResetProjectionMatrix(); if (skySaved) moved.backgroundColor = sky; }
        moved = null; skySaved = false; Paint(Hers(), ink, 0); foreach (var a in acts) if (a.bag && a.bag.activeSelf) Paint(a.bag.GetComponentsInChildren<Renderer>(), paper, 0);
    }

    Renderer[] Hers() => hers ??= target ? target.GetComponentsInChildren<Renderer>(true).Where(r => !r.transform.IsChildOf(transform)).ToArray() : Array.Empty<Renderer>();

    void Paint(Renderer[] list, Color c, float amount)
    {
        block ??= new MaterialPropertyBlock(); var v = (Vector4)c.linear; v.w = amount;
        foreach (var r in list) if (r) { r.GetPropertyBlock(block); block.SetVector(Flat, v); r.SetPropertyBlock(block); }
    }

    void PoseBag(Act a, float t)
    {
        if (!a.bag || !a.motion) return;
        t = Mathf.Min(t, a.motion.length); if (!Application.isPlaying) { a.motion.SampleAnimation(a.bag, t); return; }
        if (!graph.IsValid() || shownClip != a.motion)
        {
            if (graph.IsValid()) graph.Destroy();
            graph = PlayableGraph.Create(name); graph.SetTimeUpdateMode(DirectorUpdateMode.Manual); playing = AnimationClipPlayable.Create(graph, a.motion); AnimationPlayableOutput.Create(graph, "Bag", a.bag.GetComponent<Animator>()).SetSourcePlayable(playing); shownClip = a.motion;
        }
        playing.SetTime(t); graph.Evaluate();
    }

    static void Clear(Renderer r) { if (r) r.enabled = false; }

    /// <summary>한 장의 먹 그림. 캐릭터 기준 자리에 카메라를 보는 평면으로 그린다</summary>
    public class Sheet
    {
        readonly List<Vector3> v = new(); readonly List<Color> c = new(); readonly Vector3 X, Y;
        public Sheet(Vector3 x, Vector3 y) { X = x; Y = y; }
        void Tri(Vector3 a, Vector3 b, Vector3 d, Color k) { v.Add(a); v.Add(b); v.Add(d); c.Add(k); c.Add(k); c.Add(k); }

        Vector3 At(Vector3 o, Vector2 p) => o + X * p.x + Y * p.y;
        public void Disc(Vector3 o, float r, Color k) { const int n = 20; for (int i = 0; i < n; i++) { float a = i * 2 * Mathf.PI / n, b = (i + 1) * 2 * Mathf.PI / n; Tri(o, At(o, new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r), At(o, new Vector2(Mathf.Cos(b), Mathf.Sin(b)) * r), k); } }
        public void Fan(Vector3 o, Vector2[] rim, Vector2 mid, Color k) { for (int i = 0; i < rim.Length; i++) Tri(At(o, mid), At(o, rim[i]), At(o, rim[(i + 1) % rim.Length]), k); }
        /// <summary>가운데에서 바깥으로 옅어지는 빛</summary>
        public void Halo(Vector3 o, float r, Color k, float amount)
        {
            void Put(Vector3 p, float a) { v.Add(p); var q = k; q.a = a * amount; c.Add(q); }
            const int n = 24; foreach (var (r0, a0, r1, a1) in new[] { (0f, 1f, .4f, .45f), (.4f, .45f, 1f, 0f) }) for (int i = 0; i < n; i++)
            {
                Vector2 D(int j) { float a = j * 2 * Mathf.PI / n; return new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r; }
                Vector3 p = At(o, D(i) * r0), q = At(o, D(i + 1) * r0), s = At(o, D(i) * r1), w = At(o, D(i + 1) * r1); Put(p, a0); Put(s, a1); Put(w, a1); Put(p, a0); Put(w, a1); Put(q, a0);
            }
        }

        public void Burst(Vector3 o, float s, int age, float life, uint seed, Color coral, Color ink, Color paper)
        {
            var U = Dice(seed * 7919 + 11); Vector3 At(float x, float y) => o + (X * x + Y * y) * Px;
            float grow = Mathf.Min(1, (age + 1) / 3f), fade = Mathf.Max(0, 1 - age / life); int n = (int)(7 + 6 * s); var cs = new[] { coral, ink, coral, paper };
            for (int i = 0; i < n; i++)
            {
                float a = U(-Mathf.PI, Mathf.PI), fwd = (1 + Mathf.Cos(a) * X.z + Mathf.Sin(a) * Y.z) / 2, len = s * (34 + 78 * fwd * U(.6f, 1.15f)) * (.55f + .45f * grow), a0 = s * (10 + 50 * (1 - fade)) * grow, w = s * U(5, 11) * fade, bend = U(-.25f, .25f); if (w < .7f || a0 >= len) continue;      // 때린 쪽으로 길게 튄다
                float ux = Mathf.Cos(a), uy = Mathf.Sin(a) * .85f, m = a0 + (len - a0) * .3f; Vector3 P(float t, float q) => At(ux * t - uy * q, uy * t + ux * q);
                void Kite(float p0, float p1, float half, Color k) { Vector3 l = P(p0, 0), r = P(p1, bend * w); Tri(l, P(m, half), r, k); Tri(l, r, P(m, -half), k); }
                Kite(a0 - 3, len + 7, w + 2.2f, ink); if (i % 4 != 1) Kite(a0, len, w, cs[i % 4]);
            }
            if (age >= 4) return;
            float z = s * (25 - 5 * age); var star = Enumerable.Range(0, 18).Select(i => { float a = i / 9f * Mathf.PI, t = z * (i % 2 == 1 ? 1 : .55f) * U(.8f, 1.2f); return new Vector2(Mathf.Cos(a) * t, Mathf.Sin(a) * t); }).ToArray();
            foreach (var (e, k) in new[] { (1.09f, ink), (1f, paper) }) for (int i = 0; i < 18; i++) { var p = star[i] * e; var q = star[(i + 1) % 18] * e; Tri(At(0, 0), At(p.x, p.y), At(q.x, q.y), k); }
        }

        static Func<float, float, float> Dice(uint n) => (a, b) => { unchecked { n += 0x6D2B79F5; uint q = n; q = (q ^ q >> 15) * (q | 1); q ^= q + (q ^ q >> 7) * (q | 61); return a + (b - a) * ((q ^ q >> 14) / 4294967296f); } };

        /// <summary>p에서 얼마나 벗어나야 화면에서 수직인지</summary>
        Vector3 Side(Vector3 d) { var s = new Vector2(-Vector3.Dot(d, Y), Vector3.Dot(d, X)).normalized; return X * s.x + Y * s.y; }

        /// <summary>발이 땅을 쓸고 간 붓 획. 낮게 뻗다가 끝이 들린다</summary>
        public void Dust(Vector3 o, bool back, float s, int age, uint seed, Color ink, Color paper)
        {
            float u = age / (8 + 9 * s); if (u >= 1) return;
            var U = Dice(seed * 7919 + 5); int n = Mathf.RoundToInt(4 + 4 * s); float grow = 1 - Mathf.Exp(-(age + 1) / 3.2f);
            for (int i = 0; i < n; i++)
            {
                float t = i / (n - 1f), a = U(-.5f, .5f) + (back ? Mathf.PI : 0), len = s * (.62f - .30f * t) * U(.8f, 1.2f) * grow, h = s * (.015f + .17f * t * t + U(0, .025f)) * grow, a0 = len * (.10f + .75f * u * u), w = s * U(.020f, .034f) * (1.15f - .35f * t) * Mathf.Pow(1 - u, .8f); if (w < .004f) continue;
                var d = new Vector3(-Mathf.Sin(a), 0, Mathf.Cos(a)); var p = new Vector3[9]; var r = new float[9];
                for (int k = 0; k < 9; k++) { float x = k / 8f, z = a0 + (len - a0) * x, y = z / len; p[k] = o + d * z + Vector3.up * (.012f + w * .6f + h * y * y); r[k] = w * Mathf.Pow(Mathf.Max(0, Mathf.Sin(Mathf.PI * Mathf.Pow(.04f + .96f * x, .62f))), .8f); }
                Ribbon(p, r, .006f, ink); if (i % 3 != 1) Ribbon(p, r, 0, paper);
            }
        }

        void Ribbon(Vector3[] p, float[] w, float edge, Color k)
        {
            Vector3 l0 = default, r0 = default;
            for (int i = 0; i < p.Length; i++) { var o = Side(p[Mathf.Min(i + 1, p.Length - 1)] - p[Mathf.Max(i - 1, 0)]) * (w[i] + edge); Vector3 l = p[i] + o, r = p[i] - o; if (i > 0) { Tri(l0, r0, l, k); Tri(r0, r, l, k); } l0 = l; r0 = r; }
        }

        /// <summary>막은 자리. 뚫고 나가지 못한 힘이 팔을 따라 위아래로 갈라진다</summary>
        public void Block(Vector3 o, float s, int age, uint seed, Color ink, Color paper)
        {
            float u = age / 11f; if (u >= 1) return;
            var U = Dice(seed * 7919 + 3); float grow = Mathf.Min(1, (age + 1) / 3f); var list = new List<(Vector3 a, Vector3 b, float w, bool dark, float bend)>();
            for (int i = 0; i < 10; i++)
            {
                float a = U(-.5f, .5f) + .28f, a0 = s * (.03f + .20f * u) * grow, len = s * U(.16f, .40f) * (.5f + .5f * grow), w = s * U(.014f, .030f) * (1 - u); var d = Y * ((i % 2 == 1 ? 1 : -1) * Mathf.Cos(a)) + Vector3.forward * Mathf.Sin(a);
                if (w > .003f && len > a0) list.Add((o + d * a0, o + d * len, w, i % 3 == 0, U(-.3f, .3f)));
            }
            void Kite(Vector3 a, Vector3 b, float w, Color k, float bend) { var n = Side(b - a); Vector3 m = a + (b - a) * .35f, e = b + n * bend * w; Tri(a, m + n * w, e, k); Tri(a, e, m - n * w, k); }
            foreach (var (a, b, w, _, e) in list) { var d = (b - a).normalized; Kite(a - d * .012f, b + d * .022f, w + .008f, ink, e); }
            foreach (var (a, b, w, dark, e) in list) if (!dark) Kite(a, b, w, paper, e);
            if (age >= 4) return;
            float x = s * (.085f - .017f * age), y = s * (.17f - .030f * age); var star = Enumerable.Range(0, 14).Select(i => { float t = i / 7f * Mathf.PI, m = (i % 2 == 1 ? 1 : .55f) * U(.85f, 1.15f); return X * (Mathf.Cos(t) * x * m) + Y * (Mathf.Sin(t) * y * m); }).ToArray();
            foreach (var (e, k) in new[] { (1.13f, ink), (1f, paper) }) for (int i = 0; i < 14; i++) Tri(o, o + star[i] * e, o + star[(i + 1) % 14] * e, k);
        }

        public void Trail(List<Vector3> p, float w, Color k)
        {
            if (p.Count < 2) return;
            var q = new List<Vector3>(); for (int i = 0; i + 1 < p.Count; i++) for (int j = 0; j < 6; j++) q.Add(Curve(p[Mathf.Max(i - 1, 0)], p[i], p[i + 1], p[Mathf.Min(i + 2, p.Count - 1)], j / 6f)); q.Add(p[^1]); Vector3 l0 = default, r0 = default;
            for (int i = 0; i < q.Count; i++)
            {
                var d = q[Mathf.Min(i + 1, q.Count - 1)] - q[Mathf.Max(i - 1, 0)]; var side = new Vector2(-Vector3.Dot(d, Y), Vector3.Dot(d, X)).normalized * w * Mathf.Pow(i / (q.Count - 1f), 1.4f); var o = X * side.x + Y * side.y; Vector3 l = q[i] + o, r = q[i] - o;
                if (i > 0) { Tri(l0, r0, l, k); Tri(r0, r, l, k); }
                l0 = l; r0 = r;
            }
        }

        static Vector3 Curve(Vector3 a, Vector3 b, Vector3 c, Vector3 d, float t) => .5f * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);

        public void Write(Renderer r, Transform space)
        {
            if (!r) return;
            r.enabled = v.Count > 0; if (v.Count == 0) return;
            var f = r.GetComponent<MeshFilter>(); var m = f.sharedMesh; if (!m) { m = new Mesh { name = "Ink", hideFlags = HideFlags.DontSave }; m.MarkDynamic(); f.sharedMesh = m; }
            m.Clear(); m.SetVertices(v); m.SetColors(c); m.SetTriangles(Enumerable.Range(0, v.Count).ToArray(), 0, false); m.bounds = new Bounds(Vector3.zero, Vector3.one * 50);
        }
    }

    // ---------------------------------------------------------------- 소리
    /// <summary>언제 무슨 소리가 나는지. 바람 소리는 닿기 직전에 끝난다</summary>
    public IEnumerable<(float time, string name, float volume, bool air)> Score(Act a)
    {
        foreach (var b in a.blows)
        {
            var g = grades[b.level - 1]; yield return (Mathf.Max(0, b.time - .13f), "swing", g.airVolume, true); yield return (b.time, g.hit, g.hitVolume, false);
            for (int i = 0; i < b.land.Length; i++) yield return (b.land[i], "fall", i == 0 ? .6f : .22f, false);
        }
        foreach (var m in a.spots) if (!string.IsNullOrEmpty(m.sound) && !(m.man && scene && !scene.man)) yield return (m.time, m.sound, m.volume, true);
    }

    void Listen(float t)
    {
        var a = Now; float now = target.time, d = now - was; bool on = a != null && sound && target.speed > 0, jump = a?.clip != wasClip || d < 0 || d > .5f; wasClip = a?.clip; was = now;
        if (jump) { Hush(); heard = now - 1e-4f; }      // 동작을 바꾸거나 처음부터 다시 누르면 앞의 소리를 끊고 여기서부터 센다
        if (!on) { Hush(); heard = Mathf.Max(heard, now); return; }
        float to = now + Lead * target.speed, n = target.Length; if (to <= heard || n <= 0) return;      // 이미 낸 데까지는 빠르기가 바뀌어도 다시 내지 않는다
        foreach (var e in Score(a)) if (bag || e.air) for (float k = Mathf.Floor(heard / n) * n + e.time; k <= to; k += n) if (k > heard) Play(e.name, e.volume, t);
        heard = to;
    }

    void Hush() { if (voices != null) foreach (var v in voices) if (v && v.isPlaying) v.Stop(); }

    void Play(string what, float volume, float t)
    {
        var s = sounds.Find(x => x.name == what); if (s == null || s.takes.Length == 0) return;
        if (voices == null) { voices = new AudioSource[8]; for (int i = 0; i < voices.Length; i++) { voices[i] = gameObject.AddComponent<AudioSource>(); voices[i].playOnAwake = false; voices[i].spatialBlend = 0; } }
        int k = UnityEngine.Random.Range(0, s.takes.Length); if (last.TryGetValue(what, out int l) && l == k) k = (k + 1) % s.takes.Length; last[what] = k;      // 같은 소리가 잇달아 나지 않게 한다
        var v = voices[voice++ % voices.Length]; v.clip = s.takes[k]; v.volume = volume; v.pitch = (target.speed < .6f ? .8f : 1) * UnityEngine.Random.Range(.97f, 1.03f); v.Play(); Played?.Invoke(v.clip.name, t);
    }
}
