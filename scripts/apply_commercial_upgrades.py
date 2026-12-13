#!/usr/bin/env python3
"""
Apply all P0 / P1 / P2 commercial-grade upgrades across the 7 shots,
sync shared/spacecraft_kit.js, and update docs/shot1_cz10_launch_spec.md.
"""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SHOTS_DIR = REPO / "shots"
KIT_JS = (REPO / "shared" / "spacecraft_kit.js").read_text(encoding="utf-8")

KIT_MARKER_START = "/* === SHARED_SPACECRAFT_KIT_START === */"
KIT_MARKER_END = "/* === SHARED_SPACECRAFT_KIT_END === */"

SUBTITLE_CSS_PATCH = """
/* === COMMERCIAL_SUBTITLE_SAFE_ZONE === */
#film-title-overlay, .film-title-overlay {
  left: 4.5% !important;
  right: auto !important;
  transform: none !important;
  text-align: left !important;
  bottom: calc(var(--bar-h, 9vh) + 18px) !important;
  max-width: min(560px, 76vw) !important;
  padding: 10px 18px !important;
  border-left: 2px solid rgba(226, 184, 120, 0.78) !important;
  background: linear-gradient(90deg, rgba(6, 10, 18, 0.68) 0%, rgba(6, 10, 18, 0.0) 100%) !important;
  border-radius: 2px !important;
}
.film-kicker {
  font-size: 9.5px !important;
  letter-spacing: 0.28em !important;
  margin-bottom: 4px !important;
}
.film-heading {
  font-size: clamp(14px, 1.75vw, 20px) !important;
  letter-spacing: 0.14em !important;
}
/* === COMMERCIAL_SUBTITLE_SAFE_ZONE_END === */
"""


