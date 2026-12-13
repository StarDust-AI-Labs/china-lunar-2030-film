#!/usr/bin/env python3
"""
Apply all 8 Director's Notes (v2):
  1. Sync fixed shared/spacecraft_kit.js (watertight A-frame landing legs) into all 9 shots
  2. Upgrade subtitles across all shots to large, high-end editorial short-video typography
  3. Shot 3: Remove interfering searchlight beams while preserving crisp night launch lighting
  4. Shot 5 (36.0s): Add dedicated Lunar Surface Survey & Rover Science cut (2 astronauts + moving Tansuo rover + spectral scan beam)
  5. Shot 6 (38.0s): Add dedicated Astronaut & Lunar Sample Transfer cut (2 astronauts floating through docking corridor into Mengzhou return capsule)
"""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SHOTS = REPO / "shots"
KIT_JS = (REPO / "shared" / "spacecraft_kit.js").read_text(encoding="utf-8")

KIT_MARKER_START = "/* === SHARED_SPACECRAFT_KIT_START === */"
KIT_MARKER_END = "/* === SHARED_SPACECRAFT_KIT_END === */"

# High-end editorial theatrical subtitles — large, ultra-clear on mobile short-video screens!
NEW_SUBTITLE_CSS = """/* === COMMERCIAL_SUBTITLE_SAFE_ZONE === */
#film-title-overlay, .film-title-overlay {
  left: 50% !important;
  right: auto !important;
  transform: translateX(-50%) !important;
  text-align: center !important;
  bottom: calc(var(--bar-h, 9vh) + 20px) !important;
  width: min(92vw, 980px) !important;
  max-width: min(92vw, 980px) !important;
  padding: 12px 24px 14px !important;
  border-left: none !important;
  border-bottom: 2px solid rgba(243, 202, 130, 0.72) !important;
  background: radial-gradient(ellipse at center, rgba(4, 8, 16, 0.72) 0%, rgba(4, 8, 16, 0.25) 65%, rgba(4, 8, 16, 0.0) 100%) !important;
  border-radius: 6px !important;
}
.film-kicker {
  font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", "PingFang SC", sans-serif !important;
  font-size: clamp(11.5px, 1.28vw, 16px) !important;
  letter-spacing: 0.34em !important;
  color: #f3ca82 !important;
  font-weight: 600 !important;
  margin-bottom: 8px !important;
  text-shadow: 0 2px 14px rgba(0, 0, 0, 0.96) !important;
}
.film-heading {
  font-family: "Songti SC", "Noto Serif SC", "Source Han Serif CN", "STSong", "PingFang SC", serif !important;
  font-size: clamp(23px, 3.1vw, 42px) !important;
  font-weight: 700 !important;
  letter-spacing: 0.14em !important;
  line-height: 1.24 !important;
  color: #ffffff !important;
  text-shadow: 0 4px 24px rgba(0, 0, 0, 0.98), 0 0 18px rgba(0, 0, 0, 0.88) !important;
}
/* === COMMERCIAL_SUBTITLE_SAFE_ZONE_END === */"""


def replace_exact(text: str, old: str, new: str, label: str) -> str:
    if old not in text:
        raise RuntimeError(f"[{label}] Expected block not found:\n{old[:240]}")
    return text.replace(old, new, 1)


def sync_kit_and_subtitles():
    kit_block = f"<script>\n{KIT_MARKER_START}\n{KIT_JS}\n{KIT_MARKER_END}\n</script>"
    for path in sorted(SHOTS.glob("*.html")):
        h = path.read_text(encoding="utf-8")
        # Update shared SpacecraftKit block
        if KIT_MARKER_START in h:
            h = re.sub(
                r"<script>\s*/\* === SHARED_SPACECRAFT_KIT_START === \*/.*?/\* === SHARED_SPACECRAFT_KIT_END === \*/\s*</script>",
                lambda _: kit_block,
                h,
                flags=re.S,
            )
        # Update subtitle CSS on all narrative shots (skip shot0 which has its own hero opener title)
        if path.name != "shot0_cinema_opener.html":
            if "/* === COMMERCIAL_SUBTITLE_SAFE_ZONE === */" in h:
                h = re.sub(
                    r"/\* === COMMERCIAL_SUBTITLE_SAFE_ZONE === \*/.*?/\* === COMMERCIAL_SUBTITLE_SAFE_ZONE_END === \*/",
                    NEW_SUBTITLE_CSS,
                    h,
                    flags=re.S,
                )
            else:
                idx = h.find("</style>")
                if idx != -1:
                    h = h[:idx] + "\n" + NEW_SUBTITLE_CSS + "\n  </style>" + h[idx + len("</style>"):]
        path.write_text(h, encoding="utf-8")
    print("✓ Synced fixed SpacecraftKit (watertight A-frame legs) & large editorial subtitles to all 9 shots")


