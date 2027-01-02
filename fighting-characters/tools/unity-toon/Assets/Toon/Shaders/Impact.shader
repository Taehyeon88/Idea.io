// 타격 연출의 먹 조각과 지나간 자리. 단색만 그리고 깊이를 보지 않는다. ToonImpact.cs가 메시를 만든다
Shader "Toon/Impact"
{
    Properties { [Enum(UnityEngine.Rendering.CompareFunction)] _Comp ("레이(스텐실 1) 위에 그릴지: Always 그린다, NotEqual 비워 둔다", Float) = 8 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+100" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" } ZTest Always ZWrite Off Cull Off Stencil { Ref 1 Comp [_Comp] }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float _Comp;
            CBUFFER_END
            struct V { float4 cs : SV_POSITION; half4 c : COLOR; };
            V vert (float4 p : POSITION, half4 c : COLOR) { V o; o.cs = TransformObjectToHClip(p.xyz); o.c = c; return o; }
            half4 frag (V i) : SV_Target { return half4(i.c.rgb, 1); }
            ENDHLSL
        }
    }
}
