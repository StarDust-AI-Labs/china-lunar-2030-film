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

# Use identical WebP parameters as Shots 1-3 so reel deduplication matches 100% by SHA1!
moon_albedo_uri = to_webp_b64(f"{INTER}/moon_tex_4k/moon_albedo_4k.jpg", 3072, 78)
moon_normal_uri = to_webp_b64(f"{INTER}/moon_tex_4k/moon_normal_4k.jpg", 2048, 78)
moon_disp_uri   = to_webp_b64(f"{INTER}/moon_tex_4k/moon_disp_2k.jpg",   1536, 78)
earth_day_uri   = to_webp_b64(f"{INTER}/earth_tex_4k/earth_day_4k.jpg",  2048, 80)
earth_cld_uri   = to_webp_b64(f"{INTER}/earth_tex_4k/earth_clouds_4k.jpg", 2048, 76)

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>2030 中国载人登月 · 镜头四：环月轨道交会对接（梦舟 × 揽月）</title>
  <style>
    :root {{
      --bg: #000000;
      --ink: #eef2f7;
      --muted: #8a9bb2;
      --accent: #e5b870;
      --cyan: #67d2ff;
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
    .tel-v.locked {{ color: var(--green); }}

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
    .orbit-hint {{
      position: fixed; bottom: 54px; left: 50%; transform: translateX(-50%);
      z-index: 20; font-size: 11px; color: rgba(255,255,255,0.75);
      background: rgba(8,12,20,0.72); padding: 4px 12px; border-radius: 999px;
      border: 1px solid rgba(255,255,255,0.14); opacity: 0; pointer-events: none; transition: opacity 0.3s;
    }}
    .orbit-hint.visible {{ opacity: 1; }}
  </style>
</head>
<body class="cinema-wide hud-hidden">
  <div id="stage"></div>
  <div class="letterbox top"></div>
  <div class="letterbox bottom"></div>
  <div id="cut-fader"></div>

  <div id="cinema-brand">SHOT 04 // LUNAR ORBIT RENDEZVOUS &amp; DOCKING · 200 KM</div>
  <button id="audio-prompt" type="button">🔊 点击开启交会对接与姿态推进音效</button>

  <div id="telemetry-bar">
    <div class="tel-item"><span class="tel-k">RANGE</span><span class="tel-v" id="tel-range">42.0 m</span></div>
    <div class="tel-item"><span class="tel-k">REL VEL</span><span class="tel-v" id="tel-vel">0.24 m/s</span></div>
    <div class="tel-item"><span class="tel-k">DOCKING</span><span class="tel-v" id="tel-status">APPROACH</span></div>
  </div>

  <div class="film-title-overlay" id="film-title-overlay">
    <div class="film-kicker" id="beat-tag">LUNAR ORBIT // 200 KM</div>
    <div class="film-heading" id="beat-text">环月轨道 · 梦舟揽月交会</div>
  </div>

  <div class="orbit-hint" id="orbit-hint">自由环绕：拖动旋转视角 · 滚轮缩放</div>

  <div id="director-dock">
    <button class="ctrl-btn primary" id="btn-play" type="button">暂停</button>
    <button class="ctrl-btn" id="btn-restart" type="button">重播</button>
    <input type="range" id="scrubber" min="0" max="28" step="0.02" value="0" aria-label="时间轴" />
    <span id="time-readout">00.0 / 28.0s</span>
    <span class="dock-sep"></span>
    <div id="camera-group" style="display:flex;gap:4px;">
      <button class="ctrl-btn active" data-cam="auto" type="button">导演剪辑</button>
      <button class="ctrl-btn" data-cam="approach" type="button">远距逼近</button>
      <button class="ctrl-btn" data-cam="dock" type="button">对接特写</button>
      <button class="ctrl-btn" data-cam="mated" type="button">组合体环绕</button>
      <button class="ctrl-btn" data-cam="undock" type="button">解锁分离</button>
      <button class="ctrl-btn" data-cam="orbit" type="button">自由</button>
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
      const DURATION = 28.0;
      const T_DOCK_CLOSE = 6.5;
      const T_CONTACT    = 13.8;
      const T_MATED_CUT  = 15.2;
      const T_UNDOCK     = 22.8;

      const state = {{
        time: 0,
        isPlaying: true,
        cameraMode: 'auto',
        cinemaWide: true,
        hudVisible: false,
        sfxEnabled: false,
        audioEnabled: false,
        orbitYaw: 0.72,
        orbitPitch: 0.22,
        orbitDist: 28,
        isDragging: false,
        lastX: 0, lastY: 0
      }};

      // =========================================================================
      // 1. PROCEDURAL DEEP-SPACE RCS & DOCKING LOCK SFX (CLEAN SFX ONLY)
      // =========================================================================
      const audio = {{
        ctx: null, master: null, rcsGain: null, rcsSrc: null,
        dockTriggered: false, undockTriggered: false,
        init() {{
          if (this.ctx) return;
          const AC = window.AudioContext || window.webkitAudioContext;
          if (!AC) return;
          this.ctx = new AC();
          this.master = this.ctx.createGain();
          this.master.gain.value = 0.0;
          this.master.connect(this.ctx.destination);

          // Cold-gas RCS thruster hiss
          const buf = this.ctx.createBuffer(1, this.ctx.sampleRate * 2, this.ctx.sampleRate);
          const d = buf.getChannelData(0);
          for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * 0.4;
          this.rcsSrc = this.ctx.createBufferSource();
          this.rcsSrc.buffer = buf;
          this.rcsSrc.loop = true;
          const bp = this.ctx.createBiquadFilter();
          bp.type = 'bandpass'; bp.frequency.value = 1850; bp.Q.value = 1.6;
          this.rcsGain = this.ctx.createGain();
          this.rcsGain.gain.value = 0.0;
          this.rcsSrc.connect(bp); bp.connect(this.rcsGain); this.rcsGain.connect(this.master);
          this.rcsSrc.start();
        }},
        triggerClank(pitch = 110) {{
          if (!this.ctx || !state.sfxEnabled) return;
          const now = this.ctx.currentTime;
          const osc = this.ctx.createOscillator();
          const g = this.ctx.createGain();
          osc.type = 'triangle';
          osc.frequency.setValueAtTime(pitch * 1.9, now);
          osc.frequency.exponentialRampToValueAtTime(pitch * 0.55, now + 0.28);
          g.gain.setValueAtTime(0.32, now);
          g.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
          osc.connect(g); g.connect(this.master);
          osc.start(now); osc.stop(now + 0.38);
        }},
        update(t, rcsLevel) {{
          if (!this.ctx) return;
          const now = this.ctx.currentTime;
          this.master.gain.setTargetAtTime(state.sfxEnabled ? 0.55 : 0.0, now, 0.08);
          this.rcsGain.gain.setTargetAtTime(rcsLevel * 0.35, now, 0.04);
          if (t < 1.0) {{ this.dockTriggered = false; this.undockTriggered = false; }}
          if (t >= T_CONTACT && !this.dockTriggered) {{
            this.dockTriggered = true;
            this.triggerClank(95);
          }}
          if (t >= T_UNDOCK && !this.undockTriggered) {{
            this.undockTriggered = true;
            this.triggerClank(140);
          }}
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
      // 2. THREE.JS RENDERER, LIGHTING & DEEP SPACE PMREM (PURE MeshBasicMaterial)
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
      const camera = new THREE.PerspectiveCamera(34, window.innerWidth / window.innerHeight, 0.1, 25000);

      // Pure MeshBasicMaterial environment map (prevents black PBR bug in Three.js r128)
      const pmrem = new THREE.PMREMGenerator(renderer);
      const envScene = new THREE.Scene();
      envScene.background = new THREE.Color(0x04060a);
      const envSun = new THREE.Mesh(new THREE.SphereGeometry(28, 16, 12), new THREE.MeshBasicMaterial({{ color: 0xffffff }}));
      envSun.position.set(160, 80, 120); envScene.add(envSun);
      const envMoonBounce = new THREE.Mesh(new THREE.SphereGeometry(110, 16, 12), new THREE.MeshBasicMaterial({{ color: 0x3b3d42 }}));
      envMoonBounce.position.set(0, -140, 0); envScene.add(envMoonBounce);
      scene.environment = pmrem.fromScene(envScene, 0.04).texture;
      pmrem.dispose();

      const sunDir = new THREE.Vector3(0.76, 0.36, 0.54).normalize();
      const sunLight = new THREE.DirectionalLight(0xfffaf0, 3.1);
      sunLight.position.copy(sunDir).multiplyScalar(800);
      scene.add(sunLight);

      const lunarBounce = new THREE.DirectionalLight(0x9aa4b2, 0.42);
      lunarBounce.position.set(0, -400, -100);
      scene.add(lunarBounce);
      scene.add(new THREE.AmbientLight(0x181c24, 0.35));

      // Crisp Starfield
      const starGeo = new THREE.BufferGeometry();
      const starCount = 3200;
      const starPos = new Float32Array(starCount * 3);
      const starCol = new Float32Array(starCount * 3);
      for (let i = 0; i < starCount; i++) {{
        const u = Math.random(), v = Math.random();
        const th = 2 * Math.PI * u, ph = Math.acos(2 * v - 1);
        const r = 9000 + Math.random() * 4000;
        starPos[i*3]   = r * Math.sin(ph) * Math.cos(th);
        starPos[i*3+1] = r * Math.cos(ph);
        starPos[i*3+2] = r * Math.sin(ph) * Math.sin(th);
        const b = 0.45 + Math.random() * 0.55;
        starCol[i*3] = b; starCol[i*3+1] = b * (0.94 + Math.random()*0.06); starCol[i*3+2] = b * (0.90 + Math.random()*0.10);
      }}
      starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
      starGeo.setAttribute('color', new THREE.BufferAttribute(starCol, 3));
      scene.add(new THREE.Points(starGeo, new THREE.PointsMaterial({{ size: 1.4, sizeAttenuation: false, vertexColors: true, transparent: true, opacity: 0.88 }})));

      // =========================================================================
      // 3. REAL NASA LRO/LOLA MOON + EARTHRISE (SHARED WEBP TEXTURES)
      // =========================================================================
      const texLoader = new THREE.TextureLoader();
      const moon4kTex  = texLoader.load("{moon_albedo_uri}");
      const moonNorm4k = texLoader.load("{moon_normal_uri}");
      const moonDisp2k = texLoader.load("{moon_disp_uri}");
      const earthDay1k = texLoader.load("{earth_day_uri}");
      const earthCld1k = texLoader.load("{earth_cld_uri}");
      [moon4kTex, moonNorm4k, moonDisp2k, earthDay1k, earthCld1k].forEach(tx => {{ tx.anisotropy = 8; }});

      const moonMat = new THREE.ShaderMaterial({{
        uniforms: {{
          uAlbedo: {{ value: moon4kTex }},
          uNormal: {{ value: moonNorm4k }},
          uDisp:   {{ value: moonDisp2k }},
          uSunDir: {{ value: sunDir.clone() }}
        }},
        vertexShader: `
          uniform sampler2D uDisp;
          varying vec2 vUv; varying vec3 vNormalW; varying vec3 vWorldPos;
          void main() {{
            vUv = uv;
            float d = (texture2D(uDisp, uv).r - 0.5) * 14.0;
            vec3 pos = position + normal * d;
            vec4 wp = modelMatrix * vec4(pos, 1.0);
            vWorldPos = wp.xyz;
            vNormalW = normalize(mat3(modelMatrix) * normal);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }}
        `,
        fragmentShader: `
          uniform sampler2D uAlbedo; uniform sampler2D uNormal; uniform vec3 uSunDir;
          varying vec2 vUv; varying vec3 vNormalW; varying vec3 vWorldPos;
          vec3 perturbNormal(vec3 N, vec3 V, vec2 uv, vec3 mapN) {{
            vec3 dp1 = dFdx(V); vec3 dp2 = dFdy(V);
            vec2 duv1 = dFdx(uv); vec2 duv2 = dFdy(uv);
            vec3 dp2perp = cross(dp2, N); vec3 dp1perp = cross(N, dp1);
            vec3 T = dp2perp * duv1.x + dp1perp * duv2.x;
            vec3 B = dp2perp * duv1.y + dp1perp * duv2.y;
            float invmax = inversesqrt(max(dot(T, T), dot(B, B)) + 1e-8);
            return normalize(mat3(T * invmax, B * invmax, N) * mapN);
          }}
          void main() {{
            vec3 nMacro = normalize(vNormalW);
            vec3 v = normalize(cameraPosition - vWorldPos);
            vec3 albedo = texture2D(uAlbedo, vUv).rgb;
            vec3 mapN = texture2D(uNormal, vUv).xyz * 2.0 - 1.0;
            mapN.xy *= 1.12;
            vec3 nDetail = perturbNormal(nMacro, -vWorldPos, vUv, mapN);
            float ndl = max(dot(nDetail, uSunDir), 0.0);
            float ndlMacro = dot(nMacro, uSunDir);
            float ndv = max(dot(nDetail, v), 0.04);
            float lommel = ndl / (ndl + ndv * 0.62 + 0.04);
            float microShadow = smoothstep(-0.04, 0.16, ndl);
            float terminatorSoft = smoothstep(-0.025, 0.14, ndlMacro);
            vec3 lunarTone = pow(albedo, vec3(1.85)) * vec3(0.96, 0.95, 0.93);
            vec3 lit = lunarTone * lommel * (0.28 + 0.72 * microShadow) * terminatorSoft * 1.92;
            vec3 col = pow(max(lit + lunarTone * 0.003, vec3(0.0)), vec3(1.0 / 2.2));
            gl_FragColor = vec4(col, 1.0);
          }}
        `,
        extensions: {{ derivatives: true }}
      }});
      const moonMesh = new THREE.Mesh(new THREE.SphereGeometry(1800, 192, 144), moonMat);
      moonMesh.position.set(0, -1870, -180);
      moonMesh.rotation.set(0.32, 1.25, -0.18);
      scene.add(moonMesh);

      // Real NASA Earthrise suspended in the black sky above the lunar limb
      const earthriseGroup = new THREE.Group();
      earthriseGroup.position.set(-1450, 740, -5200);
      const erMat = new THREE.ShaderMaterial({{
        uniforms: {{ uDay: {{ value: earthDay1k }}, uCld: {{ value: earthCld1k }}, uSunDir: {{ value: sunDir.clone() }} }},
        vertexShader: `varying vec2 vUv; varying vec3 vN; void main(){{ vUv=uv; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }}`,
        fragmentShader: `
          uniform sampler2D uDay; uniform sampler2D uCld; uniform vec3 uSunDir;
          varying vec2 vUv; varying vec3 vN;
          void main() {{
            float ndl = smoothstep(-0.08, 0.25, dot(normalize(vN), uSunDir));
            vec3 col = mix(texture2D(uDay, vUv).rgb, vec3(0.96,0.98,1.0), texture2D(uCld, vUv).r * 0.85);
            gl_FragColor = vec4(col * ndl * 1.15, 1.0);
          }}
        `
      }});
      earthriseGroup.add(new THREE.Mesh(new THREE.SphereGeometry(138, 48, 36), erMat));
      scene.add(earthriseGroup);

      // =========================================================================
      // 4. SPACECRAFT MODELS: LANYUE (揽月) & MENGZHOU (梦舟)
      // =========================================================================
      const whiteHullMat = new THREE.MeshStandardMaterial({{ color: 0xeef2f7, roughness: 0.34, metalness: 0.14 }});
      const goldFoilMat  = new THREE.MeshStandardMaterial({{ color: 0xd9a84e, roughness: 0.26, metalness: 0.86 }});
      const darkMetalMat = new THREE.MeshStandardMaterial({{ color: 0x262d38, roughness: 0.42, metalness: 0.72 }});
      const redBandMat   = new THREE.MeshStandardMaterial({{ color: 0xc82333, roughness: 0.40, metalness: 0.10 }});
      const blueBandMat  = new THREE.MeshStandardMaterial({{ color: 0x1d4e89, roughness: 0.38, metalness: 0.18 }});
      const solarMat     = new THREE.MeshStandardMaterial({{ color: 0x16386b, roughness: 0.18, metalness: 0.65, emissive: 0x07152e, emissiveIntensity: 0.35 }});
      const dockLedMat   = new THREE.MeshBasicMaterial({{ color: 0xffb84d }});

      // --- A. LANYUE LUNAR LANDER (揽月) — Target on the left, docking port facing +X ---
      const lanyue = new THREE.Group();
      scene.add(lanyue);

      // Build along +Y then rotate -90 deg around Z so docking port faces +X
      const lyBody = new THREE.Group();
      lyBody.rotation.z = -Math.PI / 2;
      lanyue.add(lyBody);

      // Propulsion stage (aft)
      const lyProp = new THREE.Mesh(new THREE.CylinderGeometry(2.15, 2.25, 2.8, 36), whiteHullMat);
      lyProp.position.y = -3.4; lyBody.add(lyProp);
      const lyStripeR = new THREE.Mesh(new THREE.CylinderGeometry(2.17, 2.17, 0.22, 36), redBandMat);
      lyStripeR.position.y = -2.4; lyBody.add(lyStripeR);
      const lyStripeB = new THREE.Mesh(new THREE.CylinderGeometry(2.17, 2.17, 0.18, 36), blueBandMat);
      lyStripeB.position.y = -2.18; lyBody.add(lyStripeB);

      // Aft engine bell
      const lyBell = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.92, 1.25, 28, 1, true), darkMetalMat);
      lyBell.position.y = -5.3; lyBody.add(lyBell);

      // Octagonal golden thermal-blanket lunar lander cabin
      const lyCabin = new THREE.Mesh(new THREE.CylinderGeometry(1.78, 1.98, 2.65, 8), goldFoilMat);
      lyCabin.position.y = -0.65; lyBody.add(lyCabin);

      // Forward cabin windows & folded landing legs
      for (let i = 0; i < 4; i++) {{
        const a = i * Math.PI / 2 + Math.PI / 4;
        const leg = new THREE.Mesh(new THREE.BoxGeometry(0.22, 2.4, 0.22), darkMetalMat);
        leg.position.set(Math.cos(a) * 2.05, -1.0, Math.sin(a) * 2.05);
        lyBody.add(leg);
      }}

      // Deployed Lanyue solar wings (from Shot 2!)
      [-1, 1].forEach(side => {{
        const wing = new THREE.Mesh(new THREE.BoxGeometry(4.8, 0.08, 1.55), solarMat);
        wing.position.set(side * 4.5, -2.9, 0);
        lyBody.add(wing);
        const strut = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 1.1, 10), darkMetalMat);
        strut.rotation.z = Math.PI / 2;
        strut.position.set(side * 2.35, -2.9, 0);
        lyBody.add(strut);
      }});

      // Upper docking collar & target ring (at local y = +1.15 -> world +X = +1.15)
      const lyDockCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.76, 1.12, 0.95, 32), darkMetalMat);
      lyDockCollar.position.y = 1.15; lyBody.add(lyDockCollar);
      const lyDockRing = new THREE.Mesh(new THREE.TorusGeometry(0.68, 0.08, 14, 32), whiteHullMat);
      lyDockRing.rotation.x = Math.PI / 2; lyDockRing.position.y = 1.62; lyBody.add(lyDockRing);
      const lyDockLed = new THREE.Mesh(new THREE.TorusGeometry(0.54, 0.035, 10, 32), dockLedMat);
      lyDockLed.rotation.x = Math.PI / 2; lyDockLed.position.y = 1.66; lyBody.add(lyDockLed);

      // --- B. MENGZHOU CREWED SPACECRAFT (梦舟) — Approaching from +X, docking port facing -X ---
      const mengzhou = new THREE.Group();
      scene.add(mengzhou);

      const mzBody = new THREE.Group();
      mzBody.rotation.z = Math.PI / 2; // local +Y points to world -X (toward Lanyue!)
      mengzhou.add(mzBody);

      // Service module (aft)
      const mzServ = new THREE.Mesh(new THREE.CylinderGeometry(2.12, 2.12, 3.6, 36), whiteHullMat);
      mzServ.position.y = -3.4; mzBody.add(mzServ);
      const mzBandB = new THREE.Mesh(new THREE.CylinderGeometry(2.14, 2.14, 0.35, 36), blueBandMat);
      mzBandB.position.y = -2.0; mzBody.add(mzBandB);
      const mzBandR = new THREE.Mesh(new THREE.CylinderGeometry(2.14, 2.14, 0.22, 36), redBandMat);
      mzBandR.position.y = -2.32; mzBody.add(mzBandR);
      const mzEng = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.85, 1.1, 28, 1, true), darkMetalMat);
      mzEng.position.y = -5.7; mzBody.add(mzEng);

      // Conical Return Capsule (梦舟返回舱)
      const mzCaps = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 2.15, 2.85, 36), whiteHullMat);
      mzCaps.position.y = -0.15; mzBody.add(mzCaps);
      const mzHeatShield = new THREE.Mesh(new THREE.CylinderGeometry(2.16, 2.12, 0.32, 36), darkMetalMat);
      mzHeatShield.position.y = -1.58; mzBody.add(mzHeatShield);

      // Mengzhou twin large blue solar wings
      [-1, 1].forEach(side => {{
        const wing = new THREE.Mesh(new THREE.BoxGeometry(6.6, 0.08, 1.95), solarMat);
        wing.position.set(side * 5.6, -3.5, 0);
        mzBody.add(wing);
        const strut = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 1.2, 10), darkMetalMat);
        strut.rotation.z = Math.PI / 2;
        strut.position.set(side * 2.4, -3.5, 0);
        mzBody.add(strut);
      }});

      // Mengzhou active androgynous docking ring & capture petals (local y = +1.55 -> world -X = -1.55)
      const mzDockCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.72, 0.92, 0.65, 32), darkMetalMat);
      mzDockCollar.position.y = 1.48; mzBody.add(mzDockCollar);
      const mzDockRing = new THREE.Mesh(new THREE.TorusGeometry(0.66, 0.075, 14, 32), whiteHullMat);
      mzDockRing.rotation.x = Math.PI / 2; mzDockRing.position.y = 1.82; mzBody.add(mzDockRing);
      for (let i = 0; i < 3; i++) {{
        const a = i * (Math.PI * 2 / 3);
        const petal = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.34, 0.06), darkMetalMat);
        petal.position.set(Math.cos(a) * 0.56, 1.96, Math.sin(a) * 0.56);
        petal.rotation.y = -a;
        mzBody.add(petal);
      }}

      // Cold-gas RCS thruster puffs on Mengzhou & Lanyue
      const rcsMat = new THREE.MeshBasicMaterial({{ color: 0xdff4ff, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false }});
      const rcsPuffs = [];
      [
        {{ parent: mzBody, pos: [2.15, -3.8, 0], rotZ: -Math.PI/2 }},
        {{ parent: mzBody, pos: [-2.15, -3.8, 0], rotZ: Math.PI/2 }},
        {{ parent: mzBody, pos: [0, -1.2, 2.15], rotX: Math.PI/2 }},
        {{ parent: mzBody, pos: [0, -1.2, -2.15], rotX: -Math.PI/2 }},
        {{ parent: lyBody, pos: [2.15, -3.5, 0], rotZ: -Math.PI/2 }},
        {{ parent: lyBody, pos: [-2.15, -3.5, 0], rotZ: Math.PI/2 }}
      ].forEach(cfg => {{
        const g = new THREE.ConeGeometry(0.28, 2.1, 14, 1, true);
        g.translate(0, 1.05, 0);
        const m = new THREE.Mesh(g, rcsMat.clone());
        m.position.set(...cfg.pos);
        if (cfg.rotZ) m.rotation.z = cfg.rotZ;
        if (cfg.rotX) m.rotation.x = cfg.rotX;
        cfg.parent.add(m);
        rcsPuffs.push(m);
      }});

      // =========================================================================
      // 5. KINEMATICS, DAMPED CINEMA GIMBAL & UI
      // =========================================================================
      const smootherstep = x => {{ x = THREE.MathUtils.clamp(x, 0, 1); return x*x*x*(x*(x*6 - 15) + 10); }};

      const camGimbal = {{
        pos: new THREE.Vector3(), look: new THREE.Vector3(),
        fov: 32, lastT: -1, lastMode: '', init: false
      }};
      const _tPos = new THREE.Vector3();
      const _tLook = new THREE.Vector3();

      const elCutFader = document.getElementById('cut-fader');
      const elRange = document.getElementById('tel-range');
      const elVel = document.getElementById('tel-vel');
      const elStatus = document.getElementById('tel-status');
      const elTitle = document.getElementById('film-title-overlay');
      const elBeatTag = document.getElementById('beat-tag');
      const elBeatText = document.getElementById('beat-text');
      const elScrubber = document.getElementById('scrubber');
      const elTime = document.getElementById('time-readout');

      function updateScene(t) {{
        // Subtle lunar rotation underneath
        moonMesh.rotation.y = 1.25 + t * 0.0028;

        // Relative separation between docking planes (0 = hard dock!)
        let gap = 0;
        let relVel = 0;
        let rcsLevel = 0;

        if (t < T_CONTACT) {{
          const u = smootherstep(t / T_CONTACT);
          gap = THREE.MathUtils.lerp(24.0, 0.0, u);
          relVel = (1.0 - u) * 0.42 + 0.04;
          // Pulsed RCS braking bursts during final approach
          const pulse = (Math.sin(t * 5.2) > 0.45 && t > 2.0 && t < T_CONTACT - 0.8) ? 1.0 : 0.0;
          rcsLevel = pulse * 0.85;
        }} else if (t < T_UNDOCK) {{
          gap = 0.0;
          relVel = 0.0;
          rcsLevel = 0.0;
        }} else {{
          const u = smootherstep((t - T_UNDOCK) / (DURATION - T_UNDOCK));
          gap = u * 16.5;
          relVel = 0.12 + u * 0.65;
          rcsLevel = (t > T_UNDOCK + 0.15 && t < T_UNDOCK + 2.8) ? 0.95 : 0.0;
        }}

        // Docked contact occurs when Lanyue x = -1.66 and Mengzhou x = +1.84 (rings touch cleanly)
        const lyX = -1.66 - gap * 0.35;
        const mzX =  1.84 + gap * 0.65;
        lanyue.position.set(lyX, Math.sin(t * 0.45) * 0.06, 0);
        mengzhou.position.set(mzX, Math.sin(t * 0.45 + (gap > 0 ? 0.6 : 0)) * 0.06, 0);
        // Slight roll alignment before contact
        const rollErr = t < T_CONTACT ? (1.0 - smootherstep(t / (T_CONTACT * 0.85))) * 0.22 : 0.0;
        mengzhou.rotation.x = rollErr;

        // Docking indicator LED color: amber during approach -> emerald green when hard-docked!
        if (t >= T_CONTACT && t < T_UNDOCK) {{
          dockLedMat.color.setHex(0x4ade80);
        }} else {{
          dockLedMat.color.setHex(0xffb84d);
        }}

        // Animate RCS puffs
        rcsPuffs.forEach((m, idx) => {{
          const active = (t < T_CONTACT && idx < 4) || (t >= T_UNDOCK && idx >= 4);
          m.material.opacity = active ? rcsLevel * (0.55 + 0.35 * Math.sin(t * 28 + idx)) : 0.0;
        }});

        // Camera choreography
        let mode = state.cameraMode;
        if (mode === 'auto') {{
          if (t < T_DOCK_CLOSE) mode = 'approach';
          else if (t < T_MATED_CUT) mode = 'dock';
          else if (t < T_UNDOCK) mode = 'mated';
          else mode = 'undock';
        }}

        let fade = 0;
        if (state.cameraMode === 'auto') {{
          if (t < 0.75) fade = 1.0 - smootherstep(t / 0.75);
          else if (t > DURATION - 0.85) fade = smootherstep((t - (DURATION - 0.85)) / 0.85);
        }}
        elCutFader.style.opacity = fade.toFixed(3);

        let targetFov = 32;
        if (mode === 'approach') {{
          const p = smootherstep(t / T_DOCK_CLOSE);
          _tPos.set(THREE.MathUtils.lerp(24, 13, p), THREE.MathUtils.lerp(7.5, 4.2, p), THREE.MathUtils.lerp(28, 22, p));
          _tLook.set(THREE.MathUtils.lerp(4, 1.0, p), -0.8, 0);
          targetFov = THREE.MathUtils.lerp(28, 30, p);
        }} else if (mode === 'dock') {{
          const p = smootherstep((t - T_DOCK_CLOSE) / (T_MATED_CUT - T_DOCK_CLOSE));
          _tPos.set(THREE.MathUtils.lerp(4.5, 0.2, p), THREE.MathUtils.lerp(2.2, 1.1, p), THREE.MathUtils.lerp(13.5, 8.8, p));
          _tLook.set(0.1, 0.0, 0);
          targetFov = 24;
        }} else if (mode === 'mated') {{
          const p = smootherstep((t - T_MATED_CUT) / (T_UNDOCK - T_MATED_CUT));
          const ang = 0.45 + p * 1.35;
          const r = 21 + p * 4;
          _tPos.set(Math.cos(ang) * r, 4.5 + p * 4.0, Math.sin(ang) * r);
          _tLook.set(0, -0.5, 0);
          targetFov = 34;
        }} else if (mode === 'undock') {{
          const p = smootherstep((t - T_UNDOCK) / (DURATION - T_UNDOCK));
          _tPos.set(-4 - p * 8, 5.2 + p * 3.0, 20 + p * 12);
          _tLook.set(THREE.MathUtils.lerp(0, lyX, p), -1.0, 0);
          targetFov = 32;
        }} else {{
          _tPos.set(
            Math.cos(state.orbitPitch) * Math.cos(state.orbitYaw) * state.orbitDist,
            Math.sin(state.orbitPitch) * state.orbitDist,
            Math.cos(state.orbitPitch) * Math.sin(state.orbitYaw) * state.orbitDist
          );
          _tLook.set(0, 0, 0);
          targetFov = 36;
        }}

        const dt = t - camGimbal.lastT;
        const snap = !camGimbal.init || mode !== camGimbal.lastMode || dt < 0 || dt > 0.25;
        if (snap) {{
          camGimbal.pos.copy(_tPos); camGimbal.look.copy(_tLook); camGimbal.fov = targetFov; camGimbal.init = true;
        }} else {{
          const a = 1.0 - Math.exp(-Math.max(dt, 0.008) * 5.2);
          camGimbal.pos.lerp(_tPos, a); camGimbal.look.lerp(_tLook, a);
          camGimbal.fov = THREE.MathUtils.lerp(camGimbal.fov, targetFov, a);
        }}
        camGimbal.lastT = t; camGimbal.lastMode = mode;

        camera.fov = camGimbal.fov;
        camera.position.copy(camGimbal.pos);
        camera.lookAt(camGimbal.look);
        camera.updateProjectionMatrix();

        // Telemetry & Captions
        elRange.textContent = `${{gap.toFixed(1)}} m`;
        elVel.textContent = `${{relVel.toFixed(2)}} m/s`;
        if (t < T_CONTACT) {{
          elStatus.textContent = 'FINAL APPROACH'; elStatus.className = 'tel-v';
        }} else if (t < T_UNDOCK) {{
          elStatus.textContent = 'HARD DOCK · TRANSFER'; elStatus.className = 'tel-v locked';
        }} else {{
          elStatus.textContent = 'UNDOCKED · PDI'; elStatus.className = 'tel-v';
        }}

        let op = 0;
        if (t > 1.0 && t < 5.8) {{
          op = Math.sin(((t - 1.0) / 4.8) * Math.PI);
          elBeatTag.textContent = 'LUNAR ORBIT RENDEZVOUS // 200 KM';
          elBeatText.textContent = '环月轨道 · “梦舟”逼近“揽月”';
        }} else if (t > 10.5 && t < 15.0) {{
          op = Math.sin(((t - 10.5) / 4.5) * Math.PI);
          elBeatTag.textContent = 'HARD CAPTURE · DOCKING LOCKED';
          elBeatText.textContent = '精准对接 · 刚性锁紧完成';
        }} else if (t > 16.2 && t < 21.8) {{
          op = Math.sin(((t - 16.2) / 5.6) * Math.PI);
          elBeatTag.textContent = 'CREW TRANSFER // 2 ASTRONAUTS';
          elBeatText.textContent = '航天员穿舱转移 · 进驻“揽月”着陆器';
        }} else if (t > 23.2 && t < 27.2) {{
          op = Math.sin(((t - 23.2) / 4.0) * Math.PI);
          elBeatTag.textContent = 'UNDOCKING // DESCENT INITIATION';
          elBeatText.textContent = '组合体解锁 · 踏上登月最后一步';
        }}
        elTitle.style.opacity = op.toFixed(3);
        elScrubber.value = t.toFixed(2);
        elTime.textContent = `${{t.toFixed(1).padStart(4, '0')}} / ${{DURATION.toFixed(1)}}s`;

        audio.update(t, rcsLevel);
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
          document.querySelectorAll('#camera-group .ctrl-btn').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          document.getElementById('orbit-hint').classList.toggle('visible', state.cameraMode === 'orbit');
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

      renderer.domElement.addEventListener('pointerdown', e => {{
        if (state.cameraMode !== 'orbit') return;
        state.isDragging = true; state.lastX = e.clientX; state.lastY = e.clientY;
      }});
      window.addEventListener('pointermove', e => {{
        if (!state.isDragging || state.cameraMode !== 'orbit') return;
        state.orbitYaw -= (e.clientX - state.lastX) * 0.006;
        state.orbitPitch = THREE.MathUtils.clamp(state.orbitPitch + (e.clientY - state.lastY) * 0.005, -0.8, 1.2);
        state.lastX = e.clientX; state.lastY = e.clientY;
      }});
      window.addEventListener('pointerup', () => {{ state.isDragging = false; }});
      renderer.domElement.addEventListener('wheel', e => {{
        if (state.cameraMode !== 'orbit') return;
        state.orbitDist = THREE.MathUtils.clamp(state.orbitDist + e.deltaY * 0.04, 10, 80);
      }}, {{ passive: true }});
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

out_path = os.path.join(OUT, "shot4_lunar_orbit_docking.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Wrote {out_path}: {os.path.getsize(out_path)/1024/1024:.2f} MB")
