import base64, io
from PIL import Image

def img_to_b64(path, max_w=1400, fmt='JPEG', quality=80):
    im = Image.open(path)
    if im.width > max_w:
        h = int(im.height * (max_w / im.width))
        im = im.resize((max_w, h), Image.LANCZOS)
    buf = io.BytesIO()
    if fmt == 'JPEG':
        im = im.convert('RGB')
        im.save(buf, format='JPEG', quality=quality, optimize=True)
        mime = 'image/jpeg'
    else:
        im.save(buf, format='PNG', optimize=True)
        mime = 'image/png'
    return f"data:{mime};base64," + base64.b64encode(buf.getvalue()).decode('ascii')

earth_day_b64   = img_to_b64('artifacts/file_generation/ttl=63d/intermediate/earth_tex/earth_day.jpg', 1400, 'JPEG', 78)
earth_night_b64 = img_to_b64('artifacts/file_generation/ttl=63d/intermediate/earth_tex/earth_night.jpg', 1024, 'JPEG', 74)
earth_cloud_b64 = img_to_b64('artifacts/file_generation/ttl=63d/intermediate/earth_tex/earth_clouds.png', 1024, 'PNG')
moon_small_b64  = img_to_b64('artifacts/file_generation/ttl=63d/intermediate/moon_tex/2k_moon.jpg', 512, 'JPEG', 78)

html = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>2030 中国载人登月 · 镜头 3：长征十号载人构型托举“梦舟”发射与抛逃逸塔</title>
  <style>
    :root {
      --bg: #02040a;
      --ink: #f4f6fa;
      --muted: #8b9bb0;
      --gold: #f0b96b;
      --blue: #6cb4ff;
      --bar-h: 9.2vh;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 100%; height: 100%; overflow: hidden;
      background: var(--bg); color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", "Noto Sans SC", sans-serif;
      -webkit-font-smoothing: antialiased; user-select: none;
    }
    #viewport { position: fixed; inset: 0; z-index: 1; cursor: grab; }
    #viewport:active { cursor: grabbing; }
    #cinema-vignette {
      position: fixed; inset: 0; z-index: 2; pointer-events: none;
      background: radial-gradient(ellipse 84% 76% at 50% 50%, rgba(0,0,0,0) 52%, rgba(0,0,0,0.48) 100%);
    }
    #cut-fader {
      position: fixed; inset: 0; z-index: 9; pointer-events: none;
      background: #000; opacity: 0; transition: opacity 0.04s linear;
    }
    .letterbox-bar {
      position: fixed; left: 0; right: 0; height: var(--bar-h);
      background: #000; z-index: 10; pointer-events: none; transition: height 0.45s ease;
    }
    .letterbox-top { top: 0; }
    .letterbox-bottom { bottom: 0; }
    body:not(.cinema-wide) .letterbox-bar { height: 0; }

    #audio-prompt {
      position: fixed; top: calc(var(--bar-h) + 14px); right: 24px;
      z-index: 16; padding: 7px 15px; border-radius: 999px;
      background: rgba(12, 16, 26, 0.80);
      border: 1px solid rgba(240, 185, 107, 0.52);
      backdrop-filter: blur(12px);
      color: #f8e2be; font-size: 12px; letter-spacing: 0.06em;
      cursor: pointer; transition: opacity 0.45s ease, transform 0.25s ease;
      box-shadow: 0 4px 20px rgba(0,0,0,0.55);
    }
    #audio-prompt:hover { transform: scale(1.03); border-color: #ffd38e; }
    #audio-prompt.hidden { opacity: 0; pointer-events: none; }

    .cinema-watermark {
      position: fixed; top: calc(var(--bar-h) + 18px); left: 26px; z-index: 12;
      pointer-events: none; display: flex; align-items: center; gap: 10px; opacity: 0.74;
    }
    .wm-line { width: 18px; height: 1px; background: rgba(255,255,255,0.45); }
    .wm-text {
      font-size: 10px; font-weight: 500; letter-spacing: 0.22em;
      text-transform: uppercase; color: rgba(244,246,250,0.82);
      font-variant-numeric: tabular-nums;
    }

    #hud-layer { position: fixed; inset: 0; z-index: 12; pointer-events: none; transition: opacity 0.35s ease; }
    body.hud-hidden #hud-layer { opacity: 0; }
    .telemetry-strip {
      position: fixed; bottom: calc(var(--bar-h) + 16px); left: 26px;
      display: flex; gap: 22px; padding: 8px 16px; border-radius: 4px;
      background: rgba(6, 10, 18, 0.62); border-left: 2px solid var(--gold);
      backdrop-filter: blur(10px);
    }
    .tel-metric { display: flex; flex-direction: column; gap: 2px; }
    .tel-k { font-size: 9px; letter-spacing: 0.16em; color: var(--muted); text-transform: uppercase; }
    .tel-v { font-size: 13px; font-weight: 600; font-variant-numeric: tabular-nums; color: #f4f6fa; }
    .tel-v.gold { color: var(--gold); }
    .tel-v.blue { color: var(--blue); }

    .film-title-overlay {
      position: fixed; left: 50%; bottom: calc(var(--bar-h) + 28px);
      transform: translateX(-50%); z-index: 11; pointer-events: none;
      text-align: center; opacity: 0; transition: opacity 0.45s ease;
      text-shadow: 0 2px 24px rgba(0,0,0,0.92);
    }
    .film-kicker {
      font-size: 10px; letter-spacing: 0.30em; text-transform: uppercase;
      color: var(--gold); margin-bottom: 6px;
    }
    .film-heading {
      font-size: clamp(18px, 2.3vw, 27px); font-weight: 300;
      letter-spacing: 0.20em; color: #ffffff; white-space: nowrap;
    }

    #director-dock {
      position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%);
      z-index: 20; display: flex; align-items: center; gap: 6px; flex-wrap: nowrap;
      padding: 6px 12px; border-radius: 999px;
      background: rgba(8, 12, 20, 0.74); border: 1px solid rgba(255,255,255,0.12);
      backdrop-filter: blur(14px); opacity: 0.28; transition: opacity 0.3s ease;
      max-width: 96vw; overflow-x: auto;
    }
    #director-dock:hover { opacity: 1; }
    .ctrl-btn {
      appearance: none; border: 1px solid transparent; background: transparent;
      color: rgba(235, 240, 248, 0.84); font-size: 11px; letter-spacing: 0.04em;
      padding: 4px 9px; border-radius: 999px; cursor: pointer; white-space: nowrap;
      transition: all 0.2s ease;
    }
    .ctrl-btn:hover { background: rgba(255,255,255,0.10); color: #fff; }
    .ctrl-btn.active {
      background: rgba(240, 185, 107, 0.22); border-color: rgba(240, 185, 107, 0.56); color: #fde4bc;
    }
    .ctrl-btn.primary { background: rgba(255,255,255,0.14); color: #fff; font-weight: 500; }
    .dock-sep { width: 1px; height: 14px; background: rgba(255,255,255,0.14); margin: 0 2px; }
    input[type="range"]#scrubber { width: 110px; height: 3px; accent-color: var(--gold); cursor: pointer; }
    #time-readout { font-size: 10px; color: var(--muted); font-variant-numeric: tabular-nums; min-width: 64px; text-align: center; }
    .orbit-hint {
      position: fixed; top: calc(var(--bar-h) + 56px); right: 24px; z-index: 12;
      font-size: 11px; color: rgba(244,246,250,0.68); background: rgba(8,12,20,0.6);
      padding: 4px 10px; border-radius: 4px; pointer-events: none; opacity: 0; transition: opacity 0.3s ease;
    }
    body.orbit-mode .orbit-hint { opacity: 1; }
  </style>
</head>
<body class="cinema-wide hud-hidden">
  <div id="viewport"></div>
  <div id="cinema-vignette"></div>
  <div id="cut-fader"></div>
  <div class="letterbox-bar letterbox-top"></div>
  <div class="letterbox-bar letterbox-bottom"></div>

  <button id="audio-prompt" type="button">🔊 点击开启“梦舟”暮色发射与抛逃逸塔音效</button>

  <div class="cinema-watermark">
    <span class="wm-line"></span>
    <span class="wm-text">SHOT 03 // CZ-10 (92.5M) · MENGZHOU CREWED LAUNCH · 3 ASTRONAUTS</span>
  </div>

  <div id="hud-layer">
    <div class="telemetry-strip">
      <div class="tel-metric">
        <span class="tel-k">ALTITUDE</span>
        <span class="tel-v blue" id="tel-alt">0.0 km</span>
      </div>
      <div class="tel-metric">
        <span class="tel-k">VELOCITY</span>
        <span class="tel-v gold" id="tel-vel">0.00 km/s</span>
      </div>
      <div class="tel-metric">
        <span class="tel-k">CREW</span>
        <span class="tel-v" id="tel-crew">3 TAIKONAUTS · NOMINAL</span>
      </div>
      <div class="tel-metric">
        <span class="tel-k">STAGE</span>
        <span class="tel-v" id="tel-stage">DUSK PAD READY</span>
      </div>
    </div>
  </div>

  <div class="film-title-overlay" id="film-title-overlay">
    <div class="film-kicker" id="beat-tag">WENCHANG PAD 3 // BLUE-HOUR TWILIGHT</div>
    <div class="film-heading" id="beat-text">暮色点兵 · 梦舟待发</div>
  </div>

  <div class="orbit-hint">自由环绕：拖动旋转视角 · 滚轮缩放</div>

  <div id="director-dock">
    <button class="ctrl-btn primary" id="btn-play" type="button">暂停</button>
    <button class="ctrl-btn" id="btn-restart" type="button">重播</button>
    <input type="range" id="scrubber" min="0" max="26" step="0.02" value="0" aria-label="时间轴" />
    <span id="time-readout">00.0 / 26.0s</span>
    <span class="dock-sep"></span>
    <button class="ctrl-btn active" data-cam="auto" type="button">导演剪辑</button>
    <button class="ctrl-btn" data-cam="dusk" type="button">暮色待发</button>
    <button class="ctrl-btn" data-cam="liftoff" type="button">烈焰破暮</button>
    <button class="ctrl-btn" data-cam="les" type="button">抛逃逸塔</button>
    <button class="ctrl-btn" data-cam="orbitview" type="button">展翼追月</button>
    <button class="ctrl-btn" data-cam="orbit" type="button">自由</button>
    <span class="dock-sep"></span>
    <button class="ctrl-btn active" id="btn-wide" type="button">2.39:1</button>
    <button class="ctrl-btn" id="btn-hud" type="button">遥测</button>
    <button class="ctrl-btn" id="btn-audio" type="button">🔇 音效</button>
  </div>

  <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
  <script>
    (function () {
      'use strict';

      // =========================================================================
      // 1. TIMELINE CONSTANTS (26.0s 4-Act Crewed Mengzhou Launch & LES Jettison)
      // =========================================================================
      const DURATION      = 26.0;
      const T_CUT_LIFT    = 5.2;  // Hard ignition impact cut at dusk pad!
      const T_IGNITION    = 5.25; // 21 YF-100K/L engines ignite — turning dusk into gold!
      const T_LIFTOFF     = 6.4;  // 92.5m CZ-10 crewed stack clears tower
      const T_CUT_LES     = 12.4; // Cut to 80mm high-altitude telephoto for Escape Tower Jettison!
      const T_LES_JET     = 13.8; // Pyrotechnic LES separation — revealing Mengzhou Crewed Capsule!
      const T_CUT_ORBIT   = 19.0; // Velvety dissolve into quiet orbital wing-deployment over blue Earth
      const T_WINGS_OPEN  = 19.8; // Mengzhou twin solar wings unfold toward the Moon

      const state = {
        time: 0,
        playing: true,
        cameraMode: 'auto',
        audioEnabled: false,
        orbitYaw: 0.58,
        orbitPitch: 0.16,
        orbitDist: 92,
        isDragging: false,
        lastX: 0, lastY: 0
      };

      // =========================================================================
      // 2. SYNTHESIZED TWILIGHT LAUNCH & ESCAPE-TOWER JETTISON SFX ENGINE
      // =========================================================================
      class LaunchAudio {
        constructor() {
          this.ctx = null; this.ready = false;
          this.master = null; this.roarGain = null; this.subGain = null; this.humGain = null;
          this.fired = { ign: false, les: false, wings: false };
        }
        init() {
          if (this.ready) {
            if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume();
            return;
          }
          const AC = window.AudioContext || window.webkitAudioContext;
          if (!AC) return;
          this.ctx = new AC();
          this.master = this.ctx.createGain();
          this.master.gain.value = 0.0;
          this.master.connect(this.ctx.destination);

          const len = this.ctx.sampleRate * 3;
          const buf = this.ctx.createBuffer(1, len, this.ctx.sampleRate);
          const d = buf.getChannelData(0);
          let b0 = 0, b1 = 0, b2 = 0;
          for (let i = 0; i < len; i++) {
            const w = Math.random() * 2 - 1;
            b0 = 0.996 * b0 + w * 0.032;
            b1 = 0.984 * b1 + w * 0.035;
            b2 = 0.945 * b2 + w * 0.052;
            d[i] = (b0 + b1 + b2 + w * 0.22) * 0.48;
          }

          // 21-engine heavy kerosene-LOX crackling roar
          const src = this.ctx.createBufferSource();
          src.buffer = buf; src.loop = true;
          const lp = this.ctx.createBiquadFilter();
          lp.type = 'lowpass'; lp.frequency.value = 340; lp.Q.value = 0.9;
          this.roarGain = this.ctx.createGain(); this.roarGain.gain.value = 0.0;
          src.connect(lp); lp.connect(this.roarGain); this.roarGain.connect(this.master);
          src.start();

          // Deep tectonic sub-bass rumble
          const sub = this.ctx.createOscillator();
          sub.type = 'sawtooth'; sub.frequency.value = 36;
          const subLP = this.ctx.createBiquadFilter();
          subLP.type = 'lowpass'; subLP.frequency.value = 85;
          this.subGain = this.ctx.createGain(); this.subGain.gain.value = 0.0;
          sub.connect(subLP); subLP.connect(this.subGain); this.subGain.connect(this.master);
          sub.start();

          // Subtle coastal pad floodlight / orbital hum
          const hum = this.ctx.createOscillator();
          hum.type = 'sine'; hum.frequency.value = 54;
          this.humGain = this.ctx.createGain(); this.humGain.gain.value = 0.12;
          hum.connect(this.humGain); this.humGain.connect(this.master);
          hum.start();

          this.ready = true;
        }
        reset() { this.fired = { ign: false, les: false, wings: false }; }
        playLESWhoosh() {
          if (!this.ready || !state.audioEnabled) return;
          const now = this.ctx.currentTime;
          // Crisp pyrotechnic bolt clank + short high-pitch solid-rocket escape motor whoosh
          const o = this.ctx.createOscillator();
          const g = this.ctx.createGain();
          o.type = 'triangle';
          o.frequency.setValueAtTime(190, now);
          o.frequency.exponentialRampToValueAtTime(42, now + 0.22);
          g.gain.setValueAtTime(0.60, now);
          g.gain.exponentialRampToValueAtTime(0.001, now + 0.26);
          o.connect(g); g.connect(this.master);
          o.start(now); o.stop(now + 0.28);
        }
        playChime(f) {
          if (!this.ready || !state.audioEnabled) return;
          const now = this.ctx.currentTime;
          const o = this.ctx.createOscillator();
          const g = this.ctx.createGain();
          o.type = 'sine'; o.frequency.setValueAtTime(f, now);
          g.gain.setValueAtTime(0.0, now);
          g.gain.linearRampToValueAtTime(0.08, now + 0.02);
          g.gain.exponentialRampToValueAtTime(0.0008, now + 0.42);
          o.connect(g); g.connect(this.master);
          o.start(now); o.stop(now + 0.46);
        }
        update(t, thrust, inSpace) {
          if (!this.ready) return;
          const now = this.ctx.currentTime;
          const on = state.audioEnabled && state.playing;
          this.master.gain.setTargetAtTime(on ? 0.72 : 0.0, now, 0.06);
          const atm = 1.0 - inSpace;
          this.roarGain.gain.setTargetAtTime(thrust * atm * 0.78, now, 0.06);
          this.subGain.gain.setTargetAtTime(thrust * (0.28 + atm * 0.35), now, 0.06);
          if (on) {
            if (t >= T_IGNITION && !this.fired.ign) { this.fired.ign = true; this.playChime(660); }
            if (t >= T_LES_JET && !this.fired.les) { this.fired.les = true; this.playLESWhoosh(); }
            if (t >= T_WINGS_OPEN && !this.fired.wings) { this.fired.wings = true; this.playChime(880); }
          }
        }
      }
      const sfx = new LaunchAudio();

      // =========================================================================
      // 3. THREE.JS RENDERER & r128-SAFE BLUE-HOUR TWILIGHT PMREM ENVIRONMENT
      // =========================================================================
      const container = document.getElementById('viewport');
      const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(window.innerWidth, window.innerHeight);
      renderer.outputEncoding = THREE.sRGBEncoding;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 0.94;
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      container.appendChild(renderer.domElement);

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0x050a18);
      scene.fog = new THREE.FogExp2(0x0b152c, 0.00038);
      const camera = new THREE.PerspectiveCamera(36, window.innerWidth / window.innerHeight, 0.2, 32000);

      function bakeTwilightEnv() {
        const pmrem = new THREE.PMREMGenerator(renderer);
        const envScene = new THREE.Scene();
        envScene.background = new THREE.Color(0x0b1630);

        const duskBand = new THREE.Mesh(
          new THREE.PlaneGeometry(60, 18),
          new THREE.MeshBasicMaterial({ color: 0x6b3e2e, side: THREE.DoubleSide })
        );
        duskBand.position.set(0, -4, -36);
        duskBand.lookAt(0, 0, 0);
        envScene.add(duskBand);

        const floodPanel = new THREE.Mesh(
          new THREE.PlaneGeometry(18, 18),
          new THREE.MeshBasicMaterial({ color: 0xffe8c2, side: THREE.DoubleSide })
        );
        floodPanel.position.set(24, 12, 26);
        floodPanel.lookAt(0, 0, 0);
        envScene.add(floodPanel);

        const rt = pmrem.fromScene(envScene, 0.04);
        pmrem.dispose();
        return rt.texture;
      }
      scene.environment = bakeTwilightEnv();

      // Twilight sky dome (deep indigo zenith -> burnt-amber dusk horizon -> fades to deep space black at altitude!)
      const skyUniforms = { uSpaceFade: { value: 0.0 } };
      const skyMat = new THREE.ShaderMaterial({
        side: THREE.BackSide, depthWrite: false, uniforms: skyUniforms,
        vertexShader: `
          varying vec3 vDir;
          void main() {
            vDir = normalize(position);
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          uniform float uSpaceFade;
          varying vec3 vDir;
          void main() {
            float h = clamp(vDir.y, 0.0, 1.0);
            vec3 zenith = vec3(0.025, 0.055, 0.145);
            vec3 mid    = vec3(0.07, 0.13, 0.28);
            vec3 dusk   = vec3(0.42, 0.22, 0.14);
            vec3 col = mix(dusk, mid, smoothstep(0.0, 0.14, h));
            col = mix(col, zenith, smoothstep(0.12, 0.62, h));
            col = mix(col, vec3(0.002, 0.004, 0.010), uSpaceFade);
            gl_FragColor = vec4(col, 1.0);
          }
        `
      });
      const skyDome = new THREE.Mesh(new THREE.SphereGeometry(14000, 32, 24), skyMat);
      scene.add(skyDome);

      // Crisp stars (subtle in blue-hour dusk, full brilliance in orbit)
      const starCount = 3200;
      const starPos = new Float32Array(starCount * 3);
      for (let i = 0; i < starCount; i++) {
        const th = Math.random() * Math.PI * 2;
        const ph = Math.acos(2 * Math.random() - 1);
        const r = 12500 + Math.random() * 1000;
        starPos[i * 3]     = r * Math.sin(ph) * Math.cos(th);
        starPos[i * 3 + 1] = r * Math.cos(ph);
        starPos[i * 3 + 2] = r * Math.sin(ph) * Math.sin(th);
      }
      const starGeo = new THREE.BufferGeometry();
      starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
      const starMat = new THREE.PointsMaterial({ color: 0xeaf2ff, size: 14, transparent: true, opacity: 0.25, depthWrite: false });
      scene.add(new THREE.Points(starGeo, starMat));

      // =========================================================================
      // 4. LIGHTING (BLUE-HOUR TWILIGHT FLOODLIGHTS + ORBITAL SUN + IGNITION GLOW)
      // =========================================================================
      scene.add(new THREE.AmbientLight(0x1b2b4a, 0.36));

      const sunDir = new THREE.Vector3(0.72, 0.42, 0.55).normalize();
      const keyLight = new THREE.DirectionalLight(0xffdfb8, 2.25);
      keyLight.position.copy(sunDir).multiplyScalar(600);
      keyLight.castShadow = true;
      keyLight.shadow.mapSize.set(2048, 2048);
      keyLight.shadow.camera.near = 200;
      keyLight.shadow.camera.far = 1100;
      keyLight.shadow.camera.left = -110;
      keyLight.shadow.camera.right = 110;
      keyLight.shadow.camera.top = 140;
      keyLight.shadow.camera.bottom = -40;
      scene.add(keyLight);
      scene.add(keyLight.target);

      // Pad twilight floodlight illuminating the gleaming white 92.5m CZ-10 & needle escape tower
      const floodLight = new THREE.PointLight(0xffdca8, 1.55, 220, 1.5);
      floodLight.position.set(36, 26, 44);
      scene.add(floodLight);

      const engineGlow = new THREE.PointLight(0xff9b38, 0.0, 320, 1.35);
      scene.add(engineGlow);

      // =========================================================================
      // 5. WENCHANG PAD 3 AT BLUE-HOUR TWILIGHT (TRUE-SCALE TREELINE & OCEAN)
      // =========================================================================
      const groundGroup = new THREE.Group();
      scene.add(groundGroup);

      // Coastal terrain & twilight South China Sea
      const terrain = new THREE.Mesh(
        new THREE.CircleGeometry(3200, 64),
        new THREE.MeshStandardMaterial({ color: 0x0e1c16, roughness: 0.96, metalness: 0.0 })
      );
      terrain.rotation.x = -Math.PI / 2;
      terrain.position.y = -0.4;
      terrain.receiveShadow = true;
      groundGroup.add(terrain);

      const ocean = new THREE.Mesh(
        new THREE.PlaneGeometry(7000, 7000),
        new THREE.MeshStandardMaterial({ color: 0x0b1f3a, roughness: 0.24, metalness: 0.58 })
      );
      ocean.rotation.x = -Math.PI / 2;
      ocean.position.set(1400, -0.65, -800);
      groundGroup.add(ocean);

      // Concrete launch pad apron & deep dual flame trench pedestal
      const concreteMat = new THREE.MeshStandardMaterial({ color: 0x3b424c, roughness: 0.88, metalness: 0.06 });
      const apron = new THREE.Mesh(new THREE.CylinderGeometry(84, 96, 2.2, 36), concreteMat);
      apron.position.y = -0.8;
      apron.receiveShadow = true;
      groundGroup.add(apron);

      const pedestal = new THREE.Mesh(new THREE.BoxGeometry(36, 11.5, 28), concreteMat);
      pedestal.position.set(0, 5.2, 0);
      pedestal.castShadow = true; pedestal.receiveShadow = true;
      groundGroup.add(pedestal);

      // 120m Open-Truss Red & Steel Wenchang Launch Tower
      const towerRedMat  = new THREE.MeshStandardMaterial({ color: 0xb71c1c, roughness: 0.44, metalness: 0.62 });
      const towerGrayMat = new THREE.MeshStandardMaterial({ color: 0x626e7e, roughness: 0.46, metalness: 0.72 });
      const towerGroup = new THREE.Group();
      towerGroup.position.set(-22, 0, -2);
      groundGroup.add(towerGroup);

      const tH = 118;
      [[-6, -6], [6, -6], [-6, 6], [6, 6]].forEach(([cx, cz]) => {
        const col = new THREE.Mesh(new THREE.BoxGeometry(0.92, tH, 0.92), towerGrayMat);
        col.position.set(cx, tH / 2, cz);
        towerGroup.add(col);
      });
      for (let lv = 0; lv < 11; lv++) {
        const y = 8 + lv * 10.2;
        const m = (lv % 2 === 1) ? towerRedMat : towerGrayMat;
        const b1 = new THREE.Mesh(new THREE.BoxGeometry(12.6, 0.75, 0.75), m);
        b1.position.set(0, y, 6); towerGroup.add(b1);
        const b2 = b1.clone(); b2.position.z = -6; towerGroup.add(b2);
        const b3 = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.75, 12.6), m);
        b3.position.set(6, y, 0); towerGroup.add(b3);
        const b4 = b3.clone(); b4.position.x = -6; towerGroup.add(b4);
      }
      // Red swing arms & top hammerhead crane
      const swingArms = [];
      [34, 56, 76].forEach(ay => {
        const piv = new THREE.Group();
        piv.position.set(6, ay, 0);
        const arm = new THREE.Mesh(new THREE.BoxGeometry(14.8, 0.9, 1.2), towerRedMat);
        arm.position.x = 7.4;
        piv.add(arm);
        towerGroup.add(piv);
        swingArms.push(piv);
      });
      const jib = new THREE.Mesh(new THREE.BoxGeometry(24, 1.4, 2.0), towerRedMat);
      jib.position.set(6, tH + 1.2, 0);
      towerGroup.add(jib);

      // 4 Coastal Lightning Protection Towers
      [[54, 48], [-64, 48], [54, -52], [-64, -52]].forEach(([lx, lz]) => {
        const lt = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.85, 124, 6), towerGrayMat);
        lt.position.set(lx, 62, lz);
        groundGroup.add(lt);
      });

      // True-Scale Distant Hainan Coastal Treeline (outside 215m blast perimeter, 4-8m realistic height!)
      const treeCount = 380;
      const clusterGeo = new THREE.IcosahedronGeometry(4.2, 1);
      const treeMat = new THREE.MeshStandardMaterial({ color: 0x0e2014, roughness: 0.96, metalness: 0.0, envMapIntensity: 0.14 });
      const treeInst = new THREE.InstancedMesh(clusterGeo, treeMat, treeCount);
      const tDummy = new THREE.Object3D();
      let placed = 0;
      for (let i = 0; i < 1100 && placed < treeCount; i++) {
        const tb = (i / 1100) * Math.PI * 2;
        const jit = (i * 73.13) % 1.0;
        const rad = 218 + jit * jit * 320;
        const px = -100 + Math.cos(tb * 7.0 + jit) * rad;
        const pz = 50 + Math.sin(tb * 7.0 + jit) * rad;
        if (Math.hypot(px, pz) < 210) continue;
        if (px > 140 && pz < 110) continue;
        const sx = 2.4 + ((i * 0.618) % 2.4);
        const sy = 0.85 + ((i * 0.382) % 0.9);
        tDummy.position.set(px, sy * 2.1 - 1.2, pz);
        tDummy.scale.set(sx, sy, sx);
        tDummy.updateMatrix();
        treeInst.setMatrixAt(placed++, tDummy.matrix);
      }
      treeInst.count = placed;
      treeInst.instanceMatrix.needsUpdate = true;
      groundGroup.add(treeInst);

      // Subtle dusk floodlight volumetric cone beams aimed at CZ-10
      const beamMat = new THREE.MeshBasicMaterial({
        color: 0xffe6bd, transparent: true, opacity: 0.0,
        blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide
      });
      [[42, 0, 42], [-46, 0, 44]].forEach(([bx, by, bz]) => {
        const bg = new THREE.ConeGeometry(16, 115, 20, 1, true);
        bg.translate(0, 57.5, 0);
        const bm = new THREE.Mesh(bg, beamMat);
        bm.position.set(bx, 1, bz);
        bm.lookAt(0, 58, 0);
        bm.rotateX(Math.PI / 2);
        groundGroup.add(bm);
      });

      // =========================================================================
      // 6. PURE SAPPHIRE-BLUE NASA EARTH & DISTANT MOON (FOR ACTS 3 & 4)
      // =========================================================================
      const texLoader = new THREE.TextureLoader();
      const earthDayTex   = texLoader.load("__EARTH_DAY__");
      const earthNightTex = texLoader.load("__EARTH_NIGHT__");
      const earthCloudTex = texLoader.load("__EARTH_CLOUD__");
      const moonDestTex   = texLoader.load("__MOON_SMALL__");

      const earthGroup = new THREE.Group();
      const EARTH_R = 2300;
      const earthMat = new THREE.ShaderMaterial({
        uniforms: {
          uDay: { value: earthDayTex },
          uNight: { value: earthNightTex },
          uClouds: { value: earthCloudTex },
          uSunDir: { value: new THREE.Vector3(0.68, 0.56, -0.47).normalize() }
        },
        vertexShader: `
          varying vec2 vUv; varying vec3 vNorm; varying vec3 vView;
          void main() {
            vUv = uv;
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vNorm = normalize(mat3(modelMatrix) * normal);
            vView = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform sampler2D uDay; uniform sampler2D uNight; uniform sampler2D uClouds; uniform vec3 uSunDir;
          varying vec2 vUv; varying vec3 vNorm; varying vec3 vView;
          void main() {
            vec3 n = normalize(vNorm);
            vec3 v = normalize(vView);
            float ndl = dot(n, uSunDir);
            float dayMask = smoothstep(-0.12, 0.22, ndl);
            vec3 dayCol = pow(texture2D(uDay, vUv).rgb, vec3(2.2));
            vec3 nightCol = pow(texture2D(uNight, vUv).rgb, vec3(2.0)) * vec3(1.25, 0.86, 0.48) * 1.65;
            float clouds = pow(texture2D(uClouds, vUv).r, 1.6);
            vec3 lit = mix(dayCol * 1.15, vec3(0.88, 0.92, 0.98), clouds * 0.80) * (0.05 + 1.10 * max(ndl, 0.0));
            vec3 dark = nightCol * (1.0 - clouds * 0.7) + vec3(0.002, 0.005, 0.012);
            float fresnel = pow(1.0 - max(dot(n, v), 0.0), 3.8);
            vec3 atmoRim = vec3(0.14, 0.56, 1.0) * fresnel * (0.18 + 1.25 * dayMask);
            vec3 col = mix(dark, lit * vec3(0.68, 0.78, 0.92), dayMask) + atmoRim;
            gl_FragColor = vec4(pow(max(col, vec3(0.0)), vec3(1.0 / 2.2)), 1.0);
          }
        `
      });
      const earthMesh = new THREE.Mesh(new THREE.SphereGeometry(EARTH_R, 128, 96), earthMat);
      earthGroup.add(earthMesh);
      earthGroup.position.set(0, -2380, -1520);
      earthGroup.rotation.set(1.18, 0.72, -0.32);
      earthGroup.visible = false;
      scene.add(earthGroup);

      const destMoon = new THREE.Mesh(
        new THREE.SphereGeometry(78, 40, 32),
        new THREE.MeshStandardMaterial({ map: moonDestTex, roughness: 0.92, metalness: 0.0 })
      );
      destMoon.position.set(1500, 1180, -4800);
      destMoon.visible = false;
      scene.add(destMoon);

      // =========================================================================
      // 7. OFFICIAL 92.5m CZ-10 CREWED ROCKET + "MENGZHOU" + ESCAPE TOWER (逃逸塔)
      // =========================================================================
      function createRocketTex(topStr, botStr) {
        const c = document.createElement('canvas');
        c.width = 512; c.height = 1024;
        const g = c.getContext('2d');
        g.fillStyle = '#eef1f5'; g.fillRect(0, 0, 512, 1024);
        g.strokeStyle = 'rgba(110,124,142,0.20)'; g.lineWidth = 2;
        for (let y = 64; y < 1024; y += 84) { g.beginPath(); g.moveTo(0, y); g.lineTo(512, y); g.stroke(); }
        // Official red & blue rings + roll-check band
        g.fillStyle = '#c81e28'; g.fillRect(0, 148, 512, 18);
        g.fillStyle = '#19458a'; g.fillRect(0, 174, 512, 12);
        for (let x = 0; x < 512; x += 64) {
          g.fillStyle = '#181c22'; g.fillRect(x, 82, 32, 26); g.fillRect(x + 32, 108, 32, 26);
        }
        // Flag + CZ-10 vertical text
        [128, 384].forEach(cx => {
          g.fillStyle = '#d62228'; g.fillRect(cx - 22, 224, 44, 28);
          g.fillStyle = '#f8d24c'; g.fillRect(cx - 17, 229, 8, 8);
          g.fillStyle = '#182438'; g.font = 'bold 30px sans-serif'; g.textAlign = 'center';
          g.fillText(topStr, cx, 292);
          g.fillStyle = '#1d4d99'; g.font = 'bold 26px "PingFang SC", sans-serif';
          botStr.split('').forEach((ch, idx) => g.fillText(ch, cx, 344 + idx * 34));
        });
        const tex = new THREE.CanvasTexture(c);
        tex.encoding = THREE.sRGBEncoding; tex.anisotropy = 8;
        return tex;
      }

      const coreMat    = new THREE.MeshStandardMaterial({ map: createRocketTex('CZ-10', '中国载人航天'), roughness: 0.36, metalness: 0.14 });
      const boosterMat = new THREE.MeshStandardMaterial({ map: createRocketTex('CZ-10', '长征十号'), roughness: 0.38, metalness: 0.14 });
      const whiteMat   = new THREE.MeshStandardMaterial({ color: 0xf0f3f7, roughness: 0.34, metalness: 0.14 });
      const darkMat    = new THREE.MeshStandardMaterial({ color: 0x222832, roughness: 0.50, metalness: 0.72 });
      const silverMat  = new THREE.MeshStandardMaterial({ color: 0x9aa4b2, roughness: 0.32, metalness: 0.80 });
      const solarMat   = new THREE.MeshStandardMaterial({ color: 0x163d7a, roughness: 0.24, metalness: 0.65, emissive: 0x071a38, emissiveIntensity: 0.35 });
      const winMat     = new THREE.MeshStandardMaterial({ color: 0x9ed4ff, emissive: 0x7ac4ff, emissiveIntensity: 1.2, roughness: 0.15 });

      const rocketRoot = new THREE.Group();
      rocketRoot.position.set(0, 11.0, 0);
      scene.add(rocketRoot);

      // Core Stage + Twin CBC Boosters (lowerBoosterStage separates before orbit!)
      const lowerStageGroup = new THREE.Group();
      rocketRoot.add(lowerStageGroup);

      const coreBody = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 2.5, 62, 40), coreMat);
      coreBody.position.y = 31;
      coreBody.castShadow = true;
      lowerStageGroup.add(coreBody);

      const coreSkirt = new THREE.Mesh(new THREE.CylinderGeometry(2.55, 2.65, 5.2, 32), darkMat);
      coreSkirt.position.y = 2.6;
      lowerStageGroup.add(coreSkirt);

      // Twin 5m Side Boosters
      [-5.35, 5.35].forEach(bx => {
        const bg = new THREE.Group();
        bg.position.x = bx;
        const bCyl = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 2.5, 44, 36), boosterMat);
        bCyl.position.y = 22;
        bg.add(bCyl);
        const bCone = new THREE.Mesh(new THREE.ConeGeometry(2.5, 8.2, 36), whiteMat);
        bCone.position.y = 48.1;
        bg.add(bCone);
        const bSkirt = new THREE.Mesh(new THREE.CylinderGeometry(2.55, 2.65, 4.4, 28), darkMat);
        bSkirt.position.y = 2.2;
        bg.add(bSkirt);
        lowerStageGroup.add(bg);
      });

      // --- "MENGZHOU" (梦舟) CREWED SPACECRAFT (atop y = 62..74.5) ---
      const mengzhouGroup = new THREE.Group();
      mengzhouGroup.position.y = 62.0;
      rocketRoot.add(mengzhouGroup);

      // Service Module (服务舱)
      const serviceMod = new THREE.Mesh(new THREE.CylinderGeometry(2.25, 2.38, 4.6, 40), whiteMat);
      serviceMod.position.y = 2.3;
      mengzhouGroup.add(serviceMod);
      const srvStripe = new THREE.Mesh(new THREE.CylinderGeometry(2.31, 2.31, 0.42, 40), new THREE.MeshStandardMaterial({ color: 0xc82028, roughness: 0.35 }));
      srvStripe.position.y = 3.6;
      mengzhouGroup.add(srvStripe);
      const srvEngine = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.85, 1.4, 24), darkMat);
      srvEngine.position.y = -0.6;
      mengzhouGroup.add(srvEngine);

      // Heat Shield & Conical Crew Return Capsule (梦舟返回舱)
      const heatShield = new THREE.Mesh(new THREE.CylinderGeometry(2.22, 2.28, 0.55, 40), darkMat);
      heatShield.position.y = 4.85;
      mengzhouGroup.add(heatShield);

      const crewCapsule = new THREE.Mesh(new THREE.CylinderGeometry(1.05, 2.22, 3.85, 40), whiteMat);
      crewCapsule.position.y = 7.05;
      mengzhouGroup.add(crewCapsule);

      // 3 Illuminated Cockpit Portholes on Mengzhou Return Capsule
      [-0.55, 0, 0.55].forEach(ang => {
        const w = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.34, 0.14), winMat);
        w.position.set(Math.sin(ang) * 1.56, 7.35, Math.cos(ang) * 1.56);
        w.rotation.y = ang;
        w.rotation.x = -0.28;
        mengzhouGroup.add(w);
      });

      // Top Docking Collar (ready for Shot 4 Lunar Orbit Docking!)
      const dockCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.74, 0.92, 0.72, 28), silverMat);
      dockCollar.position.y = 9.32;
      mengzhouGroup.add(dockCollar);

      // Deployable Twin Solar Wings on Mengzhou Service Module (unfold in Act 4!)
      const wingLeftPiv = new THREE.Group();
      wingLeftPiv.position.set(-2.35, 2.2, 0);
      const wl = new THREE.Mesh(new THREE.BoxGeometry(6.8, 1.9, 0.08), solarMat);
      wl.position.x = -3.4;
      wingLeftPiv.add(wl);
      mengzhouGroup.add(wingLeftPiv);

      const wingRightPiv = new THREE.Group();
      wingRightPiv.position.set(2.35, 2.2, 0);
      const wr = new THREE.Mesh(new THREE.BoxGeometry(6.8, 1.9, 0.08), solarMat);
      wr.position.x = 3.4;
      wingRightPiv.add(wr);
      mengzhouGroup.add(wingRightPiv);

      // --- ICONIC 92.5m LAUNCH ESCAPE TOWER & SHROUD (逃逸塔 · JETTISONS IN ACT 3!) ---
      const lesGroup = new THREE.Group();
      lesGroup.position.y = 62.0;
      rocketRoot.add(lesGroup);

      // Protective shroud covering Mengzhou capsule during ascent
      const shroud = new THREE.Mesh(new THREE.CylinderGeometry(1.12, 2.52, 9.6, 40, 1, true), whiteMat);
      shroud.position.y = 4.8;
      lesGroup.add(shroud);

      // 4 Lattice Grid Fins around shroud base (signature China crewed rocket look!)
      for (let i = 0; i < 4; i++) {
        const a = i * Math.PI / 2 + Math.PI / 4;
        const fin = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.95, 0.14), darkMat);
        fin.position.set(Math.cos(a) * 2.55, 1.2, Math.sin(a) * 2.55);
        fin.rotation.y = -a;
        lesGroup.add(fin);
      }

      // Tall needle-like Launch Escape Tower mast (extends rocket height to 92.5m!)
      const lesMast = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.62, 10.4, 24), whiteMat);
      lesMast.position.y = 14.8;
      lesGroup.add(lesMast);
      const lesRedBand = new THREE.Mesh(new THREE.CylinderGeometry(0.48, 0.48, 0.85, 24), towerRedMat);
      lesRedBand.position.y = 18.2;
      lesGroup.add(lesRedBand);
      const lesTip = new THREE.Mesh(new THREE.ConeGeometry(0.42, 2.4, 24), whiteMat);
      lesTip.position.y = 21.2;
      lesGroup.add(lesTip);

      // 4 canted solid-rocket escape motor nozzles + separation exhaust plumes
      const lesPlumeMat = new THREE.MeshBasicMaterial({
        color: 0xffe4b8, transparent: true, opacity: 0.0,
        blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide
      });
      for (let i = 0; i < 4; i++) {
        const a = i * Math.PI / 2;
        const pg = new THREE.ConeGeometry(0.65, 14, 14, 1, true);
        pg.translate(0, -7, 0);
        const pm = new THREE.Mesh(pg, lesPlumeMat);
        pm.position.set(Math.cos(a) * 0.6, 15.2, Math.sin(a) * 0.6);
        pm.rotation.z = -Math.cos(a) * 0.36;
        pm.rotation.x = Math.sin(a) * 0.36;
        lesGroup.add(pm);
      }

      // =========================================================================
      // 8. 21-ENGINE MOLTEN GOLD LIFTOFF PLUME & BILLOWING DELUGE STEAM WALL
      // =========================================================================
      const plumeUniforms = { uTime: { value: 0 }, uIntensity: { value: 0 } };
      const mainPlumeGeo = new THREE.CylinderGeometry(3.4, 6.2, 58, 32, 24, true);
      mainPlumeGeo.translate(0, -29, 0);
      const mainPlumeMat = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        uniforms: plumeUniforms,
        vertexShader: `
          uniform float uTime; varying vec2 vUv; varying vec3 vNorm; varying vec3 vView;
          void main() {
            vUv = uv;
            vec3 p = position;
            float down = 1.0 - uv.y;
            float flutter = 1.0 + sin(down * 18.0 - uTime * 38.0) * 0.08 * down;
            p.xz *= flutter;
            vec4 wp = modelMatrix * vec4(p, 1.0);
            vNorm = normalize(mat3(modelMatrix) * normal);
            vView = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform float uTime; uniform float uIntensity;
          varying vec2 vUv; varying vec3 vNorm; varying vec3 vView;
          void main() {
            float down = 1.0 - vUv.y;
            float edge = pow(abs(dot(normalize(vNorm), normalize(vView))), 1.75);
            float diamonds = 0.85 + 0.15 * sin(down * 36.0 - uTime * 48.0);
            float fade = pow(1.0 - down, 1.65) * smoothstep(0.0, 0.04, down);
            vec3 col = mix(vec3(1.0, 0.98, 0.90), vec3(1.0, 0.66, 0.22), smoothstep(0.04, 0.36, down));
            col = mix(col, vec3(0.92, 0.28, 0.06), smoothstep(0.36, 0.85, down));
            float alpha = fade * edge * diamonds * uIntensity * 0.95;
            gl_FragColor = vec4(col * 1.85, clamp(alpha, 0.0, 1.0));
          }
        `
      });
      const mainPlume = new THREE.Mesh(mainPlumeGeo, mainPlumeMat);
      mainPlume.position.y = 0.2;
      lowerStageGroup.add(mainPlume);

      // Soft radial deluge steam puffs illuminated warm gold by the 21 engines!
      function makeSteamTex() {
        const c = document.createElement('canvas'); c.width = 256; c.height = 256;
        const g = c.getContext('2d');
        const r = g.createRadialGradient(128, 128, 10, 128, 128, 122);
        r.addColorStop(0.0, 'rgba(255, 240, 212, 0.85)');
        r.addColorStop(0.45, 'rgba(235, 200, 165, 0.42)');
        r.addColorStop(1.0, 'rgba(180, 160, 150, 0.0)');
        g.fillStyle = r; g.fillRect(0, 0, 256, 256);
        return new THREE.CanvasTexture(c);
      }
      const steamTex = makeSteamTex();
      const steamSprites = [];
      for (let i = 0; i < 36; i++) {
        const sp = new THREE.Sprite(new THREE.SpriteMaterial({
          map: steamTex, transparent: true, opacity: 0.0, depthWrite: false
        }));
        const side = i % 2 === 0 ? 1 : -1;
        groundGroup.add(sp);
        steamSprites.push({ sp, side, phase: (i / 36), spread: 0.6 + (i % 7) * 0.14 });
      }

      // =========================================================================
      // 9. 4-ACT CINEMA CHOREOGRAPHY (26.0s)
      // =========================================================================
      function easeInOutCubic(x) {
        const c = THREE.MathUtils.clamp(x, 0, 1);
        return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2;
      }

      const cutFader = document.getElementById('cut-fader');
      const elAlt = document.getElementById('tel-alt');
      const elVel = document.getElementById('tel-vel');
      const elStage = document.getElementById('tel-stage');
      const elBeatTag = document.getElementById('beat-tag');
      const elBeatText = document.getElementById('beat-text');
      const elTitleOverlay = document.getElementById('film-title-overlay');
      const elScrubber = document.getElementById('scrubber');
      const elTimeReadout = document.getElementById('time-readout');

      function updateScene(t) {
        const inHighAlt = t >= T_CUT_LES;
        const inOrbit   = t >= T_CUT_ORBIT;

        // Swap smoothly between Wenchang twilight pad (Acts 1-2) and high-altitude/orbital Earth backdrop (Acts 3-4)
        groundGroup.visible = !inHighAlt;
        earthGroup.visible  = inHighAlt;
        destMoon.visible    = inOrbit;
        skyUniforms.uSpaceFade.value = inHighAlt ? 1.0 : THREE.MathUtils.smoothstep(t, 9.5, 12.4);
        starMat.opacity = inHighAlt ? 0.78 : 0.22;
        scene.fog.density = inHighAlt ? 0.0 : 0.00038;

        // Rocket kinematics
        let ry = 11.0, rx = 0, rz = 0, pitchZ = 0;
        let thrust = 0;
        if (!inHighAlt) {
          const ign = THREE.MathUtils.smoothstep(t, T_IGNITION, T_IGNITION + 0.65);
          thrust = ign;
          const liftT = Math.max(0, t - T_LIFTOFF);
          ry = 11.0 + Math.pow(liftT, 2.05) * 4.8;
          rx = Math.pow(liftT, 2.15) * 0.42;
          pitchZ = -Math.min(0.14, liftT * 0.022);

          // Swing arms retract cleanly at ignition
          const retract = easeInOutCubic((t - (T_IGNITION - 0.6)) / 1.4);
          swingArms.forEach(a => { a.rotation.y = retract * 1.15; });

          // Billowing dusk deluge steam wall lit gold by the 21 engines
          const ignT = Math.max(0, t - T_IGNITION);
          steamSprites.forEach(s => {
            if (ignT <= 0) { s.sp.material.opacity = 0; return; }
            const age = (ignT * 0.35 + s.phase) % 1.0;
            const dist = 14 + age * 115 * s.spread;
            s.sp.position.set(s.side * dist, 8 + age * 46, (s.phase - 0.5) * 32);
            const sc = 28 + age * 68;
            s.sp.scale.set(sc, sc, 1);
            s.sp.material.opacity = Math.sin(age * Math.PI) * ign * Math.max(0, 1.0 - liftT * 0.14) * 0.72;
          });
        } else if (!inOrbit) {
          // Act 3: High-altitude climb (80 km) — rocket pitched nearly horizontal over sapphire Earth
          const p3 = (t - T_CUT_LES) / (T_CUT_ORBIT - T_CUT_LES);
          rx = -18 + p3 * 42;
          ry = 18 + p3 * 8;
          pitchZ = -1.18;
          thrust = 0.65;
        } else {
          // Act 4: Solo Mengzhou Crewed Spacecraft gliding smoothly in LEO over sapphire Earth toward the Moon!
          const p4 = (t - T_CUT_ORBIT) / (DURATION - T_CUT_ORBIT);
          rx = -12 + p4 * 28;
          ry = 20;
          pitchZ = -1.42;
          thrust = 0.0;
        }

        rocketRoot.position.set(rx, ry, rz);
        rocketRoot.rotation.set(inOrbit ? 0.32 : 0, inOrbit ? 0.42 : 0, pitchZ);
        lowerStageGroup.visible = !inOrbit;

        // Launch Escape Tower (逃逸塔) Jettison at T_LES_JET = 13.8s!
        const lesT = Math.max(0, t - T_LES_JET);
        lesGroup.visible = !inOrbit && lesT < 4.5;
        lesGroup.position.set(0, 62.0 + lesT * 8.5 + lesT * lesT * 2.4, lesT * 1.4);
        lesGroup.rotation.set(lesT * 0.12, 0, -lesT * 0.18);
        lesPlumeMat.opacity = (lesT > 0.02 && lesT < 1.8) ? Math.sin(Math.min(1, lesT / 1.8) * Math.PI) * 0.85 : 0.0;

        // Mengzhou Twin Solar Wings unfold smoothly in Act 4 (19.8s - 23.2s)
        const wingP = easeInOutCubic((t - T_WINGS_OPEN) / 3.4);
        wingLeftPiv.scale.set(0.05 + 0.95 * wingP, 1, 1);
        wingRightPiv.scale.set(0.05 + 0.95 * wingP, 1, 1);
        wingLeftPiv.visible = inOrbit && wingP > 0.02;
        wingRightPiv.visible = inOrbit && wingP > 0.02;

        // Main plume & dynamic dusk illumination
        plumeUniforms.uTime.value = t;
        plumeUniforms.uIntensity.value = thrust;
        mainPlume.visible = thrust > 0.01 && !inOrbit;
        engineGlow.position.set(rx, Math.max(4, ry - 4), rz + 12);
        engineGlow.intensity = !inHighAlt ? thrust * 4.2 : 0.0;
        keyLight.target.position.set(rx, ry + 45, rz);
        keyLight.position.set(rx + 420, ry + 260, rz + 320);

        // 4-Act Camera Language
        let mode = state.cameraMode;
        if (mode === 'auto') {
          if (t < T_CUT_LIFT) mode = 'dusk';
          else if (t < T_CUT_LES) mode = 'liftoff';
          else if (t < T_CUT_ORBIT) mode = 'les';
          else mode = 'orbitview';
        }

        // Cinema Transitions
        let fadeB = 0;
        if (state.cameraMode === 'auto') {
          if (t < 0.8) fadeB = 1.0 - t / 0.8;
          else if (t > T_CUT_LES - 0.30 && t < T_CUT_LES + 0.30) {
            fadeB = (1.0 - Math.abs(t - T_CUT_LES) / 0.30) * 0.72;
          } else if (t > T_CUT_ORBIT - 0.45 && t < T_CUT_ORBIT + 0.45) {
            fadeB = 1.0 - Math.abs(t - T_CUT_ORBIT) / 0.45;
          } else if (t > DURATION - 0.85) {
            fadeB = (t - (DURATION - 0.85)) / 0.85;
          }
        }
        cutFader.style.opacity = THREE.MathUtils.clamp(fadeB, 0, 1).toFixed(3);

        const vib = (!inHighAlt ? thrust * 0.65 : 0.0);
        const sx = Math.sin(t * 76) * vib;
        const sy = Math.cos(t * 92) * vib;

        const mzWorld = new THREE.Vector3(0, 66.5, 0).applyMatrix4(rocketRoot.matrixWorld);

        if (mode === 'dusk') {
          // ACT 1 (0-5.2s · 暮色点兵): Monumental low-angle floodlit twilight crane sweeping up the 92.5m CZ-10 & needle Escape Tower!
          const p = easeInOutCubic(t / T_CUT_LIFT);
          camera.fov = 38 - p * 6.0;
          camera.position.set(66 - p * 12, 8 + p * 18, 86 - p * 14);
          camera.lookAt(-4, 46 + p * 30, 0);
        } else if (mode === 'liftoff') {
          // ACT 2 (5.2-12.4s · 火树银花 · 烈焰破暮): Hard ignition cut! Dusk coastline erupts in gold as 92.5m CZ-10 roars off the pad!
          const p = easeInOutCubic((t - T_CUT_LIFT) / (T_CUT_LES - T_CUT_LIFT));
          camera.fov = 42 - p * 4.5;
          const ang = 0.66 + p * 0.55;
          const r = 108 + p * 38;
          camera.position.set(
            rx + Math.cos(ang) * r + sx,
            10 + Math.max(0, ry - 11) * 0.82 + p * 18 + sy,
            Math.sin(ang) * r
          );
          camera.lookAt(rx - 2, ry + 26 + p * 14, 0);
        } else if (mode === 'les') {
          // ACT 3 (12.4-19.0s · 80mm 长焦抛逃逸塔): Tight compressed telephoto tracking as the Escape Tower rockets away revealing Mengzhou!
          const p = easeInOutCubic((t - T_CUT_LES) / (T_CUT_ORBIT - T_CUT_LES));
          camera.fov = 30;
          camera.position.set(mzWorld.x + 6 - p * 12, mzWorld.y + 5.5, 44 - p * 4);
          camera.lookAt(mzWorld.x + 6 + p * 4, mzWorld.y + 1.5, 0);
        } else if (mode === 'orbitview') {
          // ACT 4 (19.0-26.0s · 展翼追月): Quiet orbital crane pull-back as Mengzhou unfolds twin wings over blue Earth toward the Moon!
          const p = easeInOutCubic((t - T_CUT_ORBIT) / (DURATION - T_CUT_ORBIT));
          camera.fov = 34 + p * 8.0;
          camera.position.set(mzWorld.x - 10 - p * 14, mzWorld.y + 3.0 + p * 5.0, 18 + p * 24);
          camera.lookAt(mzWorld.x + 6 + p * 16, mzWorld.y + 1.0 + p * 4.0, -10 - p * 40);
        } else if (mode === 'orbit') {
          camera.fov = 38;
          const target = inHighAlt ? mzWorld : new THREE.Vector3(rx, ry + 45, 0);
          camera.position.set(
            target.x + Math.cos(state.orbitPitch) * Math.cos(state.orbitYaw) * state.orbitDist,
            target.y + Math.sin(state.orbitPitch) * state.orbitDist,
            target.z + Math.cos(state.orbitPitch) * Math.sin(state.orbitYaw) * state.orbitDist
          );
          camera.lookAt(target);
        }
        camera.updateProjectionMatrix();

        // Telemetry & Captions
        const altKm = !inHighAlt ? Math.max(0, (ry - 11) * 0.04) : (!inOrbit ? 82 + (t - T_CUT_LES) * 14 : 215 + (t - T_CUT_ORBIT) * 6);
        const velKm = !inHighAlt ? Math.max(0, (t - T_LIFTOFF) * 0.24) : (!inOrbit ? 3.8 + (t - T_CUT_LES) * 0.55 : 7.86);
        elAlt.textContent = `${altKm.toFixed(1)} km`;
        elVel.textContent = `${velKm.toFixed(2)} km/s`;
        elStage.textContent = inOrbit ? 'MENGZHOU LEO · WINGS OPEN' : (t >= T_LES_JET ? 'LES JETTISON OK' : (t >= T_LIFTOFF ? 'MAX-Q ASCENT' : 'DUSK PAD READY'));

        let titleOp = 0;
        if (t > 0.8 && t < 4.5) {
          titleOp = Math.sin(((t - 0.8) / 3.7) * Math.PI);
          elBeatTag.textContent = 'SECOND LAUNCH // CZ-10 (92.5M) CREWED CONFIG';
          elBeatText.textContent = '暮色点兵 · “梦舟”载人飞船待发';
        } else if (t > 6.5 && t < 11.4) {
          titleOp = Math.sin(((t - 6.5) / 4.9) * Math.PI);
          elBeatTag.textContent = '21 YF-100K/L ENGINES // 2,678 TON THRUST';
          elBeatText.textContent = '火树银花 · 托举三名航天员刺破苍穹';
        } else if (t > 13.6 && t < 18.2) {
          titleOp = Math.sin(((t - 13.6) / 4.6) * Math.PI);
          elBeatTag.textContent = 'LAUNCH ESCAPE TOWER JETTISON // 90 KM';
          elBeatText.textContent = '抛逃逸塔 · “梦舟”载人舱破茧而出';
        } else if (t > 20.0 && t < 25.0) {
          titleOp = Math.sin(((t - 20.0) / 5.0) * Math.PI);
          elBeatTag.textContent = 'MENGZHOU IN ORBIT // BOUND FOR LANYUE';
          elBeatText.textContent = '展翼追月 · 奔赴环月交会对接';
        }
        elTitleOverlay.style.opacity = titleOp.toFixed(3);

        elScrubber.value = t.toFixed(2);
        elTimeReadout.textContent = `${t.toFixed(1).padStart(4, '0')} / ${DURATION.toFixed(1)}s`;
        sfx.update(t, thrust, inHighAlt ? 1.0 : 0.0);
      }

      // =========================================================================
      // 10. UI CONTROLS & LOOP
      // =========================================================================
      const btnPlay = document.getElementById('btn-play');
      const btnRestart = document.getElementById('btn-restart');
      const btnWide = document.getElementById('btn-wide');
      const btnHud = document.getElementById('btn-hud');
      const btnAudio = document.getElementById('btn-audio');
      const audioPrompt = document.getElementById('audio-prompt');

      function enableAudio() {
        sfx.init(); state.audioEnabled = true;
        btnAudio.textContent = '🔊 音效'; btnAudio.classList.add('active');
        audioPrompt.classList.add('hidden');
      }
      audioPrompt.addEventListener('click', (e) => { e.stopPropagation(); enableAudio(); });
      btnAudio.addEventListener('click', () => {
        if (!state.audioEnabled) enableAudio();
        else { state.audioEnabled = false; btnAudio.textContent = '🔇 音效'; btnAudio.classList.remove('active'); }
      });

      btnPlay.addEventListener('click', () => {
        state.playing = !state.playing;
        btnPlay.textContent = state.playing ? '暂停' : '播放';
      });
      btnRestart.addEventListener('click', () => {
        state.time = 0; sfx.reset(); state.playing = true; btnPlay.textContent = '暂停';
      });
      elScrubber.addEventListener('input', () => {
        state.time = parseFloat(elScrubber.value) || 0;
        if (state.time < T_IGNITION) sfx.reset();
        updateScene(state.time);
        renderer.render(scene, camera);
      });

      document.querySelectorAll('[data-cam]').forEach(btn => {
        btn.addEventListener('click', () => {
          document.querySelectorAll('[data-cam]').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          state.cameraMode = btn.getAttribute('data-cam');
          document.body.classList.toggle('orbit-mode', state.cameraMode === 'orbit');
          if (state.cameraMode === 'dusk' && state.time >= T_CUT_LIFT) state.time = 1.8;
          if (state.cameraMode === 'liftoff' && (state.time < T_CUT_LIFT || state.time >= T_CUT_LES)) state.time = T_LIFTOFF + 1.4;
          if (state.cameraMode === 'les' && (state.time < T_CUT_LES || state.time >= T_CUT_ORBIT)) state.time = T_LES_JET + 1.0;
          if (state.cameraMode === 'orbitview' && state.time < T_CUT_ORBIT) state.time = T_WINGS_OPEN + 1.8;
          updateScene(state.time);
          renderer.render(scene, camera);
        });
      });

      btnWide.addEventListener('click', () => { document.body.classList.toggle('cinema-wide'); btnWide.classList.toggle('active'); });
      btnHud.addEventListener('click', () => { document.body.classList.toggle('hud-hidden'); btnHud.classList.toggle('active'); });

      container.addEventListener('pointerdown', (e) => {
        if (!state.audioEnabled) enableAudio();
        if (state.cameraMode !== 'orbit') return;
        state.isDragging = true; state.lastX = e.clientX; state.lastY = e.clientY;
      });
      window.addEventListener('pointermove', (e) => {
        if (!state.isDragging || state.cameraMode !== 'orbit') return;
        state.orbitYaw -= (e.clientX - state.lastX) * 0.006;
        state.orbitPitch = THREE.MathUtils.clamp(state.orbitPitch + (e.clientY - state.lastY) * 0.005, -0.9, 1.1);
        state.lastX = e.clientX; state.lastY = e.clientY;
      });
      window.addEventListener('pointerup', () => { state.isDragging = false; });
      container.addEventListener('wheel', (e) => {
        if (state.cameraMode !== 'orbit') return;
        state.orbitDist = THREE.MathUtils.clamp(state.orbitDist + e.deltaY * 0.05, 16, 180);
      }, { passive: true });

      window.addEventListener('resize', () => {
        camera.aspect = window.innerWidth / window.innerHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
      });

      let lastNow = performance.now();
      function animate(now) {
        requestAnimationFrame(animate);
        const dt = Math.min((now - lastNow) / 1000, 0.05);
        lastNow = now;
        if (state.playing) {
          state.time += dt;
          if (state.time >= DURATION) { state.time = 0; sfx.reset(); }
        }
        updateScene(state.time);
        renderer.render(scene, camera);
      }
      updateScene(0);
      renderer.render(scene, camera);
      requestAnimationFrame(animate);
    })();
  </script>
</body>
</html>
"""

html = html.replace("__EARTH_DAY__", earth_day_b64)
html = html.replace("__EARTH_NIGHT__", earth_night_b64)
html = html.replace("__EARTH_CLOUD__", earth_cloud_b64)
html = html.replace("__MOON_SMALL__", moon_small_b64)

out = 'artifacts/file_generation/ttl=63d/output/shot3_mengzhou_launch.html'
with open(out, 'w', encoding='utf-8') as f:
    f.write(html)
print("Wrote", out, f"({len(html)/1024:.1f} KB)")
