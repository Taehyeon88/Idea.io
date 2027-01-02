// 글자와 붓질 그림. 깊이를 보지 않는다. FIGHT는 재질의 그리는 순서를 앞당겨 캐릭터 뒤에, 대사는 맨 앞에 그린다
Shader "Toon/Word"
{
    Properties { [NoScaleOffset] _Map ("그림", 2D) = "white" {} _Cut ("보이는 구간 (왼쪽, 오른쪽, 진하기)", Vector) = (0,1,1,0) }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+200" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" } ZTest Always ZWrite Off Cull Off Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _Cut;
            CBUFFER_END
            TEXTURE2D(_Map); SAMPLER(sampler_Map);
            struct V { float4 cs : SV_POSITION; float2 uv : TEXCOORD0; };
            V vert (float4 p : POSITION, float2 uv : TEXCOORD0) { V o; o.cs = TransformObjectToHClip(p.xyz); o.uv = uv; return o; }
            half4 frag (V i) : SV_Target { clip(min(i.uv.x - _Cut.x, _Cut.y - i.uv.x)); half4 c = SAMPLE_TEXTURE2D(_Map, sampler_Map, i.uv); return half4(c.rgb, c.a * _Cut.z); }
            ENDHLSL
        }
    }
}
