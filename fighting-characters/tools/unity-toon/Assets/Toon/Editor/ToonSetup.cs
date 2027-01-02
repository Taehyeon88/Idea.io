using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

/// <summary>메뉴 Toon. toon.json(Blender가 만든 값)과 look.json(손으로 고치는 값)으로 재질과 시험 장면을 만든다.</summary>
public static class ToonSetup
{
    [Serializable] class Mat { public string name, light, shade; public float threshold; }
    [Serializable] class Toon { public Vector3 sun; public string body; public Mat[] materials; public ToonCharacter.Part[] views; }
    [Serializable] class Look { public Mat[] materials; public Mat[] bag, man; public string[] front_clips, inside_only; public bool mirror; }
    [Serializable] class Calm { public ToonScene.Shift[] calm; }
    [Serializable] class Marks { public float high; public float[] gone; public bool loop; public ToonImpact.Spot[] spots; }
    [Serializable] class Hits { public float far; public ToonImpact.Blow[] blows; }
    const string Settings = "Assets/Toon/Settings", Root = "Assets/Characters", ScenePath = "Assets/Scenes/ToonTest.unity";

    [MenuItem("Toon/재질과 시험 장면 다시 만들기")]
    public static void Build()
    {
        Pipeline(); GameObject last = null; EditorSceneManager.NewScene(NewSceneSetup.EmptyScene);
        foreach (var d in AssetDatabase.GetSubFolders(Root)) { if (last) last.SetActive(false); last = Character(d); }      // 장면에는 마지막 캐릭터만 켜 둔다
        Stage(last); Directory.CreateDirectory("Assets/Scenes"); EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), ScenePath);
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) }; AssetDatabase.SaveAssets(); Debug.Log("TOON scene ready");
    }

    static void Pipeline()
    {
        PlayerSettings.colorSpace = ColorSpace.Linear; Directory.CreateDirectory(Settings); AssetDatabase.Refresh(); string rp = Settings + "/ToonRenderer.asset", ap = Settings + "/ToonPipeline.asset";
        var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(ap);
        if (!asset)
        {
            var r = ScriptableObject.CreateInstance<UniversalRendererData>(); AssetDatabase.CreateAsset(r, rp);
            var f = ScriptableObject.CreateInstance<InkFeature>(); f.name = "Toon Ink"; AssetDatabase.AddObjectToAsset(f, r); AssetDatabase.SaveAssets();
            AssetDatabase.TryGetGUIDAndLocalFileIdentifier(f, out _, out long id); var s = new SerializedObject(r); var l = s.FindProperty("m_RendererFeatures"); var m = s.FindProperty("m_RendererFeatureMap");
            l.arraySize = m.arraySize = 1; l.GetArrayElementAtIndex(0).objectReferenceValue = f; m.GetArrayElementAtIndex(0).longValue = id; s.ApplyModifiedPropertiesWithoutUndo();
            asset = UniversalRenderPipelineAsset.Create(r); asset.msaaSampleCount = 4; asset.supportsHDR = false; asset.shadowDistance = 0; AssetDatabase.CreateAsset(asset, ap);
        }
        GraphicsSettings.defaultRenderPipeline = asset; for (int i = 0; i < QualitySettings.names.Length; i++) { QualitySettings.SetQualityLevel(i, false); QualitySettings.renderPipeline = asset; }
    }

    static Color Hex(string h) { ColorUtility.TryParseHtmlString(h, out var c); return c; }

    static GameObject Character(string dir)
    {
        var toon = JsonUtility.FromJson<Toon>(File.ReadAllText(dir + "/toon.json")); var look = JsonUtility.FromJson<Look>(File.ReadAllText(dir + "/look.json")); Directory.CreateDirectory(dir + "/Materials"); AssetDatabase.Refresh();
        var fbx = Directory.GetFiles(dir, "*.fbx").Select(f => f.Replace('\\', '/')).ToArray(); string model = fbx.OrderBy(f => f.Length).First(); var imp = (ModelImporter)AssetImporter.GetAtPath(model);
        foreach (var s in toon.materials)
        {
            var q = look.materials.FirstOrDefault(x => x.name == s.name) ?? s; string p = $"{dir}/Materials/{s.name}.mat"; var m = AssetDatabase.LoadAssetAtPath<Material>(p);
            if (!m) { m = new Material(Shader.Find("Toon/Character")); AssetDatabase.CreateAsset(m, p); }
            m.shader = Shader.Find("Toon/Character"); m.SetColor("_LightColor", Hex(q.light)); m.SetColor("_ShadeColor", Hex(q.shade)); m.SetFloat("_Threshold", q.threshold); m.SetFloat("_InkBack", q.name == toon.body ? .009f : .002f); m.SetVector("_CharLight", toon.sun);
            if (s.name == toon.body) { m.SetTexture("_LightMap", AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/body_light.png")); m.SetTexture("_ShadeMap", AssetDatabase.LoadAssetAtPath<Texture2D>(dir + "/body_shade.png")); }
            EditorUtility.SetDirty(m); imp.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), s.name), m);
        }
        AssetDatabase.SaveAssets(); imp.SaveAndReimport();
        var g = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(model)); g.name = Path.GetFileName(dir); var c = g.AddComponent<ToonCharacter>(); c.lightDirection = toon.sun; c.views = (toon.views ?? Array.Empty<ToonCharacter.Part>()).ToList(); c.frontClips = (look.front_clips ?? Array.Empty<string>()).ToList(); c.head = g.GetComponentsInChildren<Transform>().FirstOrDefault(x => x.name == "head"); if (c.head) c.headForward = c.head.InverseTransformDirection(g.transform.forward); g.GetComponent<Animator>().cullingMode = AnimatorCullingMode.AlwaysAnimate;
        foreach (var k in look.inside_only ?? Array.Empty<string>())      // "부품/재질". 안감을 양면으로 그리면 옷이 크게 휘날릴 때 겉감 밖으로 비친다
        {
            var q = k.Split('/'); string p = $"{dir}/Materials/{q[1]}_Inside.mat"; var src = AssetDatabase.LoadAssetAtPath<Material>($"{dir}/Materials/{q[1]}.mat"); var m = AssetDatabase.LoadAssetAtPath<Material>(p);
            if (!m) { m = new Material(src); AssetDatabase.CreateAsset(m, p); }
            m.CopyPropertiesFromMaterial(src); m.SetFloat("_Cull", (float)CullMode.Back); EditorUtility.SetDirty(m);
            foreach (var r in g.GetComponentsInChildren<Renderer>(true).Where(r => r.name == q[0])) r.sharedMaterials = r.sharedMaterials.Select(x => x == src ? m : x).ToArray();
        }
        var poses = Directory.Exists(dir + "/poses") ? Directory.GetFiles(dir + "/poses", "*.fbx").Select(f => f.Replace('\\', '/')) : Array.Empty<string>();
        foreach (var f in fbx.Where(f => f != model).Concat(poses)) c.clips.AddRange(AssetDatabase.LoadAllAssetsAtPath(f).OfType<AnimationClip>().Where(a => !a.name.StartsWith("__")));
        if (look.mirror) g.transform.localScale = new Vector3(-1, 1, 1);      // 왼쪽 옆모습에 맞춘 모델을 뒤집어 화면 오른쪽을 보게 한다
        Impact(dir, c, look, toon.sun); Scene(dir, c, look, toon.sun); c.Pose(0); c.ApplyLight(); return g;
    }

    /// <summary>bag 폴더가 있으면 공격마다 샌드백을 놓고 타격 연출과 소리를 잇는다</summary>
    static void Impact(string dir, ToonCharacter c, Look look, Vector3 sun)
    {
        if (!Directory.Exists(dir + "/bag")) return;
        var o = new GameObject("Impact"); o.transform.SetParent(c.transform, false); var t = o.AddComponent<ToonImpact>(); t.target = c; c.impact = t;
        var mats = (look.bag ?? Array.Empty<Mat>()).ToDictionary(s => s.name, s => { var m = Asset($"{dir}/Materials/{s.name}.mat", "Toon/Character"); m.SetColor("_LightColor", Hex(s.light)); m.SetColor("_ShadeColor", Hex(s.shade)); m.SetFloat("_Threshold", s.threshold); m.SetFloat("_Stencil", 0); m.SetVector("_CharLight", sun); return m; });
        foreach (var f in Directory.GetFiles(dir + "/bag", "*.fbx").Select(f => f.Replace('\\', '/')))
        {
            var b = (GameObject)PrefabUtility.InstantiatePrefab(AssetDatabase.LoadAssetAtPath<GameObject>(f), o.transform); var h = JsonUtility.FromJson<Hits>(File.ReadAllText(Path.ChangeExtension(f, ".json"))); var a = b.GetComponent<Animator>(); if (!a) a = b.AddComponent<Animator>(); a.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            foreach (var r in b.GetComponentsInChildren<Renderer>(true)) { r.sharedMaterials = r.sharedMaterials.Select(m => m && mats.TryGetValue(m.name, out var n) ? n : m).ToArray(); r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; }
            t.acts.Add(new ToonImpact.Act { clip = b.name, bag = b, motion = AssetDatabase.LoadAllAssetsAtPath(f).OfType<AnimationClip>().First(x => !x.name.StartsWith("__")), far = h.far, blows = h.blows }); b.SetActive(false);
        }
        if (Directory.Exists(dir + "/marks")) foreach (var f in Directory.GetFiles(dir + "/marks", "*.json"))
        {
            var k = JsonUtility.FromJson<Marks>(File.ReadAllText(f)); string n = Path.GetFileNameWithoutExtension(f); var a = t.Find(n); if (a == null) t.acts.Add(a = new ToonImpact.Act { clip = n }); a.spots = k.spots; a.gone = k.gone; a.loop = k.loop; a.high = k.high;
        }
        foreach (var (name, comp) in new[] { ("Ink_Under", CompareFunction.NotEqual), ("Ink_Over", CompareFunction.Always) })
        {
            var q = new GameObject(name); q.transform.SetParent(o.transform, false); q.AddComponent<MeshFilter>(); var r = q.AddComponent<MeshRenderer>(); var m = Asset($"Assets/Toon/Settings/{name}.mat", "Toon/Impact"); m.SetFloat("_Comp", (float)comp); r.sharedMaterial = m; r.shadowCastingMode = ShadowCastingMode.Off; r.enabled = false;
            if (comp == CompareFunction.Always) t.over = r; else t.under = r;
        }
        if (Directory.Exists(dir + "/audio")) t.sounds = Directory.GetFiles(dir + "/audio", "*.wav").Select(f => AssetDatabase.LoadAssetAtPath<AudioClip>(f.Replace('\\', '/'))).GroupBy(x => x.name[..x.name.LastIndexOf('_')]).Select(x => new ToonImpact.Sound { name = x.Key, takes = x.ToArray() }).ToList();
    }

    /// <summary>scenes 폴더가 있으면 담배, 연기, 글자, 임시 조직원을 그릴 것을 놓는다</summary>
    static void Scene(string dir, ToonCharacter c, Look look, Vector3 sun)
    {
        if (!Directory.Exists(dir + "/scenes") || !c.impact) return;
        var root = c.transform; var o = new GameObject("Scene"); o.transform.SetParent(c.impact.transform, false); var t = o.AddComponent<ToonScene>(); t.impact = c.impact; c.impact.scene = t; var parts = c.GetComponentsInChildren<SkinnedMeshRenderer>(true);
        foreach (var f in Directory.GetFiles(dir + "/scenes", "*.json")) { var p = JsonUtility.FromJson<ToonScene.Play>(File.ReadAllText(f)); p.clip = Path.GetFileNameWithoutExtension(f); p.words = AssetDatabase.LoadAssetAtPath<Texture2D>($"{dir}/words/{p.clip}.png"); t.plays.Add(p); var k = JsonUtility.FromJson<Calm>(File.ReadAllText(f)); if (k.calm != null && k.calm.Length > 0) t.face = Soften(dir, root, parts.First(r => r.name == "Face_Front"), k.calm); }
        MeshRenderer Part(string name, Material m, bool on = false) { var g = new GameObject(name); g.transform.SetParent(o.transform, false); g.AddComponent<MeshFilter>(); var r = g.AddComponent<MeshRenderer>(); r.sharedMaterial = m; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false; r.enabled = on; return r; }
        Material Word(string name, int queue) { var m = Asset($"{dir}/Materials/Word_{name}.mat", "Toon/Word"); m.SetTexture("_Map", AssetDatabase.LoadAssetAtPath<Texture2D>($"{dir}/words/{name}.png")); m.renderQueue = queue; return m; }
        var s = parts.First(r => r.name == "Cigarette"); t.cigarette = s; t.rest = root.worldToLocalMatrix * s.transform.localToWorldMatrix; var h = Part("Cigarette_Loose", null); h.sharedMaterials = s.sharedMaterials; h.GetComponent<MeshFilter>().sharedMesh = s.sharedMesh; t.loose = h;
        var air = Asset("Assets/Toon/Settings/Smoke.mat", "Toon/Impact"); air.SetFloat("_Comp", (float)CompareFunction.Always); air.SetFloat("_Depth", (float)CompareFunction.LessEqual); air.renderQueue = 3050; t.air = Part("Smoke", air);
        t.brush = Part("Brush", Word("brush", 1898)); t.fight = Part("Fight", Word("fight", 1899)); t.say = Part("Say", Word("say", 3300)); t.body = Part("Man", null);      // FIGHT와 붓질은 몸보다 먼저 그려 뒤에 놓인다
        t.body.sharedMaterials = (look.man ?? Array.Empty<Mat>()).Select(q => { var m = Asset($"{dir}/Materials/{q.name}.mat", "Toon/Character"); m.SetColor("_LightColor", Hex(q.light)); m.SetColor("_ShadeColor", Hex(q.shade)); m.SetFloat("_Threshold", q.threshold); m.SetFloat("_Stencil", 0); m.SetVector("_CharLight", sun); return m; }).ToArray();
    }

    /// <summary>승리의 담담한 얼굴. 정면 얼굴의 눈썹과 눈매를 펴는 셰이프를 더한 메시를 만든다. 움직임은 finish_win.py의 Calm에서 온다</summary>
    static SkinnedMeshRenderer Soften(string dir, Transform root, SkinnedMeshRenderer r, ToonScene.Shift[] calm)
    {
        Vector3Int Key(Vector3 p) => Vector3Int.RoundToInt(p * 5000); var map = new System.Collections.Generic.Dictionary<Vector3Int, Vector3>();
        foreach (var k in calm) for (int i = 0; i < 27; i++) { var q = Key(k.p) + new Vector3Int(i % 3 - 1, i / 3 % 3 - 1, i / 9 - 1); if (i == 13 || !map.ContainsKey(q)) map[q] = k.d; }
        var to = root.worldToLocalMatrix * r.transform.localToWorldMatrix; var back = to.inverse; string path = dir + "/Face_Front_Calm.asset"; var m = UnityEngine.Object.Instantiate(r.sharedMesh); m.name = "Face_Front_Calm"; m.ClearBlendShapes(); int hit = 0; var d = m.vertices.Select(v => { if (!map.TryGetValue(Key(to.MultiplyPoint3x4(v)), out var x)) return Vector3.zero; hit++; return back.MultiplyVector(x); }).ToArray();
        m.AddBlendShapeFrame("Calm", 100, d, null, null); AssetDatabase.DeleteAsset(path); AssetDatabase.CreateAsset(m, path); r.sharedMesh = m; Debug.Log($"TOON calm face {hit}/{d.Length} points of {calm.Length}"); return r;
    }

    static Material Asset(string path, string shader)
    {
        var m = AssetDatabase.LoadAssetAtPath<Material>(path); if (!m) { m = new Material(Shader.Find(shader)); AssetDatabase.CreateAsset(m, path); }
        m.shader = Shader.Find(shader); EditorUtility.SetDirty(m); return m;
    }

    static void Stage(GameObject g)
    {
        var o = new GameObject("Camera") { tag = "MainCamera" }; o.AddComponent<AudioListener>(); var c = o.AddComponent<Camera>(); c.clearFlags = CameraClearFlags.SolidColor; c.backgroundColor = Hex("#D5DDDB"); c.fieldOfView = 18; c.nearClipPlane = .1f; c.farClipPlane = 60; c.allowHDR = false;
        o.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing = false; var v = o.AddComponent<ToonViewer>(); v.target = g ? g.GetComponent<ToonCharacter>() : null; v.Place();
    }
}
