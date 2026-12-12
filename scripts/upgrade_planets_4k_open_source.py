import base64
import os
from PIL import Image

e4k_dir = 'artifacts/file_generation/ttl=63d/intermediate/earth_tex_4k'
m4k_dir = 'artifacts/file_generation/ttl=63d/intermediate/moon_tex_4k'

def b64_from_img(path):
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode('ascii')

def b64_resized(path, size, q=88):
    im = Image.open(path).convert('RGB').resize(size, Image.LANCZOS)
    import io
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=q, optimize=True)
    return base64.b64encode(buf.getvalue()).decode('ascii')

# Pre-encode textures
b64_e_day_4k    = b64_from_img(os.path.join(e4k_dir, 'earth_day_4k.jpg'))
b64_e_night_4k  = b64_from_img(os.path.join(e4k_dir, 'earth_night_4k.jpg'))
b64_e_clouds_4k = b64_from_img(os.path.join(e4k_dir, 'earth_clouds_4k.jpg'))
b64_e_norm_2k   = b64_from_img(os.path.join(e4k_dir, 'earth_normal_2k.jpg'))
b64_e_spec_2k   = b64_from_img(os.path.join(e4k_dir, 'earth_spec_2k.jpg'))

b64_e_day_2k    = b64_resized(os.path.join(e4k_dir, 'earth_day_4k.jpg'), (2048, 1024), 86)
b64_e_night_2k  = b64_resized(os.path.join(e4k_dir, 'earth_night_4k.jpg'), (2048, 1024), 84)
b64_e_clouds_2k = b64_resized(os.path.join(e4k_dir, 'earth_clouds_4k.jpg'), (2048, 1024), 82)

b64_e_day_1k    = b64_resized(os.path.join(e4k_dir, 'earth_day_4k.jpg'), (1024, 512), 84)
b64_e_clouds_1k = b64_resized(os.path.join(e4k_dir, 'earth_clouds_4k.jpg'), (1024, 512), 80)

b64_m_alb_4k    = b64_from_img(os.path.join(m4k_dir, 'moon_albedo_4k.jpg'))
b64_m_norm_4k   = b64_from_img(os.path.join(m4k_dir, 'moon_normal_4k.jpg'))
b64_m_disp_2k   = b64_from_img(os.path.join(m4k_dir, 'moon_disp_2k.jpg'))
b64_m_alb_1k    = b64_resized(os.path.join(m4k_dir, 'moon_albedo_4k.jpg'), (1024, 512), 85)

# =========================================================================
# 1. UPGRADE SHOT 1.5 (4K Open-Source Earth + Normal + Spec + Cloud Shadow)
# =========================================================================
s15_path = 'artifacts/file_generation/ttl=63d/output/shot1_5_tli_separation.html'
with open(s15_path, 'r', encoding='utf-8') as f:
    s15 = f.read()

p1 = s15.find("      const texLoader = new THREE.TextureLoader();")
p2 = s15.find("      // Outer luminous Rayleigh atmosphere halo shell")
assert p1 != -1 and p2 != -1, "Missing Earth block in shot1_5"

