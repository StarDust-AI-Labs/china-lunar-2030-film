#!/usr/bin/env python3
"""
Generate Act 00 (shot0_cinema_opener.html) and Act 05 (shot3_5_crew_tli_cabin.html)
using the existing embedded Earth texture from shot5 so reel texture deduplication stays 100% shared.
"""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SHOTS = REPO / "shots"
KIT_JS = (REPO / "shared" / "spacecraft_kit.js").read_text(encoding="utf-8")

# Extract existing Earth data URI from shot5 so it shares the same deduplicated texture in the full reel!
s5_txt = (SHOTS / "shot5_lunar_descent_landing.html").read_text(encoding="utf-8")
m_earth = re.search(r'texLoader\.load\((["\'])(data:image/[^"\']+)\1\)', s5_txt)
assert m_earth, "Could not extract Earth texture data URI from shot5"
EARTH_DATA_URI = m_earth.group(2)

SHOT0_HTML = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ACT 00 · 2030 中国载人登月计划 · 电影级震撼片头</title>
  <style>
    :root {{ --bar-h: 9.2vh; }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 100%; height: 100%; overflow: hidden; background: #000; color: #fff;
      font-family: "Songti SC", "Noto Serif SC", "Source Han Serif CN", "STSong", "PingFang SC", serif;
      -webkit-font-smoothing: antialiased; user-select: none;
    }}
    #canvas-wrap {{ position: fixed; inset: 0; }}
    .cinema-bar {{ position: fixed; left: 0; right: 0; height: var(--bar-h); background: #000; z-index: 10; pointer-events: none; }}
    #bar-top {{ top: 0; }} #bar-bot {{ bottom: 0; }}
    #cut-fader {{ position: fixed; inset: 0; background: #000; z-index: 15; pointer-events: none; opacity: 0; }}
    #opener-title {{
      position: fixed; left: 50%; top: 24%; transform: translate(-50%, -50%);
      z-index: 20; text-align: center; pointer-events: none; width: min(92vw, 980px);
      opacity: 0;
    }}
    .op-kicker {{
      font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", "PingFang SC", sans-serif;
      font-size: clamp(11px, 1.25vw, 15px); letter-spacing: 0.42em; text-transform: uppercase;
      color: #f3ca82; font-weight: 600; margin-bottom: 12px;
      text-shadow: 0 2px 18px rgba(0,0,0,0.95);
    }}
    .op-main {{
      font-size: clamp(32px, 5.2vw, 68px); font-weight: 700; letter-spacing: 0.16em;
      color: #ffffff; line-height: 1.18;
      text-shadow: 0 6px 36px rgba(0,0,0,0.96), 0 0 24px rgba(243, 202, 130, 0.28);
    }}
    .op-rule {{
      width: 120px; height: 2px; margin: 16px auto 14px;
      background: linear-gradient(90deg, transparent, #f3ca82, transparent);
    }}
    .op-sub {{
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans SC", sans-serif;
      font-size: clamp(14px, 1.8vw, 22px); font-weight: 400; letter-spacing: 0.22em;
      color: rgba(242, 246, 252, 0.94);
      text-shadow: 0 3px 20px rgba(0,0,0,0.98);
    }}
    #director-dock {{
      position: fixed; bottom: 10px; left: 50%; transform: translateX(-50%); z-index: 30;
      display: flex; align-items: center; gap: 8px; padding: 6px 14px; border-radius: 999px;
      background: rgba(8,10,16,0.78); border: 1px solid rgba(255,255,255,0.16);
      font-family: -apple-system, "PingFang SC", sans-serif; font-size: 12px;
    }}
    #director-dock button {{
      background: rgba(255,255,255,0.12); color: #fff; border: 0; border-radius: 999px;
      padding: 4px 12px; cursor: pointer; font-size: 11px;
    }}
    #time-readout {{ font-variant-numeric: tabular-nums; color: #cbd5e1; font-size: 11px; }}
  </style>
</head>
<body>
  <div id="canvas-wrap"></div>
  <div class="cinema-bar" id="bar-top"></div>
  <div class="cinema-bar" id="bar-bot"></div>
  <div id="cut-fader"></div>
  <div id="opener-title">
    <div class="op-kicker">CHINA MANNED SPACE AGENCY · 2030</div>
    <div class="op-main">2030 · 中国载人登月计划</div>
    <div class="op-rule"></div>
    <div class="op-sub">全流程任务三维演示 · 两次发射 · 环月对接 · 踏足月面</div>
  </div>
  <div id="director-dock">
    <button id="btn-play" type="button">暂停</button>
    <span id="time-readout">00.0 / 9.0s</span>
  </div>

  <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"></script>
  <script>