def fix_shot3_remove_beams():
    p = SHOTS / "shot3_mengzhou_launch.html"
    h = p.read_text(encoding="utf-8")

    # Remove the 4 volumetric searchlight cones (user feedback #4: beams interfere with rocket body)
    old_beams = """      // Wenchang Night Launch Pad Volumetric Searchlights (4 sweeping xenon beams)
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
      });"""
    new_beams = """      // Clean Wenchang Night Pad Floodlighting (no interfering volumetric beams across rocket hull)"""
    h = replace_exact(h, old_beams, new_beams, "shot3_remove_beams")

    old_anim = """        const padFade = 1.0 - THREE.MathUtils.smoothstep(t, T_CUT_SKY, T_ONBOARD);
        beamMat.opacity = 0.15 * padFade;
        searchlightBeams.forEach((b) => {
          b.mesh.visible = padFade > 0.02;
          const sw = Math.sin(t * 0.8 + b.idx * 1.7) * 5.0;
          b.mesh.lookAt(sw, 56 + Math.max(0, kin.pos.y * 0.65), sw * 0.5);
          b.mesh.rotateX(Math.PI / 2);
        });"""
    h = replace_exact(h, old_anim, "        // Clean night lighting (searchlight cones removed)", "shot3_remove_beam_anim")

    # Also update opening caption from "探照灯下" to "星夜之下"
    h = h.replace("文昌深夜 · 探照灯下“梦舟”三名航天员待发", "文昌星夜 · “梦舟”三名航天员整装待发")
    p.write_text(h, encoding="utf-8")
    print("✓ Fixed shot3: removed interfering searchlight beams")