new_s15_earth = f"""      const texLoader = new THREE.TextureLoader();
      const earthDayTex   = texLoader.load("data:image/jpeg;base64,{b64_e_day_4k}");
      const earthNightTex = texLoader.load("data:image/jpeg;base64,{b64_e_night_4k}");
      const earthCloudTex = texLoader.load("data:image/jpeg;base64,{b64_e_clouds_4k}");
      const earthNormTex  = texLoader.load("data:image/jpeg;base64,{b64_e_norm_2k}");
      const earthSpecTex  = texLoader.load("data:image/jpeg;base64,{b64_e_spec_2k}");
      const moonDestTex   = texLoader.load("data:image/jpeg;base64,{b64_m_alb_1k}");
      earthDayTex.anisotropy = 8;
      earthCloudTex.anisotropy = 8;
      earthNormTex.anisotropy = 4;

      const earthGroup = new THREE.Group();
      const EARTH_R = 2250;
      const earthMat = new THREE.ShaderMaterial({{
        extensions: {{ derivatives: true }},
        uniforms: {{
          uDay: {{ value: earthDayTex }},
          uNight: {{ value: earthNightTex }},
          uClouds: {{ value: earthCloudTex }},
          uNormalMap: {{ value: earthNormTex }},
          uSpecMap: {{ value: earthSpecTex }},
          uSunDir: {{ value: sunDir }},
          uCloudOffset: {{ value: 0 }}
        }},
        vertexShader: `
          varying vec2 vUv;
          varying vec3 vNorm;
          varying vec3 vView;
          varying vec3 vWorldPos;
          void main() {{
            vUv = uv;
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vWorldPos = wp.xyz;
            vNorm = normalize(mat3(modelMatrix) * normal);
            vView = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }}
        `,
        fragmentShader: `
          uniform sampler2D uDay;
          uniform sampler2D uNight;
          uniform sampler2D uClouds;
          uniform sampler2D uNormalMap;
          uniform sampler2D uSpecMap;
          uniform vec3 uSunDir;
          uniform float uCloudOffset;
          varying vec2 vUv;
          varying vec3 vNorm;
          varying vec3 vView;
          varying vec3 vWorldPos;

          vec3 perturbNormal(vec3 N, vec3 p, vec2 uv, vec3 mapN) {{
            vec3 dp1 = dFdx(p);
            vec3 dp2 = dFdy(p);
            vec2 duv1 = dFdx(uv);
            vec2 duv2 = dFdy(uv);
            vec3 dp2perp = cross(dp2, N);
            vec3 dp1perp = cross(N, dp1);
            vec3 T = dp2perp * duv1.x + dp1perp * duv2.x;
            vec3 B = dp2perp * duv1.y + dp1perp * duv2.y;
            float invmax = inversesqrt(max(dot(T, T), dot(B, B)));
            mat3 TBN = mat3(T * invmax, B * invmax, N);
            return normalize(TBN * mapN);
          }}

          void main() {{
            vec3 nMacro = normalize(vNorm);
            vec3 v = normalize(vView);

            // Real 2K GEBCO/NASA terrain tangent-space normal map
            vec3 mapN = texture2D(uNormalMap, vUv).xyz * 2.0 - 1.0;
            mapN.xy *= 1.55;
            vec3 nTerrain = perturbNormal(nMacro, -vWorldPos, vUv, mapN);

            float ndlMacro = dot(nMacro, uSunDir);
            float ndlTerrain = dot(nTerrain, uSunDir);
            float dayMask = smoothstep(-0.12, 0.20, ndlMacro);

            // Decode sRGB textures to linear space before lighting
            vec3 dayRaw = texture2D(uDay, vUv).rgb;
            vec3 dayCol = pow(dayRaw, vec3(2.2));
            vec3 nightCol = pow(texture2D(uNight, vUv).rgb, vec3(2.0)) * vec3(1.30, 0.88, 0.48) * 1.95;

            vec2 cUv = vec2(fract(vUv.x + uCloudOffset), vUv.y);
            float clouds = pow(texture2D(uClouds, cUv).r, 1.35);
            // Cloud drop shadow projected onto Earth's surface opposite the sun
            vec2 shadowUv = vec2(fract(cUv.x - 0.0022), clamp(cUv.y - 0.0012, 0.0, 1.0));
            float cloudShadow = 1.0 - pow(texture2D(uClouds, shadowUv).r, 1.35) * 0.42;

            // Real 2K water/land specular mask
            float oceanMask = texture2D(uSpecMap, vUv).r;
            vec3 nSpec = mix(nTerrain, nMacro, oceanMask * 0.85);
            vec3 halfV = normalize(uSunDir + v);
            float spec = pow(max(dot(nSpec, halfV), 0.0), 58.0) * oceanMask * (1.0 - clouds * 0.9) * 0.58;

            // Combine terrain relief on land + smooth specular ocean + crisp 4K volumetric-looking clouds
            float surfNdl = mix(ndlTerrain, ndlMacro, oceanMask * 0.75);
            vec3 landOcean = dayCol * 1.18 * (0.03 + 1.12 * max(surfNdl, 0.0)) * cloudShadow + vec3(0.92, 0.96, 1.0) * spec;
            vec3 cloudLit = vec3(0.94, 0.96, 1.0) * (0.04 + 1.08 * max(ndlMacro, 0.0));
            vec3 litSurface = mix(landOcean, cloudLit, clouds * 0.84);
            vec3 darkSurface = nightCol * (1.0 - clouds * 0.78) + vec3(0.002, 0.004, 0.010);

            // Crisp Rayleigh blue atmospheric scattering hugging the curved limb
            float fresnel = pow(1.0 - max(dot(nMacro, v), 0.0), 3.8);
            vec3 atmoRim = vec3(0.14, 0.56, 1.0) * fresnel * (0.18 + 1.25 * dayMask);

            vec3 finalCol = mix(darkSurface, litSurface * vec3(0.94, 0.98, 1.06), dayMask) + atmoRim;
            finalCol = pow(max(finalCol, vec3(0.0)), vec3(1.0 / 2.2));
            gl_FragColor = vec4(finalCol, 1.0);
          }}
        `
      }});
      const earthMesh = new THREE.Mesh(new THREE.SphereGeometry(EARTH_R, 128, 96), earthMat);
      earthGroup.add(earthMesh);

"""
s15 = s15[:p1] + new_s15_earth + s15[p2:]
with open(s15_path, 'w', encoding='utf-8') as f:
    f.write(s15)
