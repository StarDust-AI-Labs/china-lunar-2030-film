import os
import re
import base64
from io import BytesIO
from PIL import Image

OUT = "artifacts/file_generation/ttl=63d/output"
INTER = "artifacts/file_generation/ttl=63d/intermediate"

def to_webp_b64(img_path, max_w=None, quality=80):
    im = Image.open(img_path)
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGB")
    if max_w and im.width > max_w:
        new_h = int(round(im.height * (max_w / im.width)))
        im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
    buf = BytesIO()
    im.save(buf, format="WEBP", quality=quality, method=5)
    raw = buf.getvalue()
    return "data:image/webp;base64," + base64.b64encode(raw).decode("ascii"), len(raw)

# Build high-efficiency WebP planetary textures (crisp 3K/2K visual fidelity, compact for instant Canvas inline playback)
webp_map = {}
specs = [
    ("earth_day_2k",   f"{INTER}/earth_tex_4k/earth_day_4k.jpg",    2048, 80),
    ("earth_night_2k", f"{INTER}/earth_tex_4k/earth_night_4k.jpg",  2048, 78),
    ("earth_clouds_2k",f"{INTER}/earth_tex_4k/earth_clouds_4k.jpg", 2048, 76),
    ("earth_day_4k",   f"{INTER}/earth_tex_4k/earth_day_4k.jpg",    3072, 80),
    ("earth_clouds_4k",f"{INTER}/earth_tex_4k/earth_clouds_4k.jpg", 2560, 76),
    ("earth_normal_2k",f"{INTER}/earth_tex_4k/earth_normal_2k.jpg", 1536, 80),
    ("earth_spec_2k",  f"{INTER}/earth_tex_4k/earth_spec_2k.jpg",   1536, 78),
    ("moon_albedo_4k", f"{INTER}/moon_tex_4k/moon_albedo_4k.jpg",   3072, 78),
    ("moon_normal_4k", f"{INTER}/moon_tex_4k/moon_normal_4k.jpg",   2048, 78),
    ("moon_disp_2k",   f"{INTER}/moon_tex_4k/moon_disp_2k.jpg",     1536, 78),
    ("moon_albedo_1k", f"{INTER}/moon_tex_4k/moon_albedo_4k.jpg",   1024, 78),
]
total_b64 = 0
for k, path, mw, q in specs:
    uri, sz = to_webp_b64(path, mw, q)
    webp_map[k] = uri
    total_b64 += len(uri)
    print(f"  {k:16s}: {sz/1024:6.1f} KB (b64 {len(uri)/1024:6.1f} KB)")
print(f"Total unique WebP base64: {total_b64/1024/1024:.2f} MB")

def replace_tex_loader(html, var_name, new_uri):
    pat = rf"(const\s+{re.escape(var_name)}\s*=\s*texLoader\.load\(['\"])data:image/[^'\"]+(['\"]\);)"
    new_html, n = re.subn(pat, lambda m: m.group(1) + new_uri + m.group(2), html, count=1)
    assert n == 1, f"Failed to replace texLoader.load for {var_name}"
    return new_html

SUBTITLE_CSS_EXTRA = """
    .film-title-overlay {
      padding: 10px 26px 12px;
      border-radius: 999px;
      background: radial-gradient(ellipse at center, rgba(4, 8, 16, 0.52) 0%, rgba(4, 8, 16, 0.18) 62%, rgba(4, 8, 16, 0) 100%);
    }
    .film-kicker {
      text-shadow: 0 1px 10px rgba(0, 0, 0, 0.95), 0 0 22px rgba(0, 0, 0, 0.85);
    }
    .film-heading {
      text-shadow: 0 2px 14px rgba(0, 0, 0, 0.98), 0 0 28px rgba(0, 0, 0, 0.9);
    }
"""

# =========================================================================
# Shot 1 & Shot 3: Verify Fix 1 already applied + replace textures with WebP
# =========================================================================
for fn in ["shot1_cz10_launch.html", "shot3_mengzhou_launch.html"]:
    p = os.path.join(OUT, fn)
    s = open(p, "r", encoding="utf-8").read()
    assert "rocketRoot.updateMatrixWorld(true);" in s, f"Fix 1 missing in {fn}"
    s = replace_tex_loader(s, "nasaDayTex", webp_map["earth_day_2k"])
    s = replace_tex_loader(s, "nasaNightTex", webp_map["earth_night_2k"])
    s = replace_tex_loader(s, "nasaCloudsTex", webp_map["earth_clouds_2k"])
    open(p, "w", encoding="utf-8").write(s)
    print(f"Updated {fn}: {os.path.getsize(p)/1024/1024:.2f} MB")

