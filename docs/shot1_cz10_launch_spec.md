# Shot 1 Specification: Long March 10 (CZ-10) Wenchang Vertical Launch

## 1. User Request Alignment & Functional Scope
- Build Shot 1 of the China Crewed Lunar Landing cinematic video in Three.js (`shot1_cz10_launch.html`), benchmarked against SpaceX's Starship/Mars cinematic animation style.
- Showcase the first Long March 10 (CZ-10) rocket carrying the Lanyue (揽月) lunar lander launching vertically from Hainan Wenchang Launch Site at dawn, climbing into the upper atmosphere, and performing side-booster separation.
- Interactive Cinema Director Controls:
  - Play / Pause toggle (`Space` shortcut)
  - Restart button (`R` shortcut)
  - Continuous timeline scrubber (`0.0s` to `22.0s`)
  - Camera mode selector: Auto Director (3-beat cinematic choreography), Pad Low-Angle, Coastal Telephoto Tracking, Onboard Booster Cam, and Free Orbit (mouse drag / wheel zoom)
  - Aspect ratio toggle: `2.35:1` Cinema Letterbox vs `16:9` Full Viewport
  - HUD visibility toggle (`H` shortcut) for clean framing review
  - Synthesized Web Audio API launch SFX (ignition roar, low-frequency rumble, LOX venting hiss, countdown tones) with Mute/Unmute toggle (initialized on user gesture)

## 2. Grounded Real-World Data Inventory (Verified from CMSA / Official Media)
- Mission Name: China Crewed Lunar Exploration Program (2030 target, "Two Launches, Lunar Orbit Docking" architecture)
- Launch Vehicle: Long March 10 (CZ-10 / 长征十号)
  - Height: 92.5 m
  - Core & Booster Diameter: 5.0 m (core stage + 2 side boosters)
  - Liftoff Mass: ~2,189 t
  - Liftoff Thrust: ~2,678 t (7 engines per core/booster = 21 engines at liftoff)
  - TLI Payload Capacity: >= 27 t
- Payload (Launch #1): Lanyue (揽月) Lunar Lander (~26 t, propulsion stage + descent/ascent cabin)
- Launch Site: Hainan Wenchang Spacecraft Launch Site (海南文昌航天发射场)

## 3. Timeline Choreography (22.0s Total)
- Beat 1 (0.0s – 6.0s | T-6.0s to T-0.0s): Dawn low-angle crane reveal around the 92.5m CZ-10 on the Wenchang pad; sweeping searchlights; cryogenic LOX mist; umbilical swing arms retract at 3.0s; 21-engine ignition at 4.5s with blinding bloom and billowing flame-trench steam.
- Beat 2 (6.0s – 15.0s | T+0.0s to T+9.0s): Vertical liftoff with physical camera shake; rocket clears the umbilical tower and pitches slightly eastward over the South China Sea; climbs through dawn cloud layer as sky deepens from twilight gold to deep navy.
- Beat 3 (15.0s – 22.0s | T+9.0s to T+16.0s): Cut to Onboard Hull Camera looking aft along the white fuselage toward the curving sunlit Earth and coastline; at 18.5s (T+12.5s), both 5m side boosters ignite separation motors, detach, and tumble gracefully away into the darkening upper atmosphere.

## 4. State Model & Verification Rules
- Single master timeline state (`currentTime`, `duration = 22.0`, `isPlaying`, `cameraMode`, `letterbox`, `hudVisible`, `sfxEnabled`).
- Every UI control mutates state and immediately updates the WebGL scene, HUD telemetry readouts (altitude, velocity, mission phase, T-clock), and active button styling.
- Zero external texture URLs or local file paths; all rocket hull markings, cloud/smoke sprites, and starfields are procedurally generated via HTML5 Canvas and GLSL shaders.