/* === SHARED_SPACECRAFT_KIT_START === */
{KIT_JS}
/* === SHARED_SPACECRAFT_KIT_END === */
  </script>
  <script>
    (function () {{
      'use strict';
      const DURATION = 9.0;
      const state = {{ time: 0, isPlaying: true, audioEnabled: false, sfxEnabled: false }};

      const wrap = document.getElementById('canvas-wrap');
      const renderer = new THREE.WebGLRenderer({{ antialias: true, powerPreference: 'high-performance' }});
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.setSize(window.innerWidth, window.innerHeight);
      renderer.shadowMap.enabled = true;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.15;
      renderer.outputEncoding = THREE.sRGBEncoding;
      wrap.appendChild(renderer.domElement);

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0x010205);
      const camera = new THREE.PerspectiveCamera(34, window.innerWidth / window.innerHeight, 0.2, 8000);

      // Dramatic low-angle lunar sunlight (crisp shadows + rim light)
      const sun = new THREE.DirectionalLight(0xfff7ea, 3.15);
      sun.position.set(68, 22, 34);
      sun.castShadow = true;
      sun.shadow.mapSize.set(2048, 2048);
      sun.shadow.camera.near = 10; sun.shadow.camera.far = 220;
      sun.shadow.camera.left = -28; sun.shadow.camera.right = 28;
      sun.shadow.camera.top = 24; sun.shadow.camera.bottom = -16;
      sun.shadow.bias = -0.0005;
      scene.add(sun);

      // Subtle cool Earthshine fill from the blue Earth overhead
      const earthFill = new THREE.DirectionalLight(0x6fb2ff, 0.52);
      earthFill.position.set(-25, 35, -70);
      scene.add(earthFill);
      scene.add(new THREE.AmbientLight(0x161c28, 0.28));

      // Deep Starfield
      const starPos = new Float32Array(2600 * 3);
      for (let i = 0; i < 2600; i++) {{
        const th = Math.random() * Math.PI * 2;
        const ph = Math.acos(2 * Math.random() - 1);
        const r = 2400 + Math.random() * 600;
        starPos[i*3] = r * Math.sin(ph) * Math.cos(th);
        starPos[i*3+1] = Math.abs(r * Math.cos(ph)) - 120;
        starPos[i*3+2] = r * Math.sin(ph) * Math.sin(th);
      }}
      const starGeo = new THREE.BufferGeometry();
      starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
      scene.add(new THREE.Points(starGeo, new THREE.PointsMaterial({{ color: 0xe6f0ff, size: 2.1, sizeAttenuation: true }})));

      // Sculpted Cratered Lunar Regolith Terrain
      const regCanvas = document.createElement('canvas');
      regCanvas.width = 512; regCanvas.height = 512;
      const rg = regCanvas.getContext('2d');
      rg.fillStyle = '#7c7d80'; rg.fillRect(0, 0, 512, 512);
      for (let i = 0; i < 3600; i++) {{
        const x = (i * 89) % 512, y = (i * 173) % 512, r = 1.5 + (i % 7);
        const g = 90 + ((i * 23) % 68);
        rg.fillStyle = `rgba(${{g}},${{g}},${{g+2}},0.35)`;
        rg.beginPath(); rg.arc(x, y, r, 0, Math.PI * 2); rg.fill();
      }}
      const regTex = new THREE.CanvasTexture(regCanvas);
      regTex.wrapS = regTex.wrapT = THREE.RepeatWrapping;
      regTex.repeat.set(22, 22);
      regTex.encoding = THREE.sRGBEncoding;

      const groundGeo = new THREE.PlaneGeometry(420, 420, 120, 120);
      const gp = groundGeo.attributes.position;
      for (let i = 0; i < gp.count; i++) {{
        const vx = gp.getX(i), vy = gp.getY(i);
        const dCenter = Math.hypot(vx, vy);
        let z = Math.sin(vx * 0.045) * Math.cos(vy * 0.042) * 1.15 + Math.sin(vx * 0.13 + vy * 0.11) * 0.28;
        // Keep central landing zone flat within r < 14m
        const flatMask = THREE.MathUtils.smoothstep(dCenter, 9.0, 24.0);
        // Distant lunar rim ridges for dramatic horizon silhouette
        const rim = Math.max(0, (dCenter - 55) / 140) * (16 + 9 * Math.sin(Math.atan2(vy, vx) * 5.0));
        gp.setZ(i, z * flatMask + rim);
      }}
      groundGeo.computeVertexNormals();
      const ground = new THREE.Mesh(groundGeo, new THREE.MeshStandardMaterial({{ map: regTex, roughness: 0.96, metalness: 0.02 }}));
      ground.rotation.x = -Math.PI / 2;
      ground.receiveShadow = true;
      scene.add(ground);

      // Glowing Blue Earthrise in deep space background!
      const texLoader = new THREE.TextureLoader();
      const earthTex = texLoader.load('{EARTH_DATA_URI}');
      earthTex.encoding = THREE.sRGBEncoding;
      const earthMesh = new THREE.Mesh(
        new THREE.SphereGeometry(26, 64, 48),
        new THREE.MeshStandardMaterial({{ map: earthTex, roughness: 0.65, metalness: 0.05 }})
      );
      earthMesh.position.set(-14, 34, -145);
      earthMesh.rotation.set(0.28, 2.35, -0.18);
      scene.add(earthMesh);

      // Luminous Earth atmospheric halo
      const haloMat = new THREE.ShaderMaterial({{
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.BackSide,
        vertexShader: `varying vec3 vN; varying vec3 vV; void main(){{ vec4 wp=modelMatrix*vec4(position,1.0); vN=normalize(mat3(modelMatrix)*normal); vV=normalize(cameraPosition-wp.xyz); gl_Position=projectionMatrix*viewMatrix*wp; }}`,
        fragmentShader: `varying vec3 vN; varying vec3 vV; void main(){{ float f=pow(0.68 - dot(normalize(vN), normalize(vV)), 2.8); gl_FragColor=vec4(0.32,0.68,1.0, clamp(f*1.35,0.0,0.85)); }}`
      }});
      const earthHalo = new THREE.Mesh(new THREE.SphereGeometry(28.4, 48, 36), haloMat);
      earthHalo.position.copy(earthMesh.position);
      scene.add(earthHalo);

      // Intact CMSA Lanyue Lunar Lander with watertight A-frame legs!
      const lanyue = window.SpacecraftKit.createLanyue(THREE, {{
        includePropulsion: false,
        legsDeployed: true,
        solarDeployed: true,
        includeRover: false,
        cabinGlow: true
      }});
      lanyue.position.set(-2.4, 1.65, -2.0);
      lanyue.rotation.y = 0.42;
      scene.add(lanyue);

      // Five-Star Red Flag gleaming in lunar sunlight (right-foreground hero)
      const fc = document.createElement('canvas'); fc.width = 512; fc.height = 340;
      const fg = fc.getContext('2d');
      fg.fillStyle = '#de2910'; fg.fillRect(0, 0, 512, 340);
      function drawStar(cx, cy, r, rot) {{
        fg.save(); fg.translate(cx, cy); fg.rotate(rot);
        fg.fillStyle = '#ffde00'; fg.beginPath();
        for (let i = 0; i < 5; i++) {{
          const a = (i * 4 * Math.PI) / 5 - Math.PI / 2;
          fg.lineTo(Math.cos(a) * r, Math.sin(a) * r);
        }}
        fg.closePath(); fg.fill(); fg.restore();
      }}
      drawStar(85, 85, 42, 0);
      drawStar(168, 36, 14, 0.4); drawStar(198, 68, 14, 0.7);
      drawStar(198, 112, 14, 0.0); drawStar(168, 148, 14, 0.4);
      const flagTex = new THREE.CanvasTexture(fc); flagTex.encoding = THREE.sRGBEncoding;

      const flagGroup = new THREE.Group();
      flagGroup.position.set(3.2, 0, 3.4);
      flagGroup.rotation.y = -0.28;
      const poleMat = new THREE.MeshStandardMaterial({{ color: 0xe6ecf2, metalness: 0.65, roughness: 0.3 }});
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 2.75, 10), poleMat);
      pole.position.y = 1.375; pole.castShadow = true; flagGroup.add(pole);
      const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 1.48, 8), poleMat);
      bar.rotation.z = Math.PI / 2; bar.position.set(0.74, 2.68, 0); flagGroup.add(bar);
      const flagMesh = new THREE.Mesh(
        new THREE.PlaneGeometry(1.42, 0.94),
        new THREE.MeshStandardMaterial({{ map: flagTex, roughness: 0.55, side: THREE.DoubleSide }})
      );
      flagMesh.position.set(0.74, 2.19, 0); flagMesh.castShadow = true; flagGroup.add(flagMesh);
      scene.add(flagGroup);

      // Wangyu Astronaut beside the flag
      const astro = window.SpacecraftKit.createWangyuAstronaut(THREE, {{ withSampler: true }});
      astro.position.set(1.9, 0, 3.9);
      astro.rotation.y = -0.52;
      scene.add(astro);

      // Tansuo Lunar Rover on the left flank
      const rover = new THREE.Group();
      rover.position.set(-7.6, 0, 3.6); rover.rotation.y = 0.68;
      const goldMat = window.SpacecraftKit.makeGoldFoilMaterial(THREE);
      const darkMat = new THREE.MeshStandardMaterial({{ color: 0x262d38, roughness: 0.45, metalness: 0.72 }});
      const chassis = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.36, 2.35), goldMat);
      chassis.position.y = 0.64; chassis.castShadow = true; rover.add(chassis);
      const rMast = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.32, 8), poleMat);
      rMast.position.set(0, 1.32, 0.75); rover.add(rMast);
      const rDish = new THREE.Mesh(new THREE.SphereGeometry(0.38, 16, 10, 0, Math.PI*2, 0, 1.1), poleMat);
      rDish.position.set(0, 1.98, 0.75); rDish.rotation.x = 0.7; rover.add(rDish);
      [[-0.95, 0.85], [0.95, 0.85], [-0.95, -0.85], [0.95, -0.85]].forEach(([wx, wz]) => {{
        const w = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 0.24, 16), darkMat);
        w.rotation.z = Math.PI / 2; w.position.set(wx, 0.35, wz); w.castShadow = true; rover.add(w);
      }});
      scene.add(rover);

      const elTitle = document.getElementById('opener-title');
      const elFader = document.getElementById('cut-fader');
      const elTime = document.getElementById('time-readout');
      const smootherstep = x => {{ x = THREE.MathUtils.clamp(x, 0, 1); return x*x*x*(x*(x*6 - 15) + 10); }};

      function updateScene(t) {{
        const p = smootherstep(t / DURATION);
        earthMesh.rotation.y = 2.35 + t * 0.014;

        // Majestic IMAX crane push-in & gentle arc revealing Flag, Astronaut, Lanyue & Earthrise!
        camera.position.set(
          THREE.MathUtils.lerp(9.8, 6.2, p),
          THREE.MathUtils.lerp(1.55, 2.75, p),
          THREE.MathUtils.lerp(15.2, 11.4, p)
        );
        camera.lookAt(
          THREE.MathUtils.lerp(0.6, -0.4, p),
          THREE.MathUtils.lerp(2.2, 3.1, p),
          THREE.MathUtils.lerp(1.0, -1.2, p)
        );
        camera.updateProjectionMatrix();

        // Crisp theatrical title reveal (0.6s -> 7.6s)
        let titleOp = 0;
        if (t > 0.5 && t < 7.8) {{
          titleOp = Math.min(1, (t - 0.5) / 1.1) * Math.min(1, (7.8 - t) / 1.0);
        }}
        elTitle.style.opacity = titleOp.toFixed(3);

        let fade = 0;
        if (t < 0.75) fade = 1.0 - smootherstep(t / 0.75);
        else if (t > DURATION - 0.85) fade = smootherstep((t - (DURATION - 0.85)) / 0.85);
        elFader.style.opacity = fade.toFixed(3);
        elTime.textContent = `${{t.toFixed(1).padStart(4, '0')}} / ${{DURATION.toFixed(1)}}s`;
      }}

      document.getElementById('btn-play').addEventListener('click', () => {{
        state.isPlaying = !state.isPlaying;
        document.getElementById('btn-play').textContent = state.isPlaying ? '暂停' : '播放';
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
      requestAnimationFrame(animate);
    }})();
  </script>
