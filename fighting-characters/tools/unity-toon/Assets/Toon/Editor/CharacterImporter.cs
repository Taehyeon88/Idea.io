using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

/// <summary>Assets/Characters 안의 FBX를 가져오는 규칙. 외곽선용 평균 노멀을 탄젠트에 넣어 모서리가 갈라지지 않게 한다.</summary>
class CharacterImporter : AssetPostprocessor
{
    bool Mine => assetPath.StartsWith("Assets/Characters/");
    public override uint GetVersion() => 3;

    void OnPreprocessModel()
    {
        if (!Mine) return;
        var m = (ModelImporter)assetImporter; m.animationType = ModelImporterAnimationType.Generic; m.avatarSetup = ModelImporterAvatarSetup.NoAvatar; m.optimizeGameObjects = false; m.preserveHierarchy = true;      // 동작과 모델의 뼈 경로(Rig/root/...)를 맞춘다
        m.importNormals = ModelImporterNormals.Import; m.importTangents = ModelImporterTangents.None; m.meshCompression = ModelImporterMeshCompression.Off; m.importBlendShapes = assetPath.Contains("/bag/");      // 샌드백의 눌린 자국
        m.importBlendShapeNormals = ModelImporterNormals.Calculate; m.importCameras = m.importLights = false;
        m.animationCompression = ModelImporterAnimationCompression.Off; m.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
    }

    void OnPreprocessAnimation()
    {
        if (!Mine) return;
        var m = (ModelImporter)assetImporter; var c = m.defaultClipAnimations; var n = System.IO.Path.GetFileNameWithoutExtension(assetPath);
        for (int i = 0; i < c.Length; i++) { c[i].name = n; c[i].loopTime = n.EndsWith("idle") || n.EndsWith("run") || n.EndsWith("walk") || n.EndsWith("walk-back"); }
        m.clipAnimations = c;
    }

    void OnPreprocessAudio()
    {
        if (!Mine) return;
        var a = (AudioImporter)assetImporter; a.forceToMono = true; var s = a.defaultSampleSettings; s.loadType = AudioClipLoadType.DecompressOnLoad; s.compressionFormat = AudioCompressionFormat.PCM; s.preloadAudioData = true; a.defaultSampleSettings = s;      // 짧은 타격음이라 바로 나와야 한다
    }

    void OnPreprocessTexture()
    {
        if (!Mine) return;
        var t = (TextureImporter)assetImporter; t.textureCompression = TextureImporterCompression.Uncompressed; if (assetPath.Contains("/words/")) { t.npotScale = TextureImporterNPOTScale.None; t.alphaIsTransparency = true; t.wrapMode = TextureWrapMode.Clamp; }      // 글자는 그림의 가로세로 비를 그대로 쓴다
        t.maxTextureSize = 4096; t.anisoLevel = 8; t.mipmapEnabled = true;
    }

    void OnPostprocessModel(GameObject g)
    {
        if (!Mine) return;
        foreach (var r in g.GetComponentsInChildren<SkinnedMeshRenderer>())
        {
            Smooth(r.sharedMesh); r.updateWhenOffscreen = true; r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false;
        }
    }

    static void Smooth(Mesh m)
    {
        var p = m.vertices; var n = m.normals; var sum = new Dictionary<Vector3Int, Vector3>(); var key = new Vector3Int[p.Length];
        for (int i = 0; i < p.Length; i++) key[i] = Vector3Int.RoundToInt(p[i] / m.bounds.size.magnitude * 2e5f);
        var t = m.triangles;
        for (int i = 0; i < t.Length; i++)      // 꼭짓점마다 면이 이루는 각도만큼 더한다
        {
            int b = i / 3 * 3, k = i % 3, a = t[i]; Vector3 u = p[t[b + (k + 1) % 3]] - p[a], v = p[t[b + (k + 2) % 3]] - p[a];
            sum.TryGetValue(key[a], out var s); sum[key[a]] = s + n[a] * Vector3.Angle(u, v);
        }
        var o = new Vector4[p.Length];
        for (int i = 0; i < p.Length; i++) { var s = sum.TryGetValue(key[i], out var q) && q.sqrMagnitude > 1e-6f ? q.normalized : n[i]; o[i] = new Vector4(s.x, s.y, s.z, 1); }
        m.tangents = o;
    }
}