print("Upgraded shot1_5:", len(s15))

# =========================================================================
# 2. UPGRADE SHOT 2 (4K LRO Albedo + 4K LOLA Normal + 2K LOLA Vertex Displacement + Real Earthrise)
# =========================================================================
s2_path = 'artifacts/file_generation/ttl=63d/output/shot2_lanyue_lunar_orbit.html'
with open(s2_path, 'r', encoding='utf-8') as f:
    s2 = f.read()

m1 = s2.find("      const texLoader = new THREE.TextureLoader();")
m2 = s2.find("      // Subtle Grazing Anamorphic Sun-Rim Corona")
assert m1 != -1 and m2 != -1, "Missing Moon/Earth block in shot2"

new_s2_moon_earth = f"""      const texLoader = new THREE.TextureLoader();
      const moon4kTex  = texLoader.load("data:image/jpeg;base64,{b64_m_alb_4k}");
      const moonNorm4k = texLoader.load("data:image/jpeg;base64,{b64_m_norm_4k}");
      const moonDisp2k = texLoader.load("data:image/jpeg;base64,{b64_m_disp_2k}");
      const earthDay1k = texLoader.load("data:image/jpeg;base64,{b64_e_day_1k}");
      const earthCld1k = texLoader.load("data:image/jpeg;base64,{b64_e_clouds_1k}");
      moon4kTex.anisotropy = 8;
      moonNorm4k.anisotropy = 8;
      earthDay1k.anisotropy = 4;

      const moonShaderMat = new THREE.ShaderMaterial({{
        extensions: {{ derivatives: true }},
        uniforms: {{
          uMoonMap: {{ value: moon4kTex }},
          uMoonNormal: {{ value: moonNorm4k }},
          uMoonDisp: {{ value: moonDisp2k }},
          uSunDir: {{ value: sunDir }}
        }},
        vertexShader: `
          uniform sampler2D uMoonDisp;
          varying vec2 vUv;
          varying vec3 vNormal;
          varying vec3 vWorldPos;
          void main() {{
            vUv = uv;
            // Real NASA LOLA laser-altimetry vertex displacement so the lunar horizon silhouette has authentic craters & ridges!
            float disp = texture2D(uMoonDisp, uv).r;
            vec3 displacedPos = position + normal * ((disp - 0.45) * 34.0);
            vNormal = normalize(mat3(modelMatrix) * normal);
            vec4 wp = modelMatrix * vec4(displacedPos, 1.0);
            vWorldPos = wp.xyz;
            gl_Position = projectionMatrix * viewMatrix * wp;
          }}
        `,
        fragmentShader: `
          uniform sampler2D uMoonMap;
          uniform sampler2D uMoonNormal;
          uniform vec3 uSunDir;
          varying vec2 vUv;
          varying vec3 vNormal;
          varying vec3 vWorldPos;

          vec3 perturbNormal(vec3 N, vec3 p, vec2 uv, vec3 mapN) {{
            vec3 dp1 = dFdx(p);
            vec3 dp2 = dFdy(p);
            vec2 duv1 = dFdx(uv);
            vec2 duv2 = dFdy(uv);
            vec3 dp2perp = cross(dp2, N);
            vec3 dp1perp = cross(N, dp1);
            vec3 T = dp2perp * duv1.x + dp1perp * duv2.x;
            vec3 B = dp2perp * duv1.y + dp1perp * duv2.y;
            float invmax = inversesqrt(max(dot(T, T), dot(B, B)));
            mat3 TBN = mat3(T * invmax, B * invmax, N);
            return normalize(TBN * mapN);
          }}

          void main() {{
            vec3 nMacro = normalize(vNormal);
            vec3 v = normalize(cameraPosition - vWorldPos);

            // Real 4K NASA LRO Albedo + Real 4K NASA LOLA Laser-Altimetry Tangent Normal Map!
            vec3 albedo = texture2D(uMoonMap, vUv).rgb;
            vec3 mapN = texture2D(uMoonNormal, vUv).xyz * 2.0 - 1.0;
            mapN.xy *= 1.45;
            vec3 nDetail = perturbNormal(nMacro, -vWorldPos, vUv, mapN);

            float ndl = max(dot(nDetail, uSunDir), 0.0);
            float ndlMacro = dot(nMacro, uSunDir);
            float ndv = max(dot(nDetail, v), 0.04);

            // Authentic Apollo/LRO Hapke-Lommel-Seeliger dusty regolith scattering + crisp crater shadow cutoff
            float lommel = ndl / (ndl + ndv * 0.62 + 0.04);
            float microShadow = smoothstep(0.0, 0.14, ndl);
            float terminatorSoft = smoothstep(-0.025, 0.14, ndlMacro);

            // Decode sRGB albedo to linear for photographic silver-basalt contrast
            vec3 lunarTone = pow(albedo, vec3(1.85)) * vec3(0.96, 0.95, 0.93);
            vec3 lit = lunarTone * lommel * (0.18 + 0.82 * microShadow) * terminatorSoft * 1.95;

            // Near-pitch-black lunar night side with faintest earthshine contour
            vec3 nightSide = lunarTone * 0.003;
            vec3 col = pow(max(lit + nightSide, vec3(0.0)), vec3(1.0 / 2.2));
            gl_FragColor = vec4(col, 1.0);
          }}
        `
      }});

      const moonRadius = 1780;
      const moonMesh = new THREE.Mesh(new THREE.SphereGeometry(moonRadius, 256, 192), moonShaderMat);
      // Sweeping immense lunar horizon positioned so its curved limb arcs gracefully inside the 2.39:1 frame!
      moonMesh.position.set(420, -1740, -1820);
      moonMesh.rotation.set(0.22, 2.35, -0.12);
      scene.add(moonMesh);

      // Distant jewel-like Real NASA Crescent Earth ("Earthrise" motif, 380,000 km away in the deep starfield)
      const earthGroup = new THREE.Group();
      const earthShaderMat = new THREE.ShaderMaterial({{
        uniforms: {{
          uDay: {{ value: earthDay1k }},
          uClouds: {{ value: earthCld1k }},
          uSunDir: {{ value: sunDir }}
        }},
        vertexShader: `
          varying vec3 vNorm;
          varying vec3 vView;
          varying vec2 vUv;
          void main() {{
            vUv = uv;
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vNorm = normalize(mat3(modelMatrix) * normal);
            vView = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }}
        `,
        fragmentShader: `
          uniform sampler2D uDay;
          uniform sampler2D uClouds;
          uniform vec3 uSunDir;
          varying vec3 vNorm;
          varying vec3 vView;
          varying vec2 vUv;
          void main() {{
            vec3 n = normalize(vNorm);
            vec3 v = normalize(vView);
            float ndl = smoothstep(-0.08, 0.28, dot(n, uSunDir));
            float fresnel = pow(1.0 - max(dot(n, v), 0.0), 3.4);
            vec3 dayCol = pow(texture2D(uDay, vUv).rgb, vec3(2.2));
            float cld = pow(texture2D(uClouds, vUv).r, 1.35);
            vec3 surf = mix(dayCol * 1.15, vec3(0.95, 0.97, 1.0), cld * 0.85);
            vec3 atmo = vec3(0.24, 0.62, 1.0) * fresnel * (0.15 + 1.35 * ndl);
            vec3 col = surf * ndl + atmo + vec3(0.004, 0.008, 0.016);
            col = pow(max(col, vec3(0.0)), vec3(1.0 / 2.2));
            gl_FragColor = vec4(col, 1.0);
          }}
        `
      }});
      const earthMesh = new THREE.Mesh(new THREE.SphereGeometry(56, 64, 48), earthShaderMat);
      earthMesh.rotation.set(0.45, 1.85, -0.2);
      earthGroup.add(earthMesh);
      earthGroup.position.set(-1080, 480, -4800);
      scene.add(earthGroup);

"""
s2 = s2[:m1] + new_s2_moon_earth + s2[m2:]
with open(s2_path, 'w', encoding='utf-8') as f:
    f.write(s2)
