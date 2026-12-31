// 해와 달, 하늘빛, 구름, 날씨. 시각과 날씨를 받아 모든 빛의 값을 정한다.
import * as THREE from 'three';
import { SunLight } from 'three/addons/lights/SunLight.js';
import { U, GLSL_SHARED } from '../core/gl.js';
import { clamp, lerp, smooth, damp } from '../core/util.js';

// 시각 | 해 색 | 세기 | 천정 | 지평선 | 해 둘레 빛 | 주변광 위 | 주변광 아래 | 주변광 세기 | 노출
const K = [
  [0, [0.42, 0.56, 1.0], 0.55, [0.006, 0.011, 0.030], [0.017, 0.028, 0.058], [0, 0, 0], [0.16, 0.24, 0.48], [0.06, 0.07, 0.10], 0.80, 1.95],
  [5.4, [0.42, 0.56, 1.0], 0.45, [0.010, 0.018, 0.045], [0.040, 0.050, 0.085], [0.05, 0.02, 0.01], [0.18, 0.26, 0.48], [0.07, 0.07, 0.10], 0.84, 1.9],
  [6.6, [1.0, 0.42, 0.20], 0.9, [0.075, 0.125, 0.27], [0.62, 0.34, 0.22], [0.85, 0.34, 0.12], [0.42, 0.46, 0.68], [0.24, 0.18, 0.16], 1.5, 1.30],
  [7.6, [1.0, 0.63, 0.34], 4.4, [0.13, 0.24, 0.50], [0.72, 0.54, 0.40], [0.90, 0.50, 0.22], [0.52, 0.62, 0.86], [0.34, 0.26, 0.19], 1.9, 1.08],
  [9.5, [1.0, 0.82, 0.60], 7.4, [0.11, 0.25, 0.56], [0.50, 0.58, 0.66], [0.55, 0.40, 0.24], [0.52, 0.65, 0.88], [0.36, 0.30, 0.22], 1.75, 0.92],
  [12, [1.0, 0.90, 0.74], 8.6, [0.10, 0.24, 0.57], [0.44, 0.56, 0.69], [0.42, 0.34, 0.24], [0.52, 0.67, 0.90], [0.38, 0.33, 0.25], 1.8, 0.86],
  [14.8, [1.0, 0.80, 0.55], 8.2, [0.085, 0.225, 0.54], [0.46, 0.56, 0.66], [0.65, 0.44, 0.24], [0.52, 0.64, 0.86], [0.38, 0.31, 0.22], 1.75, 0.92],
  [16.4, [1.0, 0.60, 0.29], 6.4, [0.095, 0.195, 0.43], [0.70, 0.52, 0.38], [1.10, 0.52, 0.20], [0.50, 0.55, 0.78], [0.36, 0.25, 0.17], 1.8, 1.05],
  [17.4, [1.0, 0.34, 0.14], 1.2, [0.075, 0.105, 0.25], [0.72, 0.32, 0.19], [1.00, 0.32, 0.10], [0.38, 0.38, 0.60], [0.24, 0.16, 0.14], 1.4, 1.30],
  [18.4, [0.42, 0.56, 1.0], 0.35, [0.020, 0.032, 0.085], [0.115, 0.085, 0.115], [0.12, 0.04, 0.02], [0.24, 0.30, 0.52], [0.09, 0.08, 0.11], 0.9, 1.55],
  [19.6, [0.42, 0.56, 1.0], 0.55, [0.007, 0.013, 0.035], [0.022, 0.034, 0.068], [0, 0, 0], [0.17, 0.25, 0.48], [0.06, 0.07, 0.10], 0.84, 1.95],
  [24, [0.42, 0.56, 1.0], 0.55, [0.006, 0.011, 0.030], [0.017, 0.028, 0.058], [0, 0, 0], [0.16, 0.24, 0.48], [0.06, 0.07, 0.10], 0.80, 1.95],
];
export const WEATHER = {
  clear: { cloud: 0.18, fog: 1, snow: 0, rain: 0, wind: 0.35, dim: 0 },
  fair: { cloud: 0.42, fog: 1.15, snow: 0, rain: 0, wind: 0.5, dim: 0.05 },
  mist: { cloud: 0.5, fog: 4.5, snow: 0, rain: 0, wind: 0.15, dim: 0.25 },
  overcast: { cloud: 0.85, fog: 2.0, snow: 0, rain: 0, wind: 0.65, dim: 0.55 },
  rain: { cloud: 0.95, fog: 3.2, snow: 0, rain: 1, wind: 0.7, dim: 0.7 },
  flurry: { cloud: 0.85, fog: 3.0, snow: 0.35, rain: 0, wind: 0.6, dim: 0.5 },
  snow: { cloud: 1.0, fog: 6.0, snow: 0.7, rain: 0, wind: 0.8, dim: 0.7 },
  blizzard: { cloud: 1.0, fog: 30, snow: 1, rain: 0, wind: 2.4, dim: 0.88 },
};
const c3 = (a, b, t, o) => o.setRGB(lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t), THREE.LinearSRGBColorSpace);

