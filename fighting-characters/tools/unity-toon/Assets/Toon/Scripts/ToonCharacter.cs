using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

/// <summary>캐릭터 전용 빛과 끊어 재생. 빛은 캐릭터를 따라 돌고 배경 조명과 상관없다.</summary>
[ExecuteAlways, RequireComponent(typeof(Animator))]
public class ToonCharacter : MonoBehaviour
{
    [Tooltip("캐릭터가 보는 쪽이 +Z일 때 빛이 오는 방향")] public Vector3 lightDirection = new(0, .5f, 1);
    [Tooltip("동작과 자세")] public List<AnimationClip> clips = new();
    public int clip;
    [Tooltip("1초에 보여 줄 그림 수. 0이면 끊지 않는다")] public float drawingsPerSecond = 12;
    [Range(0, 2)] public float speed = 1;
    public float time;
    [Serializable] public class Part { public string name, view; }
    [Header("보는 방향에 따라 바꾸는 부품")]
    [Tooltip("side 싸우는 동작, front 서 있는 자세, face_side / face_front 카메라 방향, profile 정확히 옆")] public List<Part> views = new();
    [Tooltip("정면용 옷을 쓰는 동작. 나머지는 측면용 옷을 쓴다")] public List<string> frontClips = new();
    [Tooltip("타격 연출. 없으면 동작만 재생한다")] public ToonImpact impact;
    public Transform head; public Vector3 headForward = Vector3.forward;
    static readonly int Light = Shader.PropertyToID("_CharLight");
    MaterialPropertyBlock block; Renderer[] parts; PlayableGraph graph; AnimationClipPlayable playing;

    void OnEnable() => parts = GetComponentsInChildren<Renderer>(true);

    void OnDisable() { if (graph.IsValid()) graph.Destroy(); }

    void LateUpdate()
    {
        if (Application.isPlaying) { time += Time.deltaTime * speed; Pose(time); }
        ApplyLight(); if (Camera.main) PickView(Camera.main.transform);
    }

    public void ApplyLight()
    {
        block ??= new MaterialPropertyBlock(); parts ??= GetComponentsInChildren<Renderer>(true); Vector4 d = transform.TransformVector(lightDirection).normalized;
        foreach (var r in parts) if (r) { r.GetPropertyBlock(block); block.SetVector(Light, d); r.SetPropertyBlock(block); }
    }

    /// <summary>옷은 동작으로, 얼굴 그림은 카메라 방향으로 고른다. 옆얼굴 그림은 캐릭터의 오른쪽에만 있다</summary>
    public void PickView(Transform cam)
    {
        if (views.Count == 0) return;
        parts ??= GetComponentsInChildren<Renderer>(true); bool front = clip >= 0 && clip < clips.Count && clips[clip] && frontClips.Contains(clips[clip].name); float a = 0; bool turned = impact && impact.scene && clip >= 0 && clip < clips.Count && clips[clip] && impact.scene.Turned(clips[clip].name, Mathf.Min(Stepped(Wrapped), clips[clip].length)); front |= turned;      // 돌아선 뒤에는 정면용 옷을 입는다. 바지의 그늘만 옆모습용을 그대로 쓴다
        if (head)
        {
            var f = Vector3.ProjectOnPlane(head.TransformDirection(headForward), transform.up); var c = Vector3.ProjectOnPlane(-cam.forward, transform.up); a = Vector3.SignedAngle(f, c, transform.up) * (transform.lossyScale.x < 0 ? -1 : 1);
        }
        bool side = a > 48 && a < 150, profile = side && Mathf.Abs(a - 87) < 20;
        foreach (var r in parts)
        {
            if (!r) continue;
            var v = views.Find(x => x.name == r.name); if (v == null) continue;
            r.enabled = v.view switch { "side" => !front || turned && r.name.StartsWith("Ink_Trousers"), "front" => front && !(turned && r.name.StartsWith("Ink_Trousers")), "face_side" => side, "face_front" => !side, "profile" => profile, _ => true };
        }
    }

    /// <summary>한 번 재생하는 길이. 샌드백이 쓰러질 때까지다</summary>
    public float Length => impact ? impact.Length(clips[clip]) : clips[clip].length;
    float Wrap(float t) { float n = Length; return n > 0 ? Mathf.Repeat(t, n) : 0; }
    /// <summary>지금 동작의 몇 초째인지</summary>
    public float Wrapped => clip >= 0 && clip < clips.Count && clips[clip] ? Wrap(time) : 0;
    /// <summary>끊어 보여 줄 때 실제로 보이는 그림의 때. 타격이 닿으면 거기서부터 다시 센다</summary>
    public float Stepped(float t)
    {
        if (drawingsPerSecond <= 0) return t;
        float b = impact ? impact.Beat(clips[clip], t) : 0; return b + Mathf.Floor((t - b) * drawingsPerSecond + 1e-3f) / drawingsPerSecond;
    }

    public void Pose(float t)
    {
        if (clip < 0 || clip >= clips.Count || !clips[clip]) return;
        var c = clips[clip]; t = Mathf.Min(Stepped(Wrap(t)), c.length);
        if (!Application.isPlaying) { c.SampleAnimation(gameObject, t); return; }
        if (!graph.IsValid() || playing.GetAnimationClip() != c)      // 실행 중에는 Animator를 거쳐야 한다. 시간은 직접 넣어 끊어 재생한다
        {
            if (graph.IsValid()) graph.Destroy();
            graph = PlayableGraph.Create(name); graph.SetTimeUpdateMode(DirectorUpdateMode.Manual); playing = AnimationClipPlayable.Create(graph, c); AnimationPlayableOutput.Create(graph, "Toon", GetComponent<Animator>()).SetSourcePlayable(playing);
        }
        playing.SetTime(t); graph.Evaluate();
    }
}
