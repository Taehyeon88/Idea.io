// 두 색 셀 셰이딩 + 펜 선. 배경 조명을 쓰지 않고 캐릭터 전용 빛(_CharLight) 하나로 밝은 색과 그늘 색 중 하나를 고른다.
// 버텍스 컬러: R 빛 치우침(.5 보통, 1 항상 밝음, 0 항상 그늘), G 선 굵기(1 = 8mm), B 그려 넣은 선
// 탄젠트: 외곽선용으로 평균 낸 노멀(CharacterImporter가 넣는다)
Shader "Toon/Character"
{
    Properties
    {
        _LightColor ("밝은 색", Color) = (1,1,1,1)
        _ShadeColor ("그늘 색", Color) = (.5,.5,.5,1)
        [NoScaleOffset] _LightMap ("밝은 그림", 2D) = "white" {}
        [NoScaleOffset] _ShadeMap ("그늘 그림", 2D) = "white" {}
        _Threshold ("그늘 경계 (클수록 그늘이 넓다)", Range(-1,1)) = 0
        _CharLight ("캐릭터 전용 빛 방향", Vector) = (0,.5,1,0)
        [Header(Ink)]
        _InkColor ("선 색", Color) = (0,0,0,1)
        _InkScale ("선 굵기 배율", Range(0,3)) = 1
        _InkVary ("빛 쪽은 가늘게, 그늘 쪽은 굵게", Range(0,1)) = .35
        _InkBack ("선을 뒤로 미는 거리 (m, 접힌 곳의 잔선을 지운다)", Range(0,.02)) = .002
        [HideInInspector] _Flat ("번쩍일 때의 한 가지 색 (a: 정도)", Vector) = (0,0,0,0)
        _Stencil ("스텐실 (1 캐릭터, 0 샌드백)", Float) = 1
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("그리는 면", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
        half4 _LightColor, _ShadeColor, _InkColor; float4 _CharLight, _Flat;
        float _Threshold, _InkScale, _InkVary, _InkBack, _Cull, _Stencil;
        CBUFFER_END
        TEXTURE2D(_LightMap); SAMPLER(sampler_LightMap); TEXTURE2D(_ShadeMap);
        struct A { float4 pos : POSITION; float3 n : NORMAL; float4 tan : TANGENT; float4 col : COLOR; float2 uv : TEXCOORD0; };
        ENDHLSL

        Pass
        {
            Name "Cel" Tags { "LightMode"="UniversalForward" } Cull [_Cull] Stencil { Ref [_Stencil] Pass Replace }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct V { float4 cs : SV_POSITION; float3 n : TEXCOORD0; float2 uv : TEXCOORD1; float bias : TEXCOORD2; };
            V vert (A i) { V o; o.cs = TransformObjectToHClip(i.pos.xyz); o.n = TransformObjectToWorldNormal(i.n); o.uv = i.uv; o.bias = i.col.r; return o; }
            half4 frag (V i, bool front : SV_IsFrontFace) : SV_Target
            {
                float d = dot(normalize(i.n) * (front ? 1 : -1), normalize(_CharLight.xyz)) - _Threshold + (i.bias - .5) * 4;
                float lit = saturate(d / max(fwidth(d), 1e-5) + .5);      // 한 픽셀만 섞어 계단을 없앤다
                half3 a = _LightColor.rgb * SAMPLE_TEXTURE2D(_LightMap, sampler_LightMap, i.uv).rgb, b = _ShadeColor.rgb * SAMPLE_TEXTURE2D(_ShadeMap, sampler_LightMap, i.uv).rgb;
                return half4(lerp(lerp(b, a, lit), _Flat.rgb, _Flat.a), 1);
            }
            ENDHLSL
        }

        Pass      // InkFeature가 불투명한 것을 모두 그린 뒤에 부른다
        {
            Name "Ink" Tags { "LightMode"="ToonInk" } Cull Front Stencil { Ref [_Stencil] Pass Replace }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct V { float4 pos : SV_POSITION; float g : TEXCOORD0; };
            V vert (A i)
            {
                V v; float4 o; float3 n = TransformObjectToWorldNormal(i.tan.xyz), p = TransformObjectToWorld(i.pos.xyz);
                float w = i.col.g * .008 * _InkScale * (i.col.b > .5 ? 1 : 1 - _InkVary * dot(n, normalize(_CharLight.xyz)));
                p += n * w; o = TransformWorldToHClip(p); float4 b = TransformWorldToHClip(p - GetWorldSpaceNormalizeViewDir(p) * _InkBack); o.z = b.z / b.w * o.w;
                v.pos = o; v.g = i.col.g; return v;
            }
            half4 frag (V v) : SV_Target { clip(v.g - .004); return half4(lerp(_InkColor.rgb, _Flat.rgb, _Flat.a), 1); }      // 굵기 0인 곳은 픽셀에서 지운다. 꼭짓점을 화면 밖으로 보내면 섞인 삼각형이 길게 늘어난다
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } Cull [_Cull] ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            float4 vert (A i) : SV_POSITION { return TransformObjectToHClip(i.pos.xyz); }
            half frag (float4 p : SV_POSITION) : SV_Target { return p.z; }
            ENDHLSL
        }
    }
}
