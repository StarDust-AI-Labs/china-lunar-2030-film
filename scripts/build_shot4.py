import os
import base64
from io import BytesIO
from PIL import Image

INTER = "artifacts/file_generation/ttl=63d/intermediate"
OUT   = "artifacts/file_generation/ttl=63d/output/shot4_lunar_orbit_docking.html"

def to_webp_b64(img_path, max_w=None, quality=78):
    im = Image.open(img_path)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGB")
    if max_w and im.width > max_w:
        new_h = int(round(im.height * (max_w / im.width)))
        im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
    buf = BytesIO()
    im.save(buf, format="WEBP", quality=quality, method=5)
    raw = buf.getvalue()
    return "data:image/webp;base64," + base64.b64encode(raw).decode("ascii")

moon_albedo_uri = to_webp_b64(f"{INTER}/moon_tex_4k/moon_albedo_4k.jpg", 3072, 78)
moon_normal_uri = to_webp_b64(f"{INTER}/moon_tex_4k/moon_normal_4k.jpg", 2048, 78)
moon_disp_uri   = to_webp_b64(f"{INTER}/moon_tex_4k/moon_disp_2k.jpg",   1536, 78)
earth_day_uri   = to_webp_b64(f"{INTER}/earth_tex_4k/earth_day_4k.jpg",  1536, 78)
earth_cld_uri   = to_webp_b64(f"{INTER}/earth_tex_4k/earth_clouds_4k.jpg", 1536, 76)

html = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>镜头四 · 环月轨道交会对接（“梦舟”与“揽月” 38 万公里吻合）</title>
  <style>
    :root {
      --bg: #000;
      --ink: #f4f6fa;
      --muted: #93a4ba;
      --gold: #e2b878;
      --cyan: #66d9ff;
      --green: #4ade80;
      --bar-h: 9.2vh;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 100%; height: 100%; overflow: hidden;
      background: #000; color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", "Noto Sans SC", sans-serif;
      -webkit-font-smoothing: antialiased; user-select: none;
    }
    #stage { position: fixed; inset: 0; width: 100%; height: 100%; display: block; }

    /* 2.39:1 IMAX Anamorphic Letterbox Bars */
    .letterbox {
      position: fixed; left: 0; right: 0; height: var(--bar-h);
      background: #000; z-index: 12; pointer-events: none;
      transition: transform 0.55s cubic-bezier(0.22, 1, 0.36, 1);
    }
    #bar-top { top: 0; }
    #bar-bot { bottom: 0; }
    body:not(.cinema-wide) #bar-top { transform: translateY(-100%); }
    body:not(.cinema-wide) #bar-bot { transform: translateY(100%); }

    #cut-fader {
      position: fixed; inset: 0; z-index: 15; pointer-events: none;
      background: #000; opacity: 0;
    }

    #top-watermark {
      position: fixed; top: calc(var(--bar-h) + 14px); left: 26px; z-index: 16;
      font-size: 11px; letter-spacing: 0.28em; text-transform: uppercase;
      color: rgba(236, 242, 250, 0.56); pointer-events: none;
      text-shadow: 0 2px 10px rgba(0,0,0,0.85);
      transition: top 0.45s ease;
    }
    body:not(.cinema-wide) #top-watermark { top: 20px; }

    #telemetry-hud {
      position: fixed; top: calc(var(--bar-h) + 42px); left: 26px; z-index: 16;
      display: flex; flex-direction: column; gap: 6px; pointer-events: none;
      padding: 10px 14px; border-radius: 10px;
      background: rgba(6, 10, 18, 0.54);
      border: 1px solid rgba(255,255,255,0.10);
      backdrop-filter: blur(10px);
      transition: opacity 0.35s ease, top 0.45s ease;
    }
    body:not(.cinema-wide) #telemetry-hud { top: 46px; }
    body.hud-hidden #telemetry-hud { opacity: 0; }
    .tel-row { display: flex; justify-content: space-between; gap: 18px; font-size: 11px; }
    .tel-k { color: var(--muted); letter-spacing: 0.14em; }
    .tel-v { color: #f6f9ff; font-variant-numeric: tabular-nums; font-weight: 500; }
    .tel-v.locked { color: var(--green); }

    #audio-prompt {
      position: fixed; top: calc(var(--bar-h) + 14px); right: 24px; z-index: 22;
      padding: 7px 15px; border-radius: 999px;
      background: rgba(10, 14, 22, 0.78);
      border: 1px solid rgba(226, 184, 120, 0.52);
      backdrop-filter: blur(12px);
      color: #f6e1be; font-size: 12px; letter-spacing: 0.06em;
      cursor: pointer; transition: opacity 0.35s ease, transform 0.2s ease, top 0.45s ease;
    }
    body:not(.cinema-wide) #audio-prompt { top: 18px; }
    #audio-prompt:hover { transform: scale(1.03); border-color: #f4d69e; }
    #audio-prompt.hidden { opacity: 0; pointer-events: none; }

    .film-title-overlay {
      position: fixed; left: 50%; bottom: calc(var(--bar-h) + 22px);
      transform: translateX(-50%); z-index: 16; pointer-events: none;
      text-align: center; opacity: 0; transition: bottom 0.45s ease;
      padding: 10px 28px 12px; border-radius: 999px;
      background: radial-gradient(ellipse at center, rgba(4, 8, 16, 0.58) 0%, rgba(4, 8, 16, 0.22) 64%, rgba(4, 8, 16, 0) 100%);
    }
    body:not(.cinema-wide) .film-title-overlay { bottom: 68px; }
    .film-kicker {
      font-size: 10px; letter-spacing: 0.34em; text-transform: uppercase;
      color: var(--gold); margin-bottom: 5px;
      text-shadow: 0 1px 10px rgba(0,0,0,0.95), 0 0 22px rgba(0,0,0,0.85);
    }
    .film-heading {
      font-size: clamp(16px, 2.2vw, 24px); font-weight: 300; letter-spacing: 0.22em;
      color: rgba(255,255,255,0.96); white-space: nowrap;
      text-shadow: 0 2px 14px rgba(0,0,0,0.98), 0 0 28px rgba(0,0,0,0.9);
    }

    .orbit-hint {
      position: fixed; left: 50%; bottom: 62px; transform: translateX(-50%);
      z-index: 22; padding: 5px 14px; border-radius: 999px;
      background: rgba(10,14,22,0.78); border: 1px solid rgba(255,255,255,0.16);
      font-size: 11px; color: #dbe6f5; letter-spacing: 0.08em;
      opacity: 0; pointer-events: none; transition: opacity 0.3s ease;
    }
    .orbit-hint.visible { opacity: 1; }

    #director-dock {
      position: fixed; left: 50%; bottom: 10px; transform: translateX(-50%); z-index: 30;
      width: min(960px, calc(100vw - 24px)); padding: 6px 14px; border-radius: 999px;
      background: rgba(8, 10, 16, 0.74); border: 1px solid rgba(255,255,255,0.14);
      backdrop-filter: blur(14px);
      display: flex; align-items: center; gap: 6px; flex-wrap: nowrap; overflow-x: auto;
      opacity: 0.34; transition: opacity 0.3s ease;
    }
    #director-dock:hover, body.paused #director-dock { opacity: 1; }
    .ctrl-btn {
      appearance: none; border: 1px solid transparent; background: transparent;
      color: rgba(235, 240, 248, 0.85); font-size: 11px; letter-spacing: 0.04em;
      padding: 4px 9px; border-radius: 999px; cursor: pointer; white-space: nowrap;
      transition: all 0.2s ease;
    }
    .ctrl-btn:hover { background: rgba(255,255,255,0.12); color: #fff; }
    .ctrl-btn.active {
      background: rgba(226, 184, 120, 0.22);
      border-color: rgba(226, 184, 120, 0.56);
      color: #f8e3be;
    }
    .ctrl-btn.primary { background: rgba(255,255,255,0.14); color: #fff; font-weight: 500; }
    .dock-sep { width: 1px; height: 14px; background: rgba(255,255,255,0.16); flex-shrink: 0; }
    #camera-group { display: flex; align-items: center; gap: 3px; }
    #scrubber {
      flex: 1; min-width: 90px; height: 4px; accent-color: var(--gold); cursor: pointer;
    }
    #time-readout {
      font-size: 10px; color: var(--muted); font-variant-numeric: tabular-nums;
      min-width: 72px; text-align: center;
    }
  </style>