# =========================================================================
# Shot 1.5: Fix 2 (YF-75E Plume) + Fix 3 (destMoon Shader) + Fix 4 (Scrim) + WebP
# =========================================================================
p15 = os.path.join(OUT, "shot1_5_tli_separation.html")
s15 = open(p15, "r", encoding="utf-8").read()

OLD_PLUME = """      const tliPlumeMat = new THREE.ShaderMaterial({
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
      });"""

NEW_PLUME = """      const tliPlumeMat = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        uniforms: tliPlumeUniforms,
        vertexShader: `
          varying vec2 vUv; varying vec3 vNorm; varying vec3 vView;
          void main() {
            vUv = uv;
            vec3 p = position;
            float down = 1.0 - uv.y;
            float expand = 1.0 + pow(down, 0.62) * 1.25;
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
            float edge = pow(abs(dot(normalize(vNorm), normalize(vView))), 1.55);
            float mach = 0.86 + 0.14 * sin(down * 34.0 - uTime * 56.0);
            float coreHot = exp(-down * 6.5);
            float fade = pow(1.0 - down, 1.85) * smoothstep(0.0, 0.018, down);
            vec3 col = mix(vec3(1.0, 0.99, 0.96), vec3(0.42, 0.82, 1.0), smoothstep(0.02, 0.26, down));
            col = mix(col, vec3(0.44, 0.50, 1.0), smoothstep(0.26, 0.82, down));
            col += vec3(0.55, 0.78, 1.0) * coreHot;
            float alpha = fade * (0.35 + 0.65 * edge) * mach * uIntensity * 0.96;
            gl_FragColor = vec4(col * 1.95, clamp(alpha, 0.0, 1.0));
          }
        `
      });
      const tliCoreMat = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        uniforms: tliPlumeUniforms,
        vertexShader: `
          varying vec2 vUv;
          void main() {
            vUv = uv;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: `
          uniform float uTime; uniform float uIntensity;
          varying vec2 vUv;
          void main() {
            float down = 1.0 - vUv.y;
            float flicker = 0.92 + 0.08 * sin(down * 42.0 - uTime * 68.0);
            float fade = pow(1.0 - down, 2.2) * smoothstep(0.0, 0.02, down);
            vec3 col = mix(vec3(1.0, 0.98, 0.94), vec3(0.58, 0.88, 1.0), smoothstep(0.0, 0.65, down));
            gl_FragColor = vec4(col * 2.2, clamp(fade * flicker * uIntensity * 0.95, 0.0, 1.0));
          }
        `
      });
      const tliPlumes = [];
      [-0.92, 0.92].forEach(bx => {
        const pg = new THREE.CylinderGeometry(0.72, 2.75, 24, 32, 24, true);
        pg.translate(0, -12, 0);
        const pm = new THREE.Mesh(pg, tliPlumeMat);
        pm.position.set(bx, -14.55, 0);
        stage3Group.add(pm);
        tliPlumes.push(pm);

        const cg = new THREE.CylinderGeometry(0.46, 0.95, 10.5, 24, 12, true);
        cg.translate(0, -5.25, 0);
        const cm = new THREE.Mesh(cg, tliCoreMat);
        cm.position.set(bx, -14.50, 0);
        stage3Group.add(cm);
        tliPlumes.push(cm);
      });"""

if "const tliCoreMat =" not in s15:
    assert OLD_PLUME in s15, "OLD_PLUME missing in shot1_5"
    s15 = s15.replace(OLD_PLUME, NEW_PLUME, 1)

OLD_DEST_MOON = """      const destMoon = new THREE.Mesh(
        new THREE.SphereGeometry(92, 48, 36),
        new THREE.MeshStandardMaterial({ map: moonDestTex, roughness: 0.92, metalness: 0.0 })
      );"""