def upgrade_shot5_add_survey():
    p = SHOTS / "shot5_lunar_descent_landing.html"
    h = p.read_text(encoding="utf-8")

    # 1. Extend duration 32.0s -> 36.0s and insert dedicated Lunar Surface Survey cut (25.2s -> 30.6s)
    h = replace_exact(
        h,
        '<span id="time-readout">00.0 / 32.0s</span>',
        '<span id="time-readout">00.0 / 36.0s</span>',
        "shot5_time_label",
    )
    h = h.replace('max="32"', 'max="36"').replace('max="32.0"', 'max="36.0"')

    h = replace_exact(
        h,
        """      const DURATION    = 32.0;
      const T_PROP_SEP  = 5.8;   // Mid-descent Propulsion Stage jettison + 4x7500N lander ignition!
      const T_HOVER     = 10.2;  // Hover & LiDAR obstacle avoidance, legs deploy
      const T_FINAL     = 14.5;  // Vertical final descent & regolith dust plume
      const T_TOUCHDOWN = 18.4;  // Soft lunar touchdown & MECO
      const T_ORBIT_CREW= 19.6;  // 2.6s Cutaway to 3rd astronaut waiting aboard Mengzhou in lunar orbit
      const T_LADDER    = 22.2;  // EVA descent down landing-leg ladder onto lunar regolith
      const T_EVA_CUT   = 25.4;  // Hero surface tableau: Wangyu, Five-Star Red Flag, Tansuo rover & Earthrise""",
        """      const DURATION    = 36.0;
      const T_PROP_SEP  = 5.6;   // Mid-descent Propulsion Stage jettison + 4x7500N lander ignition!
      const T_HOVER     = 9.8;   // Hover & LiDAR obstacle avoidance, legs deploy
      const T_FINAL     = 13.8;  // Vertical final descent & regolith dust plume
      const T_TOUCHDOWN = 17.6;  // Soft lunar touchdown & MECO
      const T_ORBIT_CREW= 18.8;  // Cutaway to 3rd astronaut waiting aboard Mengzhou in lunar orbit
      const T_LADDER    = 21.4;  // EVA descent down landing-leg ladder onto lunar regolith
      const T_SURVEY    = 24.6;  // Dedicated Lunar Surface Survey: 2 astronauts + Tansuo rover + spectral scan!
      const T_EVA_CUT   = 30.2;  // Hero surface tableau: Wangyu, Five-Star Red Flag, Tansuo rover & Earthrise""",
        "shot5_timeline_v2",
    )

    # 2. Add 2nd Wangyu Astronaut, lunar rock outcrop, spectral scan laser & science station to evaGroup!
    h = replace_exact(
        h,
        "evaGroup.add(rover);",
        """evaGroup.add(rover);

      // 2nd Wangyu Astronaut for Lunar Surface Survey & Geological Sampling!
      const astro2 = window.SpacecraftKit.createWangyuAstronaut(THREE, { withSampler: true });
      astro2.position.set(-3.4, 0, 6.2);
      astro2.rotation.y = 0.72;
      evaGroup.add(astro2);

      // Lunar Geological Outcrop & Science Instrument Station for Survey Cut
      const rockOutcrop = new THREE.Mesh(
        new THREE.DodecahedronGeometry(0.95, 1),
        new THREE.MeshStandardMaterial({ color: 0x6f7175, roughness: 0.96, metalness: 0.04 })
      );
      rockOutcrop.scale.set(1.4, 0.72, 1.1);
      rockOutcrop.position.set(-2.2, 0.42, 7.8);
      rockOutcrop.castShadow = true;
      evaGroup.add(rockOutcrop);

      const sciStation = new THREE.Group();
      sciStation.position.set(-4.2, 0, 8.6);
      const sciBase = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.48, 0.72), goldFoilMat);
      sciBase.position.y = 0.24; sciStation.add(sciBase);
      const sciAnt = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 1.35, 8), whiteHullMat);
      sciAnt.position.set(0, 0.92, 0); sciStation.add(sciAnt);
      evaGroup.add(sciStation);

      // Spectral Laser Survey Beam from Tansuo Rover Mast -> Lunar Rock Outcrop
      const scanBeamMat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8, transparent: true, opacity: 0.0,
        blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide
      });
      const scanBeamGeo = new THREE.ConeGeometry(0.85, 4.6, 18, 1, true);
      scanBeamGeo.translate(0, -2.3, 0);
      const scanBeam = new THREE.Mesh(scanBeamGeo, scanBeamMat);
      scanBeam.position.set(0, 1.88, 0.72);
      scanBeam.rotation.x = -1.12;
      rover.add(scanBeam);""",
        "shot5_survey_props",
    )

    # 3. Wire up 'survey' mode choreography, rover motion, laser scan & captions
    h = replace_exact(
        h,
        """        // Mode choreography (6 commercial cuts!)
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
        }""",
        """        // Mode choreography (7 commercial cuts including dedicated Lunar Surface Survey!)
        let mode = state.cameraMode;
        if (mode === 'auto') {
          if (t < T_PROP_SEP + 2.8) mode = 'braking';
          else if (t < T_FINAL) mode = 'hover';
          else if (t < T_ORBIT_CREW) mode = 'touchdown';
          else if (t < T_LADDER) mode = 'orbitcrew';
          else if (t < T_SURVEY) mode = 'ladder';
          else if (t < T_EVA_CUT) mode = 'survey';
          else mode = 'eva';
        }

        orbitCrewGroup.visible = (mode === 'orbitcrew');
        ladderAstro.visible = (mode === 'ladder');
        evaGroup.visible = (mode === 'survey' || mode === 'eva');

        // Animate Wangyu astronaut climbing down the front-right landing-leg ladder!
        if (mode === 'ladder') {
          const lp = smootherstep((t - T_LADDER) / (T_SURVEY - T_LADDER));
          ladderAstro.position.set(
            THREE.MathUtils.lerp(1.65, 2.85, lp),
            THREE.MathUtils.lerp(2.20, 0.0, lp),
            THREE.MathUtils.lerp(1.65, 2.85, lp)
          );
          ladderAstro.rotation.y = Math.PI * 0.25;
        }

        // Animate Tansuo Rover cruising & spectral laser scanning during Survey Cut!
        if (mode === 'survey') {
          const sp = smootherstep((t - T_SURVEY) / (T_EVA_CUT - T_SURVEY));
          rover.position.set(THREE.MathUtils.lerp(-7.2, -5.0, sp), 0, THREE.MathUtils.lerp(4.6, 6.2, sp));
          rover.rotation.y = 0.62 - sp * 0.14;
          scanBeamMat.opacity = 0.26 + 0.14 * Math.sin(t * 16.0);
          scanBeam.rotation.z = Math.sin(t * 2.4) * 0.22;
        } else {
          rover.position.set(-5.8, 0, 5.4);
          rover.rotation.y = 0.55;
          scanBeamMat.opacity = 0.0;
        }

        let fade = 0;
        if (state.cameraMode === 'auto') {
          if (t < 0.65) fade = 1.0 - smootherstep(t / 0.65);
          else if (Math.abs(t - T_ORBIT_CREW) < 0.25) fade = 1.0 - Math.abs(t - T_ORBIT_CREW) / 0.25;
          else if (Math.abs(t - T_LADDER) < 0.25) fade = 1.0 - Math.abs(t - T_LADDER) / 0.25;
          else if (Math.abs(t - T_SURVEY) < 0.25) fade = 1.0 - Math.abs(t - T_SURVEY) / 0.25;
          else if (Math.abs(t - T_EVA_CUT) < 0.28) fade = 1.0 - Math.abs(t - T_EVA_CUT) / 0.28;
          else if (t > DURATION - 0.85) fade = smootherstep((t - (DURATION - 0.85)) / 0.85);
        }""",
        "shot5_mode_survey",
    )

    h = replace_exact(
        h,
        """        } else if (mode === 'ladder') {
          const p = smootherstep((t - T_LADDER) / (T_EVA_CUT - T_LADDER));
          _tPos.set(THREE.MathUtils.lerp(7.2, 8.5, p), THREE.MathUtils.lerp(2.6, 1.8, p), THREE.MathUtils.lerp(6.8, 8.2, p));
          _tLook.set(ladderAstro.position.x, ladderAstro.position.y + 1.0, ladderAstro.position.z);
          targetFov = 30;
        } else if (mode === 'eva') {""",
        """        } else if (mode === 'ladder') {
          const p = smootherstep((t - T_LADDER) / (T_SURVEY - T_LADDER));
          _tPos.set(THREE.MathUtils.lerp(7.2, 8.5, p), THREE.MathUtils.lerp(2.6, 1.8, p), THREE.MathUtils.lerp(6.8, 8.2, p));
          _tLook.set(ladderAstro.position.x, ladderAstro.position.y + 1.0, ladderAstro.position.z);
          targetFov = 30;
        } else if (mode === 'survey') {
          const p = smootherstep((t - T_SURVEY) / (T_EVA_CUT - T_SURVEY));
          _tPos.set(THREE.MathUtils.lerp(-1.2, -9.8, p), THREE.MathUtils.lerp(2.4, 3.2, p), THREE.MathUtils.lerp(13.2, 11.4, p));
          _tLook.set(THREE.MathUtils.lerp(-4.2, -3.4, p), 1.05, THREE.MathUtils.lerp(6.2, 7.0, p));
          targetFov = 32;
        } else if (mode === 'eva') {""",
        "shot5_cam_survey",
    )

    h = replace_exact(
        h,
        """        } else if (t > T_LADDER + 0.2 && t < T_EVA_CUT - 0.2) {
          op = Math.sin(((t - (T_LADDER + 0.2)) / (T_EVA_CUT - T_LADDER - 0.4)) * Math.PI);
          elBeatTag.textContent = 'FIRST FOOTSTEP · WANGYU EVA SUIT';
          elBeatText.textContent = '沿登月梯缓步而下 · 中国足迹首印月壤';
        } else if (t > 25.8 && t < 31.4) {
          op = Math.sin(((t - 25.8) / 5.6) * Math.PI);
          elBeatTag.textContent = 'CHINA CREWED LUNAR LANDING · 2030';
          elBeatText.textContent = '五星红旗插上月面 · “望宇”与“探索”巡视';
        }""",
        """        } else if (t > T_LADDER + 0.2 && t < T_SURVEY - 0.2) {
          op = Math.sin(((t - (T_LADDER + 0.2)) / (T_SURVEY - T_LADDER - 0.4)) * Math.PI);
          elBeatTag.textContent = 'FIRST FOOTSTEP · WANGYU EVA SUIT';
          elBeatText.textContent = '沿登月梯缓步而下 · 中国足迹首印月壤';
        } else if (t > T_SURVEY + 0.2 && t < T_EVA_CUT - 0.2) {
          op = Math.sin(((t - (T_SURVEY + 0.2)) / (T_EVA_CUT - T_SURVEY - 0.4)) * Math.PI);
          elBeatTag.textContent = 'LUNAR GEOLOGICAL SURVEY · TANSUO ROVER';
          elBeatText.textContent = '月面科考勘察 · 驾驶“探索”巡视采样';
        } else if (t > T_EVA_CUT + 0.3 && t < DURATION - 0.6) {
          op = Math.sin(((t - (T_EVA_CUT + 0.3)) / (DURATION - T_EVA_CUT - 0.9)) * Math.PI);
          elBeatTag.textContent = 'CHINA CREWED LUNAR LANDING · 2030';
          elBeatText.textContent = '五星红旗耀映月面 · 蔚蓝地球悬于天际';
        }""",
        "shot5_captions_survey",
    )

    p.write_text(h, encoding="utf-8")
    print("✓ Upgraded shot5: added Lunar Surface Survey & Science cut (36.0s)")