</body>
</html>
"""

SHOT3_5_HTML = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ACT 05 · 梦舟载人舱 · 三名航天员共赴月球</title>
  <style>
    :root {{ --bar-h: 9.2vh; }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 100%; height: 100%; overflow: hidden; background: #000; color: #fff;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Noto Sans SC", sans-serif;
      -webkit-font-smoothing: antialiased; user-select: none;
    }}
    #canvas-wrap {{ position: fixed; inset: 0; }}
    .cinema-bar {{ position: fixed; left: 0; right: 0; height: var(--bar-h); background: #000; z-index: 10; pointer-events: none; }}
    #bar-top {{ top: 0; }} #bar-bot {{ bottom: 0; }}
    #cut-fader {{ position: fixed; inset: 0; background: #000; z-index: 15; pointer-events: none; opacity: 0; }}
    #film-title-overlay {{
      position: fixed; left: 50%; bottom: calc(var(--bar-h) + 22px); transform: translateX(-50%);
      z-index: 20; text-align: center; pointer-events: none; width: min(90vw, 960px); opacity: 0;
    }}
    .film-kicker {{
      font-size: clamp(12px, 1.25vw, 15px); letter-spacing: 0.34em; text-transform: uppercase;
      color: #f3ca82; font-weight: 600; margin-bottom: 8px;
      text-shadow: 0 2px 14px rgba(0,0,0,0.95);
    }}
    .film-heading {{
      font-family: "Songti SC", "Noto Serif SC", "Source Han Serif CN", "STSong", "PingFang SC", serif;
      font-size: clamp(24px, 3.2vw, 42px); font-weight: 700; letter-spacing: 0.14em;
      color: #ffffff;
      text-shadow: 0 4px 26px rgba(0,0,0,0.98), 0 0 18px rgba(0,0,0,0.85);
    }}
    #director-dock {{
      position: fixed; bottom: 10px; left: 50%; transform: translateX(-50%); z-index: 30;
      display: flex; align-items: center; gap: 8px; padding: 6px 14px; border-radius: 999px;
      background: rgba(8,10,16,0.78); border: 1px solid rgba(255,255,255,0.16); font-size: 12px;
    }}
    #director-dock button {{
      background: rgba(255,255,255,0.12); color: #fff; border: 0; border-radius: 999px;
      padding: 4px 12px; cursor: pointer; font-size: 11px;
    }}
    #time-readout {{ font-variant-numeric: tabular-nums; color: #cbd5e1; font-size: 11px; }}
  </style>
</head>
<body>
  <div id="canvas-wrap"></div>
  <div class="cinema-bar" id="bar-top"></div>
  <div class="cinema-bar" id="bar-bot"></div>
  <div id="cut-fader"></div>
  <div id="film-title-overlay">
    <div class="film-kicker" id="beat-tag">TRANS-LUNAR CRUISE · MENGZHOU CREW CABIN</div>
    <div class="film-heading" id="beat-text">三名航天员齐聚“梦舟” · 共赴三十八万公里奔月征程</div>
  </div>
  <div id="director-dock">
    <button id="btn-play" type="button">暂停</button>
    <span id="time-readout">00.0 / 10.0s</span>
  </div>

  <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"></script>
  <script>
/* === SHARED_SPACECRAFT_KIT_START === */
{KIT_JS}
/* === SHARED_SPACECRAFT_KIT_END === */
  </script>
  <script>
    (function () {{
      'use strict';
      const DURATION = 10.0;
      const state = {{ time: 0, isPlaying: true, audioEnabled: false, sfxEnabled: false }};

      const wrap = document.getElementById('canvas-wrap');
      const renderer = new THREE.WebGLRenderer({{ antialias: true, powerPreference: 'high-performance' }});
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.setSize(window.innerWidth, window.innerHeight);
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.18;
      renderer.outputEncoding = THREE.sRGBEncoding;
      wrap.appendChild(renderer.domElement);

      const scene = new THREE.Scene();
      scene.background = new THREE.Color(0x02040a);
      const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.1, 2000);

      // Warm pressurized cabin interior lighting + cool cyan console glow
      scene.add(new THREE.AmbientLight(0x3a4d6b, 0.65));
      const cabinKey = new THREE.PointLight(0xffe7c4, 1.85, 18);
      cabinKey.position.set(0, 2.3, 1.8);
      scene.add(cabinKey);
      const consoleGlow = new THREE.PointLight(0x38bdf8, 1.25, 9);
      consoleGlow.position.set(0, 0.75, 1.65);
      scene.add(consoleGlow);
      const rimBlue = new THREE.DirectionalLight(0x7cc4ff, 0.85);
      rimBlue.position.set(-4, 3, -6);
      scene.add(rimBlue);

      // Deep Space outside cabin viewport (stars + receding Earth + approaching Moon)
      const starPos = new Float32Array(1800 * 3);
      for (let i = 0; i < 1800; i++) {{
        starPos[i*3] = (Math.random() - 0.5) * 420;
        starPos[i*3+1] = (Math.random() - 0.5) * 240;
        starPos[i*3+2] = -35 - Math.random() * 260;
      }}
      const sGeo = new THREE.BufferGeometry();
      sGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
      scene.add(new THREE.Points(sGeo, new THREE.PointsMaterial({{ color: 0xe2eeff, size: 0.65 }})));

      const texLoader = new THREE.TextureLoader();
      const earthTex = texLoader.load('{EARTH_DATA_URI}');
      earthTex.encoding = THREE.sRGBEncoding;
      const earthOut = new THREE.Mesh(
        new THREE.SphereGeometry(7.2, 48, 36),
        new THREE.MeshBasicMaterial({{ map: earthTex }})
      );
      earthOut.position.set(-7.5, 4.2, -52);
      scene.add(earthOut);

      const moonOut = new THREE.Mesh(
        new THREE.SphereGeometry(3.2, 36, 24),
        new THREE.MeshStandardMaterial({{ color: 0xd8dce2, roughness: 0.9, emissive: 0x222630 }})
      );
      moonOut.position.set(6.8, 3.8, -56);
      scene.add(moonOut);

      // Mengzhou Pressurized Cabin Bulkhead & Large Panoramic Viewport Frame
      const hullMat = new THREE.MeshStandardMaterial({{ color: 0xd8dfe8, roughness: 0.52, metalness: 0.25 }});
      const trimMat = new THREE.MeshStandardMaterial({{ color: 0x243044, roughness: 0.38, metalness: 0.72 }});
      const seatMat = new THREE.MeshStandardMaterial({{ color: 0x1e293b, roughness: 0.65, metalness: 0.18 }});
      const padMat  = new THREE.MeshStandardMaterial({{ color: 0x334155, roughness: 0.75 }});

      // Cabin curved side walls & floor
      const floor = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.2, 5.2), trimMat);
      floor.position.set(0, -0.4, 0.4); scene.add(floor);
      for (const sx of [-2.95, 2.95]) {{
        const wall = new THREE.Mesh(new THREE.BoxGeometry(0.28, 3.6, 5.2), hullMat);
        wall.position.set(sx, 1.35, 0.4);
        wall.rotation.z = sx > 0 ? 0.16 : -0.16;
        scene.add(wall);
      }}
      // Rear bulkhead with large circular viewport cut-out ring framing Earth & Moon!
      const vpRing = new THREE.Mesh(new THREE.TorusGeometry(1.75, 0.22, 16, 48), trimMat);
      vpRing.position.set(0, 1.75, -1.95);
      scene.add(vpRing);
      // Surrounding bulkhead panels around the viewport
      const bhLeft = new THREE.Mesh(new THREE.BoxGeometry(2.2, 3.8, 0.22), hullMat);
      bhLeft.position.set(-2.65, 1.4, -2.02); scene.add(bhLeft);
      const bhRight = new THREE.Mesh(new THREE.BoxGeometry(2.2, 3.8, 0.22), hullMat);
      bhRight.position.set(2.65, 1.4, -2.02); scene.add(bhRight);
      const bhBot = new THREE.Mesh(new THREE.BoxGeometry(5.6, 1.0, 0.22), hullMat);
      bhBot.position.set(0, -0.15, -2.02); scene.add(bhBot);

      // 3 Chinese Astronauts Seated Side-by-Side in Mengzhou Flight Couches!
      const crew = [];
      const suitWhite = new THREE.MeshStandardMaterial({{ color: 0xf1f5f9, roughness: 0.48, metalness: 0.08 }});
      const suitBlue  = new THREE.MeshStandardMaterial({{ color: 0x1d4ed8, roughness: 0.42, metalness: 0.15 }});
      const suitRed   = new THREE.MeshStandardMaterial({{ color: 0xdc2626, roughness: 0.45 }});
      const skinMat   = new THREE.MeshStandardMaterial({{ color: 0xe6bc98, roughness: 0.58 }});
      const visorGlass= new THREE.MeshStandardMaterial({{ color: 0xa5f3fc, transparent: true, opacity: 0.28, roughness: 0.05, metalness: 0.9 }});

      [-1.18, 0.0, 1.18].forEach((cx, idx) => {{
        const seatGroup = new THREE.Group();
        seatGroup.position.set(cx, 0.0, idx === 1 ? -0.25 : 0.05);
        seatGroup.rotation.y = idx === 0 ? 0.14 : (idx === 2 ? -0.14 : 0);

        // Ergonomic sculpted flight couch
        const seatBack = new THREE.Mesh(new THREE.BoxGeometry(0.76, 1.25, 0.16), seatMat);
        seatBack.position.set(0, 0.88, -0.26); seatBack.rotation.x = -0.12; seatGroup.add(seatBack);
        const headrest = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.34, 0.18), padMat);
        headrest.position.set(0, 1.56, -0.32); seatGroup.add(headrest);
        const seatBase = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.18, 0.68), seatMat);
        seatBase.position.set(0, 0.28, 0.06); seatGroup.add(seatBase);

        // Astronaut body in sleek white-and-blue CMSA intravehicular flight suit
        const astro = new THREE.Group();
        const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.22, 0.66, 16), suitWhite);
        torso.position.set(0, 0.78, 0.0); astro.add(torso);
        const chestBlue = new THREE.Mesh(new THREE.CylinderGeometry(0.246, 0.242, 0.16, 16), suitBlue);
        chestBlue.position.set(0, 0.92, 0.0); astro.add(chestBlue);
        const chestFlag = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.09, 0.04), suitRed);
        chestFlag.position.set(0.08, 0.94, 0.23); astro.add(chestFlag);

        // Seated legs
        for (const lx of [-0.14, 0.14]) {{
          const thigh = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.09, 0.46, 12), suitWhite);
          thigh.rotation.x = Math.PI / 2 - 0.12; thigh.position.set(lx, 0.42, 0.24); astro.add(thigh);
          const shin = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.08, 0.44, 12), suitWhite);
          shin.position.set(lx, 0.16, 0.46); astro.add(shin);
        }}
        // Arms resting near controls / floating gently
        for (const sx of [-1, 1]) {{
          const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.058, 0.42, 10), suitWhite);
          arm.position.set(sx * 0.28, 0.78, 0.14);
          arm.rotation.x = -0.82; arm.rotation.z = sx * 0.18;
          astro.add(arm);
        }}

        // Head + open-visor intravehicular helmet shell
        const headGroup = new THREE.Group();
        headGroup.position.set(0, 1.30, 0.02);
        const shell = new THREE.Mesh(new THREE.SphereGeometry(0.21, 18, 16), suitWhite);
        headGroup.add(shell);
        const face = new THREE.Mesh(new THREE.SphereGeometry(0.165, 16, 14), skinMat);
        face.position.set(0, -0.01, 0.06); headGroup.add(face);
        const glass = new THREE.Mesh(new THREE.SphereGeometry(0.215, 18, 14, -1.0, 2.0, 0.35, 1.35), visorGlass);
        glass.position.set(0, 0, 0.02); headGroup.add(glass);
        astro.add(headGroup);

        seatGroup.add(astro);
        scene.add(seatGroup);
        crew.push({{ astro, headGroup, idx }});
      }});

      // Central Glowing Holographic Earth-Moon Trajectory Console in foreground!
      const holoCanvas = document.createElement('canvas');
      holoCanvas.width = 768; holoCanvas.height = 256;
      const hc = holoCanvas.getContext('2d');
      hc.fillStyle = 'rgba(6, 20, 42, 0.88)'; hc.fillRect(0, 0, 768, 256);
      hc.strokeStyle = 'rgba(56, 189, 248, 0.45)'; hc.lineWidth = 3; hc.strokeRect(8, 8, 752, 240);
      // Draw Earth -> Moon transfer arc
      hc.strokeStyle = '#38bdf8'; hc.lineWidth = 4; hc.setLineDash([10, 6]);
      hc.beginPath(); hc.moveTo(110, 170); hc.quadraticCurveTo(384, 30, 650, 118); hc.stroke();
      hc.setLineDash([]);
      hc.fillStyle = '#3b82f6'; hc.beginPath(); hc.arc(110, 170, 26, 0, Math.PI * 2); hc.fill();
      hc.fillStyle = '#e2e8f0'; hc.beginPath(); hc.arc(650, 118, 15, 0, Math.PI * 2); hc.fill();
      hc.fillStyle = '#facc15'; hc.beginPath(); hc.arc(410, 96, 8, 0, Math.PI * 2); hc.fill();
      hc.fillStyle = '#bae6fd'; hc.font = 'bold 26px sans-serif';
      hc.fillText('地月转移轨道 · TLI CRUISE', 34, 48);
      hc.fillStyle = '#f3ca82'; hc.font = 'bold 24px monospace';
      hc.fillText('MENGZHOU CREW: 3  |  DIST TO MOON: 186,400 KM', 34, 224);

      const holoTex = new THREE.CanvasTexture(holoCanvas); holoTex.encoding = THREE.sRGBEncoding;
      const consolePanel = new THREE.Mesh(
        new THREE.PlaneGeometry(2.35, 0.78),
        new THREE.MeshBasicMaterial({{ map: holoTex, transparent: true, opacity: 0.92 }})
      );
      consolePanel.position.set(0, 0.56, 1.38);
      consolePanel.rotation.x = -0.45;
      scene.add(consolePanel);

      const elTitle = document.getElementById('film-title-overlay');
      const elFader = document.getElementById('cut-fader');
      const elTime = document.getElementById('time-readout');
      const smootherstep = x => {{ x = THREE.MathUtils.clamp(x, 0, 1); return x*x*x*(x*(x*6 - 15) + 10); }};

      function updateScene(t) {{
        const p = smootherstep(t / DURATION);
        earthOut.rotation.y = t * 0.04;

        // Subtle lifelike breathing & crew head-turn glances toward trajectory console & viewport
        crew.forEach(({{ astro, headGroup, idx }}) => {{
          astro.position.y = Math.sin(t * 1.4 + idx * 1.1) * 0.015;
          headGroup.rotation.y = Math.sin(t * 0.55 + idx * 1.8) * 0.16;
          headGroup.rotation.x = -0.06 + Math.sin(t * 0.4 + idx) * 0.05;
        }});

        // Intimate cinema dolly-in across all 3 astronauts with Earth & Moon framed in viewport behind them
        camera.position.set(
          THREE.MathUtils.lerp(-1.35, 1.15, p),
          THREE.MathUtils.lerp(1.22, 1.36, p),
          THREE.MathUtils.lerp(3.65, 2.78, p)
        );
        camera.lookAt(0, 1.12, -0.4);
        camera.updateProjectionMatrix();

        let titleOp = 0;
        if (t > 0.7 && t < 8.8) titleOp = Math.min(1, (t - 0.7) / 0.9) * Math.min(1, (8.8 - t) / 0.9);
        elTitle.style.opacity = titleOp.toFixed(3);

        let fade = 0;
        if (t < 0.65) fade = 1.0 - smootherstep(t / 0.65);
        else if (t > DURATION - 0.75) fade = smootherstep((t - (DURATION - 0.75)) / 0.75);
        elFader.style.opacity = fade.toFixed(3);
        elTime.textContent = `${{t.toFixed(1).padStart(4, '0')}} / ${{DURATION.toFixed(1)}}s`;
      }}

      document.getElementById('btn-play').addEventListener('click', () => {{
        state.isPlaying = !state.isPlaying;
        document.getElementById('btn-play').textContent = state.isPlaying ? '暂停' : '播放';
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
      requestAnimationFrame(animate);
    }})();
  </script>
</body>
</html>
"""

(SHOTS / "shot0_cinema_opener.html").write_text(SHOT0_HTML, encoding="utf-8")
(SHOTS / "shot3_5_crew_tli_cabin.html").write_text(SHOT3_5_HTML, encoding="utf-8")
print("✓ Generated shots/shot0_cinema_opener.html (9.0s) and shots/shot3_5_crew_tli_cabin.html (10.0s)")
