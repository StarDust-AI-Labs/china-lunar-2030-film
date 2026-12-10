import os

OUT = "artifacts/file_generation/ttl=63d/output"

# =========================================================================
# 1. POLISH SHOT 2 (shot2_lanyue_lunar_orbit.html)
#    - True 200 km circular lunar orbit framing (realistic distance & curvature)
#    - Authentic Apollo/LRO filmic ACES lunar regolith shader (zero white washout!)
#    - Balanced cinema exposure (0.76), calmer sunLight (2.15), warm engine glow (2.0),
#      refined translucent LOI vacuum plume, subtle rim corona (0.20)
# =========================================================================
p2 = os.path.join(OUT, "shot2_lanyue_lunar_orbit.html")
s2 = open(p2, "r", encoding="utf-8").read()

replacements_s2 = [
    ("renderer.toneMappingExposure = 0.90;", "renderer.toneMappingExposure = 0.76;"),
    ("const sunLight = new THREE.DirectionalLight(0xfff6e8, 3.15);", "const sunLight = new THREE.DirectionalLight(0xfff5e6, 2.15);"),
    ("const moonBounceLight = new THREE.DirectionalLight(0xd6d3cc, 0.48);", "const moonBounceLight = new THREE.DirectionalLight(0xb8b5ae, 0.22);"),
    ("const engineGlowLight = new THREE.PointLight(0xffa44c, 0.0, 42, 1.5);", "const engineGlowLight = new THREE.PointLight(0xff9238, 0.0, 36, 1.8);"),
    ("engineGlowLight.intensity = burnLevel * 6.2;", "engineGlowLight.intensity = burnLevel * 2.0;"),
    ("mainBellMat.emissiveIntensity = burnLevel * 2.4;", "mainBellMat.emissiveIntensity = burnLevel * 1.45;"),
    # Realistic 200 km orbital elevation scale & distance (sweeping planetary globe, not low-altitude skimming!)
    (
        "vec3 displacedPos = position + normal * ((disp - 0.45) * 34.0);",
        "vec3 displacedPos = position + normal * ((disp - 0.45) * 10.5);"
    ),
    (
        """      const moonRadius = 1780;
      const moonMesh = new THREE.Mesh(new THREE.SphereGeometry(moonRadius, 256, 192), moonShaderMat);
      // Sweeping immense lunar horizon positioned so its curved limb arcs gracefully inside the 2.39:1 frame!
      moonMesh.position.set(420, -1740, -1820);
      moonMesh.rotation.set(0.22, 2.35, -0.12);""",
        """      const moonRadius = 1737;
      const moonMesh = new THREE.Mesh(new THREE.SphereGeometry(moonRadius, 256, 192), moonShaderMat);
      // Authentic 200 km circular lunar orbit framing: majestic curved planetary globe suspended in deep velvet space
      moonMesh.position.set(580, -2060, -3720);
      moonMesh.rotation.set(0.18, 2.38, -0.10);"""
    ),
    # Soften harsh anamorphic sun rim glare & align with new orbital limb
    (
        """        opacity: 0.62
      }));
      sunRimSprite.scale.set(1650, 620, 1);
      sunRimSprite.position.set(-1080, 130, -2380);""",
        """        opacity: 0.20
      }));
      sunRimSprite.scale.set(1350, 420, 1);
      sunRimSprite.position.set(-1320, 80, -4050);"""
    ),
    # Photorealistic Apollo/LRO ACES filmic lunar surface shading (rich charcoal-silver basalt, zero white blowout!)
    (
        """            // Real 4K NASA LRO Albedo + Real 4K NASA LOLA Laser-Altimetry Tangent Normal Map!
            vec3 albedo = texture2D(uMoonMap, vUv).rgb;
            vec3 mapN = texture2D(uMoonNormal, vUv).xyz * 2.0 - 1.0;
            mapN.xy *= 1.12;
            vec3 nDetail = perturbNormal(nMacro, -vWorldPos, vUv, mapN);

            float ndl = max(dot(nDetail, uSunDir), 0.0);
            float ndlMacro = dot(nMacro, uSunDir);
            float ndv = max(dot(nDetail, v), 0.04);

            // Authentic Apollo/LRO Hapke-Lommel-Seeliger dusty regolith scattering + crisp crater shadow cutoff
            float lommel = ndl / (ndl + ndv * 0.62 + 0.04);
            float microShadow = smoothstep(-0.04, 0.16, ndl);
            float terminatorSoft = smoothstep(-0.025, 0.14, ndlMacro);

            // Decode sRGB albedo to linear for photographic silver-basalt contrast
            vec3 lunarTone = pow(albedo, vec3(1.85)) * vec3(0.96, 0.95, 0.93);
            vec3 lit = lunarTone * lommel * (0.28 + 0.72 * microShadow) * terminatorSoft * 1.92;

            // Near-pitch-black lunar night side with faintest earthshine contour
            vec3 nightSide = lunarTone * 0.003;
            vec3 col = pow(max(lit + nightSide, vec3(0.0)), vec3(1.0 / 2.2));
            gl_FragColor = vec4(col, 1.0);""",
        """            // Real 4K NASA LRO Albedo + Real 4K NASA LOLA Laser-Altimetry Tangent Normal Map!
            vec3 albedo = texture2D(uMoonMap, vUv).rgb;
            vec3 mapN = texture2D(uMoonNormal, vUv).xyz * 2.0 - 1.0;
            mapN.xy *= 0.92;
            vec3 nDetail = perturbNormal(nMacro, -vWorldPos, vUv, mapN);

            float ndl = max(dot(nDetail, uSunDir), 0.0);
            float ndlMacro = dot(nMacro, uSunDir);
            float ndv = max(dot(nDetail, v), 0.06);

            // Authentic Apollo/LRO Hapke-Lommel-Seeliger dusty regolith scattering (deep Maria seas, crisp highland relief)
            float lommel = ndl / (ndl + ndv * 0.72 + 0.06);
            float microShadow = smoothstep(-0.03, 0.22, ndl);
            float terminatorSoft = smoothstep(-0.02, 0.16, ndlMacro);

            // Authentic low-albedo lunar basalt & regolith (never chalky or blown-out white)
            vec3 lunarTone = pow(albedo, vec3(2.15)) * vec3(0.94, 0.92, 0.89);
            vec3 lit = lunarTone * lommel * (0.26 + 0.74 * microShadow) * terminatorSoft * 1.06;

            // Deep velvety lunar night side with barely perceptible earthshine
            vec3 nightSide = lunarTone * 0.0022;
            vec3 hdr = max(lit + nightSide, vec3(0.0));
            // In-shader ACES Filmic roll-off for authentic 65mm IMAX tonal richness
            vec3 mapped = clamp((hdr * (2.51 * hdr + 0.03)) / (hdr * (2.43 * hdr + 0.59) + 0.14), 0.0, 1.0);
            vec3 col = pow(mapped, vec3(1.0 / 2.2));
            gl_FragColor = vec4(col, 1.0);"""
    ),
    # Refined translucent deep-space vacuum LOI plume (never a glaring solid white ball)
    (
        """            vec3 col = mix(vec3(1.0, 0.96, 0.88), vec3(1.0, 0.62, 0.44), smoothstep(0.03, 0.24, down));
            col = mix(col, vec3(0.56, 0.70, 1.0), smoothstep(0.24, 0.78, down));
            float alpha = fade * edgeSoft * shimmer * uIntensity * 0.82;
            gl_FragColor = vec4(col * 1.55, clamp(alpha, 0.0, 1.0));""",
        """            vec3 col = mix(vec3(1.0, 0.90, 0.74), vec3(0.96, 0.54, 0.34), smoothstep(0.04, 0.28, down));
            col = mix(col, vec3(0.46, 0.58, 0.95), smoothstep(0.28, 0.80, down));
            float alpha = fade * edgeSoft * shimmer * uIntensity * 0.64;
            gl_FragColor = vec4(col * 1.05, clamp(alpha, 0.0, 1.0));"""
    ),
]