print("Upgraded shot2:", len(s2))

# =========================================================================
# 3. UPGRADE SHOT 1 & SHOT 3 (2K Open-Source NASA Earth Day/Night/Clouds in LEO)
# =========================================================================
import re
for path in [
    'artifacts/file_generation/ttl=63d/output/shot1_cz10_launch.html',
    'artifacts/file_generation/ttl=63d/output/shot3_mengzhou_launch.html'
]:
    with open(path, 'r', encoding='utf-8') as f:
        code = f.read()
    code = re.sub(
        r'const nasaDayTex = texLoader\.load\("data:image/jpeg;base64,[^"]+"\);',
        f'const nasaDayTex = texLoader.load("data:image/jpeg;base64,{b64_e_day_2k}");',
        code, count=1
    )
    code = re.sub(
        r'const nasaNightTex = texLoader\.load\("data:image/jpeg;base64,[^"]+"\);',
        f'const nasaNightTex = texLoader.load("data:image/jpeg;base64,{b64_e_night_2k}");',
        code, count=1
    )
    code = re.sub(
        r'const nasaCloudsTex = texLoader\.load\("data:image/jpeg;base64,[^"]+"\);',
        f'const nasaCloudsTex = texLoader.load("data:image/jpeg;base64,{b64_e_clouds_2k}");',
        code, count=1
    )
    with open(path, 'w', encoding='utf-8') as f:
        f.write(code)
    print(f"Upgraded {path}: {len(code)}")
