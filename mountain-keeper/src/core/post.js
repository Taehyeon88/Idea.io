// 그리기 순서: 불투명 → (AO 를 입혀 복사) → 물과 입자 → 번짐과 빛줄기 → 톤 매핑
import * as THREE from 'three';
import { U } from './gl.js';

const VS = 'out vec2 v; void main(){ v = position.xy*.5+.5; gl_Position = vec4(position.xy,0.,1.); }';
export class Post {
  constructor(renderer, q) {
    this.r = renderer; this.q = q; this.cam = new THREE.Camera(); this.scene = new THREE.Scene();
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
    this.quad = new THREE.Mesh(g); this.quad.frustumCulled = false; this.scene.add(this.quad);
    const hf = (depth, s = 0) => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: s, depthBuffer: depth, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
    this.A = hf(true, q.msaa); this.A.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType);
    this.B = hf(true); this.ao = hf(false); this.ao2 = hf(false); this.rays = hf(false); this.bl = Array.from({ length: 6 }, () => hf(false)); this.up = Array.from({ length: 5 }, () => hf(false));
    const m = (fs, u = {}, o = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader: 'precision highp float; in vec2 v; out vec4 o;\n' + fs, uniforms: u, depthTest: false, depthWrite: false, ...o });
    const t = x => ({ value: x }), res = t(new THREE.Vector2()), inv = t(new THREE.Matrix4()), proj = t(new THREE.Matrix4()); this.u = { res, inv, proj };
    const DEP = 'uniform sampler2D tD; uniform mat4 inv; vec3 vp(vec2 u){ float d = texture(tD,u).r; vec4 p = inv * vec4(vec3(u,d)*2.-1.,1.); return p.xyz/p.w; }\n';
    this.mAO = m(DEP + `uniform vec2 res; uniform mat4 proj; void main(){ float d = texture(tD, v).r; if (d >= 1.) { o = vec4(1.); return; }
      vec3 p = vp(v); vec2 e = 1./res; vec3 r = vp(v+vec2(e.x,0.))-p, l = p-vp(v-vec2(e.x,0.)), t = vp(v+vec2(0.,e.y))-p, b = p-vp(v-vec2(0.,e.y));
      vec3 n = normalize(cross(abs(r.z)<abs(l.z)?r:l, abs(t.z)<abs(b.z)?t:b));
      float R = 0.9, a = fract(52.9829189*fract(dot(gl_FragCoord.xy, vec2(.06711056,.00583715))))*6.2831, occ = 0.; float sr = clamp(R * proj[1][1] / -p.z * .5, .004, .22);
      for (int i=0;i<12;i++){ float f = (float(i)+.5)/12.; float an = a + float(i)*2.399963; vec2 uv = v + vec2(cos(an)*res.y/res.x, sin(an)) * sr * f; vec3 q = vp(uv) - p; float L = length(q); occ += max(0., dot(n,q)/(L+.001) - .12) * smoothstep(R*1.6, 0., L); }
      o = vec4(clamp(1. - occ/12.*2.6, 0., 1.), -p.z, 0., 1.); }`, { tD: t(null), inv, proj, res });
    this.mAOb = m(`uniform sampler2D t; uniform vec2 d; void main(){ vec2 c = texture(t,v).rg; float s = 0., w = 0.; for(int i=-3;i<=3;i++){ vec2 q = texture(t, v + d*float(i)).rg; float k = exp(-float(i*i)*.12) * exp(-abs(q.g-c.g)*3./(1.+c.g*.05)); s += q.r*k; w += k; } o = vec4(s/w, c.g, 0., 1.); }`, { t: t(null), d: t(new THREE.Vector2()) });
    this.mCopy = m(`uniform sampler2D tC, tD, tA; void main(){ float d = texture(tD,v).r; o = texture(tC,v); vec2 a = texture(tA,v).rg; o.rgb *= mix(1., mix(a.r, 1., smoothstep(60.,160.,a.g)), step(d,.9999999)); gl_FragDepth = d; }`, { tC: t(null), tD: t(null), tA: t(null) }, { depthTest: true, depthWrite: true, depthFunc: THREE.AlwaysDepth });
    this.mDown = m(`uniform sampler2D t; uniform vec2 e; uniform float f; void main(){ vec3 c = texture(t,v).rgb*4.; c += texture(t,v+e).rgb + texture(t,v-e).rgb + texture(t,v+vec2(e.x,-e.y)).rgb + texture(t,v+vec2(-e.x,e.y)).rgb; c /= 8.; if (f>0.) { c = min(c, vec3(24.)); float l = max(c.r,max(c.g,c.b)); c *= smoothstep(.55,2.2,l)*.9+.03; } o = vec4(c,1.); }`, { t: t(null), e: t(new THREE.Vector2()), f: t(0) });
    this.mUp = m(`uniform sampler2D t, t2; uniform vec2 e; void main(){ vec3 c = vec3(0.); c += texture(t,v+vec2(e.x*2.,0.)).rgb+texture(t,v-vec2(e.x*2.,0.)).rgb+texture(t,v+vec2(0.,e.y*2.)).rgb+texture(t,v-vec2(0.,e.y*2.)).rgb; c += 2.*(texture(t,v+e).rgb+texture(t,v-e).rgb+texture(t,v+vec2(e.x,-e.y)).rgb+texture(t,v+vec2(-e.x,e.y)).rgb); o = vec4(c/12. + texture(t2,v).rgb, 1.); }`, { t: t(null), t2: t(null), e: t(new THREE.Vector2()) });
    this.mRays = m(`uniform sampler2D tC, tD; uniform vec2 s; uniform float k; void main(){ vec2 d = (s - v) / 40. * .9; vec2 u = v + d * fract(52.98*fract(dot(gl_FragCoord.xy, vec2(.0671,.00583)))); vec3 c = vec3(0.); float w = 1.; for(int i=0;i<40;i++){ if (texture(tD,u).r >= .99999) c += min(texture(tC,u).rgb, vec3(4.)) * w; w *= .955; u += d; } o = vec4(c/40.*k, 1.); }`, { tC: t(null), tD: t(null), s: t(new THREE.Vector2()), k: t(0) });
    this.mOut = m(`uniform sampler2D tC, tB, tR; uniform float ex, cold, hurt, time, fade, sat, focus; uniform vec2 res; uniform sampler2D tN;
      vec3 aces(vec3 c){ c = mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777)*c; vec3 a = c*(c+.0245786)-.000090537, b = c*(.983729*c+.4329510)+.238081; return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*(a/b),0.,1.); }
      void main(){ vec2 q = v - .5; vec3 c = texture(tC, v).rgb; vec2 e = 1./res; vec3 bl = (texture(tC,v+vec2(e.x,0.)).rgb+texture(tC,v-vec2(e.x,0.)).rgb+texture(tC,v+vec2(0.,e.y)).rgb+texture(tC,v-vec2(0.,e.y)).rgb)*.25; c = max(c + clamp(c - bl, -.25, .25) * .35, 0.);
        c += texture(tB,v).rgb*.085 + texture(tR,v).rgb; c *= ex * 1.32; float r2 = dot(q,q); c *= 1. - r2 * (.55 + focus*1.1);
        c = aces(c); c = pow(c, vec3(1./2.2)); float l = dot(c, vec3(.299,.587,.114)); c = mix(vec3(l), c, 1.10*sat); c = mix(c, c*c*(3.-2.*c), .16); c = mix(c, c*vec3(1.03,1.,.965) + vec3(-.004,.0,.012), .6);
        float fr = texture(tN, v*vec2(res.x/res.y,1.)*1.6).r*.6 + texture(tN, v*vec2(res.x/res.y,1.)*5.3).a*.25; float edge = smoothstep(.62,1.02,length(q*vec2(1.12,1.2)) + (fr-.38)*.42); c = mix(c, vec3(.72,.82,.94)*(.25+.75*clamp(dot(c,vec3(.33))*3.+.15,0.,1.)), edge*cold*.8);
        c = mix(c, vec3(.45,.02,.0), smoothstep(.25,.8,length(q))*hurt); c += (fract(sin(dot(gl_FragCoord.xy+fract(time)*61., vec2(12.9898,78.233)))*43758.5453)-.5)*.014; o = vec4(c*fade, 1.); }`,
      { tC: t(null), tB: t(null), tR: t(null), tN: U.uNoise, ex: t(1), cold: t(0), hurt: t(0), time: t(0), fade: t(1), sat: t(1), focus: t(0), res });
    this.out = this.mOut.uniforms;
  }
  size(w, h) {
    this.w = w; this.h = h; this.A.setSize(w, h); this.B.setSize(w, h); const hw = Math.ceil(w / 2), hh = Math.ceil(h / 2); this.ao.setSize(hw, hh); this.ao2.setSize(hw, hh); this.rays.setSize(Math.ceil(w / 4), Math.ceil(h / 4));
    this.bl.forEach((t, i) => t.setSize(Math.max(2, w >> (i + 1)), Math.max(2, h >> (i + 1)))); this.up.forEach((t, i) => t.setSize(Math.max(2, w >> (i + 1)), Math.max(2, h >> (i + 1)))); this.u.res.value.set(w, h);
  }
  pass(mat, target) { this.quad.material = mat; this.r.setRenderTarget(target); this.r.render(this.scene, this.cam); }
  render(scene, camera, waterScene, exposure, screen = null) {
    const r = this.r, u = this.u; u.proj.value.copy(camera.projectionMatrix); u.inv.value.copy(camera.projectionMatrixInverse);
    r.shadowMap.autoUpdate = true; r.setRenderTarget(this.A); r.clear(); r.render(scene, camera); r.shadowMap.autoUpdate = false;
    const D = this.A.depthTexture;
    if (this.q.ao) {
      this.mAO.uniforms.tD.value = D; this.pass(this.mAO, this.ao); const e = this.mAOb.uniforms;
      e.t.value = this.ao.texture; e.d.value.set(1 / this.ao.width, 0); this.pass(this.mAOb, this.ao2); e.t.value = this.ao2.texture; e.d.value.set(0, 1 / this.ao.height); this.pass(this.mAOb, this.ao);
    } else { r.setRenderTarget(this.ao); r.setClearColor(0xffffff, 1); r.clear(); }
    const c = this.mCopy.uniforms; c.tC.value = this.A.texture; c.tD.value = D; c.tA.value = this.ao.texture; this.pass(this.mCopy, this.B);
    const ac = r.autoClear; r.autoClear = false; r.setRenderTarget(this.B); r.render(waterScene, camera); r.autoClear = ac;
    let src = this.B; const d = this.mDown.uniforms; this.bl.forEach((t, i) => { d.t.value = src.texture; d.e.value.set(1 / src.width, 1 / src.height); d.f.value = i === 0 ? 1 : 0; this.pass(this.mDown, t); src = t; });
    const p = this.mUp.uniforms; let last = this.bl[5]; for (let i = 4; i >= 0; i--) { p.t.value = last.texture; p.t2.value = this.bl[i].texture; p.e.value.set(1 / last.width, 1 / last.height); this.pass(this.mUp, this.up[i]); last = this.up[i]; }
    const s = U.uSunDir.value, sp = new THREE.Vector3().copy(camera.position).addScaledVector(s, 1000).project(camera), y = this.mRays.uniforms, fwd = camera.getWorldDirection(new THREE.Vector3()).dot(s);
    y.tC.value = this.A.texture; y.tD.value = D; y.s.value.set(sp.x * 0.5 + 0.5, sp.y * 0.5 + 0.5); y.k.value = fwd > 0.05 ? Math.min(1, (fwd - 0.05) * 2) * (1 - U.uNight.value) * (0.10 + 0.16 * (1 - Math.min(1, Math.max(0, s.y) * 2))) * (1 - U.uCloud.value * 0.6) : 0; this.pass(this.mRays, this.rays);
    const o = this.out; o.tC.value = this.B.texture; o.tB.value = this.up[0].texture; o.tR.value = this.rays.texture; o.ex.value = exposure; o.time.value = U.uTime.value; this.pass(this.mOut, screen); r.setRenderTarget(null);
  }
}
