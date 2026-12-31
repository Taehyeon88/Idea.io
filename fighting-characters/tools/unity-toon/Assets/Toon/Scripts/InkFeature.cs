using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

/// <summary>URP 렌더러에 넣는 기능. 캐릭터의 면을 모두 그린 뒤 외곽선(ToonInk 패스)을 그린다.</summary>
public class InkFeature : ScriptableRendererFeature
{
    class Pass : ScriptableRenderPass
    {
        class Data { public RendererListHandle list; }
        static readonly ShaderTagId Tag = new("ToonInk");

        public override void RecordRenderGraph(RenderGraph graph, ContextContainer frame)
        {
            var res = frame.Get<UniversalResourceData>(); var cam = frame.Get<UniversalCameraData>(); var r = frame.Get<UniversalRenderingData>();
            using var b = graph.AddRasterRenderPass<Data>("Toon Ink", out var data);
            var draw = RenderingUtils.CreateDrawingSettings(Tag, r, cam, frame.Get<UniversalLightData>(), SortingCriteria.CommonOpaque);
            data.list = graph.CreateRendererList(new RendererListParams(r.cullResults, draw, new FilteringSettings(RenderQueueRange.opaque)));
            b.UseRendererList(data.list);
            b.SetRenderAttachment(res.activeColorTexture, 0); b.SetRenderAttachmentDepth(res.activeDepthTexture, AccessFlags.ReadWrite);
            b.SetRenderFunc((Data d, RasterGraphContext c) => c.cmd.DrawRendererList(d.list));
        }
    }

    Pass pass;
    public override void Create() => pass = new Pass { renderPassEvent = RenderPassEvent.AfterRenderingOpaques };
    public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData data)
        => renderer.EnqueuePass(pass);
}