for old, new in replacements_s2:
    assert old in s2, f"Missing pattern in shot2:\n{old[:120]}"
    s2 = s2.replace(old, new, 1)

open(p2, "w", encoding="utf-8").write(s2)
print("Polished shot2_lanyue_lunar_orbit.html")

# =========================================================================
# 2. POLISH SHOT 1.5 (shot1_5_tli_separation.html)
#    - Calmer filmic exposure (0.82) to eliminate bright white washout on Earth/hull
#    - Refined translucent SpaceX-style cryogenic YF-75E vacuum bell (no clipped white blowout)
# =========================================================================
p15 = os.path.join(OUT, "shot1_5_tli_separation.html")
s15 = open(p15, "r", encoding="utf-8").read()

replacements_s15 = [
    ("renderer.toneMappingExposure = 0.94;", "renderer.toneMappingExposure = 0.82;"),
    (
        """            float alpha = fade * (0.35 + 0.65 * edge) * mach * uIntensity * 0.96;
            gl_FragColor = vec4(col * 1.95, clamp(alpha, 0.0, 1.0));""",
        """            float alpha = fade * (0.22 + 0.78 * edge) * mach * uIntensity * 0.72;
            gl_FragColor = vec4(col * 1.18, clamp(alpha, 0.0, 1.0));"""
    ),
    (
        """            gl_FragColor = vec4(col * 2.2, clamp(fade * flicker * uIntensity * 0.95, 0.0, 1.0));""",
        """            gl_FragColor = vec4(col * 1.25, clamp(fade * flicker * uIntensity * 0.62, 0.0, 1.0));"""
    ),
]

for old, new in replacements_s15:
    assert old in s15, f"Missing pattern in shot1_5:\n{old[:120]}"
    s15 = s15.replace(old, new, 1)

open(p15, "w", encoding="utf-8").write(s15)
print("Polished shot1_5_tli_separation.html")
