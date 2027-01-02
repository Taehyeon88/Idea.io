using UnityEngine;

/// <summary>시험 장면의 카메라. 끌면 돌고, 휠로 다가가고, 버튼으로 동작을 고른다.</summary>
public class ToonViewer : MonoBehaviour
{
    public ToonCharacter target;
    public float yaw = 90, pitch = 2, distance = 6.6f, height = .92f;

    public void Place()
    {
        var cam = GetComponent<Camera>(); float ahead = 0, up = 0, back = 1; if (target && target.impact) { float span = 2 * 6.6f * Mathf.Tan(cam.fieldOfView * Mathf.Deg2Rad / 2); var r = target.impact.Room(cam.aspect, span); ahead = r.ahead; up = r.up; back = r.span / span; }      // 샌드백이 날아가거나 높이 뛰면 물러나 함께 담는다
        var c = (target ? target.transform.position + target.transform.forward * ahead : Vector3.zero) + Vector3.up * (height + up); var q = Quaternion.Euler(pitch, yaw + 180, 0);
        transform.SetPositionAndRotation(c - q * Vector3.forward * distance * back, q);
    }

    void LateUpdate() => Place();

    void OnGUI()
    {
        var e = Event.current; if (!target) return;
        GUILayout.BeginArea(new Rect(10, 10, 190, Screen.height - 20));
        for (int i = 0; i < target.clips.Count; i++) if (GUILayout.Button((i == target.clip ? "▶ " : "") + target.clips[i].name)) { target.clip = i; target.time = 0; }
        GUILayout.Space(8); GUILayout.Label("1초에 그림 " + (target.drawingsPerSecond > 0 ? target.drawingsPerSecond + "장" : "60장(끊지 않음)")); GUILayout.BeginHorizontal();
        foreach (var n in new[] { 8, 12, 15, 24, 0 }) if (GUILayout.Button(n == 0 ? "60" : n.ToString())) target.drawingsPerSecond = n;
        GUILayout.EndHorizontal(); GUILayout.Label($"빠르기 {target.speed:0.00}"); target.speed = GUILayout.HorizontalSlider(target.speed, 0, 1.5f);
        if (target.impact) { var m = target.impact; m.effects = GUILayout.Toggle(m.effects, " 타격 연출"); m.sound = GUILayout.Toggle(m.sound, " 소리"); m.bag = GUILayout.Toggle(m.bag, " 샌드백"); if (m.scene) m.scene.man = GUILayout.Toggle(m.scene.man, " 임시 조직원"); }
        GUILayout.EndArea();
        if (e.type == EventType.MouseDrag) { if (e.button == 0) { yaw += e.delta.x * .4f; pitch = Mathf.Clamp(pitch + e.delta.y * .3f, -60, 80); } else height = Mathf.Clamp(height + e.delta.y * .003f * distance / 3, 0, 1.9f); e.Use(); }
        if (e.type == EventType.ScrollWheel) { distance = Mathf.Clamp(distance * (1 + e.delta.y * .04f), 1, 14); e.Use(); }
    }
}
