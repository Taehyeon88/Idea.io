// 타격 연출의 먹 조각과 지나간 자리, 담배 연기와 불. 단색만 그린다. 먹은 깊이를 보지 않고 연기는 본다. ToonImpact.cs와 ToonScene.cs가 메시를 만든다
Shader "Toon/Impact"
{
    Properties { [Enum(UnityEngine.Rendering.CompareFunction)] _Comp ("레이(스텐실 1) 위에 그릴지: Always 그린다, NotEqual 비워 둔다", Float) = 8 [Enum(UnityEngine.Rendering.CompareFunction)] _Depth ("깊이 비교: Always 늘 보인다, LessEqual 몸에 가린다", Float) = 8 }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+100" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" } ZTest [_Depth] ZWrite Off Cull Off Blend SrcAlpha OneMinusSrcAlpha Stencil { Ref 1 Comp [_Comp] }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float _Comp, _Depth;
            CBUFFER_END
            struct V { float4 cs : SV_POSITION; half4 c : COLOR; };
            V vert (float4 p : POSITION, half4 c : COLOR) { V o; o.cs = TransformObjectToHClip(p.xyz); o.c = c; return o; }
            half4 frag (V i) : SV_Target { return i.c; }
            ENDHLSL
        }
    }
}
