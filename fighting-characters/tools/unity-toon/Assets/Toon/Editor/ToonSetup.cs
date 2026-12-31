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
    [Serializable] class Look { public Mat[] materials; public string[] front_clips, inside_only; public bool mirror; }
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
        c.Pose(0); c.ApplyLight(); return g;
    }

    static void Stage(GameObject g)
    {
        var o = new GameObject("Camera") { tag = "MainCamera" }; var c = o.AddComponent<Camera>(); c.clearFlags = CameraClearFlags.SolidColor; c.backgroundColor = Hex("#D5DDDB"); c.fieldOfView = 18; c.nearClipPlane = .1f; c.farClipPlane = 60; c.allowHDR = false;
        o.AddComponent<UniversalAdditionalCameraData>().renderPostProcessing = false; var v = o.AddComponent<ToonViewer>(); v.target = g ? g.GetComponent<ToonCharacter>() : null; v.Place();
    }
}