</head>
<body class="cinema-wide hud-hidden">
  <canvas id="stage"></canvas>
  <div id="bar-top" class="letterbox"></div>
  <div id="bar-bot" class="letterbox"></div>
  <div id="cut-fader"></div>

  <div id="top-watermark">— SHOT 04 // LUNAR ORBIT RENDEZVOUS &amp; DOCKING · 200 KM —</div>

  <div id="telemetry-hud">
    <div class="tel-row"><span class="tel-k">ORBIT ALT</span><span class="tel-v">200.4 km</span></div>
    <div class="tel-row"><span class="tel-k">RANGE</span><span class="tel-v" id="tel-range">28.00 m</span></div>
    <div class="tel-row"><span class="tel-k">REL VEL</span><span class="tel-v" id="tel-vel">-0.24 m/s</span></div>
    <div class="tel-row"><span class="tel-k">DOCKING</span><span class="tel-v" id="tel-phase">APPROACH</span></div>
  </div>

  <button id="audio-prompt" type="button">🔊 点击开启交会对接与姿态推进音效</button>

  <div class="film-title-overlay" id="film-title-overlay">
    <div class="film-kicker" id="beat-tag">LUNAR ORBIT // 380,000 KM FROM EARTH</div>
    <div class="film-heading" id="beat-text">银辉双影 · 环月轨道交会</div>
  </div>

  <div class="orbit-hint" id="orbit-hint">自由环绕：左键拖动旋转 · 滚轮缩放视角</div>

  <div id="director-dock">
    <button class="ctrl-btn primary" id="btn-play" type="button">暂停</button>
    <button class="ctrl-btn" id="btn-restart" type="button">重播</button>
    <input type="range" id="scrubber" min="0" max="30" step="0.02" value="0" aria-label="时间轴" />
    <span id="time-readout">00.0 / 30.0s</span>
    <span class="dock-sep"></span>
    <div id="camera-group">
      <button class="ctrl-btn active" data-cam="auto" type="button">导演剪辑</button>
      <button class="ctrl-btn" data-cam="reveal" type="button">双船同框</button>
      <button class="ctrl-btn" data-cam="approach" type="button">轴线逼近</button>
      <button class="ctrl-btn" data-cam="macro" type="button">微距对接</button>
      <button class="ctrl-btn" data-cam="transfer" type="button">组合体巡礼</button>
      <button class="ctrl-btn" data-cam="undock" type="button">分离启程</button>
      <button class="ctrl-btn" data-cam="orbit" type="button">自由</button>
    </div>
    <span class="dock-sep"></span>
    <button class="ctrl-btn active" id="btn-aspect" type="button">2.39:1</button>
    <button class="ctrl-btn" id="btn-hud" type="button">遥测</button>
    <button class="ctrl-btn" id="btn-sfx" type="button">音效</button>
  </div>

  <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"></script>
  <script>
    (function () {
      'use strict';

      // =========================================================================
      // 1. TIMELINE & CINEMATIC BEATS (30.0 s)
      // =========================================================================
      const DURATION     = 30.0;
      const T_APPROACH   = 6.2;   // Act 1 -> Act 2: Docking-axis tracking dolly
      const T_MACRO      = 13.0;  // Act 2 -> Act 3: 105mm macro telephoto on docking petals
      const T_CONTACT    = 15.3;  // Soft capture contact!
      const T_HARD_LOCK  = 16.9;  // Rigid latches locked -> emerald green status
      const T_TRANSFER   = 19.2;  // Act 3 -> Act 4: Mated stack hero sweep + 2 crew transfer
      const T_UNDOCK_CUT = 24.4;  // Act 4 -> Act 5: Grand crane pull-back
      const T_UNDOCK_SEP = 25.4;  // Lanyue undocks & begins descent toward the Moon!

      const state = {
        time: 0,
        isPlaying: true,
        cameraMode: 'auto',
        cinemaWide: true,
        hudVisible: false,
        sfxEnabled: false,
        orbitYaw: 0.72,
        orbitPitch: 0.16,
        orbitDist: 28,
        isDragging: false,
        lastX: 0, lastY: 0,
        contactFired: false,
        lockFired: false,
        undockFired: false
      };

      const smootherstep = (x) => {
        const c = Math.max(0, Math.min(1, x));
        return c * c * c * (c * (c * 6 - 15) + 10);
      };
      const easeOutCubic = (x) => 1 - Math.pow(1 - Math.max(0, Math.min(1, x)), 3);

      // =========================================================================
      // 2. PROCEDURAL DEEP-SPACE DOCKING & RCS SFX ENGINE (No BGM/VO)
      // =========================================================================
      const audio = {
        ctx: null, noiseBuf: null, master: null,
        init() {
          if (this.ctx) return;
          const AC = window.AudioContext || window.webkitAudioContext;
          if (!AC) return;
          this.ctx = new AC();
          this.master = this.ctx.createGain();
          this.master.gain.value = 0.55;
          this.master.connect(this.ctx.destination);
          const sr = this.ctx.sampleRate;
          const buf = this.ctx.createBuffer(1, sr * 2, sr);
          const d = buf.getChannelData(0);
          for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
          this.noiseBuf = buf;
        },
        rcsPuff(dur = 0.22, gainVal = 0.12) {
          if (!state.sfxEnabled || !this.ctx || this.ctx.state !== 'running') return;
          const now = this.ctx.currentTime;
          const src = this.ctx.createBufferSource();
          src.buffer = this.noiseBuf;
          const bp = this.ctx.createBiquadFilter();
          bp.type = 'bandpass'; bp.frequency.value = 1850; bp.Q.value = 1.4;
          const g = this.ctx.createGain();
          g.gain.setValueAtTime(0.0001, now);
          g.gain.exponentialRampToValueAtTime(gainVal, now + 0.025);
          g.gain.exponentialRampToValueAtTime(0.0001, now + dur);
          src.connect(bp); bp.connect(g); g.connect(this.master);
          src.start(now); src.stop(now + dur + 0.03);
        },
        hullThump(freq = 64, dur = 0.65, gainVal = 0.55) {
          if (!state.sfxEnabled || !this.ctx || this.ctx.state !== 'running') return;
          const now = this.ctx.currentTime;
          const osc = this.ctx.createOscillator();
          osc.type = 'sine';
          osc.frequency.setValueAtTime(freq, now);
          osc.frequency.exponentialRampToValueAtTime(24, now + dur);
          const g = this.ctx.createGain();
          g.gain.setValueAtTime(0.0001, now);
          g.gain.linearRampToValueAtTime(gainVal, now + 0.015);
          g.gain.exponentialRampToValueAtTime(0.0001, now + dur);
          osc.connect(g); g.connect(this.master);
          osc.start(now); osc.stop(now + dur + 0.04);

          // Metallic ring overtone
          const m = this.ctx.createOscillator();
          m.type = 'triangle';
          m.frequency.setValueAtTime(340, now);
          m.frequency.exponentialRampToValueAtTime(190, now + 0.25);
          const mg = this.ctx.createGain();
          mg.gain.setValueAtTime(gainVal * 0.22, now);
          mg.gain.exponentialRampToValueAtTime(0.0001, now + 0.28);
          m.connect(mg); mg.connect(this.master);
          m.start(now); m.stop(now + 0.30);
        }
      };

      function enableAudio() {
        audio.init();
        if (audio.ctx && audio.ctx.state === 'suspended') audio.ctx.resume();
        state.sfxEnabled = true;
        document.getElementById('audio-prompt').classList.add('hidden');
        const btn = document.getElementById('btn-sfx');
        btn.classList.add('active');
        btn.textContent = '音效开';
      }

      // =========================================================================
      // 3. RENDERER, SCENE, LIGHTING & PURE MeshBasicMaterial PMREM ENV
      // =========================================================================
      const canvas = document.getElementById('stage');
      const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(window.innerWidth, window.innerHeight);
      renderer.outputEncoding = THREE.sRGBEncoding;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.12;
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0x000104);

      const camera = new THREE.PerspectiveCamera(32, window.innerWidth / window.innerHeight, 0.15, 22000);

      // Pure MeshBasicMaterial envScene for crisp metallic reflections (never ShaderMaterial in PMREM!)
      const pmrem = new THREE.PMREMGenerator(renderer);
      const envScene = new THREE.Scene();
      envScene.background = new THREE.Color(0x02040a);
      const envSun = new THREE.Mesh(new THREE.SphereGeometry(22, 16, 12), new THREE.MeshBasicMaterial({ color: 0xfff8ec }));
      envSun.position.set(160, 88, 95);
      envScene.add(envSun);
      const envMoonBounce = new THREE.Mesh(new THREE.SphereGeometry(95, 20, 14), new THREE.MeshBasicMaterial({ color: 0x4b515c }));
      envMoonBounce.position.set(0, -140, -15);
      envScene.add(envMoonBounce);
      const envEarthBounce = new THREE.Mesh(new THREE.SphereGeometry(28, 16, 12), new THREE.MeshBasicMaterial({ color: 0x2a66b8 }));
      envEarthBounce.position.set(-90, 65, -140);
      envScene.add(envEarthBounce);
      scene.environment = pmrem.fromScene(envScene, 0.04).texture;
      pmrem.dispose();

      // Dramatic raking deep-space sunlight + lunar albedo bounce + subtle Earthshine rim
      const sunDir = new THREE.Vector3(0.76, 0.34, 0.55).normalize();
      const sunLight = new THREE.DirectionalLight(0xfff6e8, 3.9);
      sunLight.position.copy(sunDir).multiplyScalar(320);
      sunLight.castShadow = true;
      sunLight.shadow.mapSize.set(2048, 2048);
      sunLight.shadow.camera.near = 240;
      sunLight.shadow.camera.far = 420;
      sunLight.shadow.camera.left = -28; sunLight.shadow.camera.right = 28;
      sunLight.shadow.camera.top = 28; sunLight.shadow.camera.bottom = -28;
      sunLight.shadow.bias = -0.0004;
      scene.add(sunLight);

      // Cool silver lunar regolith bounce from directly below
      const moonBounce = new THREE.DirectionalLight(0x96abc6, 0.48);
      moonBounce.position.set(-15, -120, 20);
      scene.add(moonBounce);

      // Subtle cool-blue Earthshine edge rim light
      const earthRim = new THREE.DirectionalLight(0x5288d8, 0.42);
      earthRim.position.set(-110, 55, -120);
      scene.add(earthRim);

      scene.add(new THREE.AmbientLight(0x0d1624, 0.10));

      // =========================================================================
      // 4. DEEP STARFIELD + REAL 3K/2K NASA LRO/LOLA MOON + REAL EARTHRISE
      // =========================================================================
      (function buildStars() {
        const count = 4200;
        const pos = new Float32Array(count * 3);
        const col = new Float32Array(count * 3);
        let seed = 203004;
        const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
        for (let i = 0; i < count; i++) {
          const u = rnd() * 2 - 1;
          const th = rnd() * Math.PI * 2;
          const r = 7500 + rnd() * 3500;
          const s = Math.sqrt(1 - u * u);
          pos[i * 3]     = r * s * Math.cos(th);
          pos[i * 3 + 1] = r * u;
          pos[i * 3 + 2] = r * s * Math.sin(th);
          const b = Math.pow(rnd(), 2.2) * 0.85 + 0.15;
          const tint = rnd();
          col[i * 3]     = b * (tint > 0.7 ? 1.0 : 0.85);
          col[i * 3 + 1] = b * 0.92;
          col[i * 3 + 2] = b * (tint < 0.35 ? 1.0 : 0.88);
        }
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
        g.setAttribute('color', new THREE.BufferAttribute(col, 3));
        scene.add(new THREE.Points(g, new THREE.PointsMaterial({
          size: 8.5, vertexColors: true, transparent: true, opacity: 0.9, sizeAttenuation: true, depthWrite: false
        })));
      })();

      const texLoader = new THREE.TextureLoader();
      const moon4kTex  = texLoader.load("__MOON_ALBEDO_URI__");
      const moonNorm4k = texLoader.load("__MOON_NORMAL_URI__");
      const moonDisp2k = texLoader.load("__MOON_DISP_URI__");
      const earthDay1k = texLoader.load("__EARTH_DAY_URI__");
      const earthCld1k = texLoader.load("__EARTH_CLD_URI__");
      [moon4kTex, moonNorm4k, moonDisp2k, earthDay1k, earthCld1k].forEach(t => {
        t.anisotropy = 8;
      });

      // Colossal 200 km Lunar Orbit Moon (NASA LRO Albedo + LOLA Laser-Altimetry Normal & Displacement)
      const moonSunDir = new THREE.Vector3(0.72, 0.26, 0.64).normalize();
      const moonShaderMat = new THREE.ShaderMaterial({
        extensions: { derivatives: true },
        uniforms: {
          uAlbedo: { value: moon4kTex },
          uNormalMap: { value: moonNorm4k },
          uDispMap: { value: moonDisp2k },
          uSunDir: { value: moonSunDir }
        },
        vertexShader: `
          uniform sampler2D uDispMap;
          varying vec2 vUv;
          varying vec3 vNormalW;
          varying vec3 vWorldPos;
          void main() {
            vUv = uv;
            float h = texture2D(uDispMap, uv).r - 0.5;
            vec3 displaced = position + normal * (h * 26.0);
            vec4 wp = modelMatrix * vec4(displaced, 1.0);
            vWorldPos = wp.xyz;
            vNormalW = normalize(mat3(modelMatrix) * normal);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform sampler2D uAlbedo;
          uniform sampler2D uNormalMap;
          uniform vec3 uSunDir;
          varying vec2 vUv;
          varying vec3 vNormalW;
          varying vec3 vWorldPos;

          vec3 perturbNormal(vec3 N, vec3 V, vec2 uv, vec3 mapN) {
            vec3 dp1 = dFdx(V);
            vec3 dp2 = dFdy(V);
            vec2 duv1 = dFdx(uv);
            vec2 duv2 = dFdy(uv);
            vec3 dp2perp = cross(dp2, N);
            vec3 dp1perp = cross(N, dp1);
            vec3 T = dp2perp * duv1.x + dp1perp * duv2.x;
            vec3 B = dp2perp * duv1.y + dp1perp * duv2.y;
            float invmax = inversesqrt(max(dot(T, T), dot(B, B)) + 1e-6);
            mat3 TBN = mat3(T * invmax, B * invmax, N);
            return normalize(TBN * mapN);
          }

          void main() {
            vec3 nMacro = normalize(vNormalW);
            vec3 v = normalize(cameraPosition - vWorldPos);
            vec3 albedo = texture2D(uAlbedo, vUv).rgb;
            vec3 mapN = texture2D(uNormalMap, vUv).xyz * 2.0 - 1.0;
            mapN.xy *= 1.08;
            vec3 nDetail = perturbNormal(nMacro, -vWorldPos, vUv, mapN);

            float ndl = max(dot(nDetail, uSunDir), 0.0);
            float ndlMacro = dot(nMacro, uSunDir);
            float ndv = max(dot(nDetail, v), 0.04);

            float lommel = ndl / (ndl + ndv * 0.62 + 0.04);
            float microShadow = smoothstep(-0.04, 0.16, ndl);
            float terminatorSoft = smoothstep(-0.03, 0.15, ndlMacro);

            vec3 lunarTone = pow(albedo, vec3(1.85)) * vec3(0.96, 0.95, 0.93);
            vec3 lit = lunarTone * lommel * (0.28 + 0.72 * microShadow) * terminatorSoft * 1.92;
            vec3 nightSide = lunarTone * 0.003;
            vec3 col = pow(max(lit + nightSide, vec3(0.0)), vec3(1.0 / 2.2));
            gl_FragColor = vec4(col, 1.0);
          }
        `
      });

      const moonRadius = 1820;
      const moonMesh = new THREE.Mesh(new THREE.SphereGeometry(moonRadius, 224, 168), moonShaderMat);
      moonMesh.position.set(0, -moonRadius - 108, -165);
      moonMesh.rotation.set(0.32, 2.35, -0.14);
      scene.add(moonMesh);

      // Real NASA Earthrise suspended above the lunar limb!
      const earthriseGroup = new THREE.Group();
      earthriseGroup.position.set(-280, 175, -1380);
      scene.add(earthriseGroup);

      const earthriseMat = new THREE.ShaderMaterial({
        uniforms: {
          uDay: { value: earthDay1k },
          uCld: { value: earthCld1k },
          uSunDir: { value: sunDir }
        },
        vertexShader: `
          varying vec2 vUv; varying vec3 vNorm; varying vec3 vWorldPos;
          void main() {
            vUv = uv;
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vWorldPos = wp.xyz;
            vNorm = normalize(mat3(modelMatrix) * normal);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform sampler2D uDay; uniform sampler2D uCld; uniform vec3 uSunDir;
          varying vec2 vUv; varying vec3 vNorm; varying vec3 vWorldPos;
          void main() {
            vec3 n = normalize(vNorm);
            vec3 v = normalize(cameraPosition - vWorldPos);
            float ndl = max(dot(n, uSunDir), 0.0);
            float dayTerm = smoothstep(-0.08, 0.16, dot(n, uSunDir));
            vec3 dayCol = texture2D(uDay, vUv).rgb;
            float cld = texture2D(uCld, vUv).r;
            vec3 surf = mix(dayCol, vec3(0.96, 0.98, 1.0), cld * 0.82);
            float fres = pow(1.0 - max(dot(n, v), 0.0), 3.2);
            vec3 col = surf * (0.04 + 1.15 * ndl) * dayTerm + vec3(0.28, 0.62, 1.0) * fres * (0.2 + 0.8 * dayTerm);
            gl_FragColor = vec4(col, 1.0);
          }
        `
      });
      const earthriseMesh = new THREE.Mesh(new THREE.SphereGeometry(84, 56, 40), earthriseMat);
      earthriseMesh.rotation.y = 2.6;
      earthriseGroup.add(earthriseMesh);

      // =========================================================================
      // 5. SHARED SPACECRAFT MATERIALS & CANVAS DECALS
      // =========================================================================
      function makeHullTex(title, sub, stripeA, stripeB, bg = '#eef1f6') {
        const c = document.createElement('canvas');
        c.width = 1024; c.height = 512;
        const g = c.getContext('2d');
        g.fillStyle = bg;
        g.fillRect(0, 0, 1024, 512);
        // Subtle panel seams
        g.strokeStyle = 'rgba(30, 42, 58, 0.16)';
        g.lineWidth = 2;
        for (let x = 0; x < 1024; x += 128) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 512); g.stroke(); }
        for (let y = 0; y < 512; y += 128) { g.beginPath(); g.moveTo(0, y); g.lineTo(1024, y); g.stroke(); }
        // Heritage red & navy stripes
        g.fillStyle = stripeA; g.fillRect(0, 42, 1024, 18);
        g.fillStyle = stripeB; g.fillRect(0, 72, 1024, 12);
        // Markings
        g.fillStyle = '#182438';
        g.font = '600 40px "PingFang SC", "Helvetica Neue", sans-serif';
        g.fillText(title, 90, 240);
        g.fillText(title, 602, 240);
        g.font = '400 24px "PingFang SC", "Helvetica Neue", sans-serif';
        g.fillStyle = '#334a6e';
        g.fillText(sub, 90, 286);
        g.fillText(sub, 602, 286);
        // Small PRC flag accent
        [280, 792].forEach(fx => {
          g.fillStyle = '#d92323'; g.fillRect(fx, 132, 62, 40);
          g.fillStyle = '#ffd73b'; g.beginPath(); g.arc(fx + 14, 146, 5.5, 0, Math.PI * 2); g.fill();
        });
        const t = new THREE.CanvasTexture(c);
        t.encoding = THREE.sRGBEncoding;
        t.anisotropy = 8;
        return t;
      }

      function makeSolarTex() {
        const c = document.createElement('canvas');
        c.width = 512; c.height = 512;
        const g = c.getContext('2d');
        g.fillStyle = '#0d2244';
        g.fillRect(0, 0, 512, 512);
        g.strokeStyle = 'rgba(130, 195, 255, 0.34)';
        g.lineWidth = 2;
        for (let x = 0; x < 512; x += 32) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 512); g.stroke(); }
        for (let y = 0; y < 512; y += 64) { g.beginPath(); g.moveTo(0, y); g.lineTo(512, y); g.stroke(); }
        g.fillStyle = 'rgba(70, 145, 235, 0.14)';
        for (let y = 0; y < 512; y += 64) g.fillRect(0, y, 512, 30);
        const t = new THREE.CanvasTexture(c);
        t.encoding = THREE.sRGBEncoding;
        t.anisotropy = 8;
        return t;
      }

      function makeFoilTex() {
        const c = document.createElement('canvas');
        c.width = 512; c.height = 512;
        const g = c.getContext('2d');
        g.fillStyle = '#c59b49';
        g.fillRect(0, 0, 512, 512);
        let s = 918273;
        const r = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
        for (let i = 0; i < 650; i++) {
          const x = r() * 512, y = r() * 512, w = 14 + r() * 44, h = 14 + r() * 44;
          const v = r() > 0.5 ? 'rgba(255,232,165,0.22)' : 'rgba(92,62,18,0.22)';
          g.fillStyle = v;
          g.fillRect(x, y, w, h);
        }
        const t = new THREE.CanvasTexture(c);
        t.encoding = THREE.sRGBEncoding;
        return t;
      }

      const solarMat = new THREE.MeshStandardMaterial({ map: makeSolarTex(), roughness: 0.24, metalness: 0.72 });
      const goldFoilMat = new THREE.MeshStandardMaterial({ map: makeFoilTex(), roughness: 0.36, metalness: 0.82 });
      const titaniumMat = new THREE.MeshStandardMaterial({ color: 0xb9c3d1, roughness: 0.28, metalness: 0.88 });
      const darkMetalMat = new THREE.MeshStandardMaterial({ color: 0x262d38, roughness: 0.45, metalness: 0.76 });
      const whiteHullMat = new THREE.MeshStandardMaterial({ color: 0xedf1f7, roughness: 0.34, metalness: 0.22 });
      const heatshieldMat = new THREE.MeshStandardMaterial({ color: 0x2b2726, roughness: 0.78, metalness: 0.12 });

      // =========================================================================
      // 6. HERO CRAFT A: "揽月" (LANYUE) LUNAR LANDER (Oriented along +X docking axis)
      //    Docking port face at local X = +4.65
      // =========================================================================
      const lanyueRoot = new THREE.Group();
      scene.add(lanyueRoot);

      // Build along local +Y then rotate -90 deg around Z so docking port faces +X
      const lanyueBody = new THREE.Group();
      lanyueBody.rotation.z = -Math.PI / 2;
      lanyueRoot.add(lanyueBody);

      // Propulsion stage (aft cylinder)
      const lanyuePropMat = new THREE.MeshStandardMaterial({
        map: makeHullTex('揽月 · LANYUE', '中国载人航天 · CMSA', '#c82626', '#1c3b72'),
        roughness: 0.34, metalness: 0.26
      });
      const lyProp = new THREE.Mesh(new THREE.CylinderGeometry(2.05, 2.12, 2.8, 40), lanyuePropMat);
      lyProp.position.y = -1.6;
      lyProp.castShadow = true; lyProp.receiveShadow = true;
      lanyueBody.add(lyProp);

      // Aft 4 spherical propellant tanks & central main engine bell
      [0, Math.PI/2, Math.PI, Math.PI*1.5].forEach(a => {
        const tk = new THREE.Mesh(new THREE.SphereGeometry(0.62, 20, 14), titaniumMat);
        tk.position.set(Math.cos(a) * 1.15, -3.1, Math.sin(a) * 1.15);
        lanyueBody.add(tk);
      });
      const lyBell = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.85, 1.35, 28, 1, true), darkMetalMat);
      lyBell.position.y = -3.65;
      lanyueBody.add(lyBell);

      // Octagonal gold MLI landing & ascent cabin
      const lyCabin = new THREE.Mesh(new THREE.CylinderGeometry(1.72, 1.98, 2.95, 8), goldFoilMat);
      lyCabin.position.y = 1.3;
      lyCabin.castShadow = true; lyCabin.receiveShadow = true;
      lanyueBody.add(lyCabin);

      // Lanyue cabin triangular crew viewports (light up warmly during Act 4 crew transfer!)
      const lyWindowMat = new THREE.MeshStandardMaterial({
        color: 0x0b1524, emissive: 0xffb85c, emissiveIntensity: 0.08, roughness: 0.12, metalness: 0.85
      });
      [-0.55, 0.55].forEach(wx => {
        const win = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.42, 0.10), lyWindowMat);
        win.position.set(wx, 1.95, 1.72);
        win.rotation.y = wx * 0.32;
        lanyueBody.add(win);
      });

      // Stowed 4 landing legs folded neatly along cabin sides
      [0.4, 1.97, 3.54, 5.11].forEach(a => {
        const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.8, 10), titaniumMat);
        leg.position.set(Math.cos(a) * 2.08, 0.75, Math.sin(a) * 2.08);
        lanyueBody.add(leg);
        const pad = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.42, 0.14, 16), darkMetalMat);
        pad.position.set(Math.cos(a) * 2.14, -0.65, Math.sin(a) * 2.14);
        pad.rotation.z = Math.PI / 2;
        lanyueBody.add(pad);
      });

      // Deployed dual Lanyue solar wings (extending along +/- Z)
      [-1, 1].forEach(side => {
        const strut = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 1.2, 8), titaniumMat);
        strut.rotation.x = Math.PI / 2;
        strut.position.set(0, -1.2, side * 2.5);
        lanyueBody.add(strut);
        const panel = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.06, 6.2), solarMat);
        panel.position.set(0, -1.2, side * 6.1);
        panel.rotation.z = 0.25;
        panel.castShadow = true;
        lanyueBody.add(panel);
      });

      // Lanyue top docking collar & passive petals (at local Y = +2.85 -> +4.25)
      const lyNeck = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 1.45, 0.85, 32), whiteHullMat);
      lyNeck.position.y = 3.15;
      lanyueBody.add(lyNeck);

      const lyDockRing = new THREE.Mesh(new THREE.TorusGeometry(0.84, 0.11, 16, 40), titaniumMat);
      lyDockRing.rotation.x = Math.PI / 2;
      lyDockRing.position.y = 3.68;
      lanyueBody.add(lyDockRing);

      // 3 passive guide petals angled outward
      for (let i = 0; i < 3; i++) {
        const ang = (i * Math.PI * 2) / 3 + Math.PI / 3;
        const petal = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.48, 0.07), titaniumMat);
        petal.position.set(Math.cos(ang) * 0.86, 3.92, Math.sin(ang) * 0.86);
        petal.rotation.y = -ang + Math.PI / 2;
        petal.rotation.x = -0.35;
        lanyueBody.add(petal);
      }

      // Lanyue optical rendezvous target crosshair + docking status LED ring
      const lyLedMat = new THREE.MeshBasicMaterial({ color: 0xf59e0b }); // Amber -> Emerald green on hard lock
      const lyLedRing = new THREE.Mesh(new THREE.TorusGeometry(0.98, 0.032, 10, 36), lyLedMat);
      lyLedRing.rotation.x = Math.PI / 2;
      lyLedRing.position.y = 3.55;
      lanyueBody.add(lyLedRing);

      // Pulsing navigation strobe on Lanyue
      const strobeMat = new THREE.MeshBasicMaterial({ color: 0x66ff99 });
      const lyStrobe = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 10), strobeMat);
      lyStrobe.position.set(1.65, 2.5, 1.35);
      lanyueBody.add(lyStrobe);

      // =========================================================================
      // 7. HERO CRAFT B: "梦舟" (MENGZHOU) CREWED SPACECRAFT (Faces -X toward Lanyue)
      //    Active docking ring at local X = -4.15
      // =========================================================================
      const mengzhouRoot = new THREE.Group();
      scene.add(mengzhouRoot);

      // Build along local +Y then rotate +90 deg around Z so nose faces -X!
      const mzBody = new THREE.Group();
      mzBody.rotation.z = Math.PI / 2;
      mengzhouRoot.add(mzBody);

      // Service Module (aft cylinder with thermal radiators)
      const mzSvcMat = new THREE.MeshStandardMaterial({
        map: makeHullTex('梦舟 · MENGZHOU', '中国载人飞船 · CMSA', '#c82626', '#163569', '#edf1f6'),
        roughness: 0.32, metalness: 0.28
      });
      const mzSvc = new THREE.Mesh(new THREE.CylinderGeometry(2.18, 2.22, 4.2, 44), mzSvcMat);
      mzSvc.position.y = -2.25;
      mzSvc.castShadow = true; mzSvc.receiveShadow = true;
      mzBody.add(mzSvc);

      // Service module aft main orbital engine + radiator collar
      const mzAftRing = new THREE.Mesh(new THREE.CylinderGeometry(2.24, 2.10, 0.55, 36), darkMetalMat);
      mzAftRing.position.y = -4.55;
      mzBody.add(mzAftRing);
      const mzBell = new THREE.Mesh(new THREE.CylinderGeometry(0.30, 0.78, 1.15, 28, 1, true), darkMetalMat);
      mzBell.position.y = -5.3;
      mzBody.add(mzBell);

      // Deployed blue Mengzhou solar wings (extending along +/- Z)
      [-1, 1].forEach(side => {
        const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 1.35, 10), titaniumMat);
        arm.rotation.x = Math.PI / 2;
        arm.position.set(0, -2.5, side * 2.8);
        mzBody.add(arm);
        const wing = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.06, 7.6), solarMat);
        wing.position.set(0, -2.5, side * 7.1);
        wing.rotation.z = -0.22;
        wing.castShadow = true;
        mzBody.add(wing);
      });

      // Conical Crewed Return Capsule (authentic Mengzhou geometry!)
      const mzHeatshield = new THREE.Mesh(new THREE.CylinderGeometry(2.22, 2.14, 0.34, 44), heatshieldMat);
      mzHeatshield.position.y = 0.02;
      mzBody.add(mzHeatshield);

      const mzCapsule = new THREE.Mesh(new THREE.CylinderGeometry(1.12, 2.22, 2.95, 44), whiteHullMat);
      mzCapsule.position.y = 1.65;
      mzCapsule.castShadow = true; mzCapsule.receiveShadow = true;
      mzBody.add(mzCapsule);

      // Red & navy heritage bands around Mengzhou crew capsule
      const mzRedBand = new THREE.Mesh(new THREE.CylinderGeometry(1.76, 1.84, 0.22, 44), new THREE.MeshStandardMaterial({ color: 0xc82626, roughness: 0.35 }));
      mzRedBand.position.y = 1.15;
      mzBody.add(mzRedBand);

      // Mengzhou crew capsule portholes (warm interior cabin glow!)
      const mzWinMat = new THREE.MeshStandardMaterial({
        color: 0x0b1524, emissive: 0xffc670, emissiveIntensity: 0.55, roughness: 0.1, metalness: 0.85
      });
      [0.35, -0.35, Math.PI + 0.35, Math.PI - 0.35].forEach(a => {
        const w = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.08, 20), mzWinMat);
        w.position.set(Math.sin(a) * 1.66, 1.85, Math.cos(a) * 1.66);
        w.rotation.x = Math.PI / 2 - 0.35;
        w.rotation.z = -a;
        mzBody.add(w);
      });

      // Active Androgynous Docking Ring & Capture Petals (at local Y = +3.12 -> +4.10)
      const mzDockGroup = new THREE.Group();
      mzDockGroup.position.y = 3.12;
      mzBody.add(mzDockGroup);

      const mzTunnel = new THREE.Mesh(new THREE.CylinderGeometry(0.86, 1.06, 0.65, 36), titaniumMat);
      mzTunnel.position.y = 0.32;
      mzDockGroup.add(mzTunnel);

      const mzRing = new THREE.Mesh(new THREE.TorusGeometry(0.84, 0.11, 16, 40), titaniumMat);
      mzRing.rotation.x = Math.PI / 2;
      mzRing.position.y = 0.68;
      mzDockGroup.add(mzRing);

      // 3 active capture petals (offset by 60 deg from Lanyue's passive petals so they interleave cleanly!)
      const mzPetals = new THREE.Group();
      mzPetals.position.y = 0.68;
      mzDockGroup.add(mzPetals);
      for (let i = 0; i < 3; i++) {
        const ang = (i * Math.PI * 2) / 3;
        const p = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.48, 0.07), titaniumMat);
        p.position.set(Math.cos(ang) * 0.86, 0.22, Math.sin(ang) * 0.86);
        p.rotation.y = -ang + Math.PI / 2;
        p.rotation.x = -0.35;
        mzPetals.add(p);
      }

      // Mengzhou status LED ring (amber -> emerald green when hard-docked)
      const mzLedMat = new THREE.MeshBasicMaterial({ color: 0xf59e0b });
      const mzLedRing = new THREE.Mesh(new THREE.TorusGeometry(0.96, 0.032, 10, 36), mzLedMat);
      mzLedRing.rotation.x = Math.PI / 2;
      mzLedRing.position.y = 0.56;
      mzDockGroup.add(mzLedRing);

      // Pressurized docking tunnel warm illumination (glows softly during crew transfer)
      const tunnelGlowLight = new THREE.PointLight(0xffcb78, 0.0, 12);
      tunnelGlowLight.position.set(0, 0.8, 0);
      mzDockGroup.add(tunnelGlowLight);

      // Laser optical rendezvous alignment beam (subtle cyan-green lidar guide during Act 2)
      const lidarMat = new THREE.MeshBasicMaterial({
        color: 0x38f8b8, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false
      });
      const lidarBeam = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.045, 1.0, 12, 1, true), lidarMat);
      lidarBeam.rotation.z = Math.PI / 2;
      scene.add(lidarBeam);

      // Cold-Gas RCS Attitude Thruster Cones on Mengzhou (sparkling white-cyan vacuum puffs!)
      const rcsMat = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        uniforms: { uAlpha: { value: 0 } },
        vertexShader: `
          varying vec2 vUv;
          void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
        `,
        fragmentShader: `
          uniform float uAlpha;
          varying vec2 vUv;
          void main() {
            float fade = pow(1.0 - vUv.y, 2.2) * smoothstep(0.0, 0.08, vUv.y);
            vec3 col = mix(vec3(0.95, 0.99, 1.0), vec3(0.55, 0.86, 1.0), vUv.y);
            gl_FragColor = vec4(col * 1.4, fade * uAlpha);
          }
        `
      });
      const rcsPlumes = [];
      [
        { pos: [2.25, -0.5, 0],   rot: [0, 0, -Math.PI/2] },
        { pos: [-2.25, -0.5, 0],  rot: [0, 0, Math.PI/2] },
        { pos: [0, -0.5, 2.25],   rot: [Math.PI/2, 0, 0] },
        { pos: [0, -0.5, -2.25],  rot: [-Math.PI/2, 0, 0] },
        { pos: [1.55, 2.1, 0],    rot: [0, 0, -Math.PI/4] },
        { pos: [-1.55, 2.1, 0],   rot: [0, 0, Math.PI/4] }
      ].forEach(cfg => {
        const g = new THREE.CylinderGeometry(0.04, 0.55, 3.2, 14, 1, true);
        g.translate(0, 1.6, 0);
        const m = new THREE.Mesh(g, rcsMat.clone());
        m.position.set(...cfg.pos);
        m.rotation.set(...cfg.rot);
        mzBody.add(m);
        rcsPlumes.push(m);
      });

      // =========================================================================
      // 8. KINEMATICS: APPROACH -> SOFT CAPTURE -> HARD LOCK -> TRANSFER -> UNDOCK
      // =========================================================================
      // Exact contact distance along X: Lanyue port at +3.72, Mengzhou port at -3.84 -> sum = 7.56
      const DOCK_DIST = 7.64;

      function computeKinematics(t) {
        let gap = 0;         // Separation between docking rings in meters
        let relVel = 0;
        let phase = 'APPROACH';
        let docked = false;
        let locked = false;
        let transferGlow = 0;
        let undockY = 0;
        let rcsBurst = 0;

        if (t < T_CONTACT) {
          const u = smootherstep(t / T_CONTACT);
          // Smooth asymptotic rendezvous closure: 26 m -> 0 m
          gap = 17.5 * Math.pow(1.0 - u, 1.65);
          relVel = -(gap * 0.14 + 0.04);
          phase = gap > 8 ? 'FINAL APPROACH' : (gap > 1.2 ? 'AXIS ALIGNMENT' : 'SOFT CAPTURE');
          // Periodic crisp RCS vernier pulses during approach & braking
          const pulseA = Math.exp(-Math.pow((t - 2.6) / 0.24, 2));
          const pulseB = Math.exp(-Math.pow((t - 7.8) / 0.28, 2));
          const pulseC = Math.exp(-Math.pow((t - 11.4) / 0.22, 2));
          const pulseD = Math.exp(-Math.pow((t - 14.3) / 0.18, 2));
          rcsBurst = Math.max(pulseA, pulseB, pulseC, pulseD);
        } else if (t < T_UNDOCK_SEP) {
          docked = true;
          // Tiny spring compression rebound right at contact (15.3 - 16.5s)
          const dtC = t - T_CONTACT;
          const spring = Math.exp(-dtC * 3.8) * Math.sin(dtC * 12.0) * 0.09;
          gap = Math.max(-0.04, spring);
          relVel = 0;
          locked = t >= T_HARD_LOCK;
          phase = locked ? (t >= T_TRANSFER ? 'CREW TRANSFER (2)' : 'HARD DOCK LOCKED') : 'CAPTURE LATCHING';
          if (t >= T_TRANSFER) {
            transferGlow = smootherstep((t - T_TRANSFER) / 2.2) * (1.0 - smootherstep((t - 23.4) / 1.4));
          }
        } else {
          // Undocking: Lanyue backs away cleanly & drops gently toward the Moon below!
          const u = smootherstep((t - T_UNDOCK_SEP) / (DURATION - T_UNDOCK_SEP));
          gap = 0.08 + u * u * 11.5;
          undockY = -u * u * 3.8;
          relVel = 0.18 + u * 0.65;
          phase = 'UNDOCK · DESCENT PREP';
          rcsBurst = Math.exp(-Math.pow((t - (T_UNDOCK_SEP + 0.45)) / 0.30, 2)) * 0.85;
        }

        // Lanyue stays centered near origin (slight orbital drift), Mengzhou closes along +X -> 0
        const lyX = -DOCK_DIST * 0.5 - (t > T_UNDOCK_SEP ? gap * 0.45 : 0);
        const mzX =  DOCK_DIST * 0.5 + (t > T_UNDOCK_SEP ? gap * 0.55 : gap);

        lanyueRoot.position.set(lyX, undockY, 0);
        mengzhouRoot.position.set(mzX, 0, 0);

        // Gentle micro-attitude alignment before contact
        const alignWobble = t < T_CONTACT ? Math.pow(1 - t / T_CONTACT, 2) * 0.045 : 0;
        mengzhouRoot.rotation.set(
          Math.sin(t * 0.7) * alignWobble,
          Math.cos(t * 0.5) * alignWobble * 0.6,
          Math.sin(t * 0.9) * alignWobble * 0.4
        );
        lanyueRoot.rotation.set(0, 0, t > T_UNDOCK_SEP ? -undockY * 0.025 : 0);

        // Active capture petal lock rotation at hard dock
        const lockU = t >= T_CONTACT ? smootherstep((t - T_CONTACT) / (T_HARD_LOCK - T_CONTACT)) : 0;
        mzPetals.rotation.y = lockU * 0.18;

        // Docking status LEDs: amber -> pulsing -> solid emerald green
        const ledColor = locked ? 0x34d399 : (docked ? 0xfbbf24 : 0xf59e0b);
        lyLedMat.color.setHex(ledColor);
        mzLedMat.color.setHex(ledColor);

        // Navigation strobe pulse
        const strobeOn = (t % 1.4) < 0.14;
        strobeMat.color.setHex(strobeOn ? 0x88ffbb : 0x123822);

        // Crew transfer warm cabin illumination
        lyWindowMat.emissiveIntensity = 0.10 + transferGlow * 1.45;
        mzWinMat.emissiveIntensity = 0.55 + transferGlow * 0.85;
        tunnelGlowLight.intensity = transferGlow * 2.8;

        // Laser lidar guide beam visible during Act 2 approach
        if (t > 4.5 && t < T_CONTACT - 0.15 && gap > 0.25) {
          const lyPortX = lyX + 3.72;
          const mzPortX = mzX - 3.84;
          const len = Math.max(0.1, mzPortX - lyPortX);
          lidarBeam.scale.set(1, len, 1);
          lidarBeam.position.set((lyPortX + mzPortX) * 0.5, 0, 0);
          lidarMat.opacity = 0.42 * smootherstep((t - 4.5) / 1.5) * Math.min(1, gap / 1.2);
        } else {
          lidarMat.opacity = 0;
        }

        // RCS thruster plumes
        rcsPlumes.forEach((m, idx) => {
          const active = (idx % 2 === 0) ? rcsBurst : rcsBurst * 0.65;
          m.material.uniforms.uAlpha.value = active * 0.88;
        });

        // Slow majestic lunar orbital rotation beneath the spacecraft
        moonMesh.rotation.y = 2.35 + t * 0.0028;

        // Trigger one-shot sound effects during forward playback
        if (state.isPlaying) {
          if (t >= T_CONTACT && !state.contactFired) { state.contactFired = true; audio.hullThump(62, 0.72, 0.58); }
          if (t >= T_HARD_LOCK && !state.lockFired) { state.lockFired = true; audio.hullThump(128, 0.32, 0.36); }
          if (t >= T_UNDOCK_SEP && !state.undockFired) { state.undockFired = true; audio.hullThump(92, 0.42, 0.40); audio.rcsPuff(0.45, 0.16); }
          if (t < T_CONTACT - 1) { state.contactFired = false; state.lockFired = false; state.undockFired = false; }
          if (rcsBurst > 0.75 && Math.random() < 0.08) audio.rcsPuff(0.18, 0.10);
        }

        return { gap, relVel, phase, docked, locked, lyX, mzX };
      }

      // =========================================================================
      // 9. CRITICALLY-DAMPED IMAX CINEMA CAMERA (5-ACT SHOT LANGUAGE)
      // =========================================================================
      const camGimbal = {
        pos: new THREE.Vector3(),
        look: new THREE.Vector3(),
        fov: 28,
        roll: 0,
        lastT: -1,
        lastMode: '',
        initialized: false
      };
      const _tPos = new THREE.Vector3();
      const _tLook = new THREE.Vector3();
      const cutFader = document.getElementById('cut-fader');

      function updateCamera(t, k) {
        let mode = state.cameraMode;
        if (mode === 'auto') {
          if (t < T_APPROACH) mode = 'reveal';
          else if (t < T_MACRO) mode = 'approach';
          else if (t < T_TRANSFER) mode = 'macro';
          else if (t < T_UNDOCK_CUT) mode = 'transfer';
          else mode = 'undock';
        }

        // Cinema fade-in / brief dip-to-black on macro cut / closing fade-out
        let fade = 0;
        if (state.cameraMode === 'auto') {
          if (t < 0.85) fade = 1.0 - smootherstep(t / 0.85);
          else if (Math.abs(t - T_MACRO) < 0.28) fade = 1.0 - Math.abs(t - T_MACRO) / 0.28;
          else if (t > DURATION - 0.9) fade = smootherstep((t - (DURATION - 0.9)) / 0.9);
        }
        cutFader.style.opacity = THREE.MathUtils.clamp(fade, 0, 1).toFixed(3);

        let targetFov = 32;
        let targetRoll = 0;
        let stiffness = 4.6;

        // Subtle hull shock micro-shake right at docking contact!
        const shock = (t >= T_CONTACT && t < T_CONTACT + 0.65)
          ? Math.exp(-(t - T_CONTACT) * 7.5) * Math.sin((t - T_CONTACT) * 58.0) * 0.14
          : 0;

        if (mode === 'reveal') {
          // ACT 1 (0-6.2s): Hero IMAX Wide-Telephoto Reveal — Both craft framed over colossal NASA Moon & Earthrise!
          const p = smootherstep(t / T_APPROACH);
          _tPos.set(-14.0 + p * 8.5, 9.8 - p * 2.4, 33.5 - p * 4.5);
          _tLook.set(2.8 - p * 1.6, -1.6 + p * 0.6, -1.0);
          targetFov = 34 - p * 3.0;
          targetRoll = -0.022 + p * 0.016;
          stiffness = 3.8;
        } else if (mode === 'approach') {
          // ACT 2 (6.2-13.0s): High-3/4 Interstellar Sweeping Dolly — Zero wing occlusion, laser guide beam & colossal Moon below!
          const p = smootherstep((t - T_APPROACH) / (T_MACRO - T_APPROACH));
          const midX = (k.lyX + k.mzX) * 0.5;
          const ang = 1.15 + p * 0.68;
          const dist = 24.5 - p * 6.5;
          _tPos.set(midX + Math.cos(ang) * dist, 7.6 - p * 3.2, Math.sin(ang) * dist);
          _tLook.set(midX, -0.6, 0);
          targetFov = 33 - p * 4.5;
          targetRoll = 0.026 * Math.sin(p * Math.PI);
          stiffness = 4.2;
        } else if (mode === 'macro') {
          // ACT 3 (13.0-19.2s): 85mm Macro Telephoto on Interleaving Petals & Emerald Lock with Lunar Horizon below!
          const p = smootherstep((t - T_MACRO) / (T_TRANSFER - T_MACRO));
          const dockX = (k.lyX + 3.72 + k.mzX - 3.84) * 0.5;
          _tPos.set(dockX + 3.8 - p * 7.2, 3.2 - p * 1.0 + shock, 12.6 - p * 1.6);
          _tLook.set(dockX, -0.35 + shock * 0.5, 0);
          targetFov = 27.5;
          targetRoll = -0.018 + p * 0.036;
          stiffness = 5.5;
        } else if (mode === 'transfer') {
          // ACT 4 (19.2-24.4s): Hero Orbital Sweep along the Mated Mengzhou-Lanyue Stack as Crew Transfer!
          const p = smootherstep((t - T_TRANSFER) / (T_UNDOCK_CUT - T_TRANSFER));
          const ang = 2.05 - p * 1.25;
          const dist = 16.5 + p * 7.5;
          _tPos.set(Math.cos(ang) * dist, 3.8 + p * 3.4, Math.sin(ang) * dist);
          _tLook.set(0.2, 0.2, 0);
          targetFov = 34 + p * 3.5;
          targetRoll = -0.02 * Math.sin(p * Math.PI);
          stiffness = 4.0;
        } else if (mode === 'undock') {
          // ACT 5 (24.4-30.0s): Grand IMAX Crane Pull-Back — Lanyue Separates & Descends Toward the Moon!
          const p = smootherstep((t - T_UNDOCK_CUT) / (DURATION - T_UNDOCK_CUT));
          _tPos.set(-4.0 + p * 14.0, 5.8 + p * 6.5, 22.0 + p * 15.0);
          _tLook.set(k.lyX * 0.55, lanyueRoot.position.y * 0.5 - 0.8, 0);
          targetFov = 36 + p * 4.0;
          targetRoll = 0.018 * p;
          stiffness = 3.6;
        } else {
          // Free orbit camera
          targetFov = 38;
          _tPos.set(
            Math.cos(state.orbitPitch) * Math.cos(state.orbitYaw) * state.orbitDist,
            Math.sin(state.orbitPitch) * state.orbitDist,
            Math.cos(state.orbitPitch) * Math.sin(state.orbitYaw) * state.orbitDist
          );
          _tLook.set(0, 0, 0);
          stiffness = 12.0;
        }

        const dt = t - camGimbal.lastT;
        const isCut = !camGimbal.initialized || mode !== camGimbal.lastMode || dt < 0 || dt > 0.25;
        if (isCut) {
          camGimbal.pos.copy(_tPos);
          camGimbal.look.copy(_tLook);
          camGimbal.fov = targetFov;
          camGimbal.roll = targetRoll;
          camGimbal.initialized = true;
        } else {
          const alpha = 1.0 - Math.exp(-Math.max(dt, 0.008) * stiffness);
          camGimbal.pos.lerp(_tPos, alpha);
          camGimbal.look.lerp(_tLook, alpha);
          camGimbal.fov = THREE.MathUtils.lerp(camGimbal.fov, targetFov, alpha);
          camGimbal.roll = THREE.MathUtils.lerp(camGimbal.roll, targetRoll, alpha);
        }
        camGimbal.lastT = t;
        camGimbal.lastMode = mode;

        camera.fov = camGimbal.fov;
        camera.position.copy(camGimbal.pos);
        camera.lookAt(camGimbal.look);
        if (Math.abs(camGimbal.roll) > 0.0005) camera.rotateZ(camGimbal.roll);
        camera.updateProjectionMatrix();
      }

      // =========================================================================
      // 10. UI, SUBTITLES & INTERACTIVE CONTROLS
      // =========================================================================
      const elRange = document.getElementById('tel-range');
      const elVel = document.getElementById('tel-vel');
      const elPhase = document.getElementById('tel-phase');
      const elBeatTag = document.getElementById('beat-tag');
      const elBeatText = document.getElementById('beat-text');
      const elTitleOverlay = document.getElementById('film-title-overlay');
      const elScrubber = document.getElementById('scrubber');
      const elTimeReadout = document.getElementById('time-readout');
      const btnPlay = document.getElementById('btn-play');
      const btnRestart = document.getElementById('btn-restart');
      const btnAspect = document.getElementById('btn-aspect');
      const btnHud = document.getElementById('btn-hud');
      const btnSfx = document.getElementById('btn-sfx');
      const orbitHint = document.getElementById('orbit-hint');

      function updateUI(t, k) {
        elRange.textContent = `${Math.max(0, k.gap).toFixed(2)} m`;
        elVel.textContent = `${k.relVel >= 0 ? '+' : ''}${k.relVel.toFixed(2)} m/s`;
        elPhase.textContent = k.phase;
        elPhase.classList.toggle('locked', k.locked);

        let titleOp = 0;
        if (t >= 0.9 && t < 5.4) {
          titleOp = Math.sin(((t - 0.9) / 4.5) * Math.PI);
          elBeatTag.textContent = 'LUNAR ORBIT // 200 KM · 380,000 KM FROM EARTH';
          elBeatText.textContent = '银辉双影 · “梦舟”与“揽月”环月交会';
        } else if (t >= 7.0 && t < 11.8) {
          titleOp = Math.sin(((t - 7.0) / 4.8) * Math.PI);
          elBeatTag.textContent = 'OPTICAL RENDEZVOUS // LASER AXIS ALIGNMENT';
          elBeatText.textContent = '激光导引 · 毫米级轴线精准逼近';
        } else if (t >= 14.6 && t < 18.7) {
          titleOp = Math.sin(((t - 14.6) / 4.1) * Math.PI);
          elBeatTag.textContent = t >= T_HARD_LOCK ? 'HARD CAPTURE // RIGID LOCK CONFIRMED' : 'SOFT CAPTURE // DOCKING CONTACT';
          elBeatText.textContent = t >= T_HARD_LOCK ? '刚性锁紧 · 环月太空之吻圆满达成' : '对接机构捕获 · 38 万公里外精准牵手';
        } else if (t >= 19.8 && t < 23.8) {
          titleOp = Math.sin(((t - 19.8) / 4.0) * Math.PI);
          elBeatTag.textContent = 'CREW TRANSFER // 2 TAIKONAUTS ENTER LANYUE';
          elBeatText.textContent = '两名航天员进驻“揽月” · 准备月面降落';
        } else if (t >= 25.2 && t < 29.1) {
          titleOp = Math.sin(((t - 25.2) / 3.9) * Math.PI);
          elBeatTag.textContent = 'UNDOCKING // POWERED DESCENT INITIATION';
          elBeatText.textContent = '组合体解锁分离 · 奔赴静海月面';
        }
        elTitleOverlay.style.opacity = titleOp.toFixed(3);
        elScrubber.value = t.toFixed(2);
        elTimeReadout.textContent = `${t.toFixed(1).padStart(4, '0')} / ${DURATION.toFixed(1)}s`;
      }

      function updateScene(t) {
        const k = computeKinematics(t);
        updateCamera(t, k);
        updateUI(t, k);
      }

      document.getElementById('audio-prompt').addEventListener('click', enableAudio);
      btnSfx.addEventListener('click', () => {
        if (!state.sfxEnabled) enableAudio();
        else {
          state.sfxEnabled = false;
          btnSfx.classList.remove('active');
          btnSfx.textContent = '音效';
        }
      });

      btnPlay.addEventListener('click', () => {
        if (state.time >= DURATION) state.time = 0;
        state.isPlaying = !state.isPlaying;
        btnPlay.textContent = state.isPlaying ? '暂停' : '播放';
        document.body.classList.toggle('paused', !state.isPlaying);
      });

      btnRestart.addEventListener('click', () => {
        state.time = 0;
        state.isPlaying = true;
        state.contactFired = false; state.lockFired = false; state.undockFired = false;
        btnPlay.textContent = '暂停';
        document.body.classList.remove('paused');
        updateScene(0);
      });

      elScrubber.addEventListener('input', (e) => {
        state.time = parseFloat(e.target.value);
        updateScene(state.time);
      });

      let hintTimer = null;
      document.querySelectorAll('#camera-group .ctrl-btn').forEach(btn => {
        btn.addEventListener('click', () => {
          state.cameraMode = btn.getAttribute('data-cam');
          document.querySelectorAll('#camera-group .ctrl-btn').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          if (state.cameraMode === 'orbit') {
            orbitHint.classList.add('visible');
            clearTimeout(hintTimer);
            hintTimer = setTimeout(() => orbitHint.classList.remove('visible'), 2200);
          } else {
            orbitHint.classList.remove('visible');
          }
          updateScene(state.time);
        });
      });

      btnAspect.addEventListener('click', () => {
        state.cinemaWide = !state.cinemaWide;
        document.body.classList.toggle('cinema-wide', state.cinemaWide);
        btnAspect.classList.toggle('active', state.cinemaWide);
        btnAspect.textContent = state.cinemaWide ? '2.39:1' : '16:9';
      });

      btnHud.addEventListener('click', () => {
        state.hudVisible = !state.hudVisible;
        document.body.classList.toggle('hud-hidden', !state.hudVisible);
        btnHud.classList.toggle('active', state.hudVisible);
      });

      renderer.domElement.addEventListener('pointerdown', (e) => {
        if (state.cameraMode !== 'orbit') return;
        state.isDragging = true; state.lastX = e.clientX; state.lastY = e.clientY;
      });
      window.addEventListener('pointermove', (e) => {
        if (!state.isDragging || state.cameraMode !== 'orbit') return;
        state.orbitYaw -= (e.clientX - state.lastX) * 0.0055;
        state.orbitPitch = THREE.MathUtils.clamp(state.orbitPitch + (e.clientY - state.lastY) * 0.0045, -1.1, 1.1);
        state.lastX = e.clientX; state.lastY = e.clientY;
        if (!state.isPlaying) updateScene(state.time);
      });
      window.addEventListener('pointerup', () => { state.isDragging = false; });
      renderer.domElement.addEventListener('wheel', (e) => {
        if (state.cameraMode !== 'orbit') return;
        state.orbitDist = THREE.MathUtils.clamp(state.orbitDist + e.deltaY * 0.04, 10, 68);
        if (!state.isPlaying) updateScene(state.time);
      }, { passive: true });

      window.addEventListener('keydown', (e) => {
        if (e.code === 'Space') { e.preventDefault(); btnPlay.click(); }
        else if (e.key === 'r' || e.key === 'R') btnRestart.click();
        else if (e.key === 'h' || e.key === 'H') btnHud.click();
      });

      window.addEventListener('resize', () => {
        camera.aspect = window.innerWidth / window.innerHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
      });

      window.__renderFrame = function (timeSec) {
        state.isPlaying = false;
        state.time = THREE.MathUtils.clamp(timeSec, 0, DURATION);
        updateScene(state.time);
        renderer.render(scene, camera);
      };

      let lastTs = performance.now();
      function animate(now) {
        requestAnimationFrame(animate);
        const dt = Math.min((now - lastTs) / 1000, 0.05);
        lastTs = now;
        if (state.isPlaying) {
          state.time += dt;
          if (state.time >= DURATION) state.time = 0;
        }
        updateScene(state.time);
        renderer.render(scene, camera);
      }

      updateScene(0);
      requestAnimationFrame(animate);
    })();
  </script>
</body>
</html>
"""

html = (html
    .replace("__MOON_ALBEDO_URI__", moon_albedo_uri)
    .replace("__MOON_NORMAL_URI__", moon_normal_uri)
    .replace("__MOON_DISP_URI__",   moon_disp_uri)
    .replace("__EARTH_DAY_URI__",   earth_day_uri)
    .replace("__EARTH_CLD_URI__",   earth_cld_uri)
)

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Wrote {OUT}: {os.path.getsize(OUT)/1024/1024:.2f} MB")
