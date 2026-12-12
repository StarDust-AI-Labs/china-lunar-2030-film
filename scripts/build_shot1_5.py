import base64, io
from PIL import Image

def img_to_b64(path, max_w=1600, fmt='JPEG', quality=82):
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

earth_day_b64   = img_to_b64('artifacts/file_generation/ttl=63d/intermediate/earth_tex/earth_day.jpg', 1600, 'JPEG', 80)
earth_night_b64 = img_to_b64('artifacts/file_generation/ttl=63d/intermediate/earth_tex/earth_night.jpg', 1200, 'JPEG', 76)
earth_cloud_b64 = img_to_b64('artifacts/file_generation/ttl=63d/intermediate/earth_tex/earth_clouds.png', 1200, 'PNG')
moon_small_b64  = img_to_b64('artifacts/file_generation/ttl=63d/intermediate/moon_tex/2k_moon.jpg', 512, 'JPEG', 78)

html = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>2030 中国载人登月 · 镜头 1.5：近地轨道地月转移（TLI）与船箭分离</title>
  <style>
    :root {
      --bg: #000000;
      --ink: #f4f6fa;
      --muted: #8b9bb0;
      --gold: #e2b878;
      --blue: #5fa8ff;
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
      background: radial-gradient(ellipse 84% 76% at 50% 50%, rgba(0,0,0,0) 54%, rgba(0,0,0,0.44) 100%);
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
      background: rgba(12, 16, 24, 0.78);
      border: 1px solid rgba(95, 168, 255, 0.50);
      backdrop-filter: blur(12px);
      color: #d8ebff; font-size: 12px; letter-spacing: 0.06em;
      cursor: pointer; transition: opacity 0.45s ease, transform 0.25s ease;
      box-shadow: 0 4px 20px rgba(0,0,0,0.55);
    }
    #audio-prompt:hover { transform: scale(1.03); border-color: #8cc4ff; }
    #audio-prompt.hidden { opacity: 0; pointer-events: none; }

    .cinema-watermark {
      position: fixed; top: calc(var(--bar-h) + 18px); left: 26px; z-index: 12;
      pointer-events: none; display: flex; align-items: center; gap: 10px; opacity: 0.72;
    }
    .wm-line { width: 18px; height: 1px; background: rgba(255,255,255,0.45); }
    .wm-text {
      font-size: 10px; font-weight: 500; letter-spacing: 0.22em;
      text-transform: uppercase; color: rgba(244,246,250,0.78);
      font-variant-numeric: tabular-nums;
    }

    #hud-layer {
      position: fixed; inset: 0; z-index: 12; pointer-events: none;
      transition: opacity 0.35s ease;
    }
    body.hud-hidden #hud-layer { opacity: 0; }
    .telemetry-strip {
      position: fixed; bottom: calc(var(--bar-h) + 16px); left: 26px;
      display: flex; gap: 22px; padding: 8px 16px; border-radius: 4px;
      background: rgba(6, 10, 18, 0.58);
      border-left: 2px solid var(--blue);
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
      color: var(--blue); margin-bottom: 6px;
    }
    .film-heading {
      font-size: clamp(18px, 2.3vw, 27px); font-weight: 300;
      letter-spacing: 0.20em; color: #ffffff; white-space: nowrap;
    }

    #director-dock {
      position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%);
      z-index: 20; display: flex; align-items: center; gap: 6px; flex-wrap: nowrap;
      padding: 6px 12px; border-radius: 999px;
      background: rgba(8, 12, 20, 0.72);
      border: 1px solid rgba(255,255,255,0.12);
      backdrop-filter: blur(14px);
      opacity: 0.28; transition: opacity 0.3s ease;
      max-width: 96vw; overflow-x: auto;
    }
    #director-dock:hover, body.dock-active #director-dock { opacity: 1; }
    .ctrl-btn {
      appearance: none; border: 1px solid transparent; background: transparent;
      color: rgba(235, 240, 248, 0.84); font-size: 11px; letter-spacing: 0.04em;
      padding: 4px 9px; border-radius: 999px; cursor: pointer; white-space: nowrap;
      transition: all 0.2s ease;
    }
    .ctrl-btn:hover { background: rgba(255,255,255,0.10); color: #fff; }
    .ctrl-btn.active {
      background: rgba(95, 168, 255, 0.20);
      border-color: rgba(95, 168, 255, 0.55);
      color: #cce4ff;
    }
    .ctrl-btn.primary {
      background: rgba(255,255,255,0.14); color: #fff; font-weight: 500;
    }
    .dock-sep { width: 1px; height: 14px; background: rgba(255,255,255,0.14); margin: 0 2px; }
    input[type="range"]#scrubber {
      width: 110px; height: 3px; accent-color: var(--blue); cursor: pointer;
    }
    #time-readout {
      font-size: 10px; color: var(--muted); font-variant-numeric: tabular-nums;
      min-width: 64px; text-align: center;
    }
    .orbit-hint {
      position: fixed; top: calc(var(--bar-h) + 56px); right: 24px;
      z-index: 12; font-size: 11px; color: rgba(244,246,250,0.68);
      background: rgba(8,12,20,0.6); padding: 4px 10px; border-radius: 4px;
      pointer-events: none; opacity: 0; transition: opacity 0.3s ease;
    }
    body.orbit-mode .orbit-hint { opacity: 1; }
    body.embedded-reel #director-dock,
    body.embedded-reel #audio-prompt { display: none !important; }
  </style>