def upgrade_shot6_add_transfer():
    p = SHOTS / "shot6_ascent_docking_return.html"
    h = p.read_text(encoding="utf-8")

    # 1. Extend duration 34.0s -> 38.0s and insert Crew & Lunar Sample Transfer cut!
    h = replace_exact(
        h,
        '<span id="time-readout">00.0 / 34.0s</span>',
        '<span id="time-readout">00.0 / 38.0s</span>',
        "shot6_time_label",
    )
    h = h.replace('max="34"', 'max="38"').replace('max="34.0"', 'max="38.0"')

    h = replace_exact(
        h,
        """      const DURATION   = 34.0;
      const T_REDOCK   = 10.2;  // Cut to Act 2: Lunar Orbit Second Docking & TEI burn
      const T_REENTRY  = 19.6;  // Cut to Act 3: 11.2 km/s Hypersonic Plasma Reentry over real Earth
      const T_CHUTE    = 26.8;  // Cut to Act 4: Triple Red-White Main Parachutes over golden steppe""",
        """      const DURATION   = 38.0;
      const T_REDOCK   = 8.8;   // Cut to Act 2: Lunar Orbit Second Docking
      const T_TRANSFER = 14.6;  // Cut to Act 2.5: Astronauts & Lunar Sample Transfer to Mengzhou Capsule!
      const T_TEI      = 20.4;  // Cut to Act 2.8: Mengzhou TEI Departure Burn
      const T_REENTRY  = 24.4;  // Cut to Act 3: 11.2 km/s Hypersonic Plasma Reentry over real Earth
      const T_CHUTE    = 31.2;  // Cut to Act 4: Triple Red-White Main Parachutes + 6 Airbags over Dongfeng Gobi""",
        "shot6_timeline_v2",
    )

    # 2. Build the Illuminated Pressurized Docking Transfer Corridor Scene (gTransfer)!
    h = replace_exact(
        h,
        "      // =========================================================================\n      // ACT 3 GROUP: 11.2 KM/S HYPERSONIC PLASMA REENTRY OVER REAL EARTH",
        """      // =========================================================================
      // ACT 2.5 GROUP: ASTRONAUTS & LUNAR SAMPLE TRANSFER INTO MENGZHOU CAPSULE
      // =========================================================================
      const gTransfer = new THREE.Group();
      scene.add(gTransfer);

      // Illuminated pressurized cylindrical docking tunnel (Lanyue left -X -> Mengzhou right +X)
      const tunnelMat = new THREE.MeshStandardMaterial({ color: 0xd9e1ec, roughness: 0.45, metalness: 0.3, side: THREE.BackSide });
      const tunnelCyl = new THREE.Mesh(new THREE.CylinderGeometry(2.1, 2.1, 14, 32, 1, true), tunnelMat);
      tunnelCyl.rotation.z = Math.PI / 2;
      gTransfer.add(tunnelCyl);

      // Glowing structural guide ribs & cyan/warm cabin LED rings along corridor
      const ribMat = new THREE.MeshStandardMaterial({ color: 0x2a364a, roughness: 0.35, metalness: 0.72 });
      const ledRingMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8 });
      for (let x = -5.5; x <= 5.5; x += 2.2) {
        const rib = new THREE.Mesh(new THREE.TorusGeometry(2.02, 0.08, 10, 32), ribMat);
        rib.rotation.y = Math.PI / 2; rib.position.x = x; gTransfer.add(rib);
        const led = new THREE.Mesh(new THREE.TorusGeometry(1.94, 0.025, 8, 32), ledRingMat);
        led.rotation.y = Math.PI / 2; led.position.x = x + 0.12; gTransfer.add(led);
      }
      // Mengzhou open hatch bulkhead at right end (+X = +5.6)
      const mzHatchFrame = new THREE.Mesh(new THREE.TorusGeometry(1.32, 0.24, 14, 32), ribMat);
      mzHatchFrame.rotation.y = Math.PI / 2; mzHatchFrame.position.x = 5.6; gTransfer.add(mzHatchFrame);
      const tunnelKey = new THREE.PointLight(0xfff0d6, 2.1, 24);
      tunnelKey.position.set(1.5, 0.8, 1.2); gTransfer.add(tunnelKey);
      const tunnelFill = new THREE.PointLight(0x60a5fa, 1.3, 20);
      tunnelFill.position.set(-3.5, -0.5, 0.5); gTransfer.add(tunnelFill);

      // Returning Astronaut #1 floating horizontally through tunnel carrying Golden Lunar Sample Canister!
      const tfAstro1 = window.SpacecraftKit.createWangyuAstronaut(THREE, { withSampler: false });
      tfAstro1.rotation.set(0, Math.PI / 2, -Math.PI / 2 + 0.12);
      const sampleCanister = new THREE.Mesh(
        new THREE.CylinderGeometry(0.18, 0.18, 0.52, 18),
        new THREE.MeshStandardMaterial({ color: 0xf4c45c, metalness: 0.9, roughness: 0.18, emissive: 0x4a2f00 })
      );
      sampleCanister.position.set(0.18, 1.25, 0.45);
      tfAstro1.add(sampleCanister);
      gTransfer.add(tfAstro1);

      // Returning Astronaut #2 gliding right behind into Mengzhou return capsule
      const tfAstro2 = window.SpacecraftKit.createWangyuAstronaut(THREE, { withSampler: false });
      tfAstro2.rotation.set(0.15, Math.PI / 2, -Math.PI / 2 + 0.08);
      gTransfer.add(tfAstro2);

      // 3rd Orbital Crewmember welcoming them at the Mengzhou capsule hatch (+X = +4.4)
      const tfAstro3 = window.SpacecraftKit.createWangyuAstronaut(THREE, { withSampler: false });
      tfAstro3.position.set(4.5, -0.85, -0.3);
      tfAstro3.rotation.y = -Math.PI / 2;
      gTransfer.add(tfAstro3);

      // =========================================================================
      // ACT 3 GROUP: 11.2 KM/S HYPERSONIC PLASMA REENTRY OVER REAL EARTH""",
        "shot6_transfer_group",
    )

    # 3. Wire up gTransfer visibility, animation, TEI burn & captions in updateScene
    h = replace_exact(
        h,
        """        let mode = state.cameraMode;
        if (mode === 'auto') {
          if (t < T_REDOCK) mode = 'ascent';
          else if (t < T_REENTRY) mode = 'redock';
          else if (t < T_CHUTE) mode = 'reentry';
          else mode = 'chute';
        }

        gAscent.visible  = (mode === 'ascent');
        gRedock.visible  = (mode === 'redock');
        gReentry.visible = (mode === 'reentry');
        gChute.visible   = (mode === 'chute');
        starField.visible = (mode !== 'chute');

        let fade = 0;
        if (state.cameraMode === 'auto') {
          if (t < 0.65) fade = 1.0 - smootherstep(t / 0.65);
          else if (t > T_REDOCK - 0.35 && t < T_REDOCK + 0.35) fade = 1.0 - Math.abs(t - T_REDOCK) / 0.35;
          else if (t > T_REENTRY - 0.35 && t < T_REENTRY + 0.35) fade = 1.0 - Math.abs(t - T_REENTRY) / 0.35;
          else if (t > T_CHUTE - 0.35 && t < T_CHUTE + 0.35) fade = 1.0 - Math.abs(t - T_CHUTE) / 0.35;
          else if (t > DURATION - 1.1) fade = smootherstep((t - (DURATION - 1.1)) / 1.1);
        }""",
        """        let mode = state.cameraMode;
        if (mode === 'auto') {
          if (t < T_REDOCK) mode = 'ascent';
          else if (t < T_TRANSFER) mode = 'redock';
          else if (t < T_TEI) mode = 'transfer';
          else if (t < T_REENTRY) mode = 'tei';
          else if (t < T_CHUTE) mode = 'reentry';
          else mode = 'chute';
        }

        gAscent.visible   = (mode === 'ascent');
        gRedock.visible   = (mode === 'redock' || mode === 'tei');
        gTransfer.visible = (mode === 'transfer');
        gReentry.visible  = (mode === 'reentry');
        gChute.visible    = (mode === 'chute');
        starField.visible = (mode !== 'chute' && mode !== 'transfer');

        let fade = 0;
        if (state.cameraMode === 'auto') {
          if (t < 0.65) fade = 1.0 - smootherstep(t / 0.65);
          else if (Math.abs(t - T_REDOCK) < 0.30) fade = 1.0 - Math.abs(t - T_REDOCK) / 0.30;
          else if (Math.abs(t - T_TRANSFER) < 0.30) fade = 1.0 - Math.abs(t - T_TRANSFER) / 0.30;
          else if (Math.abs(t - T_TEI) < 0.30) fade = 1.0 - Math.abs(t - T_TEI) / 0.30;
          else if (Math.abs(t - T_REENTRY) < 0.30) fade = 1.0 - Math.abs(t - T_REENTRY) / 0.30;
          else if (Math.abs(t - T_CHUTE) < 0.30) fade = 1.0 - Math.abs(t - T_CHUTE) / 0.30;
          else if (t > DURATION - 1.1) fade = smootherstep((t - (DURATION - 1.1)) / 1.1);
        }""",
        "shot6_mode_transfer",
    )

    h = replace_exact(
        h,
        """        } else if (mode === 'redock') {
          const lt = THREE.MathUtils.clamp(t - T_REDOCK, 0, T_REENTRY - T_REDOCK);
          const dur = T_REENTRY - T_REDOCK;
          redockMoon.rotation.y = 1.4 + lt * 0.004;
          // 0-4.2s: Lanyue docks 2nd time with Mengzhou; 4.2-6.2s: transfer; 6.2-9.4s: Mengzhou fires TEI departing Moon!
          let gap = 0, tei = 0, mzShift = 0;
          if (lt < 4.0) {
            gap = THREE.MathUtils.lerp(14.0, 0.0, smootherstep(lt / 4.0));
          } else if (lt < 6.0) {
            gap = 0.0;
          } else {
            const u = smootherstep((lt - 6.0) / (dur - 6.0));
            tei = Math.sin(Math.min(1, u * 1.4) * Math.PI);
            mzShift = u * 26.0;
            gap = mzShift;
          }
          rdLanyue.position.set(-1.66 - (lt < 4.0 ? gap * 0.45 : 0), 0, 0);
          rdMengzhou.position.set(1.84 + (lt < 4.0 ? gap * 0.55 : mzShift), 0, 0);
          teiPlume.material.opacity = tei * 0.9;
          sfxInt = tei * 0.65; sfxFreq = 420;

          const p = smootherstep(lt / dur);
          camera.fov = 32;
          camera.position.set(THREE.MathUtils.lerp(6, 18, p), 5.5 + p * 3.0, THREE.MathUtils.lerp(18, 28, p));
          camera.lookAt(THREE.MathUtils.lerp(0, rdMengzhou.position.x * 0.65, p), -0.8, 0);
          elPhase.textContent = lt < 6.0 ? '2ND ORBIT DOCKING' : 'TRANS-EARTH BURN';
          elVel.textContent = lt < 6.0 ? '1.62 km/s' : `${(1.62 + tei * 1.15).toFixed(2)} km/s`;
        } else if (mode === 'reentry') {""",
        """        } else if (mode === 'redock') {
          const lt = THREE.MathUtils.clamp(t - T_REDOCK, 0, T_TRANSFER - T_REDOCK);
          const dur = T_TRANSFER - T_REDOCK;
          redockMoon.rotation.y = 1.4 + lt * 0.004;
          const gap = lt < 4.2 ? THREE.MathUtils.lerp(13.5, 0.0, smootherstep(lt / 4.2)) : 0.0;
          rdLanyue.position.set(-1.66 - gap * 0.45, 0, 0);
          rdMengzhou.position.set(1.84 + gap * 0.55, 0, 0);
          teiPlume.material.opacity = 0.0;
          sfxInt = 0.15; sfxFreq = 260;

          const p = smootherstep(lt / dur);
          camera.fov = 32;
          camera.position.set(THREE.MathUtils.lerp(8, 2.5, p), 4.8 - p * 1.5, THREE.MathUtils.lerp(19, 13.5, p));
          camera.lookAt(0, -0.4, 0);
          elPhase.textContent = '2ND ORBIT DOCKING';
          elVel.textContent = '1.62 km/s';
        } else if (mode === 'transfer') {
          const lt = THREE.MathUtils.clamp(t - T_TRANSFER, 0, T_TEI - T_TRANSFER);
          const p = smootherstep(lt / (T_TEI - T_TRANSFER));
          // 2 astronauts float smoothly through docking tunnel carrying lunar sample canister into Mengzhou!
          tfAstro1.position.set(THREE.MathUtils.lerp(-2.8, 2.4, p), Math.sin(t * 2.1) * 0.08, 0.15);
          tfAstro2.position.set(THREE.MathUtils.lerp(-5.2, -0.4, p), -0.15 + Math.cos(t * 1.8) * 0.08, -0.25);
          tfAstro3.position.y = -0.85 + Math.sin(t * 1.6) * 0.05;
          sfxInt = 0.12; sfxFreq = 220;

          camera.fov = 44;
          camera.position.set(THREE.MathUtils.lerp(2.6, 3.8, p), 0.35, THREE.MathUtils.lerp(1.35, 1.05, p));
          camera.lookAt(THREE.MathUtils.lerp(-1.2, 2.6, p), 0.05, 0);
          elPhase.textContent = 'CREW & SAMPLE TRANSFER';
          elVel.textContent = '0.00 m/s';
        } else if (mode === 'tei') {
          const lt = THREE.MathUtils.clamp(t - T_TEI, 0, T_REENTRY - T_TEI);
          const u = smootherstep(lt / (T_REENTRY - T_TEI));
          redockMoon.rotation.y = 1.44 + lt * 0.005;
          const tei = Math.sin(Math.min(1, u * 1.35) * Math.PI);
          const mzShift = u * 26.0;
          rdLanyue.position.set(-1.66, 0, 0);
          rdMengzhou.position.set(1.84 + mzShift, 0, 0);
          teiPlume.material.opacity = tei * 0.92;
          sfxInt = tei * 0.72; sfxFreq = 440;

          camera.fov = 32;
          camera.position.set(THREE.MathUtils.lerp(10, 22, u), 5.5 + u * 3.0, THREE.MathUtils.lerp(22, 30, u));
          camera.lookAt(mzShift * 0.65, -0.6, 0);
          elPhase.textContent = 'TRANS-EARTH BURN';
          elVel.textContent = `${(1.62 + tei * 1.18).toFixed(2)} km/s`;
        } else if (mode === 'reentry') {""",
        "shot6_transfer_anim",
    )

    h = replace_exact(
        h,
        """        // Captions
        let op = 0;
        if (t > 1.2 && t < 8.8) {
          op = Math.sin(((t - 1.2) / 7.6) * Math.PI);
          elBeatTag.textContent = 'LUNAR LIFTOFF // ASCENT TO ORBIT';
          elBeatText.textContent = '月面点火起飞 · 重返环月轨道';
        } else if (t > 11.0 && t < 18.5) {
          op = Math.sin(((t - 11.0) / 7.5) * Math.PI);
          elBeatTag.textContent = 'SECOND LUNAR DOCKING & TEI BURN';
          elBeatText.textContent = '环月二次对接 · “梦舟”点火启程归途';
        } else if (t > 20.4 && t < 26.0) {
          op = Math.sin(((t - 20.4) / 5.6) * Math.PI);
          elBeatTag.textContent = 'EARTH ATMOSPHERIC REENTRY // 11.2 KM/S';
          elBeatText.textContent = '跳跃式再入大气层 · 穿越烈焰黑障';
        } else if (t > 27.6 && t < 33.2) {
          op = Math.sin(((t - 27.6) / 5.6) * Math.PI);
          elBeatTag.textContent = 'CHINA 2030 CREWED LUNAR MISSION COMPLETE';
          elBeatText.textContent = '主伞绽放 · 中国航天员凯旋回家';
        }""",
        """        // Captions
        let op = 0;
        if (t > 0.8 && t < T_REDOCK - 0.5) {
          op = Math.sin(((t - 0.8) / (T_REDOCK - 1.3)) * Math.PI);
          elBeatTag.textContent = 'LUNAR LIFTOFF // INTACT LANYUE ASCENT';
          elBeatText.textContent = '“揽月”整舱月面起飞 · 重返环月轨道';
        } else if (t > T_REDOCK + 0.4 && t < T_TRANSFER - 0.4) {
          op = Math.sin(((t - (T_REDOCK + 0.4)) / (T_TRANSFER - T_REDOCK - 0.8)) * Math.PI);
          elBeatTag.textContent = 'SECOND LUNAR ORBIT DOCKING';
          elBeatText.textContent = '环月轨道二次交会对接 · 精准锁紧';
        } else if (t > T_TRANSFER + 0.3 && t < T_TEI - 0.3) {
          op = Math.sin(((t - (T_TRANSFER + 0.3)) / (T_TEI - T_TRANSFER - 0.6)) * Math.PI);
          elBeatTag.textContent = 'CREW & LUNAR SAMPLE TRANSFER';
          elBeatText.textContent = '航天员携珍贵月壤样品 · 穿舱转移至“梦舟”返回舱';
        } else if (t > T_TEI + 0.2 && t < T_REENTRY - 0.3) {
          op = Math.sin(((t - (T_TEI + 0.2)) / (T_REENTRY - T_TEI - 0.5)) * Math.PI);
          elBeatTag.textContent = 'TRANS-EARTH INJECTION BURN';
          elBeatText.textContent = '“梦舟”月地转移点火 · 启程返回地球';
        } else if (t > T_REENTRY + 0.4 && t < T_CHUTE - 0.4) {
          op = Math.sin(((t - (T_REENTRY + 0.4)) / (T_CHUTE - T_REENTRY - 0.8)) * Math.PI);
          elBeatTag.textContent = 'EARTH ATMOSPHERIC REENTRY // 11.2 KM/S';
          elBeatText.textContent = '半弹道跳跃式再入 · 穿越烈焰黑障';
        } else if (t > T_CHUTE + 0.5 && t < DURATION - 0.6) {
          op = Math.sin(((t - (T_CHUTE + 0.5)) / (DURATION - T_CHUTE - 1.1)) * Math.PI);
          elBeatTag.textContent = 'CHINA 2030 CREWED LUNAR MISSION COMPLETE';
          elBeatText.textContent = '三主伞与六气囊绽放 · 中国航天员凯旋回家';
        }""",
        "shot6_captions_v2",
    )

    p.write_text(h, encoding="utf-8")
    print("✓ Upgraded shot6: added Astronaut & Lunar Sample Transfer cut (38.0s)")


if __name__ == "__main__":
    sync_kit_and_subtitles()
    fix_shot3_remove_beams()
    upgrade_shot5_add_survey()
    upgrade_shot6_add_transfer()
    print("\nAll Director's Notes v2 applied cleanly!")
