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
earth_day_uri = to_webp_b64(f"{INTER}/earth_tex_4k/earth_day_4k.jpg",    2048, 80)
earth_cld_uri = to_webp_b64(f"{INTER}/earth_tex_4k/earth_clouds_4k.jpg", 2048, 76)
moon_alb_1k   = to_webp_b64(f"{INTER}/moon_tex_4k/moon_albedo_4k.jpg",   1024, 78)

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>2030 中国载人登月 · 镜头五：动力下降与月面软着陆</title>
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
    .tel-v.landed {{ color: var(--green); }}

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

  <div id="cinema-brand">SHOT 05 // LANYUE POWERED DESCENT &amp; LUNAR TOUCHDOWN · 2030</div>
  <button id="audio-prompt" type="button">🔊 点击开启变推力发动机与月面着陆音效</button>

  <div id="telemetry-bar">
    <div class="tel-item"><span class="tel-k">ALTITUDE</span><span class="tel-v" id="tel-alt">280.0 m</span></div>
    <div class="tel-item"><span class="tel-k">VERT VEL</span><span class="tel-v" id="tel-vel">-18.4 m/s</span></div>
    <div class="tel-item"><span class="tel-k">STATUS</span><span class="tel-v" id="tel-status">POWERED DESCENT</span></div>
  </div>

  <div class="film-title-overlay" id="film-title-overlay">
    <div class="film-kicker" id="beat-tag">POWERED DESCENT // LUNAR SOUTH POLE</div>
    <div class="film-heading" id="beat-text">动力下降 · 飞向月面着陆区</div>
  </div>

  <div class="orbit-hint" id="orbit-hint">自由环绕：拖动旋转视角 · 滚轮缩放</div>

  <div id="director-dock">
    <button class="ctrl-btn primary" id="btn-play" type="button">暂停</button>
    <button class="ctrl-btn" id="btn-restart" type="button">重播</button>
    <input type="range" id="scrubber" min="0" max="32" step="0.02" value="0" aria-label="时间轴" />
    <span id="time-readout">00.0 / 32.0s</span>
    <span class="dock-sep"></span>
    <div id="camera-group" style="display:flex;gap:4px;">
      <button class="ctrl-btn active" data-cam="auto" type="button">导演剪辑</button>
      <button class="ctrl-btn" data-cam="braking" type="button">动力减速</button>
      <button class="ctrl-btn" data-cam="hover" type="button">悬停避障</button>
      <button class="ctrl-btn" data-cam="touchdown" type="button">月面着陆</button>
      <button class="ctrl-btn" data-cam="eva" type="button">红旗与巡视器</button>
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
      const DURATION    = 32.0;
      const T_HOVER     = 9.5;   // Begin vertical hover & obstacle avoidance
      const T_FINAL     = 16.5;  // Low-angle surface hero camera for touchdown
      const T_TOUCHDOWN = 22.4;  // Soft touchdown & engine cutoff!
      const T_EVA_CUT   = 24.4;  // Cut to Wangyu astronaut, Five-Star Red Flag & Tansuo lunar rover

      const state = {{
        time: 0, isPlaying: true, cameraMode: 'auto',
        cinemaWide: true, hudVisible: false, sfxEnabled: false, audioEnabled: false,
        orbitYaw: 0.65, orbitPitch: 0.25, orbitDist: 26,
        isDragging: false, lastX: 0, lastY: 0
      }};

      // =========================================================================
      // 1. PROCEDURAL VARIABLE-THRUST ENGINE & TOUCHDOWN SFX
      // =========================================================================
      const audio = {{
        ctx: null, master: null, engGain: null, lpFilter: null, landedTriggered: false,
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
          let b0 = 0, b1 = 0;
          for (let i = 0; i < d.length; i++) {{
            const w = Math.random() * 2 - 1;
            b0 = 0.96 * b0 + w * 0.04;
            b1 = 0.85 * b1 + w * 0.15;
            d[i] = (b0 * 1.4 + b1 * 0.6);
          }}
          const src = this.ctx.createBufferSource();
          src.buffer = buf; src.loop = true;
          this.lpFilter = this.ctx.createBiquadFilter();
          this.lpFilter.type = 'lowpass'; this.lpFilter.frequency.value = 260;
          this.engGain = this.ctx.createGain();
          this.engGain.gain.value = 0.0;
          src.connect(this.lpFilter); this.lpFilter.connect(this.engGain); this.engGain.connect(this.master);
          src.start();
        }},
        triggerTouchdown() {{
          if (!this.ctx || !state.sfxEnabled) return;
          const now = this.ctx.currentTime;
          const osc = this.ctx.createOscillator();
          const g = this.ctx.createGain();
          osc.type = 'sine';
          osc.frequency.setValueAtTime(72, now);
          osc.frequency.exponentialRampToValueAtTime(28, now + 0.35);
          g.gain.setValueAtTime(0.45, now);
          g.gain.exponentialRampToValueAtTime(0.001, now + 0.42);
          osc.connect(g); g.connect(this.master);
          osc.start(now); osc.stop(now + 0.45);
        }},
        update(t, thrust) {{
          if (!this.ctx) return;
          const now = this.ctx.currentTime;
          this.master.gain.setTargetAtTime(state.sfxEnabled ? 0.58 : 0.0, now, 0.08);
          this.engGain.gain.setTargetAtTime(thrust * 0.55, now, 0.05);
          this.lpFilter.frequency.setTargetAtTime(160 + thrust * 320, now, 0.08);
          if (t < 1.0) this.landedTriggered = false;
          if (t >= T_TOUCHDOWN && !this.landedTriggered) {{
            this.landedTriggered = true;
            this.triggerTouchdown();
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
      // 2. THREE.JS RENDERER, RAKING APOLLO SUNLIGHT & PMREM
      // =========================================================================
      const container = document.getElementById('stage');
      const renderer = new THREE.WebGLRenderer({{ antialias: true, powerPreference: 'high-performance' }});
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.setSize(window.innerWidth, window.innerHeight);
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.08;
      renderer.outputEncoding = THREE.sRGBEncoding;
      container.appendChild(renderer.domElement);

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0x000000);
      const camera = new THREE.PerspectiveCamera(36, window.innerWidth / window.innerHeight, 0.1, 18000);

      // Pure MeshBasicMaterial environment map
      const pmrem = new THREE.PMREMGenerator(renderer);
      const envScene = new THREE.Scene();
      envScene.background = new THREE.Color(0x050608);
      const envSun = new THREE.Mesh(new THREE.SphereGeometry(28, 16, 12), new THREE.MeshBasicMaterial({{ color: 0xffffff }}));
      envSun.position.set(180, 55, -90); envScene.add(envSun);
      const envGround = new THREE.Mesh(new THREE.SphereGeometry(120, 16, 12), new THREE.MeshBasicMaterial({{ color: 0x35363a }}));
      envGround.position.set(0, -140, 0); envScene.add(envGround);
      scene.environment = pmrem.fromScene(envScene, 0.04).texture;
      pmrem.dispose();

      // Dramatic low-angle raking lunar sunlight (long sculptural shadows!)
      const sunDir = new THREE.Vector3(0.84, 0.26, -0.48).normalize();
      const sunLight = new THREE.DirectionalLight(0xfff9ee, 2.35);
      sunLight.position.copy(sunDir).multiplyScalar(320);
      sunLight.castShadow = true;
      sunLight.shadow.mapSize.set(2048, 2048);
      sunLight.shadow.camera.near = 60;
      sunLight.shadow.camera.far = 650;
      const dShadow = 95;
      sunLight.shadow.camera.left = -dShadow; sunLight.shadow.camera.right = dShadow;
      sunLight.shadow.camera.top = dShadow; sunLight.shadow.camera.bottom = -dShadow;
      sunLight.shadow.bias = -0.0005;
      scene.add(sunLight);

      const bounceLight = new THREE.DirectionalLight(0x8c929c, 0.28);
      bounceLight.position.set(-100, -120, 80);
      scene.add(bounceLight);
      scene.add(new THREE.AmbientLight(0x16181e, 0.24));

      // Crisp Starfield
      const starGeo = new THREE.BufferGeometry();
      const starCount = 2600;
      const starPos = new Float32Array(starCount * 3);
      for (let i = 0; i < starCount; i++) {{
        const th = Math.random() * Math.PI * 2;
        const ph = Math.acos(Math.random() * 0.96); // Upper hemisphere stars
        const r = 6000 + Math.random() * 3000;
        starPos[i*3] = r * Math.sin(ph) * Math.cos(th);
        starPos[i*3+1] = r * Math.cos(ph) + 20;
        starPos[i*3+2] = r * Math.sin(ph) * Math.sin(th);
      }}
      starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
      scene.add(new THREE.Points(starGeo, new THREE.PointsMaterial({{ color: 0xf4f7ff, size: 1.3, sizeAttenuation: false, transparent: true, opacity: 0.82 }})));

      // =========================================================================
      // 3. REAL NASA EARTHRISE + SCULPTED 3D LUNAR SOUTH-POLE TERRAIN
      // =========================================================================
      const texLoader = new THREE.TextureLoader();
      const earthDay1k = texLoader.load("{earth_day_uri}");
      const earthCld1k = texLoader.load("{earth_cld_uri}");
      const moonAlbTex = texLoader.load("{moon_alb_1k}");
      moonAlbTex.wrapS = moonAlbTex.wrapT = THREE.RepeatWrapping;
      moonAlbTex.repeat.set(9, 9);
      [earthDay1k, earthCld1k, moonAlbTex].forEach(tx => {{ tx.anisotropy = 8; }});

      // Real blue Earth suspended low above the black lunar horizon
      const erMat = new THREE.ShaderMaterial({{
        uniforms: {{ uDay: {{ value: earthDay1k }}, uCld: {{ value: earthCld1k }}, uSunDir: {{ value: sunDir.clone() }} }},
        vertexShader: `varying vec2 vUv; varying vec3 vN; void main(){{ vUv=uv; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }}`,
        fragmentShader: `
          uniform sampler2D uDay; uniform sampler2D uCld; uniform vec3 uSunDir;
          varying vec2 vUv; varying vec3 vN;
          void main() {{
            float ndl = smoothstep(-0.08, 0.28, dot(normalize(vN), uSunDir));
            vec3 col = mix(texture2D(uDay, vUv).rgb, vec3(0.96,0.98,1.0), texture2D(uCld, vUv).r * 0.85);
            gl_FragColor = vec4(col * ndl * 1.25, 1.0);
          }}
        `
      }});
      const earthSky = new THREE.Mesh(new THREE.SphereGeometry(165, 48, 36), erMat);
      earthSky.position.set(-1450, 920, -4800);
      scene.add(earthSky);

      // Sculpted Lunar Terrain with craters (flat safe touchdown zone around x=0, z=0!)
      const craters = [
        {{ x: -34, z: -26, r: 22, d: 3.4 }},
        {{ x:  42, z: -42, r: 28, d: 4.2 }},
        {{ x: -68, z:  28, r: 34, d: 4.8 }},
        {{ x:  28, z:  32, r: 16, d: 2.3 }},
        {{ x:  14, z: -18, r: 7.5, d: 1.1 }}, // Obstacle crater Lanyue avoids during hover!
        {{ x: -120, z: -160, r: 75, d: 11.0 }},
        {{ x:  145, z: -190, r: 88, d: 13.0 }}
      ];
      function terrainH(x, z) {{
        const dist0 = Math.hypot(x, z);
        let h = Math.sin(x * 0.018) * Math.cos(z * 0.016) * 2.6 + Math.sin(x * 0.055 + z * 0.042) * 0.75;
        // Distant lunar basin rim mountains
        if (dist0 > 180) {{
          const m = Math.min(1, (dist0 - 180) / 420);
          h += m * m * (48 + 26 * Math.sin(Math.atan2(z, x) * 5.0 + 1.2) + 14 * Math.cos(Math.atan2(z, x) * 11.0));
        }}
        // Sculpted impact craters with raised rims
        for (let i = 0; i < craters.length; i++) {{
          const c = craters[i];
          const dr = Math.hypot(x - c.x, z - c.z) / c.r;
          if (dr < 1.55) {{
            if (dr < 1.0) {{
              h -= c.d * Math.cos(dr * Math.PI * 0.5);
            }} else {{
              const rim = Math.sin(((dr - 1.0) / 0.55) * Math.PI);
              h += c.d * 0.24 * rim;
            }}
          }}
        }}
        // Keep central landing pad (r < 12m) smoothly level at y = 0
        const flat = THREE.MathUtils.smoothstep(dist0, 7.0, 20.0);
        return h * flat;
      }}

      const terrGeo = new THREE.PlaneGeometry(1400, 1400, 200, 200);
      terrGeo.rotateX(-Math.PI / 2);
      const posArr = terrGeo.attributes.position.array;
      for (let i = 0; i < posArr.length; i += 3) {{
        posArr[i+1] = terrainH(posArr[i], posArr[i+2]);
      }}
      terrGeo.computeVertexNormals();
      const terrMat = new THREE.MeshStandardMaterial({{
        map: moonAlbTex,
        color: 0x62656b,
        roughness: 0.96,
        metalness: 0.02
      }});
      const terrain = new THREE.Mesh(terrGeo, terrMat);
      terrain.receiveShadow = true;
      scene.add(terrain);

      // Scattered angular lunar basalt rocks
      const rockMat = new THREE.MeshStandardMaterial({{ color: 0x46494f, roughness: 0.94, metalness: 0.04 }});
      const rockGeo = new THREE.DodecahedronGeometry(1.0, 1);
      for (let i = 0; i < 65; i++) {{
        const ang = (i * 2.39996) % (Math.PI * 2);
        const rad = 11 + Math.pow((i / 65), 0.72) * 145;
        const rx = Math.cos(ang) * rad;
        const rz = Math.sin(ang) * rad;
        const s = 0.25 + (i % 7) * 0.26;
        const rock = new THREE.Mesh(rockGeo, rockMat);
        rock.position.set(rx, terrainH(rx, rz) + s * 0.35, rz);
        rock.scale.set(s * 1.2, s * 0.75, s * 0.95);
        rock.rotation.set(i * 1.1, i * 0.7, i * 0.4);
        rock.castShadow = true; rock.receiveShadow = true;
        scene.add(rock);
      }}

      // =========================================================================
      // 4. LANYUE LUNAR LANDER WITH 4 ARTICULATED DEPLOYABLE LANDING LEGS
      // =========================================================================
      const whiteHullMat = new THREE.MeshStandardMaterial({{ color: 0xeef2f7, roughness: 0.34, metalness: 0.14 }});
      const goldFoilMat  = new THREE.MeshStandardMaterial({{ color: 0xd9a84e, roughness: 0.25, metalness: 0.88 }});
      const darkMetalMat = new THREE.MeshStandardMaterial({{ color: 0x242a34, roughness: 0.42, metalness: 0.74 }});
      const redBandMat   = new THREE.MeshStandardMaterial({{ color: 0xc82333, roughness: 0.38, metalness: 0.12 }});
      const blueBandMat  = new THREE.MeshStandardMaterial({{ color: 0x1d4e89, roughness: 0.38, metalness: 0.18 }});

      const lanyue = new THREE.Group();
      scene.add(lanyue);

      // Lower octagonal descent/landing base (local y = 2.65 when legs deployed so footpads touch y = 0!)
      const lyBase = new THREE.Mesh(new THREE.CylinderGeometry(2.15, 2.28, 2.25, 8), goldFoilMat);
      lyBase.position.y = 3.25; lyBase.castShadow = true; lyBase.receiveShadow = true;
      lanyue.add(lyBase);

      // Upper crewed lunar cabin (white-and-gold with red/blue CMSA accent bands)
      const lyCabin = new THREE.Mesh(new THREE.CylinderGeometry(1.75, 2.02, 2.75, 16), whiteHullMat);
      lyCabin.position.y = 5.65; lyCabin.castShadow = true; lyCabin.receiveShadow = true;
      lanyue.add(lyCabin);
      const lyRed = new THREE.Mesh(new THREE.CylinderGeometry(1.88, 1.92, 0.22, 24), redBandMat);
      lyRed.position.y = 6.2; lanyue.add(lyRed);
      const lyBlue = new THREE.Mesh(new THREE.CylinderGeometry(1.85, 1.88, 0.18, 24), blueBandMat);
      lyBlue.position.y = 6.42; lanyue.add(lyBlue);

      // Forward dark cabin viewports & upper docking hatch
      [-0.55, 0.55].forEach(wx => {{
        const win = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.38, 0.12), darkMetalMat);
        win.position.set(wx, 5.75, 1.82);
        win.rotation.y = wx > 0 ? 0.28 : -0.28;
        lanyue.add(win);
      }});
      const lyHatch = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.86, 0.65, 24), darkMetalMat);
      lyHatch.position.y = 7.3; lanyue.add(lyHatch);

      // High-gain parabolic comms dish
      const dish = new THREE.Mesh(new THREE.SphereGeometry(0.62, 20, 12, 0, Math.PI*2, 0, 1.15), whiteHullMat);
      dish.position.set(-1.75, 6.85, 0.55); dish.rotation.set(0.6, 0.4, 0.5);
      lanyue.add(dish);

      // 4 Articulated Deployable Landing Legs + Circular Footpads
      const legPivots = [];
      for (let i = 0; i < 4; i++) {{
        const ang = i * Math.PI / 2 + Math.PI / 4;
        const pivot = new THREE.Group();
        pivot.position.set(Math.cos(ang) * 2.1, 2.75, Math.sin(ang) * 2.1);
        pivot.rotation.y = -ang;
        lanyue.add(pivot);

        const strut = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.065, 3.45, 12), darkMetalMat);
        strut.position.set(0.62, -1.35, 0);
        strut.rotation.z = 0.44;
        strut.castShadow = true;
        pivot.add(strut);

        const pad = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.52, 0.12, 18), goldFoilMat);
        pad.position.set(1.36, -2.70, 0);
        pad.castShadow = true;
        pivot.add(pad);

        legPivots.push(pivot);
      }}

      // Variable-thrust descent engine bell + luminous vacuum plume
      const engBell = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.88, 1.1, 24, 1, true), darkMetalMat);
      engBell.position.y = 1.85; lanyue.add(engBell);

      const plumeUniforms = {{ uTime: {{ value: 0 }}, uThrust: {{ value: 1.0 }} }};
      const plumeMat = new THREE.ShaderMaterial({{
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        uniforms: plumeUniforms,
        vertexShader: `
          varying vec2 vUv; varying vec3 vN; varying vec3 vV;
          void main() {{
            vUv = uv;
            float down = 1.0 - uv.y;
            vec3 p = position;
            p.xz *= 1.0 + pow(down, 0.65) * 1.45;
            vec4 wp = modelMatrix * vec4(p, 1.0);
            vN = normalize(mat3(modelMatrix) * normal);
            vV = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }}
        `,
        fragmentShader: `
          uniform float uTime; uniform float uThrust;
          varying vec2 vUv; varying vec3 vN; varying vec3 vV;
          void main() {{
            float down = 1.0 - vUv.y;
            float edge = pow(abs(dot(normalize(vN), normalize(vV))), 1.4);
            float flick = 0.88 + 0.12 * sin(down * 36.0 - uTime * 55.0);
            float fade = pow(1.0 - down, 1.75) * smoothstep(0.0, 0.03, down);
            vec3 col = mix(vec3(1.0, 0.96, 0.86), vec3(0.55, 0.82, 1.0), smoothstep(0.05, 0.45, down));
            col = mix(col, vec3(0.95, 0.68, 0.35), smoothstep(0.45, 0.92, down));
            gl_FragColor = vec4(col * 1.85, clamp(fade * (0.35 + 0.65 * edge) * flick * uThrust * 0.92, 0.0, 1.0));
          }}
        `
      }});
      const plumeGeo = new THREE.CylinderGeometry(0.56, 1.85, 14.5, 24, 18, true);
      plumeGeo.translate(0, -7.25, 0);
      const plumeMesh = new THREE.Mesh(plumeGeo, plumeMat);
      plumeMesh.position.y = 1.45;
      lanyue.add(plumeMesh);

      const engGlow = new THREE.PointLight(0xffd296, 0.0, 65);
      engGlow.position.y = 1.1;
      lanyue.add(engGlow);

      // LiDAR hazard-avoidance scanning cone during hover
      const lidarMat = new THREE.MeshBasicMaterial({{ color: 0x38bdf8, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }});
      const lidarGeo = new THREE.ConeGeometry(8.5, 26, 28, 1, true);
      lidarGeo.translate(0, -13, 0);
      const lidarMesh = new THREE.Mesh(lidarGeo, lidarMat);
      lidarMesh.position.y = 2.0;
      lanyue.add(lidarMesh);

      // Dynamic Radial Lunar Regolith Dust Plume Sheet (blasts outward along ground below 38m!)
      const dustUniforms = {{ uTime: {{ value: 0 }}, uIntensity: {{ value: 0.0 }} }};
      const dustMat = new THREE.ShaderMaterial({{
        transparent: true, depthWrite: false, blending: THREE.NormalBlending, side: THREE.DoubleSide,
        uniforms: dustUniforms,
        vertexShader: `varying vec2 vUv; void main(){{ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }}`,
        fragmentShader: `
          uniform float uTime; uniform float uIntensity;
          varying vec2 vUv;
          float hash(vec2 p){{ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }}
          float noise(vec2 p){{
            vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
            return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y);
          }}
          void main() {{
            vec2 uv = vUv * 2.0 - 1.0;
            float r = length(uv);
            float ang = atan(uv.y, uv.x);
            float streaks = noise(vec2(ang * 14.0, r * 6.5 - uTime * 5.2));
            float streaks2 = noise(vec2(ang * 26.0 + 3.1, r * 11.0 - uTime * 8.4));
            float ring = smoothstep(0.06, 0.24, r) * (1.0 - smoothstep(0.35, 1.0, r));
            float a = ring * (0.45 + 0.55 * streaks) * (0.55 + 0.45 * streaks2) * uIntensity * 0.72;
            vec3 col = mix(vec3(0.86, 0.84, 0.80), vec3(0.55, 0.54, 0.52), r);
            gl_FragColor = vec4(col, clamp(a, 0.0, 0.82));
          }}
        `
      }});
      const dustSheet = new THREE.Mesh(new THREE.PlaneGeometry(52, 52), dustMat);
      dustSheet.rotation.x = -Math.PI / 2;
      dustSheet.position.y = 0.22;
      scene.add(dustSheet);

      // =========================================================================
      // 5. HISTORIC SURFACE EVA SCENE: WANGYU SPACESUIT, FIVE-STAR RED FLAG & TANSUO ROVER
      // =========================================================================
      const evaGroup = new THREE.Group();
      evaGroup.visible = false;
      scene.add(evaGroup);

      // Five-Star Red Flag (procedural crisp canvas texture)
      const flagCanvas = document.createElement('canvas');
      flagCanvas.width = 512; flagCanvas.height = 340;
      const fg = flagCanvas.getContext('2d');
      fg.fillStyle = '#de2910'; fg.fillRect(0, 0, 512, 340);
      function drawStar(cx, cy, r, rot) {{
        fg.save(); fg.translate(cx, cy); fg.rotate(rot);
        fg.fillStyle = '#ffde00'; fg.beginPath();
        for (let i = 0; i < 5; i++) {{
          const a1 = (i * 4 * Math.PI) / 5 - Math.PI / 2;
          fg.lineTo(Math.cos(a1) * r, Math.sin(a1) * r);
        }}
        fg.closePath(); fg.fill(); fg.restore();
      }}
      drawStar(85, 85, 42, 0);
      drawStar(168, 36, 14, 0.4); drawStar(198, 68, 14, 0.7);
      drawStar(198, 112, 14, 0.0); drawStar(168, 148, 14, 0.4);
      const flagTex = new THREE.CanvasTexture(flagCanvas);
      flagTex.encoding = THREE.sRGBEncoding;

      const flagGroup = new THREE.Group();
      flagGroup.position.set(5.4, 0, 4.2);
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 2.55, 10), whiteHullMat);
      pole.position.y = 1.27; pole.castShadow = true; flagGroup.add(pole);
      const crossbar = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 1.38, 8), whiteHullMat);
      crossbar.rotation.z = Math.PI / 2; crossbar.position.set(0.68, 2.48, 0); flagGroup.add(crossbar);
      const flagMesh = new THREE.Mesh(new THREE.PlaneGeometry(1.32, 0.88), new THREE.MeshStandardMaterial({{ map: flagTex, roughness: 0.65, side: THREE.DoubleSide }}));
      flagMesh.position.set(0.68, 2.02, 0); flagMesh.castShadow = true; flagGroup.add(flagMesh);
      evaGroup.add(flagGroup);

      // Astronaut in "Wangyu" (望宇) White-and-Gold Lunar Spacesuit
      const astro = new THREE.Group();
      astro.position.set(4.1, 0, 4.8);
      astro.rotation.y = -0.35;
      const suitWhite = new THREE.MeshStandardMaterial({{ color: 0xf4f6f9, roughness: 0.42, metalness: 0.08 }});
      const visorGold = new THREE.MeshStandardMaterial({{ color: 0xe6b450, roughness: 0.12, metalness: 0.95 }});
      // Boots & legs
      [-0.18, 0.18].forEach(lx => {{
        const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.12, 0.85, 12), suitWhite);
        leg.position.set(lx, 0.45, 0); leg.castShadow = true; astro.add(leg);
      }});
      // Torso + red stripes + PLSS backpack
      const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.25, 0.68, 16), suitWhite);
      torso.position.y = 1.18; torso.castShadow = true; astro.add(torso);
      const plss = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.62, 0.26), suitWhite);
      plss.position.set(0, 1.24, -0.26); plss.castShadow = true; astro.add(plss);
      // Helmet & golden reflective visor
      const helmet = new THREE.Mesh(new THREE.SphereGeometry(0.22, 18, 14), suitWhite);
      helmet.position.y = 1.68; helmet.castShadow = true; astro.add(helmet);
      const visor = new THREE.Mesh(new THREE.SphereGeometry(0.19, 16, 12, -0.9, 1.8, 0.4, 1.5), visorGold);
      visor.position.set(0, 1.69, 0.06); astro.add(visor);
      evaGroup.add(astro);

      // "Tansuo" (探索) Lunar Rover (~200 kg compact electric 4-wheel rover)
      const rover = new THREE.Group();
      rover.position.set(-5.8, 0, 5.4);
      rover.rotation.y = 0.55;
      const chassis = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.34, 2.35), goldFoilMat);
      chassis.position.y = 0.62; chassis.castShadow = true; rover.add(chassis);
      const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.25, 8), whiteHullMat);
      mast.position.set(0, 1.25, 0.72); rover.add(mast);
      const rDish = new THREE.Mesh(new THREE.SphereGeometry(0.36, 16, 10, 0, Math.PI*2, 0, 1.1), whiteHullMat);
      rDish.position.set(0, 1.88, 0.72); rDish.rotation.x = 0.7; rover.add(rDish);
      [[-0.95, 0.85], [0.95, 0.85], [-0.95, -0.85], [0.95, -0.85]].forEach(([wx, wz]) => {{
        const wheel = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.34, 0.24, 16), darkMetalMat);
        wheel.rotation.z = Math.PI / 2;
        wheel.position.set(wx, 0.34, wz); wheel.castShadow = true; rover.add(wheel);
      }});
      evaGroup.add(rover);

      // =========================================================================
      // 6. KINEMATICS, ROCKET-RELATIVE GIMBAL & UI
      // =========================================================================
      const smootherstep = x => {{ x = THREE.MathUtils.clamp(x, 0, 1); return x*x*x*(x*(x*6 - 15) + 10); }};

      const camGimbal = {{
        relPos: new THREE.Vector3(), relLook: new THREE.Vector3(),
        fov: 36, lastT: -1, lastMode: '', init: false
      }};
      const _tPos = new THREE.Vector3(), _tLook = new THREE.Vector3(), _anchor = new THREE.Vector3();
      const _relPos = new THREE.Vector3(), _relLook = new THREE.Vector3(), _finalLook = new THREE.Vector3();

      const elCutFader = document.getElementById('cut-fader');
      const elAlt = document.getElementById('tel-alt');
      const elVel = document.getElementById('tel-vel');
      const elStatus = document.getElementById('tel-status');
      const elTitle = document.getElementById('film-title-overlay');
      const elBeatTag = document.getElementById('beat-tag');
      const elBeatText = document.getElementById('beat-text');
      const elScrubber = document.getElementById('scrubber');
      const elTime = document.getElementById('time-readout');

      function updateScene(t) {{
        // Lanyue powered descent trajectory -> hover obstacle avoidance -> soft touchdown at (0, 0, 0)
        let lx = 0, ly = 0, lz = 0, pitchZ = 0, thrust = 0, vertVel = 0;

        if (t < T_HOVER) {{
          const u = t / T_HOVER;
          const eu = smootherstep(u);
          lx = THREE.MathUtils.lerp(-95, -10.5, eu);
          ly = THREE.MathUtils.lerp(145, 24.0, eu);
          lz = THREE.MathUtils.lerp(-28, -4.0, eu);
          pitchZ = THREE.MathUtils.lerp(-0.62, -0.08, eu);
          thrust = 0.95;
          vertVel = -THREE.MathUtils.lerp(22.0, 4.2, eu);
        }} else if (t < T_FINAL) {{
          const u = smootherstep((t - T_HOVER) / (T_FINAL - T_HOVER));
          // Lateral hazard-avoidance translation from (-10.5, 24, -4) -> (0, 14.5, 0)
          lx = THREE.MathUtils.lerp(-10.5, 0.0, u);
          ly = THREE.MathUtils.lerp(24.0, 14.5, u);
          lz = THREE.MathUtils.lerp(-4.0, 0.0, u);
          pitchZ = -0.08 * Math.sin(u * Math.PI);
          thrust = 0.72;
          vertVel = -1.4;
        }} else if (t < T_TOUCHDOWN) {{
          const u = smootherstep((t - T_FINAL) / (T_TOUCHDOWN - T_FINAL));
          lx = 0; lz = 0;
          ly = THREE.MathUtils.lerp(14.5, 0.0, u);
          pitchZ = 0;
          thrust = THREE.MathUtils.lerp(0.68, 0.45, u);
          vertVel = -THREE.MathUtils.lerp(2.4, 0.2, u);
        }} else {{
          lx = 0; ly = 0; lz = 0; pitchZ = 0;
          thrust = 0.0; vertVel = 0.0;
        }}

        lanyue.position.set(lx, ly, lz);
        lanyue.rotation.set(0, 0, pitchZ);
        lanyue.updateMatrixWorld(true);

        // Articulated landing legs unfold between t = 7.8s and 11.5s
        const legDeploy = smootherstep((t - 7.8) / 3.7);
        legPivots.forEach(p => {{
          p.rotation.z = THREE.MathUtils.lerp(1.08, 0.0, legDeploy);
        }});

        // Engine plume, ground bounce glow & LiDAR scan cone
        plumeUniforms.uTime.value = t;
        plumeUniforms.uThrust.value = thrust;
        plumeMesh.visible = thrust > 0.02;
        engGlow.intensity = thrust * 4.5;

        const lidarActive = (t > T_HOVER + 0.4 && t < T_FINAL - 0.3) ? Math.sin(((t - T_HOVER) / (T_FINAL - T_HOVER)) * Math.PI) : 0.0;
        lidarMat.opacity = lidarActive * (0.22 + 0.08 * Math.sin(t * 24));
        lidarMesh.visible = lidarActive > 0.02;

        // Radial regolith dust plume intensifies below 32m and vanishes immediately on MECO in vacuum!
        const altFactor = 1.0 - THREE.MathUtils.smoothstep(ly, 1.5, 32.0);
        const dustInt = thrust > 0.02 ? altFactor * thrust : Math.max(0, 1.0 - (t - T_TOUCHDOWN) / 0.55) * 0.65;
        dustUniforms.uTime.value = t;
        dustUniforms.uIntensity.value = dustInt;
        dustSheet.position.set(lx, 0.22, lz);
        dustSheet.visible = dustInt > 0.01;

        // Show EVA scene (Wangyu spacesuit, Five-Star Red Flag, Tansuo rover) after EVA cut
        evaGroup.visible = (t >= T_EVA_CUT - 0.1);

        // Camera choreography
        let mode = state.cameraMode;
        if (mode === 'auto') {{
          if (t < T_HOVER) mode = 'braking';
          else if (t < T_FINAL) mode = 'hover';
          else if (t < T_EVA_CUT) mode = 'touchdown';
          else mode = 'eva';
        }}

        let fade = 0;
        if (state.cameraMode === 'auto') {{
          if (t < 0.75) fade = 1.0 - smootherstep(t / 0.75);
          else if (t > T_EVA_CUT - 0.38 && t < T_EVA_CUT + 0.38) fade = 1.0 - Math.abs(t - T_EVA_CUT) / 0.38;
          else if (t > DURATION - 0.85) fade = smootherstep((t - (DURATION - 0.85)) / 0.85);
        }}
        elCutFader.style.opacity = fade.toFixed(3);

        let targetFov = 36;
        if (mode === 'braking') {{
          const p = smootherstep(t / T_HOVER);
          _tPos.set(lx + 16 - p * 4, ly + 4 - p * 3, lz + 24 - p * 6);
          _tLook.set(lx, ly + 3.5, lz);
          targetFov = 35;
        }} else if (mode === 'hover') {{
          const p = smootherstep((t - T_HOVER) / (T_FINAL - T_HOVER));
          const ang = 0.55 + p * 0.95;
          _tPos.set(lx + Math.cos(ang) * 20, ly + 3.5 - p * 4.5, lz + Math.sin(ang) * 20);
          _tLook.set(lx, ly + 2.5, lz);
          targetFov = 34;
        }} else if (mode === 'touchdown') {{
          // Dramatic low-angle surface hero shot looking up as Lanyue settles into the regolith dust!
          const p = smootherstep((t - T_FINAL) / (T_EVA_CUT - T_FINAL));
          _tPos.set(19.5 - p * 3.0, 4.4 + p * 0.4, 21.5 - p * 2.0);
          _tLook.set(0, ly * 0.65 + 2.2, 0);
          targetFov = 38 - p * 3;
        }} else if (mode === 'eva') {{
          // Reverent IMAX crane pull-back revealing Lanyue, Wangyu astronaut, Five-Star Red Flag, Tansuo rover & Earthrise!
          const p = smootherstep((t - T_EVA_CUT) / (DURATION - T_EVA_CUT));
          _tPos.set(THREE.MathUtils.lerp(11.5, 16.5, p), THREE.MathUtils.lerp(2.3, 4.6, p), THREE.MathUtils.lerp(14.5, 23.5, p));
          _tLook.set(THREE.MathUtils.lerp(2.2, 0.6, p), THREE.MathUtils.lerp(2.4, 3.6, p), THREE.MathUtils.lerp(3.0, 1.5, p));
          targetFov = 34;
        }} else {{
          _tPos.set(
            lx + Math.cos(state.orbitPitch) * Math.cos(state.orbitYaw) * state.orbitDist,
            Math.max(1.2, ly + 3.5 + Math.sin(state.orbitPitch) * state.orbitDist),
            lz + Math.cos(state.orbitPitch) * Math.sin(state.orbitYaw) * state.orbitDist
          );
          _tLook.set(lx, ly + 3.5, lz);
          targetFov = 38;
        }}

        if (mode === 'braking' || mode === 'hover' || mode === 'orbit') {{
          _anchor.copy(lanyue.position);
        }} else {{
          _anchor.set(0, 0, 0);
        }}
        _relPos.copy(_tPos).sub(_anchor);
        _relLook.copy(_tLook).sub(_anchor);

        const dt = t - camGimbal.lastT;
        const snap = !camGimbal.init || mode !== camGimbal.lastMode || dt < 0 || dt > 0.25;
        if (snap) {{
          camGimbal.relPos.copy(_relPos); camGimbal.relLook.copy(_relLook); camGimbal.fov = targetFov; camGimbal.init = true;
        }} else {{
          const a = 1.0 - Math.exp(-Math.max(dt, 0.008) * 5.2);
          camGimbal.relPos.lerp(_relPos, a); camGimbal.relLook.lerp(_relLook, a);
          camGimbal.fov = THREE.MathUtils.lerp(camGimbal.fov, targetFov, a);
        }}
        camGimbal.lastT = t; camGimbal.lastMode = mode;

        camera.fov = camGimbal.fov;
        camera.position.copy(_anchor).add(camGimbal.relPos);
        _finalLook.copy(_anchor).add(camGimbal.relLook);
        camera.lookAt(_finalLook);
        camera.updateProjectionMatrix();

        // Telemetry & Captions
        elAlt.textContent = `${{ly.toFixed(1)}} m`;
        elVel.textContent = `${{vertVel.toFixed(1)}} m/s`;
        if (t < T_HOVER) {{ elStatus.textContent = 'POWERED BRAKING'; elStatus.className = 'tel-v'; }}
        else if (t < T_FINAL) {{ elStatus.textContent = 'HOVER AVOIDANCE'; elStatus.className = 'tel-v'; }}
        else if (t < T_TOUCHDOWN) {{ elStatus.textContent = 'FINAL DESCENT'; elStatus.className = 'tel-v'; }}
        else {{ elStatus.textContent = 'LUNAR TOUCHDOWN'; elStatus.className = 'tel-v landed'; }}

        let op = 0;
        if (t > 1.0 && t < 6.5) {{
          op = Math.sin(((t - 1.0) / 5.5) * Math.PI);
          elBeatTag.textContent = 'POWERED DESCENT // LUNAR SOUTH POLE';
          elBeatText.textContent = '动力下降 · 变推力精准减速';
        }} else if (t > 10.2 && t < 15.6) {{
          op = Math.sin(((t - 10.2) / 5.4) * Math.PI);
          elBeatTag.textContent = 'OBSTACLE AVOIDANCE · GEAR DEPLOYED';
          elBeatText.textContent = '着陆腿展开 · 悬停激光避障';
        }} else if (t > 18.2 && t < 23.6) {{
          op = Math.sin(((t - 18.2) / 5.4) * Math.PI);
          elBeatTag.textContent = 'TOUCHDOWN // ENGINE SHUTDOWN';
          elBeatText.textContent = '月尘飞扬 · “揽月”稳稳落月';
        }} else if (t > 25.0 && t < 31.0) {{
          op = Math.sin(((t - 25.0) / 6.0) * Math.PI);
          elBeatTag.textContent = 'CHINA CREWED LUNAR LANDING · 2030';
          elBeatText.textContent = '五星红旗插上月面 · “望宇”与“探索”巡视';
        }}
        elTitle.style.opacity = op.toFixed(3);
        elScrubber.value = t.toFixed(2);
        elTime.textContent = `${{t.toFixed(1).padStart(4, '0')}} / ${{DURATION.toFixed(1)}}s`;

        audio.update(t, thrust);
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
        state.orbitPitch = THREE.MathUtils.clamp(state.orbitPitch + (e.clientY - state.lastY) * 0.005, 0.02, 1.3);
        state.lastX = e.clientX; state.lastY = e.clientY;
      }});
      window.addEventListener('pointerup', () => {{ state.isDragging = false; }});
      renderer.domElement.addEventListener('wheel', e => {{
        if (state.cameraMode !== 'orbit') return;
        state.orbitDist = THREE.MathUtils.clamp(state.orbitDist + e.deltaY * 0.04, 8, 90);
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

out_path = os.path.join(OUT, "shot5_lunar_descent_landing.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Wrote {out_path}: {os.path.getsize(out_path)/1024/1024:.2f} MB")