export class Sky {
  constructor(scene, quality) {
    this.sun = new SunLight(0xffffff, 5); this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048); this.sun.shadow.camera.far = 230; this.sun.shadow.bias = -0.0004; this.sun.shadow.normalBias = 0.07; this.sun.shadow.radius = 2.2;
    this.hemi = new THREE.HemisphereLight(0xffffff, 0xffffff, 1);
    scene.add(this.sun, this.hemi);
    this.w = { ...WEATHER.fair }; this.weather = 'fair'; this.exposure = 1; this.flash = 0;
    const mat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, uniforms: U,
      vertexShader: 'varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0); gl_Position = p.xyww; }',
      fragmentShader: /* glsl */`varying vec3 vD;` + GLSL_SHARED + /* glsl */`
      float hash(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      float cloudD(vec2 p){ vec2 w = uWind.xy * uTime * 0.0009; float a = texture2D(uNoise, p * 0.11 + w).r, b = texture2D(uNoise, p * 0.31 + w * 1.7 + 0.3).r, c = texture2D(uNoise, p * 0.93 + w * 2.6).r; return a * 0.62 + b * 0.27 + c * 0.13; }
      void main(){
        vec3 d = normalize(vD); vec3 c = skyBase(d);
        if (uNight > 0.02 && d.y > 0.0) {
          vec3 g = floor(d * 330.0); vec3 f = fract(d * 330.0) - 0.5; float h = hash(g);
          float s = step(0.9945, h) * smoothstep(0.5, 0.0, length(f)) * pow(fract(h * 977.0), 2.0) * 1.8 * (0.6 + 0.4 * sin(uTime * (1.0 + h * 40.0) + h * 700.0));
          float mw = texture2D(uNoise, vec2(dot(d, vec3(0.7,0.2,-0.6)) * 1.2, dot(d, vec3(0.3,0.5,0.8)) * 0.6)).r; float band = exp(-pow(dot(d, normalize(vec3(0.55,0.35,0.75))) * 3.6, 2.0));
          c += (vec3(0.85,0.92,1.0) * s * 1.6 + vec3(0.030,0.036,0.055) * band * smoothstep(0.35, 0.75, mw) * 1.6) * uNight * smoothstep(0.0, 0.25, d.y) * (1.0 - uCloud * 0.6);
        }
        c += uSunCol * smoothstep(0.99985, 0.99993, dot(d, uSunDir)) * 14.0 * (1.0 - smoothstep(0.7, 1.0, uCloud));
        float md = dot(d, uMoonDir); if (md > 0.9997) { vec3 r = normalize(cross(uMoonDir, vec3(0.,1.,0.))), u = cross(r, uMoonDir); vec2 q = vec2(dot(d, r), dot(d, u)) * 45.0; float m = texture2D(uNoise, q * 0.35 + 0.2).r; c = mix(c, vec3(0.75,0.82,0.95) * (0.65 + 0.7 * m) * 1.5, smoothstep(0.9997, 0.99976, md) * smoothstep(0.0, 0.4, uNight) * (1.0 - smoothstep(0.75, 1.0, uCloud))); }
        if (d.y > 0.005) {
          vec2 p = d.xz / (d.y + 0.09); float n = cloudD(p); float lo = mix(0.70, 0.20, uCloud), den = smoothstep(lo, lo + 0.22, n);
          float n2 = cloudD(p + uLightDir.xz * 0.35); float lit = clamp(0.62 + (n - n2) * 3.2, 0.0, 1.0);
          float s = max(dot(d, uSunDir), 0.0);
          vec3 amb = mix(uHorizon, uZenith, 0.35) * 0.95 + 0.012; vec3 cc = amb + uSunCol * (lit * 0.105 + pow(s, 12.0) * 0.16 * (1.0 - den * 0.7)) * (1.0 - uCloud * 0.72);
          cc *= 1.0 - den * mix(0.12, 0.30, uCloud);
          c = mix(c, cc, den * smoothstep(0.005, 0.16, d.y) * 0.94);
        }
        gl_FragColor = vec4(c, 1.0);
      }` });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 24), mat); this.dome.frustumCulled = false; this.dome.renderOrder = 1000; scene.add(this.dome);
    this.gust = 0;
  }
  setWeather(name, instant) { this.weather = name; if (instant) Object.assign(this.w, WEATHER[name]); }
  update(hour, dt, time) {
    const w = this.w, t = WEATHER[this.weather]; for (const k in t) w[k] = damp(w[k], t[k], 0.12, dt);
    let i = 0; while (i < K.length - 2 && K[i + 1][0] <= hour) i++;
    const a = K[i], b = K[i + 1], f = clamp((hour - a[0]) / (b[0] - a[0]));
    const day = (hour - 6.35) / (17.65 - 6.35), ang = day * Math.PI, el = Math.sin(ang) * 0.72;
    const sd = U.uSunDir.value.set(Math.cos(ang) * 0.95, el, 0.52 - 0.1 * Math.sin(ang)).normalize();
    const nh = ((hour + 24 - 17.6) % 24) / 13, na = clamp(nh) * Math.PI; U.uMoonDir.value.set(Math.cos(na) * 0.8, Math.max(-0.3, Math.sin(na) * 0.85 - 0.02), 0.45).normalize();
    const isDay = hour > 6.2 && hour < 17.85, ld = U.uLightDir.value.copy(isDay ? sd : U.uMoonDir.value); ld.y = Math.max(ld.y, 0.045); ld.normalize();
    // 해와 달이 자리를 바꾸는 순간에는 빛을 꺼서 튀지 않게 한다
    const swap = Math.min(smooth(0, 0.35, Math.abs(hour - 6.2)), smooth(0, 0.35, Math.abs(hour - 17.85)));
    const dim = w.dim, night = 1 - smooth(5.6, 6.9, hour) + smooth(17.3, 18.9, hour); U.uNight.value = clamp(night);
    c3(a[1], b[1], f, this.sun.color); this.sun.intensity = lerp(a[2], b[2], f) * swap * (1 - dim * 0.9);
    c3(a[3], b[3], f, U.uZenith.value); c3(a[4], b[4], f, U.uHorizon.value); c3(a[5], b[5], f, U.uGlow.value).multiplyScalar(1 - dim);
    // 흐린 날에는 색을 잿빛으로 모은다
    const z = U.uZenith.value, h = U.uHorizon.value, lum = (h.r * 0.3 + h.g * 0.5 + h.b * 0.2) * 0.86, g = [lum * 0.93, lum * 1.0, lum * 1.09];
    z.setRGB(lerp(z.r, g[0] * 0.78, dim), lerp(z.g, g[1] * 0.78, dim), lerp(z.b, g[2] * 0.80, dim), THREE.LinearSRGBColorSpace); h.setRGB(lerp(h.r, g[0], dim), lerp(h.g, g[1], dim), lerp(h.b, g[2], dim), THREE.LinearSRGBColorSpace);
    { const k = w.snow * U.uNight.value * smooth(0.6, 1, U.uSnow.value); h.r += 0.034 * k; h.g += 0.043 * k; h.b += 0.058 * k; z.r += 0.022 * k; z.g += 0.028 * k; z.b += 0.040 * k; } // 눈 내리는 밤은 하얗게 밝다
    c3(a[6], b[6], f, this.hemi.color); c3(a[7], b[7], f, this.hemi.groundColor); this.hemi.intensity = lerp(a[8], b[8], f) * (1 + dim * 0.25 + U.uSnow.value * 0.3) * (1.25 + 0.4 * smooth(16.6, 18, hour) * (1 - smooth(6, 7, hour < 12 ? hour : 0)) + (hour < 6.5 ? 0.4 : 0));
    this.exposure = lerp(a[9], b[9], f) * (1 + dim * 0.12) * (1 - U.uSnow.value * 0.10);
    this.sun.position.copy(ld); U.uSunCol.value.copy(this.sun.color).multiplyScalar(isDay ? this.sun.intensity : this.sun.intensity * 0.6);
    U.uCloud.value = w.cloud; const dawn = Math.exp(-(((hour - 7) / 1.3) ** 2)); U.uFog.value = 0.00042 * w.fog * (1 + dawn * 2.2 + U.uNight.value * 0.5);
    U.uWet.value = damp(U.uWet.value, w.rain, 0.05, dt);
    this.gust = 0.75 + 0.25 * Math.sin(time * 0.37) + 0.2 * Math.sin(time * 0.91 + 1); const wa = 0.6 + 0.5 * Math.sin(time * 0.011);
    U.uWind.value.set(Math.cos(wa), Math.sin(wa), w.wind * this.gust, U.uWind.value.w + dt * (0.8 + w.wind)); U.uTime.value = time;
  }
  windDir() { return { x: U.uWind.value.x, z: U.uWind.value.y, s: U.uWind.value.z }; }
}