NEW_DEST_MOON = """      const destMoonMat = new THREE.ShaderMaterial({
        uniforms: {
          uMap: { value: moonDestTex },
          uSunDir: { value: sunDir.clone().normalize() }
        },
        vertexShader: `
          varying vec2 vUv; varying vec3 vNormalW; varying vec3 vWorldPos;
          void main() {
            vUv = uv;
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vWorldPos = wp.xyz;
            vNormalW = normalize(mat3(modelMatrix) * normal);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform sampler2D uMap; uniform vec3 uSunDir;
          varying vec2 vUv; varying vec3 vNormalW; varying vec3 vWorldPos;
          void main() {
            vec3 n = normalize(vNormalW);
            vec3 v = normalize(cameraPosition - vWorldPos);
            float ndl = max(dot(n, uSunDir), 0.0);
            float ndv = max(dot(n, v), 0.05);
            float lommel = ndl / (ndl + ndv * 0.58 + 0.05);
            float term = smoothstep(-0.04, 0.14, dot(n, uSunDir));
            vec3 alb = pow(texture2D(uMap, vUv).rgb, vec3(1.85)) * vec3(0.96, 0.95, 0.93);
            vec3 col = alb * lommel * term * 1.95 + alb * 0.004;
            gl_FragColor = vec4(pow(max(col, vec3(0.0)), vec3(1.0 / 2.2)), 1.0);
          }
        `
      });
      const destMoon = new THREE.Mesh(
        new THREE.SphereGeometry(96, 64, 48),
        destMoonMat
      );"""

if "const destMoonMat =" not in s15:
    assert OLD_DEST_MOON in s15, "OLD_DEST_MOON missing in shot1_5"
    s15 = s15.replace(OLD_DEST_MOON, NEW_DEST_MOON, 1)

if "radial-gradient(ellipse at center, rgba(4, 8, 16, 0.52)" not in s15:
    s15 = s15.replace("</style>", SUBTITLE_CSS_EXTRA + "  </style>", 1)

s15 = replace_tex_loader(s15, "earthDayTex", webp_map["earth_day_4k"])
s15 = replace_tex_loader(s15, "earthNightTex", webp_map["earth_night_2k"])
s15 = replace_tex_loader(s15, "earthCloudTex", webp_map["earth_clouds_4k"])
s15 = replace_tex_loader(s15, "earthNormTex", webp_map["earth_normal_2k"])
s15 = replace_tex_loader(s15, "earthSpecTex", webp_map["earth_spec_2k"])
s15 = replace_tex_loader(s15, "moonDestTex", webp_map["moon_albedo_1k"])

open(p15, "w", encoding="utf-8").write(s15)
print(f"Updated shot1_5_tli_separation.html: {os.path.getsize(p15)/1024/1024:.2f} MB")

# =========================================================================
# Shot 2: Fix 4 (Subtitle scrim + softer crater shadow) + WebP
# =========================================================================
p2 = os.path.join(OUT, "shot2_lanyue_lunar_orbit.html")
s2 = open(p2, "r", encoding="utf-8").read()

if "mapN.xy *= 1.45;" in s2:
    s2 = s2.replace("mapN.xy *= 1.45;", "mapN.xy *= 1.12;", 1)
if "float microShadow = smoothstep(0.0, 0.14, ndl);" in s2:
    s2 = s2.replace("float microShadow = smoothstep(0.0, 0.14, ndl);", "float microShadow = smoothstep(-0.04, 0.16, ndl);", 1)
if "vec3 lit = lunarTone * lommel * (0.18 + 0.82 * microShadow) * terminatorSoft * 1.95;" in s2:
    s2 = s2.replace(
        "vec3 lit = lunarTone * lommel * (0.18 + 0.82 * microShadow) * terminatorSoft * 1.95;",
        "vec3 lit = lunarTone * lommel * (0.28 + 0.72 * microShadow) * terminatorSoft * 1.92;",
        1
    )

if "radial-gradient(ellipse at center, rgba(4, 8, 16, 0.52)" not in s2:
    s2 = s2.replace("</style>", SUBTITLE_CSS_EXTRA + "  </style>", 1)

s2 = replace_tex_loader(s2, "moon4kTex", webp_map["moon_albedo_4k"])
s2 = replace_tex_loader(s2, "moonNorm4k", webp_map["moon_normal_4k"])
s2 = replace_tex_loader(s2, "moonDisp2k", webp_map["moon_disp_2k"])
s2 = replace_tex_loader(s2, "earthDay1k", webp_map["earth_day_2k"])
s2 = replace_tex_loader(s2, "earthCld1k", webp_map["earth_clouds_2k"])

open(p2, "w", encoding="utf-8").write(s2)
print(f"Updated shot2_lanyue_lunar_orbit.html: {os.path.getsize(p2)/1024/1024:.2f} MB")
