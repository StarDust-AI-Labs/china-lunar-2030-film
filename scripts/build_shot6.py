import os
import base64
from io import BytesIO
from PIL import Image

OUT = "artifacts/file_generation/ttl=63d/output"
INTER = "artifacts/file_generation/ttl=63d/intermediate"

def to_webp_b64(img_path, max_w=None, quality=78):
    im = Image.open(img_path)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGB")
    if max_w and im.width > max_w:
        new_h = int(round(im.height * (max_w / im.width)))
        im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
    buf = BytesIO()
    im.save(buf, format="WEBP", quality=quality, method=5)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

# Identical WebP params so full-mission reel deduplicates 100% by SHA1!
moon_albedo_uri = to_webp_b64(f"{INTER}/moon_tex_4k/moon_albedo_4k.jpg",   3072, 78)
moon_normal_uri = to_webp_b64(f"{INTER}/moon_tex_4k/moon_normal_4k.jpg",   2048, 78)
moon_disp_uri   = to_webp_b64(f"{INTER}/moon_tex_4k/moon_disp_2k.jpg",     1536, 78)
earth_day_uri   = to_webp_b64(f"{INTER}/earth_tex_4k/earth_day_4k.jpg",    2048, 80)
earth_cld_uri   = to_webp_b64(f"{INTER}/earth_tex_4k/earth_clouds_4k.jpg", 2048, 76)
moon_alb_1k     = to_webp_b64(f"{INTER}/moon_tex_4k/moon_albedo_4k.jpg",   1024, 78)

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>2030 中国载人登月 · 镜头六：月面起飞 · 二次对接 · 凯旋返回地球</title>
  <style>
    :root {{
      --bg: #000000;
      --ink: #eef2f7;
      --muted: #8a9bb2;
      --accent: #e5b870;
      --green: #4ade80;
      --bar-h: 9.2vh;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 100%; height: 100%; overflow: hidden;
      background: #000; color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", "Noto Sans SC", sans-serif;
      -webkit-font-smoothing: antialiased; user-select: none;
    }}
    #stage {{ position: fixed; inset: 0; width: 100%; height: 100%; }}
    canvas {{ display: block; width: 100%; height: 100%; }}

    .letterbox {{
      position: fixed; left: 0; right: 0; height: var(--bar-h);
      background: #000; z-index: 12; pointer-events: none;
      transition: height 0.45s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    .letterbox.top {{ top: 0; }}
    .letterbox.bottom {{ bottom: 0; }}
    body:not(.cinema-wide) .letterbox {{ height: 0; }}

    #cut-fader {{
      position: fixed; inset: 0; background: #000;
      z-index: 11; pointer-events: none; opacity: 1;
    }}

    #cinema-brand {{
      position: fixed; top: calc(var(--bar-h) + 16px); left: 26px;
      z-index: 14; pointer-events: none;
      font-size: 10px; letter-spacing: 0.24em; text-transform: uppercase;
      color: rgba(255,255,255,0.44);
      display: flex; align-items: center; gap: 10px;
      transition: top 0.45s ease;
    }}
    #cinema-brand::before {{
      content: ""; width: 22px; height: 1px; background: rgba(255,255,255,0.34);
    }}
    body:not(.cinema-wide) #cinema-brand {{ top: 18px; }}

    #audio-prompt {{
      position: fixed; top: calc(var(--bar-h) + 14px); right: 24px;
      z-index: 25; padding: 6px 14px; border-radius: 999px;
      background: rgba(10, 14, 22, 0.78);
      border: 1px solid rgba(229, 184, 112, 0.5);
      backdrop-filter: blur(12px);
      color: #f6e1be; font-size: 11px; letter-spacing: 0.06em;
      cursor: pointer; transition: opacity 0.35s ease, transform 0.2s ease;
    }}
    #audio-prompt:hover {{ transform: scale(1.03); }}
    #audio-prompt.hidden {{ opacity: 0; pointer-events: none; }}

    #telemetry-bar {{
      position: fixed; top: calc(var(--bar-h) + 14px); right: 26px;
      z-index: 14; pointer-events: none;
      display: flex; gap: 18px; padding: 7px 14px; border-radius: 999px;
      background: rgba(8, 12, 20, 0.56);
      border: 1px solid rgba(255,255,255,0.11);
      backdrop-filter: blur(10px);
      transition: opacity 0.35s ease;
    }}
    body.hud-hidden #telemetry-bar {{ opacity: 0; }}
    .tel-item {{ display: flex; flex-direction: column; gap: 2px; }}
    .tel-k {{ font-size: 9px; letter-spacing: 0.14em; color: var(--muted); text-transform: uppercase; }}
    .tel-v {{ font-size: 12px; font-weight: 500; font-variant-numeric: tabular-nums; color: #f6f8fc; }}
    .tel-v.ok {{ color: var(--green); }}

    .film-title-overlay {{
      position: fixed; left: 50%; bottom: calc(var(--bar-h) + 46px);
      transform: translateX(-50%); z-index: 15; pointer-events: none;
      text-align: center; opacity: 0;
      padding: 10px 26px 12px; border-radius: 999px;
      background: radial-gradient(ellipse at center, rgba(4, 8, 16, 0.56) 0%, rgba(4, 8, 16, 0.20) 62%, rgba(4, 8, 16, 0) 100%);
      transition: bottom 0.45s ease;
    }}
    body:not(.cinema-wide) .film-title-overlay {{ bottom: 68px; }}
    .film-kicker {{
      font-size: 10px; letter-spacing: 0.32em; text-transform: uppercase;
      color: var(--accent); margin-bottom: 5px;
      text-shadow: 0 1px 10px rgba(0,0,0,0.95), 0 0 22px rgba(0,0,0,0.85);
    }}
    .film-heading {{
      font-size: clamp(16px, 2.2vw, 24px); font-weight: 300; letter-spacing: 0.22em;
      color: rgba(255,255,255,0.96); white-space: nowrap;
      text-shadow: 0 2px 14px rgba(0,0,0,0.98), 0 0 28px rgba(0,0,0,0.9);
    }}

    #director-dock {{
      position: fixed; left: 50%; bottom: 10px; transform: translateX(-50%);
      z-index: 30; display: flex; align-items: center; gap: 6px;
      padding: 6px 14px; border-radius: 999px;
      background: rgba(8, 10, 16, 0.76);
      border: 1px solid rgba(255,255,255,0.14);
      backdrop-filter: blur(14px);
      opacity: 0.34; transition: opacity 0.28s ease;
      max-width: calc(100vw - 24px); overflow-x: auto;
    }}
    #director-dock:hover, body.paused #director-dock {{ opacity: 1; }}
    .ctrl-btn {{
      appearance: none; border: 1px solid transparent; background: transparent;
      color: rgba(235, 240, 248, 0.85); font-size: 11px; letter-spacing: 0.04em;
      padding: 4px 9px; border-radius: 999px; cursor: pointer; white-space: nowrap;
      transition: all 0.18s ease;
    }}
    .ctrl-btn:hover {{ background: rgba(255,255,255,0.12); color: #fff; }}
    .ctrl-btn.active {{
      background: rgba(229, 184, 112, 0.22);
      border-color: rgba(229, 184, 112, 0.56); color: #f8e3be;
    }}
    .ctrl-btn.primary {{ background: rgba(255,255,255,0.14); color: #fff; font-weight: 500; }}
    .dock-sep {{ width: 1px; height: 14px; background: rgba(255,255,255,0.16); flex-shrink: 0; }}
    #scrubber {{ width: 110px; accent-color: var(--accent); cursor: pointer; }}
    #time-readout {{ font-size: 10px; color: var(--muted); font-variant-numeric: tabular-nums; min-width: 66px; text-align: center; }}
  </style>
</head>
<body class="cinema-wide hud-hidden">
  <div id="stage"></div>
  <div class="letterbox top"></div>
  <div class="letterbox bottom"></div>
  <div id="cut-fader"></div>

  <div id="cinema-brand">SHOT 06 // LUNAR ASCENT · SECOND DOCKING · EARTH REENTRY &amp; HOME</div>
  <button id="audio-prompt" type="button">🔊 点击开启月面起飞与再入大气层音效</button>

  <div id="telemetry-bar">
    <div class="tel-item"><span class="tel-k">MISSION PHASE</span><span class="tel-v" id="tel-phase">LUNAR LIFTOFF</span></div>
    <div class="tel-item"><span class="tel-k">VELOCITY</span><span class="tel-v" id="tel-vel">1.68 km/s</span></div>
    <div class="tel-item"><span class="tel-k">CREW STATUS</span><span class="tel-v ok" id="tel-status">NOMINAL</span></div>
  </div>

  <div class="film-title-overlay" id="film-title-overlay">
    <div class="film-kicker" id="beat-tag">LUNAR ASCENT // LIFTOFF</div>
    <div class="film-heading" id="beat-text">月面点火起飞 · 重返环月轨道</div>
  </div>

  <div id="director-dock">
    <button class="ctrl-btn primary" id="btn-play" type="button">暂停</button>
    <button class="ctrl-btn" id="btn-restart" type="button">重播</button>
    <input type="range" id="scrubber" min="0" max="34" step="0.02" value="0" aria-label="时间轴" />
    <span id="time-readout">00.0 / 34.0s</span>
    <span class="dock-sep"></span>
    <div id="camera-group" style="display:flex;gap:4px;">
      <button class="ctrl-btn active" data-cam="auto" type="button">导演剪辑</button>
      <button class="ctrl-btn" data-cam="ascent" type="button">月面起飞</button>
      <button class="ctrl-btn" data-cam="redock" type="button">二次对接</button>
      <button class="ctrl-btn" data-cam="reentry" type="button">烈焰再入</button>
      <button class="ctrl-btn" data-cam="chute" type="button">主伞凯旋</button>
    </div>
    <span class="dock-sep"></span>
    <button class="ctrl-btn active" id="btn-aspect" type="button">2.39:1</button>
    <button class="ctrl-btn" id="btn-hud" type="button">遥测</button>
    <button class="ctrl-btn" id="btn-sfx" type="button">音效</button>
  </div>

  <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"></script>
  <script>
    (function () {{
      'use strict';
      const DURATION   = 34.0;
      const T_REDOCK   = 10.2;  // Cut to Act 2: Lunar Orbit Second Docking & TEI burn
      const T_REENTRY  = 19.6;  // Cut to Act 3: 11.2 km/s Hypersonic Plasma Reentry over real Earth
      const T_CHUTE    = 26.8;  // Cut to Act 4: Triple Red-White Main Parachutes over golden steppe

      const state = {{
        time: 0, isPlaying: true, cameraMode: 'auto',
        cinemaWide: true, hudVisible: false, sfxEnabled: false, audioEnabled: false
      }};

      // =========================================================================
      // 1. PROCEDURAL FINALE SFX (LUNAR LIFTOFF + PLASMA ROAR + CHUTE WIND)
      // =========================================================================
      const audio = {{
        ctx: null, master: null, roarGain: null, lp: null,
        init() {{
          if (this.ctx) return;
          const AC = window.AudioContext || window.webkitAudioContext;
          if (!AC) return;
          this.ctx = new AC();
          this.master = this.ctx.createGain();
          this.master.gain.value = 0.0;
          this.master.connect(this.ctx.destination);
          const buf = this.ctx.createBuffer(1, this.ctx.sampleRate * 2, this.ctx.sampleRate);
          const d = buf.getChannelData(0);
          let b0 = 0;
          for (let i = 0; i < d.length; i++) {{ b0 = 0.94 * b0 + (Math.random() * 2 - 1) * 0.06; d[i] = b0 * 2.2; }}
          const src = this.ctx.createBufferSource();
          src.buffer = buf; src.loop = true;
          this.lp = this.ctx.createBiquadFilter();
          this.lp.type = 'lowpass'; this.lp.frequency.value = 320;
          this.roarGain = this.ctx.createGain();
          this.roarGain.gain.value = 0.0;
          src.connect(this.lp); this.lp.connect(this.roarGain); this.roarGain.connect(this.master);
          src.start();
        }},
        update(intensity, freq) {{
          if (!this.ctx) return;
          const now = this.ctx.currentTime;
          this.master.gain.setTargetAtTime(state.sfxEnabled ? 0.55 : 0.0, now, 0.08);
          this.roarGain.gain.setTargetAtTime(intensity * 0.6, now, 0.06);
          this.lp.frequency.setTargetAtTime(freq, now, 0.08);
        }}
      }};

      function enableAudio() {{
        audio.init();
        if (audio.ctx && audio.ctx.state === 'suspended') audio.ctx.resume();
        state.sfxEnabled = true; state.audioEnabled = true;
        document.getElementById('audio-prompt').classList.add('hidden');
        const btn = document.getElementById('btn-sfx');
        if (btn) {{ btn.classList.add('active'); btn.textContent = '音效开'; }}
      }}
      window.enableAudio = enableAudio;

      // =========================================================================
      // 2. THREE.JS RENDERER, LIGHTING & SHARED WEBP PLANETARY TEXTURES
      // =========================================================================
      const container = document.getElementById('stage');
      const renderer = new THREE.WebGLRenderer({{ antialias: true, powerPreference: 'high-performance' }});
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.setSize(window.innerWidth, window.innerHeight);
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.12;
      renderer.outputEncoding = THREE.sRGBEncoding;
      container.appendChild(renderer.domElement);

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0x000000);
      const camera = new THREE.PerspectiveCamera(36, window.innerWidth / window.innerHeight, 0.1, 22000);

      // Pure MeshBasicMaterial environment map
      const pmrem = new THREE.PMREMGenerator(renderer);
      const envScene = new THREE.Scene();
      envScene.background = new THREE.Color(0x06080e);
      const envSun = new THREE.Mesh(new THREE.SphereGeometry(28, 16, 12), new THREE.MeshBasicMaterial({{ color: 0xffffff }}));
      envSun.position.set(160, 80, 100); envScene.add(envSun);
      scene.environment = pmrem.fromScene(envScene, 0.04).texture;
      pmrem.dispose();

      const sunDir = new THREE.Vector3(0.78, 0.34, 0.52).normalize();
      const sunLight = new THREE.DirectionalLight(0xfff8ec, 2.3);
      sunLight.position.copy(sunDir).multiplyScalar(600);
      scene.add(sunLight);
      scene.add(new THREE.AmbientLight(0x222836, 0.42));

      const texLoader = new THREE.TextureLoader();
      const moon4kTex  = texLoader.load("{moon_albedo_uri}");
      const moonNorm4k = texLoader.load("{moon_normal_uri}");
      const moonDisp2k = texLoader.load("{moon_disp_uri}");
      const earthDay1k = texLoader.load("{earth_day_uri}");
      const earthCld1k = texLoader.load("{earth_cld_uri}");
      const moonAlb1k  = texLoader.load("{moon_alb_1k}");
      moonAlb1k.wrapS = moonAlb1k.wrapT = THREE.RepeatWrapping; moonAlb1k.repeat.set(8, 8);
      [moon4kTex, moonNorm4k, moonDisp2k, earthDay1k, earthCld1k, moonAlb1k].forEach(tx => {{ tx.anisotropy = 8; }});

      // Shared Starfield
      const starGeo = new THREE.BufferGeometry();
      const starPos = new Float32Array(2600 * 3);
      for (let i = 0; i < 2600; i++) {{
        const u = Math.random(), v = Math.random();
        const th = 2 * Math.PI * u, ph = Math.acos(2 * v - 1), r = 8500;
        starPos[i*3] = r * Math.sin(ph) * Math.cos(th);
        starPos[i*3+1] = r * Math.cos(ph);
        starPos[i*3+2] = r * Math.sin(ph) * Math.sin(th);
      }}
      starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
      const starField = new THREE.Points(starGeo, new THREE.PointsMaterial({{ color: 0xf4f7ff, size: 1.35, sizeAttenuation: false, transparent: true, opacity: 0.86 }}));
      scene.add(starField);

      // Shared PBR Materials
      const whiteHullMat = new THREE.MeshStandardMaterial({{ color: 0xeef2f7, roughness: 0.34, metalness: 0.14 }});
      const goldFoilMat  = new THREE.MeshStandardMaterial({{ color: 0xd9a84e, roughness: 0.25, metalness: 0.88 }});
      const darkMetalMat = new THREE.MeshStandardMaterial({{ color: 0x242a34, roughness: 0.42, metalness: 0.74 }});
      const scorchedMat  = new THREE.MeshStandardMaterial({{ color: 0x3b3532, roughness: 0.65, metalness: 0.25 }});
      const redBandMat   = new THREE.MeshStandardMaterial({{ color: 0xc82333, roughness: 0.38, metalness: 0.12 }});
      const blueBandMat  = new THREE.MeshStandardMaterial({{ color: 0x1d4e89, roughness: 0.38, metalness: 0.18 }});
      const solarMat     = new THREE.MeshStandardMaterial({{ color: 0x16386b, roughness: 0.18, metalness: 0.65 }});

      // =========================================================================
      // ACT 1 GROUP: LUNAR SURFACE LIFTOFF
      // =========================================================================
      const gAscent = new THREE.Group();
      scene.add(gAscent);

      const lunPlane = new THREE.Mesh(new THREE.PlaneGeometry(900, 900, 64, 64), new THREE.MeshStandardMaterial({{ map: moonAlb1k, color: 0x62656b, roughness: 0.96 }}));
      lunPlane.rotation.x = -Math.PI / 2;
      gAscent.add(lunPlane);

      // Flag left behind on the lunar plain
      const flagC = document.createElement('canvas'); flagC.width = 256; flagC.height = 170;
      const fg = flagC.getContext('2d'); fg.fillStyle = '#de2910'; fg.fillRect(0, 0, 256, 170);
      fg.fillStyle = '#ffde00'; fg.beginPath(); fg.arc(44, 44, 16, 0, Math.PI*2); fg.fill();
      const flagPole = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 2.5, 8), whiteHullMat);
      flagPole.position.set(5.4, 1.25, 4.2); gAscent.add(flagPole);
      const flagPlane = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 0.86), new THREE.MeshStandardMaterial({{ map: new THREE.CanvasTexture(flagC), side: THREE.DoubleSide }}));
      flagPlane.position.set(6.05, 2.0, 4.2); gAscent.add(flagPlane);

      // Lanyue Ascent Vehicle (blasts off vertically from lunar surface!)
      const ascentCraft = new THREE.Group();
      gAscent.add(ascentCraft);
      const aBase = new THREE.Mesh(new THREE.CylinderGeometry(2.1, 2.25, 2.1, 8), goldFoilMat);
      aBase.position.y = 3.2; ascentCraft.add(aBase);
      const aCab = new THREE.Mesh(new THREE.CylinderGeometry(1.75, 2.0, 2.7, 16), whiteHullMat);
      aCab.position.y = 5.55; ascentCraft.add(aCab);
      const aRed = new THREE.Mesh(new THREE.CylinderGeometry(1.88, 1.92, 0.22, 20), redBandMat);
      aRed.position.y = 6.1; ascentCraft.add(aRed);
      const aBell = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.88, 1.1, 20, 1, true), darkMetalMat);
      aBell.position.y = 1.8; ascentCraft.add(aBell);

      const ascentPlumeMat = new THREE.MeshBasicMaterial({{ color: 0xffd58a, transparent: true, opacity: 0.92, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }});
      const apGeo = new THREE.ConeGeometry(2.2, 16, 24, 1, true); apGeo.translate(0, -8, 0); apGeo.rotateX(Math.PI);
      const ascentPlume = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 2.2, 15, 24, 1, true), ascentPlumeMat);
      ascentPlume.position.y = -6.0; ascentCraft.add(ascentPlume);
      const ascentFlash = new THREE.PointLight(0xffcf82, 0.0, 90);
      ascentFlash.position.y = 1.0; ascentCraft.add(ascentFlash);

      // =========================================================================
      // ACT 2 GROUP: SECOND LUNAR ORBIT DOCKING & TRANS-EARTH INJECTION
      // =========================================================================
      const gRedock = new THREE.Group();
      scene.add(gRedock);

      const moonMat = new THREE.ShaderMaterial({{
        uniforms: {{ uAlbedo: {{ value: moon4kTex }}, uNormal: {{ value: moonNorm4k }}, uDisp: {{ value: moonDisp2k }}, uSunDir: {{ value: sunDir.clone() }} }},
        vertexShader: `
          uniform sampler2D uDisp; varying vec2 vUv; varying vec3 vNormalW; varying vec3 vWorldPos;
          void main() {{
            vUv = uv;
            vec3 pos = position + normal * ((texture2D(uDisp, uv).r - 0.5) * 14.0);
            vec4 wp = modelMatrix * vec4(pos, 1.0);
            vWorldPos = wp.xyz; vNormalW = normalize(mat3(modelMatrix) * normal);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }}
        `,
        fragmentShader: `
          uniform sampler2D uAlbedo; uniform sampler2D uNormal; uniform vec3 uSunDir;
          varying vec2 vUv; varying vec3 vNormalW; varying vec3 vWorldPos;
          vec3 perturbNormal(vec3 N, vec3 V, vec2 uv, vec3 mapN) {{
            vec3 dp1 = dFdx(V); vec3 dp2 = dFdy(V); vec2 duv1 = dFdx(uv); vec2 duv2 = dFdy(uv);
            vec3 T = cross(dp2, N) * duv1.x + cross(N, dp1) * duv2.x;
            vec3 B = cross(dp2, N) * duv1.y + cross(N, dp1) * duv2.y;
            float invmax = inversesqrt(max(dot(T, T), dot(B, B)) + 1e-8);
            return normalize(mat3(T * invmax, B * invmax, N) * mapN);
          }}
          void main() {{
            vec3 nMacro = normalize(vNormalW); vec3 v = normalize(cameraPosition - vWorldPos);
            vec3 mapN = texture2D(uNormal, vUv).xyz * 2.0 - 1.0; mapN.xy *= 1.12;
            vec3 nDetail = perturbNormal(nMacro, -vWorldPos, vUv, mapN);
            float ndl = max(dot(nDetail, uSunDir), 0.0);
            float lommel = ndl / (ndl + max(dot(nDetail, v), 0.04) * 0.62 + 0.04);
            vec3 tone = pow(texture2D(uAlbedo, vUv).rgb, vec3(1.85)) * vec3(0.96, 0.95, 0.93);
            vec3 lit = tone * lommel * (0.28 + 0.72 * smoothstep(-0.04, 0.16, ndl)) * smoothstep(-0.025, 0.14, dot(nMacro, uSunDir)) * 1.92;
            gl_FragColor = vec4(pow(max(lit + tone * 0.003, vec3(0.0)), vec3(1.0 / 2.2)), 1.0);
          }}
        `,
        extensions: {{ derivatives: true }}
      }});
      const redockMoon = new THREE.Mesh(new THREE.SphereGeometry(1800, 160, 120), moonMat);
      redockMoon.position.set(0, -1875, -160); redockMoon.rotation.set(0.3, 1.4, -0.15);
      gRedock.add(redockMoon);

      // Lanyue & Mengzhou in Act 2
      const rdLanyue = new THREE.Group();
      const rdl = new THREE.Group(); rdl.rotation.z = -Math.PI / 2; rdLanyue.add(rdl);
      rdl.add(new THREE.Mesh(new THREE.CylinderGeometry(1.78, 1.98, 2.65, 8), goldFoilMat));
      const rdlCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.76, 1.12, 0.9, 24), darkMetalMat);
      rdlCollar.position.y = 1.65; rdl.add(rdlCollar);
      gRedock.add(rdLanyue);

      const rdMengzhou = new THREE.Group();
      const rdm = new THREE.Group(); rdm.rotation.z = Math.PI / 2; rdMengzhou.add(rdm);
      const rdmServ = new THREE.Mesh(new THREE.CylinderGeometry(2.12, 2.12, 3.6, 32), whiteHullMat);
      rdmServ.position.y = -3.4; rdm.add(rdmServ);
      const rdmCap = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 2.15, 2.85, 32), whiteHullMat);
      rdmCap.position.y = -0.15; rdm.add(rdmCap);
      [-1, 1].forEach(s => {{
        const w = new THREE.Mesh(new THREE.BoxGeometry(6.6, 0.08, 1.95), solarMat);
        w.position.set(s * 5.6, -3.5, 0); rdm.add(w);
      }});
      const teiPlume = new THREE.Mesh(
        new THREE.CylinderGeometry(0.55, 2.4, 16, 24, 1, true),
        new THREE.MeshBasicMaterial({{ color: 0x7dd3fc, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }})
      );
      teiPlume.position.y = -13.2; rdm.add(teiPlume);
      gRedock.add(rdMengzhou);

      // =========================================================================
      // ACT 3 GROUP: 11.2 KM/S HYPERSONIC PLASMA REENTRY OVER REAL EARTH
      // =========================================================================
      const gReentry = new THREE.Group();
      scene.add(gReentry);

      const earthMat = new THREE.ShaderMaterial({{
        uniforms: {{ uDay: {{ value: earthDay1k }}, uCld: {{ value: earthCld1k }}, uSunDir: {{ value: sunDir.clone() }} }},
        vertexShader: `varying vec2 vUv; varying vec3 vN; varying vec3 vV; void main(){{ vUv=uv; vec4 wp=modelMatrix*vec4(position,1.0); vN=normalize(mat3(modelMatrix)*normal); vV=normalize(cameraPosition-wp.xyz); gl_Position=projectionMatrix*viewMatrix*wp; }}`,
        fragmentShader: `
          uniform sampler2D uDay; uniform sampler2D uCld; uniform vec3 uSunDir;
          varying vec2 vUv; varying vec3 vN; varying vec3 vV;
          void main() {{
            vec3 n = normalize(vN); vec3 v = normalize(vV);
            float ndl = smoothstep(-0.08, 0.25, dot(n, uSunDir));
            float fres = pow(1.0 - max(dot(n, v), 0.0), 3.4);
            vec3 surf = mix(texture2D(uDay, vUv).rgb, vec3(0.97, 0.98, 1.0), texture2D(uCld, vUv).r * 0.85);
            vec3 col = surf * ndl * 0.88 + vec3(0.22, 0.56, 0.96) * fres * (0.22 + 0.78 * ndl) * 1.05;
            gl_FragColor = vec4(col, 1.0);
          }}
        `
      }});
      const reentryEarth = new THREE.Mesh(new THREE.SphereGeometry(2400, 128, 96), earthMat);
      reentryEarth.position.set(0, -2465, -240);
      reentryEarth.rotation.set(0.45, 2.2, -0.2);
      gReentry.add(reentryEarth);

      const reCapsule = new THREE.Group();
      gReentry.add(reCapsule);
      // Blunted heatshield facing forward (+X/-Y reentry vector)
      const rcBody = new THREE.Group(); rcBody.rotation.z = -1.15; reCapsule.add(rcBody);
      const rcCone = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 2.2, 2.9, 36), scorchedMat);
      rcCone.position.y = 0.8; rcBody.add(rcCone);
      const rcShield = new THREE.Mesh(new THREE.SphereGeometry(2.38, 36, 18, 0, Math.PI*2, Math.PI*0.72, Math.PI*0.28), new THREE.MeshBasicMaterial({{ color: 0xffb347 }}));
      rcShield.position.y = 1.2; rcBody.add(rcShield);

      // Sculpted hypersonic plasma sheath & glowing ion wake shader
      const plasmaUniforms = {{ uTime: {{ value: 0 }} }};
      const plasmaMat = new THREE.ShaderMaterial({{
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        uniforms: plasmaUniforms,
        vertexShader: `
          varying vec2 vUv; varying vec3 vN; varying vec3 vV;
          void main() {{
            vUv = uv;
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vN = normalize(mat3(modelMatrix) * normal);
            vV = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }}
        `,
        fragmentShader: `
          uniform float uTime; varying vec2 vUv; varying vec3 vN; varying vec3 vV;
          void main() {{
            float along = vUv.y; // 0 = nose bow shock, 1 = trailing wake
            float edge = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 0.65);
            float turb = 0.72 + 0.28 * sin(along * 26.0 - uTime * 42.0 + vUv.x * 18.0);
            float fade = smoothstep(0.0, 0.08, along) * pow(1.0 - along, 1.35);
            vec3 col = mix(vec3(1.0, 0.96, 0.84), vec3(1.0, 0.48, 0.12), smoothstep(0.05, 0.42, along));
            col = mix(col, vec3(0.88, 0.22, 0.52), smoothstep(0.42, 0.92, along));
            gl_FragColor = vec4(col * 1.12, clamp(fade * (0.38 + 0.62 * edge) * turb * 0.74, 0.0, 0.85));
          }}
        `
      }});
      const plasmaGeo = new THREE.CylinderGeometry(4.2, 2.55, 22, 32, 24, true);
      plasmaGeo.translate(0, 9.2, 0);
      rcBody.add(new THREE.Mesh(plasmaGeo, plasmaMat));
      const plasmaGlow = new THREE.PointLight(0xff7a2e, 1.6, 40);
      plasmaGlow.position.set(0, -1.2, 0); rcBody.add(plasmaGlow);

      // =========================================================================
      // ACT 4 GROUP: GOLDEN-HOUR DONGFENG LANDING SITE & 3 RED-WHITE MAIN PARACHUTES
      // =========================================================================
      const gChute = new THREE.Group();
      scene.add(gChute);

      // Golden-hour steppe sky dome
      const skyMat = new THREE.ShaderMaterial({{
        side: THREE.BackSide, depthWrite: false,
        vertexShader: `varying vec3 vD; void main(){{ vD=normalize(position); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }}`,
        fragmentShader: `
          varying vec3 vD;
          void main() {{
            float h = clamp(vD.y, 0.0, 1.0);
            vec3 col = mix(vec3(0.95, 0.68, 0.40), vec3(0.32, 0.52, 0.78), pow(h, 0.55));
            col = mix(col, vec3(0.11, 0.22, 0.42), smoothstep(0.35, 0.95, h));
            gl_FragColor = vec4(col, 1.0);
          }}
        `
      }});
      gChute.add(new THREE.Mesh(new THREE.SphereGeometry(5000, 32, 24), skyMat));

      const steppe = new THREE.Mesh(new THREE.PlaneGeometry(4000, 4000), new THREE.MeshStandardMaterial({{ color: 0x6c573c, roughness: 0.95 }}));
      steppe.rotation.x = -Math.PI / 2; steppe.position.y = -48;
      gChute.add(steppe);

      // Mengzhou Return Capsule hanging under 3 giant red-and-white striped parachutes
      const chuteStack = new THREE.Group();
      gChute.add(chuteStack);

      const chCap = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 2.2, 2.85, 36), scorchedMat);
      chuteStack.add(chCap);

      // Striped red-and-white parachute canopy texture
      const pCan = document.createElement('canvas'); pCan.width = 512; pCan.height = 128;
      const pg = pCan.getContext('2d');
      for (let i = 0; i < 16; i++) {{
        pg.fillStyle = (i % 2 === 0) ? '#d93829' : '#f4f6f9';
        pg.fillRect(i * 32, 0, 32, 128);
      }}
      const chuteTex = new THREE.CanvasTexture(pCan); chuteTex.encoding = THREE.sRGBEncoding;
      const chuteMat = new THREE.MeshStandardMaterial({{ map: chuteTex, roughness: 0.72, side: THREE.DoubleSide }});
      const cordMat  = new THREE.LineBasicMaterial({{ color: 0xe2e8f0, transparent: true, opacity: 0.7 }});

      for (let i = 0; i < 3; i++) {{
        const a = i * (Math.PI * 2 / 3) + 0.35;
        const cx = Math.cos(a) * 6.8, cy = 19.5, cz = Math.sin(a) * 6.8;
        const canopy = new THREE.Mesh(new THREE.SphereGeometry(5.2, 28, 16, 0, Math.PI*2, 0, Math.PI*0.48), chuteMat);
        canopy.position.set(cx, cy, cz);
        canopy.rotation.z = -Math.cos(a) * 0.24;
        canopy.rotation.x = Math.sin(a) * 0.24;
        chuteStack.add(canopy);
        // Suspension risers
        for (let r = 0; r < 6; r++) {{
          const ra = r * (Math.PI * 2 / 6);
          const pts = [new THREE.Vector3(0, 1.45, 0), new THREE.Vector3(cx + Math.cos(ra)*4.9, cy + 0.2, cz + Math.sin(ra)*4.9)];
          chuteStack.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), cordMat));
        }}
      }}

      // =========================================================================
      // 3. TIMELINE CHOREOGRAPHY & UI
      // =========================================================================
      const smootherstep = x => {{ x = THREE.MathUtils.clamp(x, 0, 1); return x*x*x*(x*(x*6 - 15) + 10); }};
      const elCutFader = document.getElementById('cut-fader');
      const elPhase = document.getElementById('tel-phase');
      const elVel = document.getElementById('tel-vel');
      const elTitle = document.getElementById('film-title-overlay');
      const elBeatTag = document.getElementById('beat-tag');
      const elBeatText = document.getElementById('beat-text');
      const elScrubber = document.getElementById('scrubber');
      const elTime = document.getElementById('time-readout');

      function updateScene(t) {{
        let mode = state.cameraMode;
        if (mode === 'auto') {{
          if (t < T_REDOCK) mode = 'ascent';
          else if (t < T_REENTRY) mode = 'redock';
          else if (t < T_CHUTE) mode = 'reentry';
          else mode = 'chute';
        }}

        gAscent.visible  = (mode === 'ascent');
        gRedock.visible  = (mode === 'redock');
        gReentry.visible = (mode === 'reentry');
        gChute.visible   = (mode === 'chute');
        starField.visible = (mode !== 'chute');

        let fade = 0;
        if (state.cameraMode === 'auto') {{
          if (t < 0.65) fade = 1.0 - smootherstep(t / 0.65);
          else if (t > T_REDOCK - 0.35 && t < T_REDOCK + 0.35) fade = 1.0 - Math.abs(t - T_REDOCK) / 0.35;
          else if (t > T_REENTRY - 0.35 && t < T_REENTRY + 0.35) fade = 1.0 - Math.abs(t - T_REENTRY) / 0.35;
          else if (t > T_CHUTE - 0.35 && t < T_CHUTE + 0.35) fade = 1.0 - Math.abs(t - T_CHUTE) / 0.35;
          else if (t > DURATION - 1.1) fade = smootherstep((t - (DURATION - 1.1)) / 1.1);
        }}
        elCutFader.style.opacity = fade.toFixed(3);

        let sfxInt = 0, sfxFreq = 260;

        if (mode === 'ascent') {{
          const lt = THREE.MathUtils.clamp(t, 0, T_REDOCK);
          const u = Math.max(0, (lt - 1.4) / (T_REDOCK - 1.4));
          const lift = Math.pow(u, 2.25) * 165;
          const pitch = smootherstep((u - 0.25) / 0.75) * 0.42;
          ascentCraft.position.set(lift * 0.28, lift, 0);
          ascentCraft.rotation.z = -pitch;
          const burning = lt >= 1.35;
          ascentPlume.visible = burning;
          ascentPlumeMat.opacity = burning ? (0.82 + 0.14 * Math.sin(t * 48)) : 0;
          ascentFlash.intensity = burning ? 5.5 : 0;
          sfxInt = burning ? 0.75 : 0.0; sfxFreq = 380;

          camera.fov = 38 - u * 8;
          camera.position.set(16 + u * 6, 2.6 + lift * 0.18, 22 + u * 10);
          camera.lookAt(ascentCraft.position.x, ascentCraft.position.y + 4.0, 0);
          elPhase.textContent = 'LUNAR LIFTOFF';
          elVel.textContent = `${{(u * 1.72).toFixed(2)}} km/s`;
        }} else if (mode === 'redock') {{
          const lt = THREE.MathUtils.clamp(t - T_REDOCK, 0, T_REENTRY - T_REDOCK);
          const dur = T_REENTRY - T_REDOCK;
          redockMoon.rotation.y = 1.4 + lt * 0.004;
          // 0-4.2s: Lanyue docks 2nd time with Mengzhou; 4.2-6.2s: transfer; 6.2-9.4s: Mengzhou fires TEI departing Moon!
          let gap = 0, tei = 0, mzShift = 0;
          if (lt < 4.0) {{
            gap = THREE.MathUtils.lerp(14.0, 0.0, smootherstep(lt / 4.0));
          }} else if (lt < 6.0) {{
            gap = 0.0;
          }} else {{
            const u = smootherstep((lt - 6.0) / (dur - 6.0));
            tei = Math.sin(Math.min(1, u * 1.4) * Math.PI);
            mzShift = u * 26.0;
            gap = mzShift;
          }}
          rdLanyue.position.set(-1.66 - (lt < 4.0 ? gap * 0.45 : 0), 0, 0);
          rdMengzhou.position.set(1.84 + (lt < 4.0 ? gap * 0.55 : mzShift), 0, 0);
          teiPlume.material.opacity = tei * 0.9;
          sfxInt = tei * 0.65; sfxFreq = 420;

          const p = smootherstep(lt / dur);
          camera.fov = 32;
          camera.position.set(THREE.MathUtils.lerp(6, 18, p), 5.5 + p * 3.0, THREE.MathUtils.lerp(18, 28, p));
          camera.lookAt(THREE.MathUtils.lerp(0, rdMengzhou.position.x * 0.65, p), -0.8, 0);
          elPhase.textContent = lt < 6.0 ? '2ND ORBIT DOCKING' : 'TRANS-EARTH BURN';
          elVel.textContent = lt < 6.0 ? '1.62 km/s' : `${{(1.62 + tei * 1.15).toFixed(2)}} km/s`;
        }} else if (mode === 'reentry') {{
          const lt = THREE.MathUtils.clamp(t - T_REENTRY, 0, T_CHUTE - T_REENTRY);
          const p = smootherstep(lt / (T_CHUTE - T_REENTRY));
          reentryEarth.rotation.y = 2.2 + lt * 0.015;
          plasmaUniforms.uTime.value = t;
          const shakeX = Math.sin(t * 37) * 0.14, shakeY = Math.cos(t * 43) * 0.12;
          reCapsule.position.set(shakeX * 0.3, shakeY * 0.3, 0);
          sfxInt = 0.92; sfxFreq = 520;

          camera.fov = 34;
          camera.position.set(THREE.MathUtils.lerp(13, 8.5, p) + shakeX, THREE.MathUtils.lerp(4.2, 2.2, p) + shakeY, THREE.MathUtils.lerp(15, 11.5, p));
          camera.lookAt(0, 0.5, 0);
          elPhase.textContent = 'SKIP REENTRY';
          elVel.textContent = `${{(11.2 - p * 4.6).toFixed(2)}} km/s`;
        }} else {{
          const lt = THREE.MathUtils.clamp(t - T_CHUTE, 0, DURATION - T_CHUTE);
          const p = smootherstep(lt / (DURATION - T_CHUTE));
          chuteStack.position.set(0, THREE.MathUtils.lerp(18, -22, p), 0);
          chuteStack.rotation.z = Math.sin(t * 1.1) * 0.05;
          sfxInt = 0.22; sfxFreq = 180;

          camera.fov = 36;
          camera.position.set(THREE.MathUtils.lerp(36, 44, p), THREE.MathUtils.lerp(18, -8, p), THREE.MathUtils.lerp(42, 50, p));
          camera.lookAt(0, chuteStack.position.y + 10.5, 0);
          elPhase.textContent = 'MAIN CHUTES · HOME';
          elVel.textContent = '7.2 m/s';
        }}

        camera.updateProjectionMatrix();

        // Captions
        let op = 0;
        if (t > 1.2 && t < 8.8) {{
          op = Math.sin(((t - 1.2) / 7.6) * Math.PI);
          elBeatTag.textContent = 'LUNAR LIFTOFF // ASCENT TO ORBIT';
          elBeatText.textContent = '月面点火起飞 · 重返环月轨道';
        }} else if (t > 11.0 && t < 18.5) {{
          op = Math.sin(((t - 11.0) / 7.5) * Math.PI);
          elBeatTag.textContent = 'SECOND LUNAR DOCKING & TEI BURN';
          elBeatText.textContent = '环月二次对接 · “梦舟”点火启程归途';
        }} else if (t > 20.4 && t < 26.0) {{
          op = Math.sin(((t - 20.4) / 5.6) * Math.PI);
          elBeatTag.textContent = 'EARTH ATMOSPHERIC REENTRY // 11.2 KM/S';
          elBeatText.textContent = '跳跃式再入大气层 · 穿越烈焰黑障';
        }} else if (t > 27.6 && t < 33.2) {{
          op = Math.sin(((t - 27.6) / 5.6) * Math.PI);
          elBeatTag.textContent = 'CHINA 2030 CREWED LUNAR MISSION COMPLETE';
          elBeatText.textContent = '主伞绽放 · 中国航天员凯旋回家';
        }}
        elTitle.style.opacity = op.toFixed(3);
        elScrubber.value = t.toFixed(2);
        elTime.textContent = `${{t.toFixed(1).padStart(4, '0')}} / ${{DURATION.toFixed(1)}}s`;
        audio.update(sfxInt, sfxFreq);
      }}

      // Controls
      document.getElementById('audio-prompt').addEventListener('click', enableAudio);
      const btnPlay = document.getElementById('btn-play');
      btnPlay.addEventListener('click', () => {{
        if (state.time >= DURATION) state.time = 0;
        state.isPlaying = !state.isPlaying;
        btnPlay.textContent = state.isPlaying ? '暂停' : '播放';
        document.body.classList.toggle('paused', !state.isPlaying);
      }});
      document.getElementById('btn-restart').addEventListener('click', () => {{
        state.time = 0; state.isPlaying = true; btnPlay.textContent = '暂停';
        document.body.classList.remove('paused'); updateScene(0);
      }});
      elScrubber.addEventListener('input', e => {{ state.time = parseFloat(e.target.value); updateScene(state.time); }});
      document.querySelectorAll('#camera-group .ctrl-btn').forEach(btn => {{
        btn.addEventListener('click', () => {{
          state.cameraMode = btn.getAttribute('data-cam');
          if (state.cameraMode === 'ascent') state.time = 3.0;
          else if (state.cameraMode === 'redock') state.time = T_REDOCK + 2.0;
          else if (state.cameraMode === 'reentry') state.time = T_REENTRY + 2.5;
          else if (state.cameraMode === 'chute') state.time = T_CHUTE + 2.5;
          document.querySelectorAll('#camera-group .ctrl-btn').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          updateScene(state.time);
        }});
      }});
      document.getElementById('btn-aspect').addEventListener('click', e => {{
        state.cinemaWide = !state.cinemaWide;
        document.body.classList.toggle('cinema-wide', state.cinemaWide);
        e.target.classList.toggle('active', state.cinemaWide);
        e.target.textContent = state.cinemaWide ? '2.39:1' : '16:9';
      }});
      document.getElementById('btn-hud').addEventListener('click', e => {{
        state.hudVisible = !state.hudVisible;
        document.body.classList.toggle('hud-hidden', !state.hudVisible);
        e.target.classList.toggle('active', state.hudVisible);
      }});
      document.getElementById('btn-sfx').addEventListener('click', e => {{
        if (!state.sfxEnabled) enableAudio();
        else {{ state.sfxEnabled = false; e.target.classList.remove('active'); e.target.textContent = '音效'; }}
      }});
      window.addEventListener('resize', () => {{
        camera.aspect = window.innerWidth / window.innerHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
      }});

      window.__renderFrame = function (timeSec) {{
        state.isPlaying = false;
        state.time = THREE.MathUtils.clamp(timeSec, 0, DURATION);
        updateScene(state.time);
        renderer.render(scene, camera);
      }};

      let lastTs = performance.now();
      function animate(now) {{
        requestAnimationFrame(animate);
        const dt = Math.min((now - lastTs) / 1000, 0.05);
        lastTs = now;
        if (state.isPlaying) {{
          state.time += dt;
          if (state.time >= DURATION) state.time = 0;
        }}
        updateScene(state.time);
        renderer.render(scene, camera);
      }}
      updateScene(0);
      requestAnimationFrame(animate);
    }})();
  </script>
</body>
</html>
"""

out_path = os.path.join(OUT, "shot6_ascent_docking_return.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Wrote {out_path}: {os.path.getsize(out_path)/1024/1024:.2f} MB")