def replace_exact(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise RuntimeError(f"[{label}] Expected block not found:\n{old[:240]}")
    return text.replace(old, new, 1)


def inject_shared_kit_and_css(html: str) -> str:
    # 1. Inject/update commercial subtitle CSS before </style>
    if "/* === COMMERCIAL_SUBTITLE_SAFE_ZONE === */" in html:
        html = re.sub(
            r"/\* === COMMERCIAL_SUBTITLE_SAFE_ZONE === \*/.*?/\* === COMMERCIAL_SUBTITLE_SAFE_ZONE_END === \*/",
            SUBTITLE_CSS_PATCH.strip(),
            html,
            flags=re.S,
        )
    else:
        idx = html.find("</style>")
        assert idx != -1, "</style> not found"
        html = html[:idx] + "\n" + SUBTITLE_CSS_PATCH + "\n  </style>" + html[idx + len("</style>"):]

    # 2. Inject/update SpacecraftKit right before main inline <script>
    kit_block = f"<script>\n{KIT_MARKER_START}\n{KIT_JS}\n{KIT_MARKER_END}\n</script>"
    if KIT_MARKER_START in html:
        html = re.sub(
            r"<script>\s*/\* === SHARED_SPACECRAFT_KIT_START === \*/.*?/\* === SHARED_SPACECRAFT_KIT_END === \*/\s*</script>",
            lambda _: kit_block,
            html,
            flags=re.S,
        )
    else:
        # Insert right after the three.min.js script tag
        m = re.search(r"<script[^>]*three[^>]*></script>", html)
        assert m, "three.js script tag not found"
        pos = m.end()
        html = html[:pos] + "\n  " + kit_block + html[pos:]
    return html


def upgrade_shot1():
    p = SHOTS_DIR / "shot1_cz10_launch.html"
    h = p.read_text(encoding="utf-8")
    h = inject_shared_kit_and_css(h)

    # 1. Fix timeline comment & move T_FAIRING BEFORE T_LEO!
    h = replace_exact(
        h,
        """      // 1. MASTER TIMELINE (24.0s CINEMA PACING)
      // =========================================================================
      const DURATION   = 33.0;
      const T_CUT_LOW  = 5.8;  // Shot 2: Low-angle hero ignition
      const T_IGNITION = 6.2;  // T-2.0s 21 engines ignite
      const T_LIFTOFF  = 8.2;  // T+0.0s liftoff
      const T_CUT_ORB  = 9.8;  // Shot 3: Sweeping side-orbit aerial tracking
      const T_CUT_SKY  = 15.8; // Shot 4: Ground telephoto skyward tracking
      const T_ONBOARD  = 20.4; // Shot 5: Orbital hull cam & booster sep over Real NASA Earth
      const T_STAGING  = 21.6; // Twin 5m CBC side boosters detach
      const T_LEO      = 25.4; // Shot 6: Low Earth Orbit (LEO) — Real NASA Earth & Lanyue Fairing Jettison!
      const T_FAIRING  = 27.4; // Fairing clamshell separates revealing golden Lanyue lunar lander""",
        """      // 1. MASTER TIMELINE (33.0s CINEMA PACING — AUTHENTIC FLIGHT SEQUENCE)
      // =========================================================================
      const DURATION   = 33.0;
      const T_CUT_LOW  = 5.8;  // Shot 2: Low-angle hero ignition
      const T_IGNITION = 6.2;  // T-2.0s 21 engines ignite
      const T_LIFTOFF  = 8.2;  // T+0.0s liftoff
      const T_CUT_ORB  = 9.8;  // Shot 3: Sweeping side-orbit aerial tracking
      const T_CUT_SKY  = 15.8; // Shot 4: Ground telephoto skyward tracking
      const T_ONBOARD  = 20.4; // Shot 5: Exo-atmospheric hull cam & booster sep over Real NASA Earth
      const T_STAGING  = 21.6; // Twin 5m CBC side boosters detach (~68 km)
      const T_FAIRING  = 23.4; // Fairing clamshell separates BEFORE LEO (~115 km, authentic flight order!)
      const T_LEO      = 26.2; // Shot 6: Low Earth Orbit (LEO, 220 km) — Lanyue revealed over blue Earth""",
        "shot1_timeline",
    )

    # 2. Tone down purple zenith sky to realistic Hainan golden-hour slate-navy
    h = replace_exact(
        h,
        "envScene.background = new THREE.Color(0x2c2444);",
        "envScene.background = new THREE.Color(0x162238);",
        "shot1_env_bg",
    )
    h = replace_exact(
        h,
        "new THREE.MeshBasicMaterial({ color: 0x383462, side: THREE.BackSide })",
        "new THREE.MeshBasicMaterial({ color: 0x1e3052, side: THREE.BackSide })",
        "shot1_sky_cap",
    )
    h = replace_exact(
        h,
        "const hemiLight = new THREE.HemisphereLight(0x7c6aa8, 0x261d1c, 0.42);",
        "const hemiLight = new THREE.HemisphereLight(0x5a7399, 0x261d1c, 0.44);",
        "shot1_hemi",
    )
    h = replace_exact(
        h,
        """            vec3 zenithCol   = vec3(0.032, 0.055, 0.165); // Deep twilight indigo
            vec3 upperSkyCol = vec3(0.115, 0.118, 0.275); // Dusk violet-blue
            vec3 midRoseCol  = vec3(0.46, 0.21, 0.31);    // Mauve rose twilight""",
        """            vec3 zenithCol   = vec3(0.022, 0.052, 0.135); // Realistic deep coastal navy
            vec3 upperSkyCol = vec3(0.068, 0.118, 0.228); // Clean slate twilight blue
            vec3 midRoseCol  = vec3(0.44, 0.24, 0.22);    // Warm coral-amber dusk""",
        "shot1_sky_cols",
    )

    # 3. Replace Lanyue payload inside fairing with unified SpacecraftKit.createLanyue
    h = replace_exact(
        h,
        """      // Sculpted "Lanyue" (揽月) Lunar Lander tucked inside the fairing (revealed at t=27.4s in LEO!)
      const lanyueGroup = new THREE.Group();
      lanyueGroup.position.y = 71.2;
      coreGroup.add(lanyueGroup);

      const goldFoilMat = new THREE.MeshStandardMaterial({
        color: 0xd9a13b,
        roughness: 0.34,
        metalness: 0.88
      });
      const landerWhiteMat = new THREE.MeshStandardMaterial({ color: 0xd8dee6, roughness: 0.42, metalness: 0.25 });

      // Lanyue Propulsion Stage (lower drum)
      const propStage = new THREE.Mesh(new THREE.CylinderGeometry(2.05, 2.15, 4.4, 24), landerWhiteMat);
      propStage.position.y = 2.4;
      lanyueGroup.add(propStage);

      // Lanyue Descent/Ascent Cabin (gold MLI octagonal module)
      const cabin = new THREE.Mesh(new THREE.CylinderGeometry(1.68, 1.95, 4.6, 8), goldFoilMat);
      cabin.position.y = 6.9;
      lanyueGroup.add(cabin);

      // Top docking port & windows
      const dockRing = new THREE.Mesh(new THREE.CylinderGeometry(0.75, 0.88, 0.9, 20), titaniumMat);
      dockRing.position.y = 9.65;
      lanyueGroup.add(dockRing);

      // 4 Folded Landing Legs around Lanyue cabin
      for (let i = 0; i < 4; i++) {
        const la = (i / 4) * Math.PI * 2 + Math.PI / 4;
        const leg = new THREE.Mesh(new THREE.BoxGeometry(0.28, 3.6, 0.28), titaniumMat);
        leg.position.set(Math.cos(la) * 2.02, 6.2, Math.sin(la) * 2.02);
        lanyueGroup.add(leg);
      }""",
        """      // Unified CMSA "Lanyue" (揽月) Lunar Lander tucked inside fairing (revealed before LEO!)
      const lanyueGroup = new THREE.Group();
      lanyueGroup.position.y = 75.4;
      const lanyueUnified = window.SpacecraftKit.createLanyue(THREE, {
        includePropulsion: true,
        legsDeployed: false,
        solarDeployed: false,
        includeRover: true
      });
      lanyueUnified.scale.setScalar(1.02);
      lanyueGroup.add(lanyueUnified);
      coreGroup.add(lanyueGroup);""",
        "shot1_lanyue",
    )

    # 4. Fix telemetry clock & stage labels so time-lapse milestones are physically coherent
    h = replace_exact(
        h,
        """      function updateUI(t, kin) {
        const mt = t - T_LIFTOFF;
        const sign = mt < 0 ? '-' : '+';
        const absT = Math.abs(mt);
        elClock.textContent = `T${sign}00:${Math.floor(absT).toString().padStart(2, '0')}.${Math.floor((absT % 1) * 10)}`;
        elAlt.textContent = `${kin.altKm.toFixed(2)} km`;
        elVel.textContent = `${kin.velKms.toFixed(2)} km/s`;

        let titleOpacity = 0;
        if (t >= 0.8 && t < 5.0) {
          titleOpacity = Math.sin(((t - 0.8) / 4.2) * Math.PI);
          elBeatTag.textContent = 'WENCHANG CREWED LUNAR PAD · HAINAN';
          elBeatText.textContent = '海南文昌 · 长征十号待发';
          elStage.textContent = 'COUNTDOWN';
        } else if (t < T_LIFTOFF) {
          elStage.textContent = '21-ENGINE IGNITION';
        } else if (t < T_CUT_SKY) {
          elStage.textContent = 'LIFTOFF & ASCENT';
          if (t > 10.6 && t < 15.0) {
            titleOpacity = Math.sin(((t - 10.6) / 4.4) * Math.PI);
            elBeatTag.textContent = '2,678T THRUST · LANYUE PAYLOAD';
            elBeatText.textContent = '三芯并联 · 托举揽月出征';
          }
        } else if (t < T_ONBOARD) {
          elStage.textContent = 'MAX-Q';
        } else if (t < T_STAGING) {
          elStage.textContent = 'UPPER ATMOSPHERE';
        } else if (t < T_LEO) {
          elStage.textContent = 'BOOSTER SEP';
          if (t > 21.6 && t < 24.9) {
            titleOpacity = Math.sin(((t - 21.6) / 3.3) * Math.PI);
            elBeatTag.textContent = 'STAGE SEPARATION';
            elBeatText.textContent = '助推器分离 · 冲出大气层';
          }
        } else {
          elStage.textContent = t < T_FAIRING ? 'LOW EARTH ORBIT' : 'FAIRING JETTISON';
          elAlt.textContent = `${(210 + (t - T_LEO) * 8.5).toFixed(1)} km`;
          elVel.textContent = `${(7.82 + (t - T_LEO) * 0.08).toFixed(2)} km/s`;
          if (t > 26.0 && t < 32.0) {
            titleOpacity = Math.sin(((t - 26.0) / 6.0) * Math.PI);
            elBeatTag.textContent = 'LOW EARTH ORBIT // ALT 220 KM · 7.9 KM/S';
            elBeatText.textContent = t < T_FAIRING ? '进入近地轨道 · 蔚蓝地球尽收眼底' : '整流罩分离 · “揽月”月面着陆器亮相';
          }
        }""",
        """      function formatMissionClock(sec) {
        const sign = sec < 0 ? '-' : '+';
        const a = Math.abs(sec);
        const mm = Math.floor(a / 60).toString().padStart(2, '0');
        const ss = Math.floor(a % 60).toString().padStart(2, '0');
        const ds = Math.floor((a % 1) * 10);
        return `T${sign}${mm}:${ss}.${ds}`;
      }

      function updateUI(t, kin) {
        let missionSec = t - T_LIFTOFF;
        let dispAltKm = kin.altKm;
        let dispVelKms = kin.velKms;
        if (t >= T_ONBOARD && t < T_LEO) {
          // Time-lapse jump to exo-atmospheric staging & fairing jettison (T+02:40 -> T+03:45)
          const u = (t - T_ONBOARD) / (T_LEO - T_ONBOARD);
          missionSec = 160 + u * 65;
          dispAltKm = 68.0 + u * 58.0;
          dispVelKms = 2.45 + u * 1.85;
        } else if (t >= T_LEO) {
          // Time-lapse jump to Low Earth Orbit insertion (T+08:45+)
          const u = t - T_LEO;
          missionSec = 525 + u;
          dispAltKm = 216.0 + u * 0.6;
          dispVelKms = 7.82 + u * 0.015;
        }
        elClock.textContent = formatMissionClock(missionSec);
        elAlt.textContent = `${dispAltKm.toFixed(1)} km`;
        elVel.textContent = `${dispVelKms.toFixed(2)} km/s`;

        let titleOpacity = 0;
        if (t >= 0.8 && t < 5.0) {
          titleOpacity = Math.sin(((t - 0.8) / 4.2) * Math.PI);
          elBeatTag.textContent = 'WENCHANG CREWED LUNAR PAD · HAINAN';
          elBeatText.textContent = '海南文昌 · 长征十号待发';
          elStage.textContent = 'COUNTDOWN';
        } else if (t < T_LIFTOFF) {
          elStage.textContent = '21-ENGINE IGNITION';
        } else if (t < T_CUT_SKY) {
          elStage.textContent = 'LIFTOFF & ASCENT';
          if (t > 10.6 && t < 15.0) {
            titleOpacity = Math.sin(((t - 10.6) / 4.4) * Math.PI);
            elBeatTag.textContent = '2,678T THRUST · CMSA CZ-10';
            elBeatText.textContent = '三芯并联 · 托举揽月出征';
          }
        } else if (t < T_ONBOARD) {
          elStage.textContent = 'MAX-Q';
        } else if (t < T_STAGING) {
          elStage.textContent = 'UPPER ATMOSPHERE';
        } else if (t < T_FAIRING) {
          elStage.textContent = 'BOOSTER SEP';
          if (t > 21.6 && t < 23.3) {
            titleOpacity = Math.sin(((t - 21.6) / 1.7) * Math.PI);
            elBeatTag.textContent = 'T+02:55 // STAGE SEPARATION';
            elBeatText.textContent = '助推器分离 · 冲出大气层';
          }
        } else if (t < T_LEO) {
          elStage.textContent = 'FAIRING JETTISON';
          if (t > 23.4 && t < 25.9) {
            titleOpacity = Math.sin(((t - 23.4) / 2.5) * Math.PI);
            elBeatTag.textContent = 'T+03:35 // ALT 115 KM · FAIRING SEP';
            elBeatText.textContent = '抛整流罩 · “揽月”月面着陆器亮相';
          }
        } else {
          elStage.textContent = 'LOW EARTH ORBIT';
          if (t > 26.8 && t < 32.0) {
            titleOpacity = Math.sin(((t - 26.8) / 5.2) * Math.PI);
            elBeatTag.textContent = 'T+08:45 // LEO 220 KM · 7.85 KM/S';
            elBeatText.textContent = '入轨近地轨道 · 蔚蓝地球尽收眼底';
          }
        }""",
        "shot1_update_ui",
    )

    p.write_text(h, encoding="utf-8")
    print("✓ Upgraded shot1_cz10_launch.html")


def upgrade_shot1_5():
    p = SHOTS_DIR / "shot1_5_tli_separation.html"
    h = p.read_text(encoding="utf-8")
    h = inject_shared_kit_and_css(h)

    # 1. Replace ad-hoc Lanyue geometry with unified SpacecraftKit.createLanyue
    old_ly = re.search(
        r"const lanyueGroup = new THREE\.Group\(\);\s*stackRoot\.add\(lanyueGroup\);.*?lanyueGroup\.add\(roverBox\);",
        h,
        flags=re.S,
    )
    assert old_ly, "shot1_5 lanyueGroup block not found"
    new_ly = """const lanyueGroup = new THREE.Group();
      stackRoot.add(lanyueGroup);
      const lanyueModel = window.SpacecraftKit.createLanyue(THREE, {
        includePropulsion: true,
        legsDeployed: false,
        solarDeployed: false,
        includeRover: true
      });
      lanyueModel.position.y = 4.55;
      lanyueGroup.add(lanyueModel);"""
    h = h[:old_ly.start()] + new_ly + h[old_ly.end():]

    # 2. Smoothly deploy Lanyue circular solar wings after separation
    h = replace_exact(
        h,
        "lanyueGroup.position.set(0, sepT * 1.65, 0);",
        """lanyueGroup.position.set(0, sepT * 1.65, 0);
        if (lanyueModel && lanyueModel.userData.setSolarDeploy) {
          lanyueModel.userData.setSolarDeploy(THREE.MathUtils.clamp((sepT - 1.2) / 3.5, 0, 1));
        }""",
        "shot1_5_solar_deploy",
    )

    # 3. Add deterministic window.__renderFrame(timeSec) hook for render_mp4.py
    if "window.__renderFrame" not in h:
        h = replace_exact(
            h,
            "requestAnimationFrame(animate);",
            """window.__renderFrame = function (timeSec) {
        state.isPlaying = false;
        state.time = THREE.MathUtils.clamp(timeSec, 0, DURATION);
        updateScene(state.time);
        renderer.render(scene, camera);
      };
      requestAnimationFrame(animate);""",
            "shot1_5_render_hook",
        )

    p.write_text(h, encoding="utf-8")
    print("✓ Upgraded shot1_5_tli_separation.html")


def upgrade_shot2():
    p = SHOTS_DIR / "shot2_lanyue_lunar_orbit.html"
    h = p.read_text(encoding="utf-8")
    h = inject_shared_kit_and_css(h)

    # 1. Fix initial HTML time-readout 24.0s -> 28.0s
    h = replace_exact(
        h,
        '<span class="time-readout" id="time-readout">00.0 / 24.0s</span>',
        '<span class="time-readout" id="time-readout">00.0 / 28.0s</span>',
        "shot2_time_readout",
    )

    # 2. Replace ad-hoc Lanyue mesh block with unified SpacecraftKit.createLanyue
    m = re.search(
        r"// 7A\. Squat Broad Propulsion Stage.*?// =========================================================================\n\s*// 8\. SILKY FRESNEL",
        h,
        flags=re.S,
    )
    assert m, "shot2 lanyue build block not found"
    replacement = """// 7A. Unified CMSA Lanyue Lunar Lander (Propulsion Stage + 26t Lander + Circular Solar Wings)
      const propGroup = window.SpacecraftKit.createLanyue(THREE, {
        includePropulsion: true,
        legsDeployed: false,
        solarDeployed: false,
        includeRover: true
      });
      propGroup.position.y = 0.0;
      lanyueRoot.add(propGroup);
      const cabinGroup = propGroup.userData.landerGroup;
      const solarLeftPivot = propGroup.userData.solarWings[0];
      const solarRightPivot = propGroup.userData.solarWings[1];
      const dishPivot = new THREE.Group();
      cabinGroup.add(dishPivot);

      // =========================================================================
      // 8. SILKY FRESNEL"""
    h = h[:m.start()] + replacement + h[m.end():]

    p.write_text(h, encoding="utf-8")
    print("✓ Upgraded shot2_lanyue_lunar_orbit.html")


def upgrade_shot3():
    p = SHOTS_DIR / "shot3_mengzhou_launch.html"
    h = p.read_text(encoding="utf-8")
    h = inject_shared_kit_and_css(h)

    # 1. Redesign as Wenchang NIGHT Crewed Launch with tighter 22.0s pacing!
    h = replace_exact(
        h,
        '<span class="time-readout" id="time-readout">00.0 / 33.0s</span>',
        '<span class="time-readout" id="time-readout">00.0 / 22.0s</span>',
        "shot3_time_readout",
    )
    h = h.replace('max="33"', 'max="22"').replace('max="33.0"', 'max="22.0"')

    h = replace_exact(
        h,
        """      const DURATION   = 33.0;
      const T_CUT_LOW  = 5.8;  // Shot 2: Low-angle hero ignition
      const T_IGNITION = 6.2;  // T-2.0s 21 engines ignite
      const T_LIFTOFF  = 8.2;  // T+0.0s liftoff
      const T_CUT_ORB  = 9.8;  // Shot 3: Sweeping side-orbit aerial tracking
      const T_CUT_SKY  = 15.8; // Shot 4: Ground telephoto skyward tracking
      const T_ONBOARD  = 20.4; // Shot 5: Orbital hull cam & booster sep over Real NASA Earth
      const T_STAGING  = 21.6; // Twin 5m CBC side boosters detach
      const T_LEO      = 25.4; // Shot 6: Low Earth Orbit (LEO) — Real NASA Earth & Lanyue Fairing Jettison!
      const T_FAIRING  = 27.4; // Fairing clamshell separates revealing golden Lanyue lunar lander""",
        """      const DURATION   = 22.0; // Tighter 22.0s Wenchang Night Crewed Launch (distinct from Shot 1!)
      const T_CUT_LOW  = 3.2;  // Cut 2: Floodlit low-angle ignition
      const T_IGNITION = 3.6;  // T-1.6s 21 engines ignite, lighting up night coast
      const T_LIFTOFF  = 5.2;  // T+0.0s liftoff
      const T_CUT_ORB  = 6.8;  // Cut 3: Night coastal searchlight aerial tracking
      const T_CUT_SKY  = 10.6; // Cut 4: Night skyward flame trail tracking
      const T_ONBOARD  = 13.6; // Cut 5: Exo-atmospheric hull cam & booster sep
      const T_STAGING  = 14.5; // Twin 5m CBC side boosters detach
      const T_FAIRING  = 16.0; // Launch Escape Tower (逃逸塔) jettison BEFORE LEO (~110 km)
      const T_LEO      = 17.8; // Cut 6: Dawn-terminator LEO — Mengzhou solar wings deploy""",
        "shot3_timeline",
    )

    # 2. Convert IBL, lighting & sky shader to dramatic Wenchang NIGHT Launch with Searchlights!
    h = replace_exact(
        h,
        "envScene.background = new THREE.Color(0x2c2444);",
        "envScene.background = new THREE.Color(0x050914);",
        "shot3_env_bg",
    )
    h = replace_exact(
        h,
        "new THREE.MeshBasicMaterial({ color: 0x383462, side: THREE.BackSide })",
        "new THREE.MeshBasicMaterial({ color: 0x071024, side: THREE.BackSide })",
        "shot3_sky_cap",
    )
    h = replace_exact(
        h,
        "new THREE.MeshBasicMaterial({ color: 0xffb36b, side: THREE.DoubleSide })",
        "new THREE.MeshBasicMaterial({ color: 0x7cb8ff, side: THREE.DoubleSide })",
        "shot3_sunbox",
    )
    h = replace_exact(
        h,
        "new THREE.MeshBasicMaterial({ color: 0xc96c5b, side: THREE.BackSide })",
        "new THREE.MeshBasicMaterial({ color: 0x132444, side: THREE.BackSide })",
        "shot3_horiz",
    )
    h = replace_exact(
        h,
        "const hemiLight = new THREE.HemisphereLight(0x7c6aa8, 0x261d1c, 0.42);",
        """const hemiLight = new THREE.HemisphereLight(0x3a64a8, 0x0a101d, 0.48);
      // Wenchang Night Launch Pad Volumetric Searchlights (4 sweeping xenon beams)
      const searchlightBeams = [];
      const beamMat = new THREE.MeshBasicMaterial({
        color: 0xaad6ff, transparent: true, opacity: 0.14,
        blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide
      });
      [[-32, -26], [34, -22], [-28, 30], [30, 28]].forEach(([bx, bz], idx) => {
        const bg = new THREE.ConeGeometry(11.5, 165, 20, 1, true);
        bg.translate(0, 82.5, 0);
        const bm = new THREE.Mesh(bg, beamMat);
        bm.position.set(bx, 1.0, bz);
        bm.lookAt(0, 62, 0);
        bm.rotateX(Math.PI / 2);
        scene.add(bm);
        searchlightBeams.push({ mesh: bm, bx, bz, idx });
      });
      const padFlood = new THREE.SpotLight(0xd8ecff, 3.4, 240, Math.PI / 4, 0.45, 1.2);
      padFlood.position.set(36, 48, 44);
      padFlood.target.position.set(0, 42, 0);
      scene.add(padFlood); scene.add(padFlood.target);""",
        "shot3_night_lights",
    )

    h = replace_exact(
        h,
        """            vec3 zenithCol   = vec3(0.032, 0.055, 0.165); // Deep twilight indigo
            vec3 upperSkyCol = vec3(0.115, 0.118, 0.275); // Dusk violet-blue
            vec3 midRoseCol  = vec3(0.46, 0.21, 0.31);    // Mauve rose twilight
            vec3 coralGlow   = vec3(0.88, 0.36, 0.26);    // Sunset crimson-coral
            vec3 goldHoriz   = vec3(1.00, 0.62, 0.28);    // Molten apricot horizon
            vec3 lowerMist   = vec3(0.24, 0.17, 0.23);    // Warm twilight sea mist""",
        """            vec3 zenithCol   = vec3(0.005, 0.010, 0.028); // Deep Wenchang starry night
            vec3 upperSkyCol = vec3(0.012, 0.024, 0.058); // Midnight sapphire
            vec3 midRoseCol  = vec3(0.022, 0.042, 0.095); // Cool night marine mist
            vec3 coralGlow   = vec3(0.038, 0.068, 0.135); // Distant coastal city glow
            vec3 goldHoriz   = vec3(0.065, 0.095, 0.165); // Silver moonlit sea horizon
            vec3 lowerMist   = vec3(0.015, 0.022, 0.042); // Dark South China Sea night mist""",
        "shot3_night_sky",
    )

    # Fade searchlights out cleanly when climbing to space
    h = replace_exact(
        h,
        "const leoFade = 1.0 - THREE.MathUtils.smoothstep(t, T_LEO - 0.6, T_LEO + 0.2);",
        """const leoFade = 1.0 - THREE.MathUtils.smoothstep(t, T_LEO - 0.6, T_LEO + 0.2);
        const padFade = 1.0 - THREE.MathUtils.smoothstep(t, T_CUT_SKY, T_ONBOARD);
        beamMat.opacity = 0.15 * padFade;
        searchlightBeams.forEach((b) => {
          b.mesh.visible = padFade > 0.02;
          const sw = Math.sin(t * 0.8 + b.idx * 1.7) * 5.0;
          b.mesh.lookAt(sw, 56 + Math.max(0, kin.pos.y * 0.65), sw * 0.5);
          b.mesh.rotateX(Math.PI / 2);
        });""",
        "shot3_searchlight_anim",
    )

    # 3. Update Shot 3 telemetry & captions for Night Crewed Launch + pre-LEO LES jettison
    h = replace_exact(
        h,
        """      function updateUI(t, kin) {
        const mt = t - T_LIFTOFF;
        const sign = mt < 0 ? '-' : '+';
        const absT = Math.abs(mt);
        elClock.textContent = `T${sign}00:${Math.floor(absT).toString().padStart(2, '0')}.${Math.floor((absT % 1) * 10)}`;
        elAlt.textContent = `${kin.altKm.toFixed(2)} km`;
        elVel.textContent = `${kin.velKms.toFixed(2)} km/s`;""",
        """      function formatMissionClock3(sec) {
        const sign = sec < 0 ? '-' : '+';
        const a = Math.abs(sec);
        const mm = Math.floor(a / 60).toString().padStart(2, '0');
        const ss = Math.floor(a % 60).toString().padStart(2, '0');
        return `T${sign}${mm}:${ss}.${Math.floor((a % 1) * 10)}`;
      }
      function updateUI(t, kin) {
        let missionSec = t - T_LIFTOFF;
        let dispAltKm = kin.altKm, dispVelKms = kin.velKms;
        if (t >= T_ONBOARD && t < T_LEO) {
          const u = (t - T_ONBOARD) / (T_LEO - T_ONBOARD);
          missionSec = 155 + u * 60; dispAltKm = 66 + u * 54; dispVelKms = 2.4 + u * 1.9;
        } else if (t >= T_LEO) {
          const u = t - T_LEO;
          missionSec = 520 + u; dispAltKm = 218 + u * 0.6; dispVelKms = 7.84 + u * 0.02;
        }
        elClock.textContent = formatMissionClock3(missionSec);
        elAlt.textContent = `${dispAltKm.toFixed(1)} km`;
        elVel.textContent = `${dispVelKms.toFixed(2)} km/s`;""",
        "shot3_clock",
    )

    # Update Shot 3 caption blocks to match 22s night launch
    m_cap = re.search(r"let titleOpacity = 0;.*?elTitleOverlay\.style\.opacity = titleOpacity\.toFixed\(3\);", h, flags=re.S)
    assert m_cap, "shot3 caption block not found"
    new_cap = """let titleOpacity = 0;
        if (t >= 0.4 && t < 3.4) {
          titleOpacity = Math.sin(((t - 0.4) / 3.0) * Math.PI);
          elBeatTag.textContent = 'WENCHANG NIGHT LAUNCH · CREWED MISSION';
          elBeatText.textContent = '文昌深夜 · 探照灯下“梦舟”三名航天员待发';
          elStage.textContent = 'NIGHT COUNTDOWN';
        } else if (t < T_LIFTOFF) {
          elStage.textContent = '21-ENGINE IGNITION';
        } else if (t < T_CUT_SKY) {
          elStage.textContent = 'NIGHT LIFTOFF';
          if (t > 6.5 && t < 10.2) {
            titleOpacity = Math.sin(((t - 6.5) / 3.7) * Math.PI);
            elBeatTag.textContent = 'CREWED CZ-10 · MENGZHOU SPACECRAFT';
            elBeatText.textContent = '烈焰照亮夜空 · 托举三名航天员出征';
          }
        } else if (t < T_ONBOARD) {
          elStage.textContent = 'MAX-Q';
        } else if (t < T_FAIRING) {
          elStage.textContent = 'BOOSTER SEP';
          if (t > 14.3 && t < 15.9) {
            titleOpacity = Math.sin(((t - 14.3) / 1.6) * Math.PI);
            elBeatTag.textContent = 'T+02:45 // BOOSTER SEPARATION';
            elBeatText.textContent = '助推器分离 · 冲出大气层';
          }
        } else if (t < T_LEO) {
          elStage.textContent = 'LES JETTISON';
          if (t > 16.0 && t < 17.7) {
            titleOpacity = Math.sin(((t - 16.0) / 1.7) * Math.PI);
            elBeatTag.textContent = 'T+03:20 // ESCAPE TOWER SEP';
            elBeatText.textContent = '抛逃逸塔 · 梦舟返回舱显露真容';
          }
        } else {
          elStage.textContent = 'LEO · SOLAR DEPLOY';
          if (t > 18.0 && t < 21.5) {
            titleOpacity = Math.sin(((t - 18.0) / 3.5) * Math.PI);
            elBeatTag.textContent = 'T+08:40 // LEO 220 KM · BOUND FOR THE MOON';
            elBeatText.textContent = '进入近地轨道 · “梦舟”展翼奔赴月球';
          }
        }
        elTitleOverlay.style.opacity = titleOpacity.toFixed(3);"""
    h = h[:m_cap.start()] + new_cap + h[m_cap.end():]

    p.write_text(h, encoding="utf-8")
    print("✓ Upgraded shot3_mengzhou_launch.html (Wenchang Night Crewed Launch, 22.0s)")


def upgrade_shot4():
    p = SHOTS_DIR / "shot4_lunar_orbit_docking.html"
    h = p.read_text(encoding="utf-8")
    h = inject_shared_kit_and_css(h)

    # Replace both Lanyue and Mengzhou with unified SpacecraftKit models + animated petals & soft recoil!
    m = re.search(
        r"// --- A\. LANYUE LUNAR LANDER.*?// Cold-gas RCS thruster puffs on Mengzhou & Lanyue",
        h,
        flags=re.S,
    )
    assert m, "shot4 spacecraft block not found"
    new_sc = """// --- A. UNIFIED CMSA LANYUE LUNAR LANDER (揽月) — Target on left, docking port facing +X ---
      const lanyue = new THREE.Group();
      scene.add(lanyue);
      const lyModel = window.SpacecraftKit.createLanyue(THREE, {
        includePropulsion: true,
        legsDeployed: false,
        solarDeployed: true,
        includeRover: true,
        cabinGlow: true
      });
      const lyBody = new THREE.Group();
      lyBody.rotation.z = -Math.PI / 2; // local +Y (docking port at y=+4.65) faces world +X
      lyModel.position.y = -3.00;       // docking plane lands cleanly at world x = +1.65 relative to lanyue
      lyBody.add(lyModel);
      lanyue.add(lyBody);

      // --- B. UNIFIED CMSA MENGZHOU CREWED SPACECRAFT (梦舟) — Approaching from +X, docking port facing -X ---
      const mengzhou = new THREE.Group();
      scene.add(mengzhou);
      const mzModel = window.SpacecraftKit.createMengzhou(THREE, {
        includeService: true,
        solarDeploy: 1.0,
        cabinGlow: true
      });
      const mzBody = new THREE.Group();
      mzBody.rotation.z = Math.PI / 2; // local +Y (docking port at y=+3.46) faces world -X
      mzModel.position.y = -1.62;      // docking plane lands cleanly at world x = -1.84 relative to mengzhou
      mzBody.add(mzModel);
      mengzhou.add(mzBody);

      // Cold-gas RCS thruster puffs on Mengzhou & Lanyue"""
    h = h[:m.start()] + new_sc + h[m.end():]

    # Add animated capture petals clamping, unified LED color sync, and spring-damped soft-dock recoil!
    h = replace_exact(
        h,
        """        // Docked contact occurs when Lanyue x = -1.66 and Mengzhou x = +1.84 (rings touch cleanly)
        const lyX = -1.66 - gap * 0.35;
        const mzX =  1.84 + gap * 0.65;
        lanyue.position.set(lyX, Math.sin(t * 0.45) * 0.06, 0);
        mengzhou.position.set(mzX, Math.sin(t * 0.45 + (gap > 0 ? 0.6 : 0)) * 0.06, 0);
        // Slight roll alignment before contact
        const rollErr = t < T_CONTACT ? (1.0 - smootherstep(t / (T_CONTACT * 0.85))) * 0.22 : 0.0;
        mengzhou.rotation.x = rollErr;

        // Docking indicator LED color: amber during approach -> emerald green when hard-docked!
        if (t >= T_CONTACT && t < T_UNDOCK) {
          dockLedMat.color.setHex(0x4ade80);
        } else {
          dockLedMat.color.setHex(0xffb84d);
        }""",
        """        // Spring-damped soft-dock mechanical recoil right at T_CONTACT!
        const contactDt = t - T_CONTACT;
        const recoil = (contactDt > 0 && contactDt < 2.2) ? Math.sin(contactDt * 9.5) * Math.exp(-contactDt * 2.4) * 0.14 : 0.0;
        const lyX = -1.66 - gap * 0.35 - recoil * 0.6;
        const mzX =  1.84 + gap * 0.65 + recoil * 0.4;
        lanyue.position.set(lyX, Math.sin(t * 0.45) * 0.06, 0);
        mengzhou.position.set(mzX, Math.sin(t * 0.45 + (gap > 0 ? 0.6 : 0)) * 0.06, 0);
        const rollErr = t < T_CONTACT ? (1.0 - smootherstep(t / (T_CONTACT * 0.85))) * 0.22 : 0.0;
        mengzhou.rotation.x = rollErr;

        // Animate 3 capture petals clamping on hard dock & sync LED indicators
        const clampP = (t >= T_CONTACT && t < T_UNDOCK) ? smootherstep((t - T_CONTACT) / 0.9) : 0.0;
        if (mzModel.userData.setPetalsClamp) mzModel.userData.setPetalsClamp(clampP);
        const ledHex = (t >= T_CONTACT && t < T_UNDOCK) ? 0x4ade80 : 0xffb84d;
        dockLedMat.color.setHex(ledHex);
        if (lyModel.userData.dockLedMat) lyModel.userData.dockLedMat.color.setHex(ledHex);
        if (mzModel.userData.dockLedMat) mzModel.userData.dockLedMat.color.setHex(ledHex);""",
        "shot4_dock_anim",
    )

    p.write_text(h, encoding="utf-8")
    print("✓ Upgraded shot4_lunar_orbit_docking.html (Unified Models + Petals + Soft Recoil)")


def upgrade_shot5():
    p = SHOTS_DIR / "shot5_lunar_descent_landing.html"
    h = p.read_text(encoding="utf-8")
    h = inject_shared_kit_and_css(h)

    # 1. Expand timeline to 6 crisp commercial cuts (incl. mid-descent prop-stage jettison, 3rd orbital crewmember cut, EVA ladder descent!)
    h = replace_exact(
        h,
        """      const DURATION    = 32.0;
      const T_HOVER     = 9.5;   // Begin vertical hover & obstacle avoidance
      const T_FINAL     = 16.5;  // Low-angle surface hero camera for touchdown
      const T_TOUCHDOWN = 22.4;  // Soft touchdown & engine cutoff!
      const T_EVA_CUT   = 24.4;  // Cut to Wangyu astronaut, Five-Star Red Flag & Tansuo lunar rover""",
        """      const DURATION    = 32.0;
      const T_PROP_SEP  = 5.8;   // Mid-descent Propulsion Stage jettison + 4x7500N lander ignition!
      const T_HOVER     = 10.2;  // Hover & LiDAR obstacle avoidance, legs deploy
      const T_FINAL     = 14.5;  // Vertical final descent & regolith dust plume
      const T_TOUCHDOWN = 18.4;  // Soft lunar touchdown & MECO
      const T_ORBIT_CREW= 19.6;  // 2.6s Cutaway to 3rd astronaut waiting aboard Mengzhou in lunar orbit
      const T_LADDER    = 22.2;  // EVA descent down landing-leg ladder onto lunar regolith
      const T_EVA_CUT   = 25.4;  // Hero surface tableau: Wangyu, Five-Star Red Flag, Tansuo rover & Earthrise""",
        "shot5_timeline",
    )

    # 2. Replace ad-hoc Lanyue with unified SpacecraftKit.createLanyue (with separable propStage & 4x7500N plumes!)
    m_ly = re.search(
        r"const lanyue = new THREE\.Group\(\);\s*scene\.add\(lanyue\);.*?const plumeGeo = new THREE\.CylinderGeometry",
        h,
        flags=re.S,
    )
    assert m_ly, "shot5 lanyue block not found"
    new_ly = """const lanyue = new THREE.Group();
      scene.add(lanyue);

      // Unified CMSA Lanyue (Propulsion Stage + 26t Lander with 4x7500N YF-36 engines + integrated EVA ladder)
      const lyModel = window.SpacecraftKit.createLanyue(THREE, {
        includePropulsion: true,
        legsDeployed: false,
        solarDeployed: true,
        includeRover: true,
        cabinGlow: true
      });
      // Offset so deployed footpads (y = -1.65 in local space) rest precisely on y = 0 lunar regolith!
      lyModel.position.y = 1.65;
      lanyue.add(lyModel);

      // Detachable Propulsion Stage (jettisoned mid-descent at T_PROP_SEP!)
      const sepPropGroup = lyModel.userData.propStage;
      const legPivots = lyModel.userData.legPivots;

      // Variable-thrust descent engine plume shader
      const plumeUniforms = { uTime: { value: 0 }, uThrust: { value: 1.0 } };
      const plumeMat = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        uniforms: plumeUniforms,
        vertexShader: `
          varying vec2 vUv; varying vec3 vN; varying vec3 vV;
          void main() {
            vUv = uv;
            float down = 1.0 - uv.y;
            vec3 p = position;
            p.xz *= 1.0 + pow(down, 0.65) * 1.45;
            vec4 wp = modelMatrix * vec4(p, 1.0);
            vN = normalize(mat3(modelMatrix) * normal);
            vV = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform float uTime; uniform float uThrust;
          varying vec2 vUv; varying vec3 vN; varying vec3 vV;
          void main() {
            float down = 1.0 - vUv.y;
            float edge = pow(abs(dot(normalize(vN), normalize(vV))), 1.4);
            float flick = 0.88 + 0.12 * sin(down * 36.0 - uTime * 55.0);
            float fade = pow(1.0 - down, 1.75) * smoothstep(0.0, 0.03, down);
            vec3 col = mix(vec3(1.0, 0.96, 0.86), vec3(0.55, 0.82, 1.0), smoothstep(0.05, 0.45, down));
            col = mix(col, vec3(0.95, 0.68, 0.35), smoothstep(0.45, 0.92, down));
            gl_FragColor = vec4(col * 1.85, clamp(fade * (0.35 + 0.65 * edge) * flick * uThrust * 0.92, 0.0, 1.0));
          }
        `
      });
      // Quad 7500N engine plumes + propulsion stage plume
      const quadPlumes = new THREE.Group();
      for (let i = 0; i < 4; i++) {
        const a = (i * Math.PI) / 2 + Math.PI / 4;
        const qg = new THREE.CylinderGeometry(0.24, 0.78, 9.5, 16, 10, true);
        qg.translate(0, -4.75, 0);
        const qm = new THREE.Mesh(qg, plumeMat);
        qm.position.set(Math.cos(a) * 0.82, 1.35, Math.sin(a) * 0.82);
        quadPlumes.add(qm);
      }
      lanyue.add(quadPlumes);

      const plumeGeo = new THREE.CylinderGeometry"""
    h = h[:m_ly.start()] + new_ly + h[m_ly.end():]

    # Attach main prop plume to sepPropGroup so it detaches cleanly with propulsion stage!
    h = replace_exact(
        h,
        "plumeMesh.position.y = 1.45;\n      lanyue.add(plumeMesh);",
        "plumeMesh.position.y = -3.45;\n      sepPropGroup.add(plumeMesh);",
        "shot5_prop_plume",
    )

    # 3. Replace stick-figure astronaut with full-armed Wangyu astronaut + add Orbital 3rd Crewmember cutaway group!
    m_astro = re.search(
        r"// Astronaut in \"Wangyu\" \(望宇\) White-and-Gold Lunar Spacesuit.*?evaGroup\.add\(astro\);",
        h,
        flags=re.S,
    )
    assert m_astro, "shot5 astronaut block not found"
    new_astro = """// Full-articulated "Wangyu" (望宇) Lunar Spacesuit Astronaut with arms, gloves & geological sampler
      const astro = window.SpacecraftKit.createWangyuAstronaut(THREE, { withSampler: true });
      astro.position.set(4.1, 0, 4.8);
      astro.rotation.y = -0.35;
      evaGroup.add(astro);

      // EVA Ladder-descending astronaut (animated during T_LADDER -> T_EVA_CUT)
      const ladderAstro = window.SpacecraftKit.createWangyuAstronaut(THREE, { withSampler: false });
      ladderAstro.visible = false;
      scene.add(ladderAstro);

      // Cutaway Group: 3rd Astronaut waiting in Lunar Orbit aboard Mengzhou (viewport looking at Moon!)
      const orbitCrewGroup = new THREE.Group();
      orbitCrewGroup.position.set(0, 600, 0); // Isolated high-altitude stage
      orbitCrewGroup.visible = false;
      scene.add(orbitCrewGroup);
      const mzOrbiter = window.SpacecraftKit.createMengzhou(THREE, { includeService: true, solarDeploy: 1.0, cabinGlow: true });
      mzOrbiter.rotation.set(0.18, 0.65, -0.35);
      orbitCrewGroup.add(mzOrbiter);
      const orbMoon = new THREE.Mesh(
        new THREE.SphereGeometry(22, 48, 36),
        new THREE.MeshStandardMaterial({ color: 0x9fa3a8, roughness: 0.92 })
      );
      orbMoon.position.set(-28, -22, -46);
      orbitCrewGroup.add(orbMoon);"""
    h = h[:m_astro.start()] + new_astro + h[m_astro.end():]

    # 4. Update Shot 5 kinematics, propulsion stage jettison, orbital crew cut, ladder descent & captions
    m_upd = re.search(
        r"function updateScene\(t\) \{.*?audio\.update\(t, thrust\);\s*\}",
        h,
        flags=re.S,
    )
    assert m_upd, "shot5 updateScene block not found"
    new_upd = """function updateScene(t) {
        let lx = 0, ly = 0, lz = 0, pitchZ = 0, thrust = 0, vertVel = 0;

        if (t < T_HOVER) {
          const eu = smootherstep(t / T_HOVER);
          lx = THREE.MathUtils.lerp(-92, -9.5, eu);
          ly = THREE.MathUtils.lerp(138, 24.0, eu);
          lz = THREE.MathUtils.lerp(-26, -3.5, eu);
          pitchZ = THREE.MathUtils.lerp(-0.58, -0.08, eu);
          thrust = 0.95;
          vertVel = -THREE.MathUtils.lerp(24.0, 4.2, eu);
        } else if (t < T_FINAL) {
          const u = smootherstep((t - T_HOVER) / (T_FINAL - T_HOVER));
          lx = THREE.MathUtils.lerp(-9.5, 0.0, u);
          ly = THREE.MathUtils.lerp(24.0, 13.5, u);
          lz = THREE.MathUtils.lerp(-3.5, 0.0, u);
          pitchZ = -0.08 * Math.sin(u * Math.PI);
          thrust = 0.72;
          vertVel = -1.6;
        } else if (t < T_TOUCHDOWN) {
          const u = smootherstep((t - T_FINAL) / (T_TOUCHDOWN - T_FINAL));
          lx = 0; lz = 0;
          ly = THREE.MathUtils.lerp(13.5, 0.0, u);
          pitchZ = 0;
          thrust = THREE.MathUtils.lerp(0.68, 0.42, u);
          vertVel = -THREE.MathUtils.lerp(2.2, 0.15, u);
        } else {
          lx = 0; ly = 0; lz = 0; pitchZ = 0; thrust = 0.0; vertVel = 0.0;
        }

        lanyue.position.set(lx, ly, lz);
        lanyue.rotation.set(0, 0, pitchZ);
        lanyue.updateMatrixWorld(true);

        // Mid-descent Propulsion Stage Jettison at T_PROP_SEP!
        const sepDt = Math.max(0, t - T_PROP_SEP);
        if (sepDt > 0) {
          sepPropGroup.position.set(-sepDt * 3.8, -sepDt * 4.5 - sepDt * sepDt * 2.2, sepDt * 1.4);
          sepPropGroup.rotation.set(sepDt * 0.42, sepDt * 0.25, sepDt * 0.35);
          sepPropGroup.visible = sepDt < 5.5;
        } else {
          sepPropGroup.position.set(0, 0, 0);
          sepPropGroup.rotation.set(0, 0, 0);
          sepPropGroup.visible = true;
        }

        // Articulated landing legs unfold right after propulsion stage jettison (t = 7.4s -> 10.2s)
        const legDeploy = smootherstep((t - 7.4) / 2.8);
        if (lyModel.userData.setLegsDeploy) lyModel.userData.setLegsDeploy(legDeploy);

        // Plumes: Propulsion Stage fires before T_PROP_SEP; 4x7500N YF-36 lander engines fire after!
        plumeUniforms.uTime.value = t;
        plumeUniforms.uThrust.value = thrust;
        plumeMesh.visible = (t < T_PROP_SEP && thrust > 0.02);
        quadPlumes.visible = (t >= T_PROP_SEP && thrust > 0.02);
        engGlow.intensity = thrust * 4.5;

        const lidarActive = (t > T_HOVER + 0.3 && t < T_FINAL - 0.2) ? Math.sin(((t - T_HOVER) / (T_FINAL - T_HOVER)) * Math.PI) : 0.0;
        lidarMat.opacity = lidarActive * (0.24 + 0.08 * Math.sin(t * 24));
        lidarMesh.visible = lidarActive > 0.02;

        const altFactor = 1.0 - THREE.MathUtils.smoothstep(ly, 1.5, 30.0);
        const dustInt = thrust > 0.02 ? altFactor * thrust : Math.max(0, 1.0 - (t - T_TOUCHDOWN) / 0.6) * 0.65;
        dustUniforms.uTime.value = t;
        dustUniforms.uIntensity.value = dustInt;
        dustSheet.position.set(lx, 0.22, lz);
        dustSheet.visible = dustInt > 0.01;

        // Mode choreography (6 commercial cuts!)
        let mode = state.cameraMode;
        if (mode === 'auto') {
          if (t < T_PROP_SEP + 2.8) mode = 'braking';
          else if (t < T_FINAL) mode = 'hover';
          else if (t < T_ORBIT_CREW) mode = 'touchdown';
          else if (t < T_LADDER) mode = 'orbitcrew';
          else if (t < T_EVA_CUT) mode = 'ladder';
          else mode = 'eva';
        }

        orbitCrewGroup.visible = (mode === 'orbitcrew');
        ladderAstro.visible = (mode === 'ladder');
        evaGroup.visible = (mode === 'eva');

        // Animate Wangyu astronaut climbing down the front-right landing-leg ladder!
        if (mode === 'ladder') {
          const lp = smootherstep((t - T_LADDER) / (T_EVA_CUT - T_LADDER));
          ladderAstro.position.set(
            THREE.MathUtils.lerp(1.55, 2.75, lp),
            THREE.MathUtils.lerp(2.25, 0.0, lp),
            THREE.MathUtils.lerp(1.55, 2.75, lp)
          );
          ladderAstro.rotation.y = Math.PI * 0.25;
        }

        let fade = 0;
        if (state.cameraMode === 'auto') {
          if (t < 0.65) fade = 1.0 - smootherstep(t / 0.65);
          else if (Math.abs(t - T_ORBIT_CREW) < 0.28) fade = 1.0 - Math.abs(t - T_ORBIT_CREW) / 0.28;
          else if (Math.abs(t - T_LADDER) < 0.28) fade = 1.0 - Math.abs(t - T_LADDER) / 0.28;
          else if (Math.abs(t - T_EVA_CUT) < 0.30) fade = 1.0 - Math.abs(t - T_EVA_CUT) / 0.30;
          else if (t > DURATION - 0.85) fade = smootherstep((t - (DURATION - 0.85)) / 0.85);
        }
        elCutFader.style.opacity = fade.toFixed(3);

        let targetFov = 36;
        if (mode === 'braking') {
          const p = smootherstep(t / (T_PROP_SEP + 2.8));
          _tPos.set(lx + 15 - p * 3, ly + 3.5 - p * 4, lz + 22 - p * 5);
          _tLook.set(lx, ly + 2.5, lz);
          targetFov = 34;
        } else if (mode === 'hover') {
          const p = smootherstep((t - (T_PROP_SEP + 2.8)) / (T_FINAL - (T_PROP_SEP + 2.8)));
          const ang = 0.55 + p * 0.95;
          _tPos.set(lx + Math.cos(ang) * 19, ly + 3.0 - p * 3.5, lz + Math.sin(ang) * 19);
          _tLook.set(lx, ly + 2.5, lz);
          targetFov = 34;
        } else if (mode === 'touchdown') {
          const p = smootherstep((t - T_FINAL) / (T_ORBIT_CREW - T_FINAL));
          _tPos.set(18.5 - p * 2.5, 4.2 + p * 0.4, 20.5 - p * 1.8);
          _tLook.set(0, ly * 0.65 + 2.2, 0);
          targetFov = 38 - p * 3;
        } else if (mode === 'orbitcrew') {
          const p = smootherstep((t - T_ORBIT_CREW) / (T_LADDER - T_ORBIT_CREW));
          mzOrbiter.rotation.y = 0.65 + p * 0.28;
          _tPos.set(5.2 - p * 1.4, 601.4, 8.8 - p * 1.2);
          _tLook.set(-1.5, 599.2, -2.5);
          targetFov = 30;
        } else if (mode === 'ladder') {
          const p = smootherstep((t - T_LADDER) / (T_EVA_CUT - T_LADDER));
          _tPos.set(THREE.MathUtils.lerp(7.2, 8.5, p), THREE.MathUtils.lerp(2.6, 1.8, p), THREE.MathUtils.lerp(6.8, 8.2, p));
          _tLook.set(ladderAstro.position.x, ladderAstro.position.y + 1.0, ladderAstro.position.z);
          targetFov = 30;
        } else if (mode === 'eva') {
          const p = smootherstep((t - T_EVA_CUT) / (DURATION - T_EVA_CUT));
          _tPos.set(THREE.MathUtils.lerp(11.5, 16.8, p), THREE.MathUtils.lerp(2.4, 4.8, p), THREE.MathUtils.lerp(14.5, 23.8, p));
          _tLook.set(THREE.MathUtils.lerp(2.2, 0.5, p), THREE.MathUtils.lerp(2.2, 3.4, p), THREE.MathUtils.lerp(3.0, 1.5, p));
          targetFov = 34;
        } else {
          _tPos.set(
            lx + Math.cos(state.orbitPitch) * Math.cos(state.orbitYaw) * state.orbitDist,
            Math.max(1.2, ly + 3.5 + Math.sin(state.orbitPitch) * state.orbitDist),
            lz + Math.cos(state.orbitPitch) * Math.sin(state.orbitYaw) * state.orbitDist
          );
          _tLook.set(lx, ly + 3.5, lz);
          targetFov = 38;
        }

        if (mode === 'braking' || mode === 'hover' || mode === 'orbit') {
          _anchor.copy(lanyue.position);
        } else {
          _anchor.set(0, 0, 0);
        }
        _relPos.copy(_tPos).sub(_anchor);
        _relLook.copy(_tLook).sub(_anchor);

        const dt = t - camGimbal.lastT;
        const snap = !camGimbal.init || mode !== camGimbal.lastMode || dt < 0 || dt > 0.25;
        if (snap) {
          camGimbal.relPos.copy(_relPos); camGimbal.relLook.copy(_relLook); camGimbal.fov = targetFov; camGimbal.init = true;
        } else {
          const a = 1.0 - Math.exp(-Math.max(dt, 0.008) * 5.2);
          camGimbal.relPos.lerp(_relPos, a); camGimbal.relLook.lerp(_relLook, a);
          camGimbal.fov = THREE.MathUtils.lerp(camGimbal.fov, targetFov, a);
        }
        camGimbal.lastT = t; camGimbal.lastMode = mode;

        camera.fov = camGimbal.fov;
        camera.position.copy(_anchor).add(camGimbal.relPos);
        _finalLook.copy(_anchor).add(camGimbal.relLook);
        camera.lookAt(_finalLook);
        camera.updateProjectionMatrix();

        elAlt.textContent = mode === 'orbitcrew' ? '100.0 km' : `${ly.toFixed(1)} m`;
        elVel.textContent = mode === 'orbitcrew' ? '1.63 km/s' : `${vertVel.toFixed(1)} m/s`;
        if (t < T_PROP_SEP) { elStatus.textContent = 'PROP STAGE BRAKING'; elStatus.className = 'tel-v'; }
        else if (t < T_HOVER) { elStatus.textContent = 'PROP SEP · 4×7500N'; elStatus.className = 'tel-v'; }
        else if (t < T_FINAL) { elStatus.textContent = 'HOVER AVOIDANCE'; elStatus.className = 'tel-v'; }
        else if (t < T_TOUCHDOWN) { elStatus.textContent = 'FINAL DESCENT'; elStatus.className = 'tel-v'; }
        else if (mode === 'orbitcrew') { elStatus.textContent = 'MENGZHOU ORBIT WATCH'; elStatus.className = 'tel-v'; }
        else { elStatus.textContent = 'LUNAR TOUCHDOWN'; elStatus.className = 'tel-v landed'; }

        let op = 0;
        if (t > 0.8 && t < 5.3) {
          op = Math.sin(((t - 0.8) / 4.5) * Math.PI);
          elBeatTag.textContent = 'POWERED DESCENT // LUNAR SOUTH POLE';
          elBeatText.textContent = '动力下降 · 推进舱主发动机减速';
        } else if (t > 5.8 && t < 9.5) {
          op = Math.sin(((t - 5.8) / 3.7) * Math.PI);
          elBeatTag.textContent = 'PROPULSION STAGE JETTISON · 4×7500N YF-36';
          elBeatText.textContent = '抛弃推进舱 · 登月舱四机变推力接力';
        } else if (t > 10.2 && t < 14.2) {
          op = Math.sin(((t - 10.2) / 4.0) * Math.PI);
          elBeatTag.textContent = 'OBSTACLE AVOIDANCE · GEAR DEPLOYED';
          elBeatText.textContent = '着陆腿展开 · 悬停激光避障';
        } else if (t > 15.0 && t < 19.2) {
          op = Math.sin(((t - 15.0) / 4.2) * Math.PI);
          elBeatTag.textContent = 'TOUCHDOWN // ENGINE SHUTDOWN';
          elBeatText.textContent = '月尘飞扬 · “揽月”稳稳落月';
        } else if (t > T_ORBIT_CREW + 0.2 && t < T_LADDER - 0.2) {
          op = Math.sin(((t - (T_ORBIT_CREW + 0.2)) / (T_LADDER - T_ORBIT_CREW - 0.4)) * Math.PI);
          elBeatTag.textContent = 'LUNAR ORBIT · 100 KM ALTITUDE';
          elBeatText.textContent = '环月轨道 · 第三名航天员在“梦舟”值守守望';
        } else if (t > T_LADDER + 0.2 && t < T_EVA_CUT - 0.2) {
          op = Math.sin(((t - (T_LADDER + 0.2)) / (T_EVA_CUT - T_LADDER - 0.4)) * Math.PI);
          elBeatTag.textContent = 'FIRST FOOTSTEP · WANGYU EVA SUIT';
          elBeatText.textContent = '沿登月梯缓步而下 · 中国足迹首印月壤';
        } else if (t > 25.8 && t < 31.4) {
          op = Math.sin(((t - 25.8) / 5.6) * Math.PI);
          elBeatTag.textContent = 'CHINA CREWED LUNAR LANDING · 2030';
          elBeatText.textContent = '五星红旗插上月面 · “望宇”与“探索”巡视';
        }
        elTitle.style.opacity = op.toFixed(3);
        elScrubber.value = t.toFixed(2);
        elTime.textContent = `${t.toFixed(1).padStart(4, '0')} / ${DURATION.toFixed(1)}s`;

        audio.update(t, thrust);
      }"""
    h = h[:m_upd.start()] + new_upd + h[m_upd.end():]

    p.write_text(h, encoding="utf-8")
    print("✓ Upgraded shot5_lunar_descent_landing.html (Prop-Stage Sep + 4x7500N + Orbital Crew + Ladder EVA)")


def upgrade_shot6():
    p = SHOTS_DIR / "shot6_ascent_docking_return.html"
    h = p.read_text(encoding="utf-8")
    h = inject_shared_kit_and_css(h)

    # 1. Act 1: Authentic CMSA intact Lanyue liftoff leaving Tansuo rover, Flag & science instruments behind!
    m_asc = re.search(
        r"// Lanyue Ascent Vehicle \(blasts off vertically from lunar surface!\).*?ascentFlash\.position\.y = 1\.0; ascentCraft\.add\(ascentFlash\);",
        h,
        flags=re.S,
    )
    assert m_asc, "shot6 ascentCraft block not found"
    new_asc = """// Surface items left behind on the Moon: Tansuo rover & lunar science instrument package
      const leftRover = new THREE.Group();
      leftRover.position.set(-5.8, 0, 5.4); leftRover.rotation.y = 0.55;
      const lrCh = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.34, 2.35), goldFoilMat);
      lrCh.position.y = 0.62; leftRover.add(lrCh);
      const lrMast = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.25, 8), whiteHullMat);
      lrMast.position.set(0, 1.25, 0.72); leftRover.add(lrMast);
      [[-0.95, 0.85], [0.95, 0.85], [-0.95, -0.85], [0.95, -0.85]].forEach(([wx, wz]) => {
        const w = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.34, 0.24, 14), darkMetalMat);
        w.rotation.z = Math.PI / 2; w.position.set(wx, 0.34, wz); leftRover.add(w);
      });
      gAscent.add(leftRover);

      const sciPkg = new THREE.Mesh(new THREE.BoxGeometry(0.85, 0.55, 0.85), goldFoilMat);
      sciPkg.position.set(3.4, 0.28, -3.6); gAscent.add(sciPkg);

      // Authentic CMSA Intact Lanyue Lunar Lander (lifts off whole with 4 legs + 4x7500N engines!)
      const ascentCraft = new THREE.Group();
      gAscent.add(ascentCraft);
      const ascLanyue = window.SpacecraftKit.createLanyue(THREE, {
        includePropulsion: false,
        legsDeployed: true,
        solarDeployed: true,
        includeRover: false,
        cabinGlow: true
      });
      ascLanyue.position.y = 1.65;
      ascentCraft.add(ascLanyue);

      const ascentPlumeMat = new THREE.MeshBasicMaterial({ color: 0xffd58a, transparent: true, opacity: 0.92, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
      const ascentPlume = new THREE.Group();
      for (let i = 0; i < 4; i++) {
        const a = (i * Math.PI) / 2 + Math.PI / 4;
        const pm = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.95, 13.5, 16, 1, true), ascentPlumeMat);
        pm.position.set(Math.cos(a) * 0.82, -5.5, Math.sin(a) * 0.82);
        ascentPlume.add(pm);
      }
      ascentCraft.add(ascentPlume);
      const ascentFlash = new THREE.PointLight(0xffcf82, 0.0, 90);
      ascentFlash.position.y = 1.0; ascentCraft.add(ascentFlash);"""
    h = h[:m_asc.start()] + new_asc + h[m_asc.end():]

    # 2. Act 2: Unified Lanyue (no prop stage) & Mengzhou redocking
    m_rd = re.search(
        r"// Lanyue & Mengzhou in Act 2.*?teiPlume\.position\.y = -13\.2; rdm\.add\(teiPlume\);",
        h,
        flags=re.S,
    )
    assert m_rd, "shot6 redock block not found"
    new_rd = """// Unified CMSA Lanyue (lander intact, no prop stage) & Mengzhou in Act 2
      const rdLanyue = new THREE.Group();
      const rdl = new THREE.Group(); rdl.rotation.z = -Math.PI / 2; rdLanyue.add(rdl);
      const rdLyModel = window.SpacecraftKit.createLanyue(THREE, { includePropulsion: false, legsDeployed: true, solarDeployed: true, includeRover: false, cabinGlow: true });
      rdLyModel.position.y = -3.00;
      rdl.add(rdLyModel);
      gRedock.add(rdLanyue);

      const rdMengzhou = new THREE.Group();
      const rdm = new THREE.Group(); rdm.rotation.z = Math.PI / 2; rdMengzhou.add(rdm);
      const rdMzModel = window.SpacecraftKit.createMengzhou(THREE, { includeService: true, solarDeploy: 1.0, cabinGlow: true });
      rdMzModel.position.y = -1.62;
      rdm.add(rdMzModel);
      const teiPlume = new THREE.Mesh(
        new THREE.CylinderGeometry(0.55, 2.4, 16, 24, 1, true),
        new THREE.MeshBasicMaterial({ color: 0x7dd3fc, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide })
      );
      teiPlume.position.y = -13.6; rdm.add(teiPlume);"""
    h = h[:m_rd.start()] + new_rd + h[m_rd.end():]

    # 3. Act 3: Upgrade Reentry Plasma Shader to multi-octave FBM volumetric turbulence + spark wake!
    m_pl = re.search(
        r"// Sculpted hypersonic plasma sheath & glowing ion wake shader.*?plasmaGlow\.position\.set\(0, -1\.2, 0\); rcBody\.add\(plasmaGlow\);",
        h,
        flags=re.S,
    )
    assert m_pl, "shot6 plasma block not found"
    new_pl = """// Volumetric Multi-Octave FBM Hypersonic Plasma Sheath & Spark Wake
      const plasmaUniforms = { uTime: { value: 0 } };
      const plasmaMat = new THREE.ShaderMaterial({
        transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
        uniforms: plasmaUniforms,
        vertexShader: `
          varying vec2 vUv; varying vec3 vN; varying vec3 vV; varying vec3 vLocal;
          void main() {
            vUv = uv; vLocal = position;
            vec4 wp = modelMatrix * vec4(position, 1.0);
            vN = normalize(mat3(modelMatrix) * normal);
            vV = normalize(cameraPosition - wp.xyz);
            gl_Position = projectionMatrix * viewMatrix * wp;
          }
        `,
        fragmentShader: `
          uniform float uTime;
          varying vec2 vUv; varying vec3 vN; varying vec3 vV; varying vec3 vLocal;
          float hash(vec3 p) {
            p = fract(p * 0.3183099 + 0.1);
            p *= 17.0;
            return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
          }
          float noise3(vec3 x) {
            vec3 i = floor(x), f = fract(x);
            f = f * f * (3.0 - 2.0 * f);
            return mix(
              mix(mix(hash(i+vec3(0,0,0)), hash(i+vec3(1,0,0)), f.x),
                  mix(hash(i+vec3(0,1,0)), hash(i+vec3(1,1,0)), f.x), f.y),
              mix(mix(hash(i+vec3(0,0,1)), hash(i+vec3(1,0,1)), f.x),
                  mix(hash(i+vec3(0,1,1)), hash(i+vec3(1,1,1)), f.x), f.y), f.z);
          }
          float fbm3(vec3 p) {
            float v = 0.0, a = 0.52;
            for (int i = 0; i < 4; i++) {
              v += a * noise3(p);
              p = p * 2.15 + vec3(0.0, -uTime * 1.4, 0.0);
              a *= 0.5;
            }
            return v;
          }
          void main() {
            float along = vUv.y;
            float fres = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 0.85);
            vec3 flowP = vec3(vLocal.x * 0.55, vLocal.y * 0.28 - uTime * 9.5, vLocal.z * 0.55);
            float turb = fbm3(flowP);
            float shock = exp(-along * 7.5) * 1.35;
            float fade = smoothstep(0.0, 0.05, along) * pow(1.0 - along, 1.25);
            vec3 col = mix(vec3(1.0, 0.98, 0.90), vec3(1.0, 0.54, 0.14), smoothstep(0.04, 0.36, along));
            col = mix(col, vec3(0.92, 0.24, 0.42), smoothstep(0.36, 0.88, along));
            float alpha = (fade * (0.28 + 0.72 * fres) * (0.45 + 0.85 * turb) + shock * 0.55) * 0.86;
            gl_FragColor = vec4(col * (1.25 + shock * 0.6), clamp(alpha, 0.0, 0.95));
          }
        `
      });
      const plasmaGeo = new THREE.CylinderGeometry(4.6, 2.55, 24, 36, 28, true);
      plasmaGeo.translate(0, 9.8, 0);
      rcBody.add(new THREE.Mesh(plasmaGeo, plasmaMat));

      // Glowing ablative spark stream trailing behind the heatshield
      const sparkCount = 160;
      const sparkPos = new Float32Array(sparkCount * 3);
      for (let i = 0; i < sparkCount; i++) {
        const a = (i * 2.39996) % (Math.PI * 2);
        const r = 1.8 + (i % 11) * 0.28;
        sparkPos[i * 3] = Math.cos(a) * r;
        sparkPos[i * 3 + 1] = 1.0 + (i / sparkCount) * 26.0;
        sparkPos[i * 3 + 2] = Math.sin(a) * r;
      }
      const sparkGeo = new THREE.BufferGeometry();
      sparkGeo.setAttribute('position', new THREE.BufferAttribute(sparkPos, 3));
      const sparkPts = new THREE.Points(sparkGeo, new THREE.PointsMaterial({
        color: 0xffc266, size: 0.24, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false
      }));
      rcBody.add(sparkPts);

      const plasmaGlow = new THREE.PointLight(0xff7a2e, 2.2, 48);
      plasmaGlow.position.set(0, -1.2, 0); rcBody.add(plasmaGlow);"""
    h = h[:m_pl.start()] + new_pl + h[m_pl.end():]

    # 4. Act 4: Replace flat Dongfeng steppe with rolling procedural Gobi terrain + distant ridges + 6 landing airbags!
    m_st = re.search(
        r"const steppe = new THREE\.Mesh\(new THREE\.PlaneGeometry\(4000, 4000\).*?const chCap = new THREE\.Mesh\(new THREE\.CylinderGeometry\(0\.95, 2\.2, 2\.85, 36\), scorchedMat\);\s*chuteStack\.add\(chCap\);",
        h,
        flags=re.S,
    )
    assert m_st, "shot6 steppe/chCap block not found"
    new_st = """// Procedural Dongfeng Gobi/Steppe Rolling Terrain + Distant Mountain Ridges
      const gobiCan = document.createElement('canvas'); gobiCan.width = 512; gobiCan.height = 512;
      const gg = gobiCan.getContext('2d');
      gg.fillStyle = '#7e6547'; gg.fillRect(0, 0, 512, 512);
      for (let i = 0; i < 4200; i++) {
        const x = (i * 97) % 512, y = (i * 193) % 512, r = 2 + (i % 10);
        gg.fillStyle = (i % 3 === 0) ? 'rgba(92,76,52,0.38)' : (i % 3 === 1 ? 'rgba(154,126,90,0.32)' : 'rgba(66,78,52,0.22)');
        gg.beginPath(); gg.arc(x, y, r, 0, Math.PI * 2); gg.fill();
      }
      const gobiTex = new THREE.CanvasTexture(gobiCan);
      gobiTex.wrapS = gobiTex.wrapT = THREE.RepeatWrapping;
      gobiTex.repeat.set(36, 36);
      gobiTex.encoding = THREE.sRGBEncoding;

      const steppeGeo = new THREE.PlaneGeometry(4200, 4200, 96, 96);
      const spAttr = steppeGeo.attributes.position;
      for (let i = 0; i < spAttr.count; i++) {
        const vx = spAttr.getX(i), vy = spAttr.getY(i);
        const dist = Math.hypot(vx, vy);
        const dunes = Math.sin(vx * 0.012) * Math.cos(vy * 0.011) * 4.5 + Math.sin(vx * 0.035 + vy * 0.028) * 1.4;
        const rimMtn = Math.max(0, (dist - 650) / 1400) * (58 + 38 * Math.sin(Math.atan2(vy, vx) * 7.0));
        spAttr.setZ(i, dunes + rimMtn);
      }
      steppeGeo.computeVertexNormals();
      const steppe = new THREE.Mesh(steppeGeo, new THREE.MeshStandardMaterial({ map: gobiTex, roughness: 0.94, metalness: 0.02 }));
      steppe.rotation.x = -Math.PI / 2; steppe.position.y = -48;
      gChute.add(steppe);

      // Unified Mengzhou Return Capsule with 6 inflated landing airbags under 3 red-white main parachutes!
      const chuteStack = new THREE.Group();
      gChute.add(chuteStack);

      const chCap = window.SpacecraftKit.createMengzhou(THREE, {
        includeService: false,
        withAirbags: true,
        cabinGlow: false
      });
      chCap.position.y = -1.45;
      chuteStack.add(chCap);"""
    h = h[:m_st.start()] + new_st + h[m_st.end():]

    p.write_text(h, encoding="utf-8")
    print("✓ Upgraded shot6_ascent_docking_return.html (Intact Liftoff + FBM Plasma + Gobi Terrain + 6 Airbags)")


def update_spec_doc():
    doc_path = REPO / "docs" / "shot1_cz10_launch_spec.md"
    content = """# 镜头 1 导演与工程规格书：长征十号 × 揽月着陆器文昌出征 (`shot1_cz10_launch.html`)

## 1. 规格概览（与当前主线代码完全对齐）
- **文件位置**：`shots/shot1_cz10_launch.html`
- **标准时长**：`33.0s`（全片 7 幕总时长 `201.0s`）
- **画幅与渲染**：默认 `2.39:1` IMAX 宽银幕（支持一键切换 `16:9`），Three.js r128 WebGL + ACES Filmic 色调映射 + 自定义海岸日落 PMREM 环境贴图。
- **航天器资产**：统一调用 `shared/spacecraft_kit.js` 的 CMSA 官方构型“揽月”月面着陆器（推进舱 + 26 吨级登月舱 + 4×7500N YF-36 变推力引擎 + 折叠着陆腿与登月梯 + 探索号月球车挂载位）。

## 2. 六段式电影分镜与飞行时序（修正真实航天顺序）
| 片段 | 影片时间 | 任务时钟 | 摄影机调度与核心事件 |
| --- | --- | --- | --- |
| Cut 1 黄金海岸建立 | `0.0s – 5.8s` | `T-08.2s → T-02.4s` | 文昌南海海岸低空航拍推近，深蓝暮空与暖橙余晖映衬长征十号与勤务塔，液氧排气雾飘散 |
| Cut 2 低仰角点火 | `5.8s – 9.8s` | `T-02.4s → T+01.6s` | `T_IGNITION = 6.2s` 21 台 YF-100K/L 并联点火，千吨级导流槽水雾爆发，`T_LIFTOFF = 8.2s` 拔地而起 |
| Cut 3 侧舷环绕跟拍 | `9.8s – 15.8s` | `T+01.6s → T+07.6s` | 航拍机侧翼大环绕跟拍，三芯并联 2,678 吨推力托举升空 |
| Cut 4 地面长焦仰拍 | `15.8s – 20.4s` | `T+07.6s → T+12.2s` | 地面长焦穿越云层仰拍，进入最大动压（Max-Q）阶段 |
| Cut 5 箭体视角分离 | `20.4s – 26.2s` | `T+02:40 → T+03:45` | `T_STAGING = 21.6s` 助推器分离；**`T_FAIRING = 23.4s`（~115 km）在入轨前抛整流罩**，“揽月”亮相 |
| Cut 6 近地轨道入轨 | `26.2s – 33.0s` | `T+08:45+` | `T_LEO = 26.2s` 进入 220 km 近地轨道（7.85 km/s），真实 4K 地球弧线映衬“揽月”着陆器 |

## 3. 工程接口与离线导出
- 暴露标准确定性帧渲染钩子 `window.__renderFrame(timeSec)`，支持 `scripts/render_mp4.py` 逐帧无抖动离线导出。
- 字幕采用左下角安全区低干扰排版，确保不遮挡中心火箭与航天器主体。
"""
    doc_path.write_text(content, encoding="utf-8")
    print("✓ Updated docs/shot1_cz10_launch_spec.md")


if __name__ == "__main__":
    upgrade_shot1()
    upgrade_shot1_5()
    upgrade_shot2()
    upgrade_shot3()
    upgrade_shot4()
    upgrade_shot5()
    upgrade_shot6()
    update_spec_doc()
    print("\nAll 7 shots + spec doc upgraded successfully!")
