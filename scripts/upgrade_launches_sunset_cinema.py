import os
import re

def upgrade_launch_html(filepath, is_shot3=False):
    with open(filepath, 'r', encoding='utf-8') as f:
        code = f.read()

    # 1. Update scene.fog & PMREM Golden-Hour Sunset IBL
    old_fog_ibl_start = "      scene.fog = new THREE.FogExp2(0x4b627d, 0.00032);"
    old_fog_ibl_end = "      scene.environment = bakeDawnEnvironmentMap();"
    i1 = code.find(old_fog_ibl_start)
    i2 = code.find(old_fog_ibl_end)
    assert i1 != -1 and i2 != -1, f"Missing fog/IBL block in {filepath}"

    new_fog_ibl = """      scene.fog = new THREE.FogExp2(0x6e4756, 0.00023);

      const camera = new THREE.PerspectiveCamera(32, window.innerWidth / window.innerHeight, 0.5, 45000);

      // Bake a custom high-contrast Golden-Hour Sunset Coastal IBL via PMREMGenerator
      // r128-safe PMREM IBL using pure MeshBasicMaterial (never ShaderMaterial, which breaks r128 RGBE!)
      function bakeDawnEnvironmentMap() {
        const pmrem = new THREE.PMREMGenerator(renderer);
        const envScene = new THREE.Scene();
        envScene.background = new THREE.Color(0x2c2444);

        // Deep twilight indigo-violet upper sky dome
        const skyCap = new THREE.Mesh(
          new THREE.SphereGeometry(40, 24, 16, 0, Math.PI * 2, 0, Math.PI * 0.5),
          new THREE.MeshBasicMaterial({ color: 0x383462, side: THREE.BackSide })
        );
        envScene.add(skyCap);

        // Deep twilight South China Sea bounce
        const seaFloor = new THREE.Mesh(
          new THREE.SphereGeometry(40, 24, 16, 0, Math.PI * 2, Math.PI * 0.5, Math.PI * 0.5),
          new THREE.MeshBasicMaterial({ color: 0x1b1c2e, side: THREE.BackSide })
        );
        envScene.add(seaFloor);

        // Warm golden-apricot sunset softbox over the sea horizon
        const sunBox = new THREE.Mesh(
          new THREE.PlaneGeometry(24, 18),
          new THREE.MeshBasicMaterial({ color: 0xffb36b, side: THREE.DoubleSide })
        );
        sunBox.position.set(14, 7, -28);
        sunBox.lookAt(0, 0, 0);
        envScene.add(sunBox);

        // Balanced warm bounce on camera-facing side so white rocket body stays luminous
        const frontBounce = new THREE.Mesh(
          new THREE.PlaneGeometry(22, 16),
          new THREE.MeshBasicMaterial({ color: 0xd99b7a, side: THREE.DoubleSide })
        );
        frontBounce.position.set(22, 10, 20);
        frontBounce.lookAt(0, 0, 0);
        envScene.add(frontBounce);

        // Rich rose-amber sunset afterglow horizon band
        const horizBand = new THREE.Mesh(
          new THREE.CylinderGeometry(36, 36, 12, 32, 1, true),
          new THREE.MeshBasicMaterial({ color: 0xc96c5b, side: THREE.BackSide })
        );
        envScene.add(horizBand);

        const envRT = pmrem.fromScene(envScene, 0.04);
        pmrem.dispose();
        return envRT.texture;
      }
      scene.environment = bakeDawnEnvironmentMap();"""

    code = code[:i1] + new_fog_ibl + code[i2 + len(old_fog_ibl_end):]

    # 2. Replace Sky Dome Shader with Volumetric Golden-Hour Sunset Afterglow + Drifting Clouds
    old_sky_start = "      const skyUniforms = {"
    old_sky_end = "      scene.add(new THREE.Mesh(new THREE.SphereGeometry(24000, 48, 32), skyMat));"
    s1 = code.find(old_sky_start)
    s2 = code.find(old_sky_end)
    assert s1 != -1 and s2 != -1, f"Missing sky block in {filepath}"

    new_sky = """      const skyUniforms = {
        uSunDir: { value: new THREE.Vector3(0.18, 0.105, -0.978).normalize() },
        uAltitude: { value: 0.0 },
        uIgnitionGlow: { value: 0.0 },
        uTime: { value: 0.0 }
      };

      const skyMat = new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        uniforms: skyUniforms,
        vertexShader: `
          varying vec3 vWorldPos;
          void main() {
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vWorldPos = wp.xyz;
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform vec3 uSunDir;
          uniform float uAltitude;
          uniform float uIgnitionGlow;
          uniform float uTime;
          varying vec3 vWorldPos;

          float hash21(vec2 p) {
            p = fract(p * vec2(234.34, 435.345));
            p += dot(p, p + 34.23);
            return fract(p.x * p.y);
          }

          float vnoise(vec2 p) {
            vec2 i = floor(p);
            vec2 f = fract(p);
            f = f * f * (3.0 - 2.0 * f);
            float a = hash21(i);
            float b = hash21(i + vec2(1.0, 0.0));
            float c = hash21(i + vec2(0.0, 1.0));
            float d = hash21(i + vec2(1.0, 1.0));
            return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
          }

          float fbm(vec2 p) {
            float v = 0.0;
            float a = 0.5;
            mat2 rot = mat2(0.80, 0.60, -0.60, 0.80);
            for (int i = 0; i < 5; i++) {
              v += a * vnoise(p);
              p = rot * p * 2.04 + vec2(13.7, 7.3);
              a *= 0.5;
            }
            return v;
          }

          void main() {
            vec3 dir = normalize(vWorldPos);
            float h = clamp(dir.y, -0.25, 1.0);

            // Authentic Hainan Wenchang Sunset Afterglow (美丽晚霞)
            vec3 zenithCol   = vec3(0.032, 0.055, 0.165); // Deep twilight indigo
            vec3 upperSkyCol = vec3(0.115, 0.118, 0.275); // Dusk violet-blue
            vec3 midRoseCol  = vec3(0.46, 0.21, 0.31);    // Mauve rose twilight
            vec3 coralGlow   = vec3(0.88, 0.36, 0.26);    // Sunset crimson-coral
            vec3 goldHoriz   = vec3(1.00, 0.62, 0.28);    // Molten apricot horizon
            vec3 lowerMist   = vec3(0.24, 0.17, 0.23);    // Warm twilight sea mist

            vec3 sunsetSky = mix(upperSkyCol, zenithCol, pow(max(h, 0.0), 0.55));
            float sunAz = max(dot(normalize(vec3(dir.x, 0.0, dir.z)), normalize(vec3(uSunDir.x, 0.0, uSunDir.z))), 0.0);
            float sunAzSoft = pow(sunAz, 1.4);
            float sunAzTight = pow(sunAz, 4.0);

            // Layered rose-violet & molten gold twilight bands
            float roseBand = exp(-abs(h - 0.11) * 5.2);
            float horizBand = exp(-abs(h - 0.012) * 11.5);
            sunsetSky = mix(sunsetSky, midRoseCol, roseBand * (0.48 + 0.42 * sunAzSoft));
            sunsetSky = mix(sunsetSky, coralGlow, exp(-abs(h - 0.045) * 9.5) * (0.38 + 0.62 * sunAzSoft));
            sunsetSky = mix(sunsetSky, goldHoriz, horizBand * (0.35 + 0.65 * sunAzTight));

            // Volumetric layered sunset clouds (cirrus & stratocumulus lit from below)
            float cloudFade = (1.0 - smoothstep(0.18, 0.68, uAltitude));
            if (h > 0.008 && cloudFade > 0.01) {
              vec2 uv = dir.xz / (h + 0.14);
              vec2 wind = vec2(uTime * 0.006, -uTime * 0.003);
              // Sweeping golden-hour stratocumulus bands
              float n1 = fbm(uv * vec2(0.55, 0.95) + wind);
              float n2 = fbm(uv * vec2(1.35, 2.10) - wind * 1.6 + vec2(4.2, 1.8));
              float cMask = smoothstep(0.43, 0.78, n1 * 0.68 + n2 * 0.32);
              // High delicate wispy cirrus streaks
              float cirrus = smoothstep(0.54, 0.84, fbm(uv * vec2(0.32, 1.45) + wind * 0.5 + vec2(9.1, 3.3))) * 0.55;
              float clouds = clamp(cMask + cirrus * 0.5, 0.0, 1.0);
              // Fade gently near horizon and overhead
              clouds *= smoothstep(0.008, 0.055, h) * smoothstep(0.68, 0.16, h);

              // Underlit sunset cloud shading: warm gold/crimson facing sun, deep plum-violet tops
              float edgeLit = smoothstep(0.38, 0.72, n2);
              vec3 cloudDark   = vec3(0.15, 0.12, 0.24);
              vec3 cloudRose   = vec3(0.86, 0.31, 0.32);
              vec3 cloudGold   = vec3(1.00, 0.64, 0.28);
              vec3 cloudCol = mix(cloudDark, cloudRose, clamp(0.30 + 0.55 * sunAzSoft + 0.25 * edgeLit, 0.0, 1.0));
              cloudCol = mix(cloudCol, cloudGold, pow(sunAzTight, 0.85) * (0.45 + 0.55 * edgeLit));
              sunsetSky = mix(sunsetSky, cloudCol, clouds * 0.82 * cloudFade);
            }

            if (h < 0.0) sunsetSky = mix(sunsetSky, lowerMist, smoothstep(0.0, -0.10, h));

            // Golden Mie halo + low setting sun disk
            float sunAmt = max(dot(dir, uSunDir), 0.0);
            vec3 mieBroad = vec3(1.0, 0.48, 0.22) * pow(sunAmt, 7.0) * 0.55;
            vec3 mieTight = vec3(1.0, 0.78, 0.45) * pow(sunAmt, 42.0) * 0.85;
            vec3 sunDisk  = vec3(1.0, 0.94, 0.78) * smoothstep(0.9990, 0.99975, sunAmt) * 2.8;
            sunsetSky += (mieBroad + mieTight) * (1.0 - uAltitude * 0.85) + sunDisk;

            vec3 spaceCol = vec3(0.002, 0.004, 0.01);
            vec3 limbCol  = vec3(0.06, 0.25, 0.68);
            vec3 spaceSky = mix(spaceCol, limbCol, exp(-abs(h + 0.18) * 10.0) * 0.65);

            vec3 col = mix(sunsetSky, spaceSky, smoothstep(0.18, 0.82, uAltitude));
            col += vec3(0.50, 0.20, 0.06) * uIgnitionGlow * horizBand * (1.0 - uAltitude);
            gl_FragColor = vec4(col, 1.0);
          }
        `
      });
      scene.add(new THREE.Mesh(new THREE.SphereGeometry(24000, 48, 32), skyMat));"""

    code = code[:s1] + new_sky + code[s2 + len(old_sky_end):]

    # 3. Update Physical Lighting Rig for Golden-Hour Sunset + Rim Light
    old_light_start = "      const hemiLight = new THREE.HemisphereLight(0x6d98cc, 0x1d2b1f, 0.36);"
    old_light_end = "      scene.add(padLight);"
    l1 = code.find(old_light_start)
    l2 = code.find(old_light_end)
    assert l1 != -1 and l2 != -1, f"Missing lighting block in {filepath}"

    new_lights = """      const hemiLight = new THREE.HemisphereLight(0x7c6aa8, 0x261d1c, 0.42);
      scene.add(hemiLight);

      // Warm Golden-Hour Key Light (keeps CZ-10 white fuselage & red tower trusses crisp and sculptural)
      const sunLight = new THREE.DirectionalLight(0xffbe82, 1.68);
      sunLight.position.set(460, 195, 320);
      sunLight.castShadow = true;
      sunLight.shadow.mapSize.set(2048, 2048);
      sunLight.shadow.bias = -0.0004;
      sunLight.shadow.camera.near = 150;
      sunLight.shadow.camera.far = 1600;
      sunLight.shadow.camera.left = -120;
      sunLight.shadow.camera.right = 120;
      sunLight.shadow.camera.top = 150;
      sunLight.shadow.camera.bottom = -40;
      scene.add(sunLight);
      scene.add(sunLight.target);

      // Dramatic Sunset Back-Rim Light aligned with the low setting sun over the South China Sea
      const sunsetRimLight = new THREE.DirectionalLight(0xff7838, 1.25);
      sunsetRimLight.position.set(140, 110, -760);
      scene.add(sunsetRimLight);

      // Cool twilight-violet fill light on shadow side for rich warm/cool cinema contrast
      const fillLight = new THREE.DirectionalLight(0x5a72b8, 0.46);
      fillLight.position.set(-380, 210, 240);
      scene.add(fillLight);

      // Warm tungsten pad work floodlights washing the launch mount & base of CZ-10
      const padLight = new THREE.PointLight(0xffc985, 1.75, 220, 1.5);
      padLight.position.set(28, 16, 26);
      scene.add(padLight);"""

    code = code[:l1] + new_lights + code[l2 + len(old_light_end):]

    # 4. Upgrade Ocean Shader (Sunset Glitter Highway + Shoreline Surf Foam) & Coastal Terrain + Distant Tongguling Mountains
    old_ocean_start = "      // 6A. South China Sea Shader"
    old_ocean_end = "      // 6C. Dual Deep Concrete Flame Trench (>10m depth) + Mobile Launch Platform (MLP)"
    o1 = code.find(old_ocean_start)
    o2 = code.find(old_ocean_end)
    assert o1 != -1 and o2 != -1, f"Missing ocean/terrain block in {filepath}"

    new_ocean_terrain = """      // 6A. South China Sea Sunset Shader (Molten Sunset Glitter Path + Layered Ripples + Surf)
      const oceanUniforms = {
        uTime: { value: 0 },
        uSunDir: skyUniforms.uSunDir,
        uEnginePos: { value: new THREE.Vector3(0, 6, 0) },
        uEngineIntensity: { value: 0 }
      };
      const oceanMat = new THREE.ShaderMaterial({
        uniforms: oceanUniforms,
        vertexShader: `
          varying vec3 vWorldPos;
          void main() {
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vWorldPos = wp.xyz;
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform float uTime;
          uniform vec3 uSunDir;
          uniform vec3 uEnginePos;
          uniform float uEngineIntensity;
          varying vec3 vWorldPos;

          void main() {
            vec2 p = vWorldPos.xz * 0.022;
            float w1 = sin(p.x * 1.2 + uTime * 0.85) * cos(p.y * 1.05 - uTime * 0.62);
            float w2 = sin(p.x * 3.4 - uTime * 1.35 + p.y * 2.6) * 0.36;
            float w3 = cos(p.x * 7.2 + uTime * 1.9 - p.y * 5.8) * 0.14;
            vec3 n = normalize(vec3((w1 + w2 + w3) * 0.052, 1.0, (w1 - w2 + w3) * 0.052));
            vec3 viewDir = normalize(cameraPosition - vWorldPos);

            float fresnel = pow(1.0 - max(dot(viewDir, n), 0.0), 4.2);
            vec3 deepWater = vec3(0.025, 0.075, 0.155);
            vec3 sunsetRefl = vec3(0.76, 0.36, 0.34);
            vec3 col = mix(deepWater, sunsetRefl, fresnel * 0.82);

            // Molten golden-hour sun-path glitter highway across the South China Sea
            vec3 hSun = normalize(uSunDir + viewDir);
            float sunSpec = pow(max(dot(n, hSun), 0.0), 220.0);
            float sunMid  = pow(max(dot(n, hSun), 0.0), 34.0);
            float sunWide = pow(max(dot(n, hSun), 0.0), 9.0);
            col += vec3(1.0, 0.72, 0.36) * sunSpec * 3.4;
            col += vec3(1.0, 0.48, 0.24) * sunMid * 0.65;
            col += vec3(0.72, 0.28, 0.24) * sunWide * 0.22;

            // Subtle shoreline surf foam along the curved beach shelf
            float shoreD = length(vWorldPos.xz - vec2(-210.0, 120.0));
            float surfBand = exp(-pow((shoreD - 455.0) * 0.085, 2.0));
            float wavePulse = 0.55 + 0.45 * sin(shoreD * 0.35 - uTime * 2.4 + w1 * 2.0);
            col = mix(col, vec3(0.88, 0.72, 0.64), surfBand * wavePulse * 0.42);

            // Rocket engine ignition reflection on water
            vec3 toEng = uEnginePos - vWorldPos;
            float d = length(toEng);
            vec3 engDir = toEng / max(d, 1.0);
            float engSpec = pow(max(dot(n, normalize(engDir + viewDir)), 0.0), 40.0);
            float atten = 1.0 / (1.0 + d * d * 0.000003);
            col += vec3(1.0, 0.50, 0.14) * (engSpec * 3.2 + 0.18) * atten * uEngineIntensity;

            // Warm rose-violet twilight horizon blend
            float camDist = length(cameraPosition - vWorldPos);
            float fogF = 1.0 - exp(-camDist * 0.00022);
            vec3 horizMist = mix(vec3(0.34, 0.22, 0.30), vec3(0.74, 0.38, 0.28), pow(max(dot(-viewDir, uSunDir), 0.0), 2.5));
            col = mix(col, horizMist, clamp(fogF, 0.0, 0.88));
            gl_FragColor = vec4(col, 1.0);
          }
        `
      });
      const ocean = new THREE.Mesh(new THREE.PlaneGeometry(28000, 28000), oceanMat);
      ocean.rotation.x = -Math.PI / 2;
      ocean.position.y = -2.2;
      worldGroup.add(ocean);

      // 6B. Textured Hainan Coastal Headland + Golden Sandy Beach + Distant Tongguling Hills
      function makeCoastalGroundTexture() {
        const c = document.createElement('canvas');
        c.width = 512; c.height = 512;
        const ctx = c.getContext('2d');
        ctx.fillStyle = '#1d331d';
        ctx.fillRect(0, 0, 512, 512);
        for (let i = 0; i < 4200; i++) {
          const x = (i * 137.5) % 512;
          const y = (i * 293.1 + Math.sin(i) * 40 + 512) % 512;
          const r = 2 + (i % 9);
          const pick = i % 4;
          ctx.fillStyle = pick === 0 ? 'rgba(42,68,34,0.34)' :
                          pick === 1 ? 'rgba(20,38,22,0.38)' :
                          pick === 2 ? 'rgba(72,66,40,0.22)' : 'rgba(54,78,38,0.26)';
          ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
        }
        const tex = new THREE.CanvasTexture(c);
        tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
        tex.repeat.set(10, 10);
        tex.encoding = THREE.sRGBEncoding;
        return tex;
      }

      const coastalGroundMat = new THREE.MeshStandardMaterial({
        color: 0xffffff, map: makeCoastalGroundTexture(), roughness: 0.94, metalness: 0.0, envMapIntensity: 0.36
      });
      const beachMat = new THREE.MeshStandardMaterial({ color: 0x8d7254, roughness: 0.93, metalness: 0.0, envMapIntensity: 0.38 });
      const concreteMat = new THREE.MeshStandardMaterial({ color: 0x3b404a, roughness: 0.90, metalness: 0.06, envMapIntensity: 0.38 });
      const darkConcreteMat = new THREE.MeshStandardMaterial({ color: 0x2c323c, roughness: 0.88, metalness: 0.12 });

      // Curved headland extending inland (-X / +Z) while East (+X / -Z) opens to South China Sea
      const beachShelf = new THREE.Mesh(new THREE.CylinderGeometry(430, 495, 3.2, 64), beachMat);
      beachShelf.position.set(-210, -2.6, 120);
      beachShelf.receiveShadow = true;
      worldGroup.add(beachShelf);

      const headland = new THREE.Mesh(new THREE.CylinderGeometry(400, 438, 3.8, 64), coastalGroundMat);
      headland.position.set(-220, -2.0, 125);
      headland.receiveShadow = true;
      worldGroup.add(headland);

      // Distant Hainan Coastal Mountain Silhouettes (铜鼓岭 & layered twilight ridges along inland/north horizon)
      const mountainMat = new THREE.MeshStandardMaterial({
        color: 0x262133, roughness: 0.98, metalness: 0.0, envMapIntensity: 0.25
      });
      const ridgeConfigs = [
        { ang: 1.95, dist: 1950, r: 680, h: 165, sx: 1.8, sz: 0.85 },
        { ang: 2.38, dist: 2150, r: 740, h: 215, sx: 2.0, sz: 0.95 },
        { ang: 2.85, dist: 2350, r: 820, h: 245, sx: 2.2, sz: 1.0  },
        { ang: 3.35, dist: 2100, r: 700, h: 190, sx: 1.9, sz: 0.9  },
        { ang: 3.85, dist: 2450, r: 860, h: 220, sx: 2.1, sz: 0.95 },
        { ang: 4.35, dist: 2250, r: 720, h: 175, sx: 1.8, sz: 0.85 },
        { ang: -1.42, dist: 2850, r: 780, h: 145, sx: 2.3, sz: 0.8 }, // Distant Tongguling headland silhouette in sunset haze
        { ang: -1.88, dist: 2650, r: 850, h: 195, sx: 2.2, sz: 0.9 }
      ];
      ridgeConfigs.forEach((rc) => {
        const ridge = new THREE.Mesh(new THREE.ConeGeometry(rc.r, rc.h, 9), mountainMat);
        ridge.scale.set(rc.sx, 1.0, rc.sz);
        ridge.position.set(Math.cos(rc.ang) * rc.dist, rc.h * 0.42 - 12, Math.sin(rc.ang) * rc.dist);
        ridge.rotation.y = rc.ang + 0.4;
        worldGroup.add(ridge);
      });

      // Main Wenchang Pad 3 concrete apron
      const padApron = new THREE.Mesh(new THREE.CylinderGeometry(86, 98, 2.4, 48), concreteMat);
      padApron.position.set(0, -0.9, 0);
      padApron.receiveShadow = true;
      worldGroup.add(padApron);

      // Subtle golden-amber twilight perimeter guide lights around launch apron for cinematic depth
      const apronBeaconMat = new THREE.MeshBasicMaterial({ color: 0xffb85c });
      const apronBeaconGeo = new THREE.SphereGeometry(0.42, 8, 8);
      for (let i = 0; i < 16; i++) {
        const a = (i / 16) * Math.PI * 2;
        const b = new THREE.Mesh(apronBeaconGeo, apronBeaconMat);
        b.position.set(Math.cos(a) * 82, 0.85, Math.sin(a) * 82);
        worldGroup.add(b);
      }

      // 6C. Dual Deep Concrete Flame Trench (>10m depth) + Mobile Launch Platform (MLP)"""

    code = code[:o1] + new_ocean_terrain + code[o2 + len(old_ocean_end):]

    # 5. Update dynamic sunLight position, skyUniforms.uTime, and fog density inside updateScene
    code = code.replace(
        "sunLight.position.set(kin.pos.x + 520, kin.pos.y + 320, kin.pos.z + 440);",
        "sunLight.position.set(kin.pos.x + 460, kin.pos.y + 195, kin.pos.z + 320);"
    )
    code = code.replace(
        "skyUniforms.uAltitude.value = kin.altNorm;",
        "skyUniforms.uAltitude.value = kin.altNorm;\n        skyUniforms.uTime.value = t;"
    )
    code = code.replace(
        "scene.fog.density = 0.00032 * (1.0 - kin.altNorm * 0.98);",
        "scene.fog.density = 0.00023 * (1.0 - kin.altNorm * 0.98);"
    )

    # 6. Upgrade Camera System to Silky-Smooth Critically-Damped IMAX Cinema Gimbal Choreography
    old_cam_start = "      function easeInOutCubic(x) {"
    old_cam_end = "      // =========================================================================\n      // 12. UI & INTERACTIVE CONTROLS"
    c1 = code.find(old_cam_start)
    c2 = code.find(old_cam_end)
    assert c1 != -1 and c2 != -1, f"Missing camera block in {filepath}"

    new_cam = """      function easeInOutCubic(x) {
        const c = THREE.MathUtils.clamp(x, 0, 1);
        return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2;
      }

      function smootherstep(x) {
        const c = THREE.MathUtils.clamp(x, 0, 1);
        return c * c * c * (c * (c * 6 - 15) + 10);
      }

      const cutFader = document.getElementById('cut-fader');

      // Critically-damped Cinema Gimbal state for ultra-silky, inertia-weighted camera glides
      const camGimbal = {
        pos: new THREE.Vector3(168, 20, 232),
        look: new THREE.Vector3(-4, 48, 0),
        fov: 26,
        roll: 0,
        lastT: -1,
        lastMode: '',
        initialized: false
      };
      const _tPos = new THREE.Vector3();
      const _tLook = new THREE.Vector3();

      function updateCamera(t, kin, thrust) {
        let mode = state.cameraMode;
        if (mode === 'auto') {
          if (t < T_CUT_ORB) mode = 'coastal';         // 0.0 - 9.8s: ONE unbroken golden-hour coastal sweep into liftoff hero crane!
          else if (t < T_CUT_SKY) mode = 'sideorbit';  // 9.8 - 15.8s: Sweeping aerial helicopter orbit with subtle cinema bank
          else if (t < T_ONBOARD) mode = 'skytrack';   // 15.8 - 20.4s: Damped long-lens telephoto optical tracking
          else if (t < T_LEO) mode = 'onboard';        // 20.4 - 25.4s: Orbital hull cam + booster separation
          else mode = 'leo';                           // 25.4 - 33.0s: LEO orbital dolly over real NASA Earth
        }

        // Silky cinema transitions (opening fade-in, brief dip-to-black on space cuts, closing fade-out)
        let fadeBlack = 0.0;
        if (state.cameraMode === 'auto') {
          if (t < 0.85) fadeBlack = 1.0 - smootherstep(t / 0.85);
          else if (t > T_ONBOARD - 0.38 && t < T_ONBOARD + 0.38) {
            fadeBlack = 1.0 - Math.abs(t - T_ONBOARD) / 0.38;
          } else if (t > T_LEO - 0.40 && t < T_LEO + 0.40) {
            fadeBlack = 1.0 - Math.abs(t - T_LEO) / 0.40;
          } else if (t > DURATION - 0.9) {
            fadeBlack = smootherstep((t - (DURATION - 0.9)) / 0.9);
          }
        }
        cutFader.style.opacity = THREE.MathUtils.clamp(fadeBlack, 0, 1).toFixed(3);

        // Weighted IMAX low-frequency acoustic rumble (smooth & heavy, never jittery)
        const rumbleAmp = (mode === 'onboard' ? 0.08 : (mode === 'coastal' || mode === 'lowpad' ? 0.55 : 0.32)) * thrust * (1.0 - kin.altNorm * 0.78);
        const rx = (Math.sin(t * 17.3) * 0.52 + Math.cos(t * 29.1) * 0.33 + Math.sin(t * 43.7) * 0.15) * rumbleAmp;
        const ry = (Math.cos(t * 19.7) * 0.52 + Math.sin(t * 33.3) * 0.33 + Math.cos(t * 47.9) * 0.15) * rumbleAmp;

        let targetFov = 36;
        let targetRoll = 0.0;
        let stiffness = 5.5;

        if (mode === 'coastal') {
          // UNBROKEN 9.8s GOLDEN-HOUR CINEMA CRANE SWEEP (Zero choppy cuts!)
          // Glides seamlessly from sunset shoreline telephoto -> sweeping around the pad -> pulling back & tilting up as 21 engines roar!
          const u = THREE.MathUtils.clamp(t / T_CUT_ORB, 0, 1);
          const sweep = smootherstep(Math.min(u / 0.62, 1.0));
          const lift  = smootherstep(Math.max(0, (u - 0.56) / 0.44));

          // Continuous curved arc from (168, 20, 232) -> (82, 11, 112) -> (118, 30, 86)
          const ang = THREE.MathUtils.lerp(0.94, 0.62, sweep) - lift * 0.18;
          const rad = THREE.MathUtils.lerp(286, 128, sweep) + lift * 22;
          const hCam = THREE.MathUtils.lerp(22, 10.5, sweep) + lift * 24;

          _tPos.set(
            Math.cos(ang) * rad + rx * 0.85,
            hCam + ry * 0.85,
            Math.sin(ang) * rad
          );
          _tLook.set(
            kin.pos.x - 4 * (1 - lift),
            kin.pos.y + THREE.MathUtils.lerp(52, 24, sweep) + lift * 24,
            kin.pos.z
          );
          targetFov = THREE.MathUtils.lerp(25.5, 36.5, sweep) + lift * 4.5;
          targetRoll = -0.012 * Math.sin(u * Math.PI);
          stiffness = 4.2;
        } else if (mode === 'lowpad') {
          // Manual low-pad camera button mode
          const p = smootherstep((t - T_CUT_LOW) / (T_CUT_ORB - T_CUT_LOW));
          const ang = 0.62 + p * 0.24;
          const r = 108 + p * 24;
          _tPos.set(Math.cos(ang) * r + rx, 9.5 + p * 16 + ry, Math.sin(ang) * r);
          _tLook.set(kin.pos.x - 3, kin.pos.y + 18 + p * 22, kin.pos.z);
          targetFov = 40 - p * 3.0;
          stiffness = 5.0;
        } else if (mode === 'sideorbit') {
          // Sweeping 115-deg velvety aerial helicopter ascent orbit alongside CZ-10 against glowing sunset clouds
          const p = smootherstep((t - T_CUT_ORB) / (T_CUT_SKY - T_CUT_ORB));
          const orbitAngle = 0.36 + p * 1.42;
          const dist = 112 + p * 32;
          _tPos.set(
            kin.pos.x + Math.cos(orbitAngle) * dist + rx * 0.4,
            kin.pos.y + 20 + p * 36 + ry * 0.4,
            kin.pos.z + Math.sin(orbitAngle) * dist
          );
          _tLook.set(kin.pos.x, kin.pos.y + 42, kin.pos.z);
          targetFov = 37 - p * 2.5;
          targetRoll = 0.032 * Math.sin(p * Math.PI); // Subtle IMAX helicopter bank
          stiffness = 4.5;
        } else if (mode === 'skytrack') {
          // Long-lens coastal optical tracker with gentle damped lead-lag
          const p = smootherstep((t - T_CUT_SKY) / (T_ONBOARD - T_CUT_SKY));
          _tPos.set(255 - p * 18 + rx * 0.25, 22 + p * 6 + ry * 0.25, 225 - p * 14);
          _tLook.set(kin.pos.x, kin.pos.y + 26, kin.pos.z);
          targetFov = 21.5 - p * 4.5;
          stiffness = 3.6;
        } else if (mode === 'onboard') {
          // Silent orbital hull cam looking aft toward curving Earth & twin booster separation
          const p = smootherstep((t - T_ONBOARD) / (T_LEO - T_ONBOARD));
          const wCam = new THREE.Vector3(6.4, 72 - p * 4.5, 6.0).applyMatrix4(rocketRoot.matrixWorld);
          const wAim = new THREE.Vector3(-1.4, -22, -1.8).applyMatrix4(rocketRoot.matrixWorld);
          _tPos.set(wCam.x + rx * 0.15, wCam.y + ry * 0.15, wCam.z);
          _tLook.copy(wAim);
          targetFov = 49 + p * 4.0;
          stiffness = 14.0;
        } else if (mode === 'leo') {
          // Low Earth Orbit (LEO) — Majestic slow orbital dolly arc over Real NASA Earth
          const p = smootherstep((t - T_LEO) / (DURATION - T_LEO));
          const landerWorld = new THREE.Vector3(0, 74, 0).applyMatrix4(rocketRoot.matrixWorld);
          const sweepAng = 0.62 + p * 0.88;
          const dist = 34 + p * 12;
          _tPos.set(
            landerWorld.x + Math.cos(sweepAng) * dist,
            landerWorld.y + 10.5 - p * 4.2,
            landerWorld.z + Math.sin(sweepAng) * dist
          );
          _tLook.set(landerWorld.x, landerWorld.y - 3.5, landerWorld.z);
          targetFov = 39.5;
          stiffness = 4.2;
        } else if (mode === 'orbit') {
          targetFov = 40;
          const ty = kin.pos.y + 44;
          _tPos.set(
            kin.pos.x + Math.cos(state.orbitPitch) * Math.cos(state.orbitYaw) * state.orbitDist + rx * 0.25,
            Math.max(4, ty + Math.sin(state.orbitPitch) * state.orbitDist) + ry * 0.25,
            kin.pos.z + Math.cos(state.orbitPitch) * Math.sin(state.orbitYaw) * state.orbitDist
          );
          _tLook.set(kin.pos.x, ty, kin.pos.z);
          stiffness = 12.0;
        }

        // Frame-rate-independent cinema gimbal damping (snaps cleanly on cuts or timeline scrub)
        const dt = t - camGimbal.lastT;
        const isCutOrScrub = !camGimbal.initialized || mode !== camGimbal.lastMode || dt < 0 || dt > 0.25;
        if (isCutOrScrub) {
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
        if (Math.abs(camGimbal.roll) > 0.0005) {
          camera.rotateZ(camGimbal.roll);
        }
        camera.updateProjectionMatrix();
      }

      // =========================================================================
      // 12. UI & INTERACTIVE CONTROLS"""

    code = code[:c1] + new_cam + code[c2 + len(old_cam_end):]

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(code)
    print(f"Upgraded {filepath} ({len(code):,} bytes)")

upgrade_launch_html('artifacts/file_generation/ttl=63d/output/shot1_cz10_launch.html', is_shot3=False)
upgrade_launch_html('artifacts/file_generation/ttl=63d/output/shot3_mengzhou_launch.html', is_shot3=True)