</head>
<body class="cinema-wide hud-hidden">
  <div id="viewport"></div>
  <div id="cinema-vignette"></div>
  <div id="cut-fader"></div>
  <div class="letterbox-bar letterbox-top"></div>
  <div class="letterbox-bar letterbox-bottom"></div>

  <button id="audio-prompt" type="button">🔊 点击开启芯三级点火与船箭分离音效</button>

  <div class="cinema-watermark">
    <span class="wm-line"></span>
    <span class="wm-text">SHOT 1.5 // LEO TRANS-LUNAR INJECTION · 10.9 KM/S</span>
  </div>

  <div id="hud-layer">
    <div class="telemetry-strip">
      <div class="tel-metric">
        <span class="tel-k">ALTITUDE</span>
        <span class="tel-v blue" id="tel-alt">218 km</span>
      </div>
      <div class="tel-metric">
        <span class="tel-k">VELOCITY</span>
        <span class="tel-v gold" id="tel-vel">7.82 km/s</span>
      </div>
      <div class="tel-metric">
        <span class="tel-k">STAGE 3 (YF-75E)</span>
        <span class="tel-v" id="tel-eng">CHILLDOWN</span>
      </div>
      <div class="tel-metric">
        <span class="tel-k">PHASE</span>
        <span class="tel-v" id="tel-phase">LEO COAST</span>
      </div>
    </div>
  </div>

  <div class="film-title-overlay" id="film-title-overlay">
    <div class="film-kicker" id="beat-tag">LOW EARTH ORBIT // 220 KM</div>
    <div class="film-heading" id="beat-text">蔚蓝弧线 · 芯三待发</div>
  </div>

  <div class="orbit-hint">自由环绕：拖动旋转视角 · 滚轮缩放</div>

  <div id="director-dock">
    <button class="ctrl-btn primary" id="btn-play" type="button">暂停</button>
    <button class="ctrl-btn" id="btn-restart" type="button">重播</button>
    <input type="range" id="scrubber" min="0" max="24" step="0.02" value="0" aria-label="时间轴" />
    <span id="time-readout">00.0 / 24.0s</span>
    <span class="dock-sep"></span>
    <button class="ctrl-btn active" data-cam="auto" type="button">导演剪辑</button>
    <button class="ctrl-btn" data-cam="leo" type="button">地球序幕</button>
    <button class="ctrl-btn" data-cam="tli" type="button">芯三点火</button>
    <button class="ctrl-btn" data-cam="sep" type="button">船箭分离</button>
    <button class="ctrl-btn" data-cam="coast" type="button">剑指广寒</button>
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

      const params = new URLSearchParams(window.location.search);
      const isEmbedded = (window.parent !== window) || params.get('embedded') === '1';
      if (isEmbedded) document.body.classList.add('embedded-reel');

      // =========================================================================
      // 1. TIMELINE CONSTANTS (24.0s 4-Act Earth-Orbit TLI & Separation Sequence)
      // =========================================================================
      const DURATION    = 24.0;
      const T_CUT_TLI   = 5.2;  // Hard ignition cut: YF-75E dual engines ignite for TLI!
      const T_TLI_START = 5.25;
      const T_TLI_MECO  = 12.0; // Stage 3 cutoff at 10.9 km/s trans-lunar injection speed
      const T_CUT_SEP   = 12.4; // Cut to 85mm telephoto close-up on interstage separation ring
      const T_SEP_BOLT  = 13.4; // Pyrotechnic clamps fire — Lanyue separates from CZ-10 Stage 3!
      const T_CUT_COAST = 18.4; // Sweeping crane pull-back: leaving blue Earth toward silver Moon

      const state = {
        time: 0,
        playing: true,
        cameraMode: 'auto',
        audioEnabled: false,
        orbitYaw: 0.62,
        orbitPitch: 0.16,
        orbitDist: 28,
        isDragging: false,
        lastX: 0, lastY: 0,
        endedNotified: false
      };

      // =========================================================================
      // 2. SYNTHESIZED DEEP-SPACE CRYOGENIC TLI & SEPARATION SFX ENGINE
      // =========================================================================
      class TLIAudioEngine {
        constructor() {
          this.ctx = null; this.ready = false;
          this.master = null; this.burnGain = null; this.droneGain = null; this.rcsGain = null;
          this.fired = { tli: false, meco: false, sep: false };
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

          // Pink-ish noise buffer
          const len = this.ctx.sampleRate * 3;
          const buf = this.ctx.createBuffer(1, len, this.ctx.sampleRate);
          const data = buf.getChannelData(0);
          let b0 = 0, b1 = 0, b2 = 0;
          for (let i = 0; i < len; i++) {
            const w = Math.random() * 2 - 1;
            b0 = 0.997 * b0 + w * 0.029;
            b1 = 0.985 * b1 + w * 0.032;
            b2 = 0.950 * b2 + w * 0.048;
            data[i] = (b0 + b1 + b2 + w * 0.12) * 0.45;
          }

          // Vacuum LH2/LOX hull-conducted cryogenic burn rumble
          const burnSrc = this.ctx.createBufferSource();
          burnSrc.buffer = buf; burnSrc.loop = true;
          const burnLP = this.ctx.createBiquadFilter();
          burnLP.type = 'lowpass'; burnLP.frequency.value = 145; burnLP.Q.value = 1.4;
          const burnSub = this.ctx.createOscillator();
          burnSub.type = 'triangle'; burnSub.frequency.value = 44;
          const subMix = this.ctx.createGain(); subMix.gain.value = 0.45;
          this.burnGain = this.ctx.createGain(); this.burnGain.gain.value = 0.0;
          burnSrc.connect(burnLP); burnLP.connect(this.burnGain);
          burnSub.connect(subMix); subMix.connect(this.burnGain);
          this.burnGain.connect(this.master);
          burnSrc.start(); burnSub.start();

          // Quiet orbital cosmic sub-drone
          const droneOsc = this.ctx.createOscillator();
          droneOsc.type = 'sine'; droneOsc.frequency.value = 52;
          this.droneGain = this.ctx.createGain(); this.droneGain.gain.value = 0.14;
          droneOsc.connect(this.droneGain); this.droneGain.connect(this.master);
          droneOsc.start();

          // RCS cold-gas hiss
          const rcsSrc = this.ctx.createBufferSource();
          rcsSrc.buffer = buf; rcsSrc.loop = true;
          const rcsHP = this.ctx.createBiquadFilter();
          rcsHP.type = 'bandpass'; rcsHP.frequency.value = 1600; rcsHP.Q.value = 0.9;
          this.rcsGain = this.ctx.createGain(); this.rcsGain.gain.value = 0.0;
          rcsSrc.connect(rcsHP); rcsHP.connect(this.rcsGain); this.rcsGain.connect(this.master);
          rcsSrc.start();

          this.ready = true;
        }
        resetTriggers() { this.fired = { tli: false, meco: false, sep: false }; }
        playClank() {
          if (!this.ready || !state.audioEnabled) return;
          const now = this.ctx.currentTime;
          // Crisp metallic pyrotechnic bolt release thump + harmonic ring
          const o1 = this.ctx.createOscillator();
          const g1 = this.ctx.createGain();
          o1.type = 'triangle';
          o1.frequency.setValueAtTime(160, now);
          o1.frequency.exponentialRampToValueAtTime(38, now + 0.24);
          g1.gain.setValueAtTime(0.65, now);
          g1.gain.exponentialRampToValueAtTime(0.001, now + 0.32);
          o1.connect(g1); g1.connect(this.master);
          o1.start(now); o1.stop(now + 0.34);

          const o2 = this.ctx.createOscillator();
          const g2 = this.ctx.createGain();
          o2.type = 'sine';
          o2.frequency.setValueAtTime(1180, now);
          o2.frequency.exponentialRampToValueAtTime(640, now + 0.18);
          g2.gain.setValueAtTime(0.18, now);
          g2.gain.exponentialRampToValueAtTime(0.001, now + 0.20);
          o2.connect(g2); g2.connect(this.master);
          o2.start(now); o2.stop(now + 0.22);
        }
        playChime(freq) {
          if (!this.ready || !state.audioEnabled) return;
          const now = this.ctx.currentTime;
          const o = this.ctx.createOscillator();
          const g = this.ctx.createGain();
          o.type = 'sine'; o.frequency.setValueAtTime(freq, now);
          g.gain.setValueAtTime(0.0, now);
          g.gain.linearRampToValueAtTime(0.09, now + 0.02);
          g.gain.exponentialRampToValueAtTime(0.0008, now + 0.38);
          o.connect(g); g.connect(this.master);
          o.start(now); o.stop(now + 0.42);
        }
        update(t, burnLevel, rcsOn) {
          if (!this.ready) return;
          const now = this.ctx.currentTime;
          const on = state.audioEnabled && state.playing;
          this.master.gain.setTargetAtTime(on ? 0.72 : 0.0, now, 0.06);
          this.burnGain.gain.setTargetAtTime(burnLevel * 0.72, now, 0.05);
          this.rcsGain.gain.setTargetAtTime(rcsOn ? 0.18 : 0.0, now, 0.02);
          if (on) {
            if (t >= T_TLI_START && !this.fired.tli) { this.fired.tli = true; this.playChime(740); }
            if (t >= T_TLI_MECO && !this.fired.meco) { this.fired.meco = true; this.playChime(980); }
            if (t >= T_SEP_BOLT && !this.fired.sep) { this.fired.sep = true; this.playClank(); }
          }
        }
      }
      const sfx = new TLIAudioEngine();

      // =========================================================================
      // 3. THREE.JS RENDERER & r128-SAFE PMREM SPACE LIGHTING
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
      scene.background = new THREE.Color(0x000104);
      const camera = new THREE.PerspectiveCamera(36, window.innerWidth / window.innerHeight, 0.2, 32000);

      // r128-safe PMREM using pure MeshBasicMaterial panels
      function bakeOrbitEnv() {
        const pmrem = new THREE.PMREMGenerator(renderer);
        const envScene = new THREE.Scene();
        envScene.background = new THREE.Color(0x02040a);

        const sunPanel = new THREE.Mesh(
          new THREE.PlaneGeometry(16, 16),
          new THREE.MeshBasicMaterial({ color: 0xfff8eb, side: THREE.DoubleSide })
        );
        sunPanel.position.set(28, 18, 12);
        sunPanel.lookAt(0, 0, 0);
        envScene.add(sunPanel);

        // Authentic soft blue-white Earthshine bounce from below!
        const earthBounce = new THREE.Mesh(
          new THREE.PlaneGeometry(46, 46),
          new THREE.MeshBasicMaterial({ color: 0x2c568a, side: THREE.DoubleSide })
        );
        earthBounce.position.set(-16, -28, 8);
        earthBounce.lookAt(0, 0, 0);
        envScene.add(earthBounce);

        const rt = pmrem.fromScene(envScene, 0.03);
        pmrem.dispose();
        return rt.texture;
      }
      scene.environment = bakeOrbitEnv();

      // Deep-space starfield
      const starCount = 3400;
      const starPos = new Float32Array(starCount * 3);
      const starCol = new Float32Array(starCount * 3);
      for (let i = 0; i < starCount; i++) {
        const th = Math.random() * Math.PI * 2;
        const ph = Math.acos(2 * Math.random() - 1);
        const r = 15000 + Math.random() * 4500;
        starPos[i * 3]     = r * Math.sin(ph) * Math.cos(th);
        starPos[i * 3 + 1] = r * Math.cos(ph);
        starPos[i * 3 + 2] = r * Math.sin(ph) * Math.sin(th);
        const tint = Math.random();
        starCol[i * 3]     = tint > 0.72 ? 1.0 : 0.85;
        starCol[i * 3 + 1] = tint > 0.72 ? 0.94 : 0.91;
        starCol[i * 3 + 2] = tint > 0.72 ? 0.86 : 1.0;
      }
      const starGeo = new THREE.BufferGeometry();
      starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
      starGeo.setAttribute('color', new THREE.BufferAttribute(starCol, 3));
      scene.add(new THREE.Points(starGeo, new THREE.PointsMaterial({
        size: 13, vertexColors: true, transparent: true, opacity: 0.76, depthWrite: false
      })));

      // Crisp orbital sunlight + genuine blue Earthshine bounce
      scene.add(new THREE.AmbientLight(0x121b2c, 0.14));
      const sunDir = new THREE.Vector3(0.68, 0.56, -0.47).normalize();
      const sunLight = new THREE.DirectionalLight(0xfff6e6, 3.05);
      sunLight.position.copy(sunDir).multiplyScalar(800);
      sunLight.castShadow = true;
      sunLight.shadow.mapSize.set(2048, 2048);
      sunLight.shadow.camera.near = 600;
      sunLight.shadow.camera.far = 1000;
      sunLight.shadow.camera.left = -24;
      sunLight.shadow.camera.right = 24;
      sunLight.shadow.camera.top = 24;
      sunLight.shadow.camera.bottom = -24;
      scene.add(sunLight);

      const earthBounceLight = new THREE.DirectionalLight(0x6da8f0, 0.52);
      earthBounceLight.position.set(-140, -240, 60);
      scene.add(earthBounceLight);

      const engineGlowLight = new THREE.PointLight(0x9ec8ff, 0.0, 56, 1.4);
      scene.add(engineGlowLight);

      // =========================================================================
      // 4. REAL NASA BLUE MARBLE EARTH (DAY + NIGHT CITY LIGHTS + CLOUDS + RAYLEIGH)
      // =========================================================================
      const texLoader = new THREE.TextureLoader();
      const earthDayTex   = texLoader.load("__EARTH_DAY__");
      const earthNightTex = texLoader.load("__EARTH_NIGHT__");
      const earthCloudTex = texLoader.load("__EARTH_CLOUD__");
      const moonDestTex   = texLoader.load("__MOON_SMALL__");
      earthDayTex.anisotropy = 8;

      const earthGroup = new THREE.Group();
      const EARTH_R = 2250;
      const earthMat = new THREE.ShaderMaterial({
        uniforms: {
          uDay: { value: earthDayTex },
          uNight: { value: earthNightTex },
          uClouds: { value: earthCloudTex },
          uSunDir: { value: sunDir },
          uCloudOffset: { value: 0 }
        },
        vertexShader: `
          varying vec2 vUv;
          varying vec3 vNorm;
          varying vec3 vView;
          void main() {
            vUv = uv;
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vNorm = normalize(mat3(modelMatrix) * normal);
            vView = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform sampler2D uDay;
          uniform sampler2D uNight;
          uniform sampler2D uClouds;
          uniform vec3 uSunDir;
          uniform float uCloudOffset;
          varying vec2 vUv;
          varying vec3 vNorm;
          varying vec3 vView;
          void main() {
            vec3 n = normalize(vNorm);
            vec3 v = normalize(vView);
            float ndl = dot(n, uSunDir);
            float dayMask = smoothstep(-0.14, 0.22, ndl);
            float nightMask = smoothstep(0.08, -0.22, ndl);

            // Decode sRGB textures to linear space before lighting (prevents whiteout!)
            vec3 dayRaw = texture2D(uDay, vUv).rgb;
            vec3 dayCol = pow(dayRaw, vec3(2.2));
            vec3 nightCol = pow(texture2D(uNight, vUv).rgb, vec3(2.0)) * vec3(1.25, 0.86, 0.48) * 1.85;
            vec2 cUv = vec2(fract(vUv.x + uCloudOffset), vUv.y);
            float clouds = pow(texture2D(uClouds, cUv).r, 1.6);

            // Specular ocean glint on sunlit side
            vec3 halfV = normalize(uSunDir + v);
            float oceanMask = smoothstep(0.03, 0.18, dayRaw.b - max(dayRaw.r, dayRaw.g));
            float spec = pow(max(dot(n, halfV), 0.0), 48.0) * oceanMask * (1.0 - clouds) * 0.42;

            vec3 litSurface = mix(dayCol * 1.15, vec3(0.88, 0.91, 0.96), clouds * 0.82) * (0.04 + 1.12 * max(ndl, 0.0)) + vec3(0.95, 0.96, 1.0) * spec;
            vec3 darkSurface = nightCol * (1.0 - clouds * 0.72) + vec3(0.002, 0.004, 0.010);

            // Pure deep NASA sapphire-blue oceans & crisp white clouds (zero artificial orange wash!)
            float twilight = exp(-pow((ndl + 0.01) / 0.025, 2.0));
            vec3 sunsetGlow = vec3(0.32, 0.42, 0.65) * twilight * 0.06;

            // Crisp Rayleigh blue atmospheric scattering hugging the curved limb
            float fresnel = pow(1.0 - max(dot(n, v), 0.0), 3.8);
            vec3 atmoRim = vec3(0.14, 0.56, 1.0) * fresnel * (0.18 + 1.25 * dayMask);

            vec3 finalCol = mix(darkSurface, litSurface * vec3(0.92, 0.98, 1.08), dayMask) + sunsetGlow + atmoRim;
            // Encode back to sRGB for crisp photographic filmic contrast
            finalCol = pow(max(finalCol, vec3(0.0)), vec3(1.0 / 2.2));
            gl_FragColor = vec4(finalCol, 1.0);
          }
        `
      });
      const earthMesh = new THREE.Mesh(new THREE.SphereGeometry(EARTH_R, 128, 96), earthMat);
      earthGroup.add(earthMesh);

      // Outer luminous Rayleigh atmosphere halo shell
      const atmoMat = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.BackSide,
        uniforms: { uSunDir: { value: sunDir } },
        vertexShader: `
          varying vec3 vNorm; varying vec3 vView;
          void main() {
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vNorm = normalize(mat3(modelMatrix) * normal);
            vView = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform vec3 uSunDir;
          varying vec3 vNorm; varying vec3 vView;
          void main() {
            vec3 n = normalize(vNorm);
            vec3 v = normalize(vView);
            float rim = pow(clamp(0.68 + dot(n, v), 0.0, 1.0), 5.5);
            float sunSide = smoothstep(-0.25, 0.40, dot(n, uSunDir));
            vec3 col = mix(vec3(0.14, 0.48, 1.0), vec3(0.54, 0.82, 1.0), rim);
            gl_FragColor = vec4(col, rim * (0.08 + 0.92 * sunSide) * 0.78);
          }
        `
      });
      earthGroup.add(new THREE.Mesh(new THREE.SphereGeometry(EARTH_R * 1.016, 96, 64), atmoMat));
      earthGroup.position.set(-480, -2190, -1620);
      earthGroup.rotation.set(1.18, 0.72, -0.32);
      scene.add(earthGroup);

      // Distant glowing silver Moon ahead in the deep sky (visual destination for TLI!)
      const destMoon = new THREE.Mesh(
        new THREE.SphereGeometry(92, 48, 36),
        new THREE.MeshStandardMaterial({ map: moonDestTex, roughness: 0.92, metalness: 0.0 })
      );
      destMoon.position.set(1750, 560, -4900);
      scene.add(destMoon);

      // =========================================================================
      // 5. CZ-10 THIRD STAGE (芯三级) + "LANYUE" (揽月) MATED STACK
      // =========================================================================
      const stackRoot = new THREE.Group();
      scene.add(stackRoot);

      // Helper textures
      function createHullTexture(labelTop, labelBot) {
        const c = document.createElement('canvas');
        c.width = 1024; c.height = 512;
        const g = c.getContext('2d');
        g.fillStyle = '#eceff3';
        g.fillRect(0, 0, 1024, 512);
        // Subtle aerospace panel seams
        g.strokeStyle = 'rgba(110,124,142,0.22)';
        g.lineWidth = 2;
        for (let y = 64; y < 512; y += 96) { g.beginPath(); g.moveTo(0, y); g.lineTo(1024, y); g.stroke(); }
        for (let x = 128; x < 1024; x += 256) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 512); g.stroke(); }
        // Official Chinese Aerospace red & cobalt stripe band
        g.fillStyle = '#c82028'; g.fillRect(0, 58, 1024, 16);
        g.fillStyle = '#184488'; g.fillRect(0, 82, 1024, 10);
        // Markings
        g.fillStyle = '#162844';
        g.font = 'bold 42px "PingFang SC", sans-serif';
        g.textAlign = 'center';
        [256, 768].forEach(cx => {
          g.fillText(labelTop, cx, 236);
          g.fillStyle = '#1d4d99';
          g.font = '600 28px "PingFang SC", sans-serif';
          g.fillText(labelBot, cx, 286);
          g.fillStyle = '#162844';
          g.font = 'bold 42px "PingFang SC", sans-serif';
        });
        const tex = new THREE.CanvasTexture(c);
        tex.encoding = THREE.sRGBEncoding;
        tex.anisotropy = 8;
        return tex;
      }

      function createGoldFoilBump() {
        const c = document.createElement('canvas');
        c.width = 512; c.height = 512;
        const g = c.getContext('2d');
        g.fillStyle = '#808080'; g.fillRect(0, 0, 512, 512);
        for (let i = 0; i < 950; i++) {
          const x = Math.random() * 512, y = Math.random() * 512;
          const r = 6 + Math.random() * 18;
          const v = 90 + Math.floor(Math.random() * 80);
          g.fillStyle = `rgb(${v},${v},${v})`;
          g.beginPath();
          g.moveTo(x, y);
          g.lineTo(x + (Math.random() - 0.5) * r, y + (Math.random() - 0.5) * r);
          g.lineTo(x + (Math.random() - 0.5) * r, y + (Math.random() - 0.5) * r);
          g.closePath(); g.fill();
        }
        const tex = new THREE.CanvasTexture(c);
        tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
        tex.repeat.set(3, 2);
        return tex;
      }

      const stage3Tex = createHullTexture('CZ-10  长征十号', '中国载人航天 · CMSA');
      const lanyueTex = createHullTexture('揽月 · LANYUE', '中国载人航天');
      const foilBump  = createGoldFoilBump();

      const whiteHullMat = new THREE.MeshStandardMaterial({ map: stage3Tex, roughness: 0.42, metalness: 0.14 });
      const lanyueHullMat = new THREE.MeshStandardMaterial({ map: lanyueTex, roughness: 0.38, metalness: 0.16 });
      const darkMetalMat = new THREE.MeshStandardMaterial({ color: 0x262c36, roughness: 0.48, metalness: 0.72 });
      const titaniumMat  = new THREE.MeshStandardMaterial({ color: 0x8c96a4, roughness: 0.36, metalness: 0.78 });
      const goldFoilMat  = new THREE.MeshStandardMaterial({
        color: 0xd9a742, roughness: 0.30, metalness: 0.88,
        bumpMap: foilBump, bumpScale: 0.14
      });
      const bellMat = new THREE.MeshStandardMaterial({
        color: 0x3b424e, roughness: 0.34, metalness: 0.84,
        emissive: new THREE.Color(0x5ea6ff), emissiveIntensity: 0.0
      });

      // --- A. CZ-10 THIRD STAGE (芯三级) ---
      const stage3Group = new THREE.Group();
      stackRoot.add(stage3Group);

      // Main 5m cryogenic tank (radius 2.5, length 11.5 along +Y -> rotated horizontal along +X!)
      const tankMesh = new THREE.Mesh(new THREE.CylinderGeometry(2.5, 2.5, 11.2, 48), whiteHullMat);
      tankMesh.position.y = -6.4;
      tankMesh.castShadow = true; tankMesh.receiveShadow = true;
      stage3Group.add(tankMesh);

      // Black/graphite interstage payload adapter ring at top of Stage 3
      const adapterCone = new THREE.Mesh(new THREE.CylinderGeometry(2.05, 2.5, 1.5, 48), darkMetalMat);
      adapterCone.position.y = -0.05;
      stage3Group.add(adapterCone);

      const clampRing = new THREE.Mesh(new THREE.TorusGeometry(2.04, 0.09, 12, 48), titaniumMat);
      clampRing.rotation.x = Math.PI / 2;
      clampRing.position.y = 0.70;
      stage3Group.add(clampRing);

      // Aft thrust dome & dual YF-75E vacuum hydrogen-oxygen engine bells
      const aftDome = new THREE.Mesh(new THREE.SphereGeometry(2.48, 36, 18, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), darkMetalMat);
      aftDome.position.y = -12.0;
      stage3Group.add(aftDome);

      const yfBells = [];
      [-0.92, 0.92].forEach(bx => {
        const bell = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.88, 1.95, 32, 1, true), bellMat);
        bell.position.set(bx, -13.65, 0);
        stage3Group.add(bell);
        yfBells.push(bell);
      });

      // External cryogenic feedlines along Stage 3 hull
      [0, Math.PI].forEach(ang => {
        const pipe = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 10.6, 12), titaniumMat);
        pipe.position.set(Math.cos(ang) * 2.58, -6.4, Math.sin(ang) * 2.58);
        stage3Group.add(pipe);
      });

      // Dual YF-75E Ethereal Vacuum LH2/LOX Plumes (translucent pale-blue-violet / white-core expansion)
      const tliPlumeUniforms = { uTime: { value: 0 }, uIntensity: { value: 0 } };
      const tliPlumeMat = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        uniforms: tliPlumeUniforms,
        vertexShader: `
          varying vec2 vUv; varying vec3 vNorm; varying vec3 vView;
          void main() {
            vUv = uv;
            vec3 p = position;
            float down = 1.0 - uv.y;
            float expand = 1.0 + pow(down, 0.65) * 0.92;
            p.xz *= expand;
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
            float edge = pow(abs(dot(normalize(vNorm), normalize(vView))), 2.6);
            float mach = 0.90 + 0.10 * sin(down * 32.0 - uTime * 52.0);
            float fade = pow(1.0 - down, 2.35) * smoothstep(0.0, 0.025, down);
            vec3 col = mix(vec3(0.92, 0.97, 1.0), vec3(0.38, 0.72, 1.0), smoothstep(0.02, 0.24, down));
            col = mix(col, vec3(0.36, 0.48, 0.98), smoothstep(0.24, 0.78, down));
            float alpha = fade * edge * mach * uIntensity * 0.76;
            gl_FragColor = vec4(col * 1.35, clamp(alpha, 0.0, 1.0));
          }
        `
      });
      const tliPlumes = [];
      [-0.92, 0.92].forEach(bx => {
        const pg = new THREE.CylinderGeometry(0.68, 2.05, 18, 28, 22, true);
        pg.translate(0, -9, 0);
        const pm = new THREE.Mesh(pg, tliPlumeMat);
        pm.position.set(bx, -14.55, 0);
        stage3Group.add(pm);
        tliPlumes.push(pm);
      });

      // --- B. "LANYUE" (揽月) LUNAR LANDER (MATED FORWARD OF STAGE 3) ---
      const lanyueGroup = new THREE.Group();
      stackRoot.add(lanyueGroup);

      // Propulsion stage (wide cylinder)
      const propCyl = new THREE.Mesh(new THREE.CylinderGeometry(2.15, 2.15, 2.75, 40), lanyueHullMat);
      propCyl.position.y = 2.65;
      propCyl.castShadow = true; propCyl.receiveShadow = true;
      lanyueGroup.add(propCyl);

      // Propulsion aft engine bell (tucked inside adapter ring before separation!)
      const lanyueBell = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.82, 1.15, 28), darkMetalMat);
      lanyueBell.position.y = 0.85;
      lanyueGroup.add(lanyueBell);

      // Four spherical propellant tanks around propulsion aft
      for (let i = 0; i < 4; i++) {
        const a = i * Math.PI / 2 + Math.PI / 4;
        const tk = new THREE.Mesh(new THREE.SphereGeometry(0.58, 20, 16), titaniumMat);
        tk.position.set(Math.cos(a) * 1.32, 1.48, Math.sin(a) * 1.32);
        lanyueGroup.add(tk);
      }

      // Faceted octagonal crinkled gold-foil descent/ascent cabin
      const cabin = new THREE.Mesh(new THREE.CylinderGeometry(1.78, 1.98, 2.55, 8), goldFoilMat);
      cabin.position.y = 5.32;
      cabin.castShadow = true; cabin.receiveShadow = true;
      lanyueGroup.add(cabin);

      // Upper crew dome + docking collar
      const topCap = new THREE.Mesh(new THREE.CylinderGeometry(1.05, 1.75, 0.88, 8), lanyueHullMat);
      topCap.position.y = 7.02;
      lanyueGroup.add(topCap);

      const dockRing = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.78, 0.44, 24), darkMetalMat);
      dockRing.position.y = 7.66;
      lanyueGroup.add(dockRing);

      // Stowed 4 landing legs & footpads folded tightly for TLI coast
      for (let i = 0; i < 4; i++) {
        const a = i * Math.PI / 2;
        const strut = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.065, 2.8, 10), titaniumMat);
        strut.position.set(Math.cos(a) * 2.18, 4.45, Math.sin(a) * 2.18);
        lanyueGroup.add(strut);
        const pad = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.36, 0.08, 16), goldFoilMat);
        pad.position.set(Math.cos(a) * 2.24, 3.05, Math.sin(a) * 2.24);
        pad.rotation.z = Math.cos(a) * Math.PI / 2;
        pad.rotation.x = Math.sin(a) * Math.PI / 2;
        lanyueGroup.add(pad);
      }

      // Stowed "Tansuo" rover package on cabin flank
      const roverBox = new THREE.Mesh(new THREE.BoxGeometry(0.68, 1.45, 0.92), goldFoilMat);
      roverBox.position.set(0, 5.2, 1.98);
      lanyueGroup.add(roverBox);

      // Subtle RCS cold-gas puffs on Lanyue after separation
      const rcsMat = new THREE.MeshBasicMaterial({
        color: 0xe6f4ff, transparent: true, opacity: 0.0,
        blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide
      });
      [[2.05, 6.2, 0, -Math.PI / 2], [-2.05, 6.2, 0, Math.PI / 2]].forEach(([x, y, z, rz]) => {
        const cg = new THREE.ConeGeometry(0.32, 2.4, 12, 1, true);
        cg.translate(0, -1.2, 0);
        const cm = new THREE.Mesh(cg, rcsMat);
        cm.position.set(x, y, z); cm.rotation.z = rz;
        lanyueGroup.add(cm);
      });

      // Pyrotechnic separation flash & micro ice/foil particles at interstage ring
      const sepFlashLight = new THREE.PointLight(0xffe8b8, 0.0, 26, 1.6);
      sepFlashLight.position.set(0, 0.72, 0);
      stackRoot.add(sepFlashLight);

      const sparkCount = 48;
      const sparkPos = new Float32Array(sparkCount * 3);
      const sparkVel = [];
      for (let i = 0; i < sparkCount; i++) {
        const a = Math.random() * Math.PI * 2;
        const spd = 1.4 + Math.random() * 3.2;
        sparkVel.push(new THREE.Vector3(Math.cos(a) * spd, (Math.random() - 0.5) * 1.4, Math.sin(a) * spd));
      }
      const sparkGeo = new THREE.BufferGeometry();
      sparkGeo.setAttribute('position', new THREE.BufferAttribute(sparkPos, 3));
      const sparkMat = new THREE.PointsMaterial({
        color: 0xdff2ff, size: 0.24, transparent: true, opacity: 0.0,
        blending: THREE.AdditiveBlending, depthWrite: false
      });
      const sparkPoints = new THREE.Points(sparkGeo, sparkMat);
      stackRoot.add(sparkPoints);

      // Orient stack horizontally left-to-right (pointing toward +X / distant Moon!)
      stackRoot.rotation.set(0.14, -0.22, -Math.PI / 2 + 0.16);

      // =========================================================================
      // 6. 4-ACT CINEMA CHOREOGRAPHY (24.0s)
      // =========================================================================
      function easeInOutCubic(x) {
        const c = THREE.MathUtils.clamp(x, 0, 1);
        return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2;
      }

      const cutFader = document.getElementById('cut-fader');
      const elAlt = document.getElementById('tel-alt');
      const elVel = document.getElementById('tel-vel');
      const elEng = document.getElementById('tel-eng');
      const elPhase = document.getElementById('tel-phase');
      const elBeatTag = document.getElementById('beat-tag');
      const elBeatText = document.getElementById('beat-text');
      const elTitleOverlay = document.getElementById('film-title-overlay');
      const elScrubber = document.getElementById('scrubber');
      const elTimeReadout = document.getElementById('time-readout');

      function updateScene(t) {
        // Majestic Earth rotation + cloud drift
        earthMesh.rotation.y = 0.4 + t * 0.0038;
        earthMat.uniforms.uCloudOffset.value = t * 0.00055;

        // Continuous forward orbital flight path (left-to-right across glowing blue Earth!)
        const accelExtra = t > T_TLI_START ? Math.pow(Math.min(t - T_TLI_START, T_TLI_MECO - T_TLI_START), 1.45) * 0.42 : 0;
        const postMeco   = t > T_TLI_MECO ? (t - T_TLI_MECO) * 2.8 : 0;
        const sx = -26.0 + t * 1.45 + accelExtra + postMeco;
        const sy = 4.2 + t * 0.18;
        const sz = 0.0;
        stackRoot.position.set(sx, sy, sz);

        // TLI Burn envelope (5.25s -> 12.0s)
        const burnIn  = THREE.MathUtils.smoothstep(t, T_TLI_START, T_TLI_START + 0.35);
        const burnOut = 1.0 - THREE.MathUtils.smoothstep(t, T_TLI_MECO - 0.35, T_TLI_MECO);
        const burnLevel = THREE.MathUtils.clamp(burnIn * burnOut, 0, 1);

        tliPlumeUniforms.uTime.value = t;
        tliPlumeUniforms.uIntensity.value = burnLevel;
        tliPlumes.forEach(p => { p.visible = burnLevel > 0.01; });
        bellMat.emissiveIntensity = burnLevel * 2.2;

        const aftWorld = new THREE.Vector3(0, -14.5, 0).applyMatrix4(stackRoot.matrixWorld);
        engineGlowLight.position.copy(aftWorld);
        engineGlowLight.intensity = burnLevel * 6.5;

        // Spacecraft-Rocket Separation at T_SEP_BOLT = 13.4s!
        const sepT = Math.max(0, t - T_SEP_BOLT);
        lanyueGroup.position.set(0, sepT * 1.65, 0);
        // Spent Stage 3 gently drifts back and tumbles slowly into Earth's shadow
        stage3Group.position.set(0, -sepT * 0.72, -sepT * 0.18);
        stage3Group.rotation.set(sepT * 0.06, sepT * 0.04, -sepT * 0.08);

        // Pyrotechnic separation bolt flash & radial micro-debris puff
        const flashEnv = sepT > 0 && sepT < 0.35 ? Math.sin((sepT / 0.35) * Math.PI) : 0;
        sepFlashLight.intensity = flashEnv * 8.0;
        if (sepT > 0 && sepT < 3.6) {
          const arr = sparkGeo.attributes.position.array;
          for (let i = 0; i < sparkCount; i++) {
            const v = sparkVel[i];
            arr[i * 3]     = v.x * sepT;
            arr[i * 3 + 1] = 0.72 + v.y * sepT;
            arr[i * 3 + 2] = v.z * sepT;
          }
          sparkGeo.attributes.position.needsUpdate = true;
          sparkMat.opacity = Math.max(0, 1.0 - sepT / 3.6) * 0.85;
        } else {
          sparkMat.opacity = 0.0;
        }

        // Brief RCS stabilization puffs on Lanyue after separation (16.0 - 18.2s)
        const rcsOn = (t > 16.0 && t < 18.2) && (Math.sin(t * 16.0) > 0.35);
        rcsMat.opacity = rcsOn ? 0.55 : 0.0;

        // World position of Lanyue nose/center for camera tracking after separation
        const lanyueWorld = new THREE.Vector3(0, 4.2 + sepT * 1.65, 0).applyMatrix4(stackRoot.matrixWorld);
        const sepRingWorld = new THREE.Vector3(0, 0.9, 0).applyMatrix4(stackRoot.matrixWorld);

        // 4-Act Camera Choreography
        let mode = state.cameraMode;
        if (mode === 'auto') {
          if (t < T_CUT_TLI) mode = 'leo';
          else if (t < T_CUT_SEP) mode = 'tli';
          else if (t < T_CUT_COAST) mode = 'sep';
          else mode = 'coast';
        }

        // Motivated Cinema Transitions
        let fadeB = 0;
        if (state.cameraMode === 'auto') {
          if (t < 0.85) fadeB = 1.0 - t / 0.85;
          else if (t > T_CUT_COAST - 0.35 && t < T_CUT_COAST + 0.35) {
            fadeB = (1.0 - Math.abs(t - T_CUT_COAST) / 0.35) * 0.55;
          } else if (t > DURATION - 0.85) {
            fadeB = (t - (DURATION - 0.85)) / 0.85;
          }
        }
        cutFader.style.opacity = THREE.MathUtils.clamp(fadeB, 0, 1).toFixed(3);

        const vib = burnLevel * 0.05;
        const vx = Math.sin(t * 78) * vib;
        const vy = Math.cos(t * 94) * vib;
        camera.up.set(0, 1, 0);

        if (mode === 'leo') {
          // ACT 1 (0-5.2s · 蔚蓝弧线): Sweeping IMAX Earth horizon; CZ-10 Stage 3 + Lanyue glides cleanly into frame!
          const p = easeInOutCubic(t / T_CUT_TLI);
          camera.fov = 36;
          const roll = THREE.MathUtils.degToRad(-3.2 * (1.0 - p));
          camera.up.set(Math.sin(roll), Math.cos(roll), 0);
          camera.position.set(sx + 8 - p * 12, sy + 6.5 - p * 2.5, 42 - p * 8);
          camera.lookAt(sx - 2, sy - 4.0 + p * 3.2, 0);
        } else if (mode === 'tli') {
          // ACT 2 (5.2-12.4s · 芯三点火 · 奔月加速): Hard ignition cut! SpaceX fly-by tracking as dual YF-75E blast blue vacuum plume!
          const p = easeInOutCubic((t - T_CUT_TLI) / (T_CUT_SEP - T_CUT_TLI));
          camera.fov = 35 - p * 6.0;
          camera.position.set(
            sx + 10 - p * 28 + vx,
            sy - 3.2 + p * 6.0 + vy,
            26 + p * 9
          );
          camera.lookAt(sx - 4.5 + p * 2.0, sy - 0.5, 0);
        } else if (mode === 'sep') {
          // ACT 3 (12.4-18.4s · 85mm 长焦船箭分离): Compressed telephoto on interstage adapter as Lanyue separates forward!
          const p = easeInOutCubic((t - T_CUT_SEP) / (T_CUT_COAST - T_CUT_SEP));
          camera.fov = 23;
          camera.position.set(
            sepRingWorld.x + 2.5 + p * 10.5,
            sepRingWorld.y + 2.2 - p * 1.4,
            29.0 + p * 5.0
          );
          camera.lookAt(
            THREE.MathUtils.lerp(sepRingWorld.x, lanyueWorld.x - 1.5, p),
            THREE.MathUtils.lerp(sepRingWorld.y, lanyueWorld.y, p),
            0
          );
        } else if (mode === 'coast') {
          // ACT 4 (18.4-24.0s · 剑指广寒): Sweeping crane pull-back framing Lanyue departing blue Earth toward the distant silver Moon!
          const p = easeInOutCubic((t - T_CUT_COAST) / (DURATION - T_CUT_COAST));
          camera.fov = 34 + p * 9.0;
          camera.position.set(
            lanyueWorld.x - 12 - p * 18,
            lanyueWorld.y + 3.5 + p * 7.5,
            22 + p * 26
          );
          camera.lookAt(
            lanyueWorld.x + 14 + p * 30,
            lanyueWorld.y + 1.5 + p * 6.0,
            -20 - p * 60
          );
        } else if (mode === 'orbit') {
          camera.fov = 36;
          const target = sepT > 0 ? lanyueWorld : stackRoot.position;
          camera.position.set(
            target.x + Math.cos(state.orbitPitch) * Math.cos(state.orbitYaw) * state.orbitDist,
            target.y + Math.sin(state.orbitPitch) * state.orbitDist,
            target.z + Math.cos(state.orbitPitch) * Math.sin(state.orbitYaw) * state.orbitDist
          );
          camera.lookAt(target);
        }
        camera.updateProjectionMatrix();

        // Telemetry & Captions
        const tliProg = THREE.MathUtils.clamp((t - T_TLI_START) / (T_TLI_MECO - T_TLI_START), 0, 1);
        const vel = 7.82 + tliProg * 3.09;
        const alt = 218 + Math.max(0, t - T_TLI_START) * 24.5;
        elAlt.textContent = `${alt.toFixed(0)} km`;
        elVel.textContent = `${vel.toFixed(2)} km/s`;
        elEng.textContent = burnLevel > 0.05 ? 'TLI BURN 100%' : (t >= T_TLI_MECO ? 'MECO' : 'CHILLDOWN');
        elPhase.textContent = t >= T_SEP_BOLT ? 'TLI COAST · SEP OK' : (t >= T_TLI_START ? 'TRANS-LUNAR INJ' : 'LEO COAST');

        let titleOp = 0;
        if (t > 0.7 && t < 4.5) {
          titleOp = Math.sin(((t - 0.7) / 3.8) * Math.PI);
          elBeatTag.textContent = 'LOW EARTH ORBIT // 220 KM';
          elBeatText.textContent = '蔚蓝弧线 · 芯三级待命';
        } else if (t > 5.8 && t < 11.4) {
          titleOp = Math.sin(((t - 5.8) / 5.6) * Math.PI);
          elBeatTag.textContent = 'TRANS-LUNAR INJECTION // 10.9 KM/S';
          elBeatText.textContent = '芯三级真空点火 · 冲出地球引力';
        } else if (t > 13.5 && t < 17.8) {
          titleOp = Math.sin(((t - 13.5) / 4.3) * Math.PI);
          elBeatTag.textContent = 'STAGE SEPARATION // LANYUE FREE';
          elBeatText.textContent = '船箭分离 · “揽月”独自启程';
        } else if (t > 19.0 && t < 23.2) {
          titleOp = Math.sin(((t - 19.0) / 4.2) * Math.PI);
          elBeatTag.textContent = '380,000 KM TRANS-LUNAR COAST';
          elBeatText.textContent = '告别蔚蓝 · 剑指广寒';
        }
        elTitleOverlay.style.opacity = titleOp.toFixed(3);

        elScrubber.value = t.toFixed(2);
        elTimeReadout.textContent = `${t.toFixed(1).padStart(4, '0')} / ${DURATION.toFixed(1)}s`;
        sfx.update(t, burnLevel, rcsOn);

        // Notify parent continuous reel when finished
        if (isEmbedded && t >= DURATION - 0.12 && !state.endedNotified) {
          state.endedNotified = true;
          window.parent.postMessage({ type: 'SHOT_ENDED', shot: 'shot1_5' }, '*');
        }
      }

      // =========================================================================
      // 7. CONTROLS, PARENT-REEL BRIDGE & LOOP
      // =========================================================================
      const btnPlay = document.getElementById('btn-play');
      const btnRestart = document.getElementById('btn-restart');
      const btnWide = document.getElementById('btn-wide');
      const btnHud = document.getElementById('btn-hud');
      const btnAudio = document.getElementById('btn-audio');
      const audioPrompt = document.getElementById('audio-prompt');

      function enableAudio() {
        sfx.init();
        state.audioEnabled = true;
        btnAudio.textContent = '🔊 音效';
        btnAudio.classList.add('active');
        audioPrompt.classList.add('hidden');
      }
      audioPrompt.addEventListener('click', (e) => { e.stopPropagation(); enableAudio(); });
      btnAudio.addEventListener('click', () => {
        if (!state.audioEnabled) enableAudio();
        else {
          state.audioEnabled = false;
          btnAudio.textContent = '🔇 音效';
          btnAudio.classList.remove('active');
        }
      });

      btnPlay.addEventListener('click', () => {
        state.playing = !state.playing;
        btnPlay.textContent = state.playing ? '暂停' : '播放';
      });
      btnRestart.addEventListener('click', () => {
        state.time = 0; state.endedNotified = false; sfx.resetTriggers();
        state.playing = true; btnPlay.textContent = '暂停';
      });
      elScrubber.addEventListener('input', () => {
        state.time = parseFloat(elScrubber.value) || 0;
        if (state.time < T_TLI_START) sfx.resetTriggers();
        updateScene(state.time);
        renderer.render(scene, camera);
      });

      document.querySelectorAll('[data-cam]').forEach(btn => {
        btn.addEventListener('click', () => {
          document.querySelectorAll('[data-cam]').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          state.cameraMode = btn.getAttribute('data-cam');
          document.body.classList.toggle('orbit-mode', state.cameraMode === 'orbit');
          if (state.cameraMode === 'leo' && state.time >= T_CUT_TLI) state.time = 1.5;
          if (state.cameraMode === 'tli' && (state.time < T_CUT_TLI || state.time >= T_CUT_SEP)) state.time = T_TLI_START + 1.2;
          if (state.cameraMode === 'sep' && (state.time < T_CUT_SEP || state.time >= T_CUT_COAST)) state.time = T_SEP_BOLT + 0.6;
          if (state.cameraMode === 'coast' && state.time < T_CUT_COAST) state.time = T_CUT_COAST + 1.0;
          updateScene(state.time);
        });
      });

      btnWide.addEventListener('click', () => {
        document.body.classList.toggle('cinema-wide');
        btnWide.classList.toggle('active');
      });
      btnHud.addEventListener('click', () => {
        document.body.classList.toggle('hud-hidden');
        btnHud.classList.toggle('active');
      });

      container.addEventListener('pointerdown', (e) => {
        if (!state.audioEnabled && !isEmbedded) enableAudio();
        if (state.cameraMode !== 'orbit') return;
        state.isDragging = true; state.lastX = e.clientX; state.lastY = e.clientY;
      });
      window.addEventListener('pointermove', (e) => {
        if (!state.isDragging || state.cameraMode !== 'orbit') return;
        state.orbitYaw -= (e.clientX - state.lastX) * 0.006;
        state.orbitPitch = THREE.MathUtils.clamp(state.orbitPitch + (e.clientY - state.lastY) * 0.005, -1.1, 1.1);
        state.lastX = e.clientX; state.lastY = e.clientY;
      });
      window.addEventListener('pointerup', () => { state.isDragging = false; });
      container.addEventListener('wheel', (e) => {
        if (state.cameraMode !== 'orbit') return;
        state.orbitDist = THREE.MathUtils.clamp(state.orbitDist + e.deltaY * 0.03, 12, 85);
      }, { passive: true });

      window.addEventListener('resize', () => {
        camera.aspect = window.innerWidth / window.innerHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
      });

      // Listen for parent continuous reel control commands
      window.addEventListener('message', (ev) => {
        const d = ev.data;
        if (!d || !d.type) return;
        if (d.type === 'REEL_PLAY') {
          state.playing = true; state.endedNotified = false;
          if (typeof d.time === 'number') { state.time = d.time; sfx.resetTriggers(); }
          if (d.audio) enableAudio();
        } else if (d.type === 'REEL_PAUSE') {
          state.playing = false;
        } else if (d.type === 'REEL_AUDIO') {
          if (d.enabled) enableAudio(); else state.audioEnabled = false;
        } else if (d.type === 'REEL_SEEK') {
          state.time = THREE.MathUtils.clamp(d.time, 0, DURATION);
          state.endedNotified = false;
          updateScene(state.time);
        }
      });

      let lastNow = performance.now();
      function animate(now) {
        requestAnimationFrame(animate);
        const dt = Math.min((now - lastNow) / 1000, 0.05);
        lastNow = now;
        if (state.playing) {
          state.time += dt;
          if (state.time >= DURATION) {
            if (isEmbedded) { state.time = DURATION; state.playing = false; }
            else { state.time = 0; sfx.resetTriggers(); }
          }
          updateScene(state.time);
          renderer.render(scene, camera);
        } else if (!isEmbedded) {
          updateScene(state.time);
          renderer.render(scene, camera);
        }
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

out_path = 'artifacts/file_generation/ttl=63d/output/shot1_5_tli_separation.html'
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(html)
print("Wrote", out_path, f"({len(html)/1024:.1f} KB)")
