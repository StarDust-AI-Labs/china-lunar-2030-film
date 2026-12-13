/* ============================================================================
 * 2030 中国载人登月 — 统一航天器与航天员三维资产库 (SpacecraftKit v1.0)
 * ----------------------------------------------------------------------------
 * 依据中国载人航天工程办公室 (CMSA) 官方构型：
 *   1. 揽月月面着陆器 (Lanyue): 推进舱 + 26t 级登月舱（4×7500N YF-36 变推力引擎、
 *      4 条着陆腿含 1 条登月梯、双扇形/圆形太阳翼、探索号月球车挂载位）
 *   2. 梦舟载人飞船 (Mengzhou): 服务舱 + 返回舱（总长 ~8.8m、3 瓣对接捕获机构、
 *      双 4 翼太阳电池阵、6 气囊着陆缓冲系统）
 *   3. 望宇登月服航天员 (Wangyu): 含双臂、手部、采样杆、头盔面窗、生命保障背包与月面靴
 * ============================================================================ */
(function (global) {
  'use strict';

  function makeMarkingCanvas(THREE, title, subtitle, opts) {
    opts = opts || {};
    const w = opts.width || 1024;
    const h = opts.height || 512;
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    const ctx = c.getContext('2d');

    ctx.fillStyle = opts.bg || '#e8ecf2';
    ctx.fillRect(0, 0, w, h);

    // Subtle thermal-blanket panel seams
    ctx.strokeStyle = 'rgba(70,84,105,0.22)';
    ctx.lineWidth = 2;
    for (let x = 0; x < w; x += 128) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
    }
    for (let y = 0; y < h; y += 128) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    }

    // CMSA red & aerospace blue accent stripes
    ctx.fillStyle = '#c82027';
    ctx.fillRect(0, h * 0.16, w, 12);
    ctx.fillStyle = '#1b4f9c';
    ctx.fillRect(0, h * 0.16 + 18, w, 8);

    // Stencil markings on both sides of cylinder wrap
    const drawSide = (cx) => {
      // Miniature Five-Star Red Flag emblem
      ctx.fillStyle = '#d62323';
      ctx.fillRect(cx - 56, h * 0.28, 112, 74);
      ctx.fillStyle = '#ffd73b';
      ctx.beginPath();
      ctx.arc(cx - 34, h * 0.28 + 24, 11, 0, Math.PI * 2);
      ctx.fill();
      for (let i = 0; i < 4; i++) {
        const a = -0.5 + i * 0.38;
        ctx.beginPath();
        ctx.arc(cx - 10 + Math.cos(a) * 14, h * 0.28 + 24 + Math.sin(a) * 18, 3.6, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.fillStyle = '#142033';
      ctx.font = 'bold 42px -apple-system, "PingFang SC", "Noto Sans SC", sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(title || '中国航天 · CMSA', cx, h * 0.57);

      ctx.fillStyle = '#2d405e';
      ctx.font = '600 28px -apple-system, "PingFang SC", "Noto Sans SC", sans-serif';
      ctx.fillText(subtitle || '中国载人航天', cx, h * 0.67);
    };

    drawSide(w * 0.25);
    drawSide(w * 0.75);

    const tex = new THREE.CanvasTexture(c);
    tex.encoding = THREE.sRGBEncoding;
    tex.anisotropy = 4;
    return tex;
  }

  function makeGoldFoilMaterial(THREE) {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#c8963e';
    ctx.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 650; i++) {
      const x = (i * 73) % 256;
      const y = (i * 137) % 256;
      const s = 6 + (i % 14);
      const shade = 155 + ((i * 29) % 85);
      ctx.fillStyle = `rgba(${shade}, ${Math.floor(shade * 0.72)}, ${Math.floor(shade * 0.24)}, 0.42)`;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + s, y + ((i % 7) - 3));
      ctx.lineTo(x + s * 0.4, y + s);
      ctx.closePath();
      ctx.fill();
    }
    const tex = new THREE.CanvasTexture(c);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(3, 2);
    tex.encoding = THREE.sRGBEncoding;
    return new THREE.MeshStandardMaterial({
      map: tex,
      color: 0xf4c45c,
      metalness: 0.84,
      roughness: 0.30
    });
  }

  function makeSolarCellMaterial(THREE) {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#0d1b36';
    ctx.fillRect(0, 0, 256, 256);
    ctx.strokeStyle = 'rgba(130, 185, 255, 0.32)';
    ctx.lineWidth = 2;
    for (let x = 0; x <= 256; x += 32) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 256); ctx.stroke();
    }
    for (let y = 0; y <= 256; y += 16) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(256, y); ctx.stroke();
    }
    const tex = new THREE.CanvasTexture(c);
    tex.encoding = THREE.sRGBEncoding;
    return new THREE.MeshStandardMaterial({
      map: tex,
      color: 0x1e3f78,
      metalness: 0.62,
      roughness: 0.24,
      side: THREE.DoubleSide
    });
  }

  /**
   * 统一构建“揽月”月面着陆器 (CMSA 官方构型：推进舱 + 登月舱)
   * 局部坐标系：
   *   - y = 0: 登月舱底部 4×7500N 发动机喷口参考平面（若展开着陆腿，脚垫位于 y ≈ -1.65）
   *   - 推进舱位于登月舱下方 (y = -2.90 ~ -0.35)，可在动力下降中段独立分离！
   *   - 登月舱顶部对接环位于 y ≈ +4.45
   */
  function createLanyue(THREE, opts) {
    opts = opts || {};
    const includePropulsion = opts.includePropulsion !== false;
    const legsDeployed = !!opts.legsDeployed;
    const solarDeployed = opts.solarDeployed !== false;
    const includeRover = opts.includeRover !== false;

    const root = new THREE.Group();
    const goldMat = makeGoldFoilMaterial(THREE);
    const whiteTex = makeMarkingCanvas(THREE, '中国航天 · CMSA', '揽月 · LANYUE');
    const whiteHullMat = new THREE.MeshStandardMaterial({ map: whiteTex, roughness: 0.36, metalness: 0.14 });
    const plainWhiteMat = new THREE.MeshStandardMaterial({ color: 0xe6ebf2, roughness: 0.38, metalness: 0.15 });
    const darkMetalMat = new THREE.MeshStandardMaterial({ color: 0x262c36, roughness: 0.44, metalness: 0.78 });
    const titaniumMat = new THREE.MeshStandardMaterial({ color: 0x6f7a8a, roughness: 0.35, metalness: 0.80 });
    const solarMat = makeSolarCellMaterial(THREE);
    const windowMat = new THREE.MeshStandardMaterial({
      color: 0x101c2d, emissive: 0xffc67a, emissiveIntensity: opts.cabinGlow ? 1.1 : 0.25,
      roughness: 0.12, metalness: 0.85
    });
    const dockLedMat = new THREE.MeshBasicMaterial({ color: 0xffb84d });

    // 1. 登月舱 (Lunar Lander — lands & lifts off intact with 4 legs + 4×7500N engines)
    const landerGroup = new THREE.Group();
    root.add(landerGroup);

    // Lower octagonal gold-foil propulsion/equipment bay (y = 0.2 ~ 2.0)
    const lowerBay = new THREE.Mesh(new THREE.CylinderGeometry(1.86, 2.02, 1.80, 8), goldMat);
    lowerBay.position.y = 1.10;
    lowerBay.castShadow = true; lowerBay.receiveShadow = true;
    landerGroup.add(lowerBay);

    // Structural separation ring at y = 0.16
    const sepRing = new THREE.Mesh(new THREE.CylinderGeometry(1.96, 1.98, 0.16, 32), darkMetalMat);
    sepRing.position.y = 0.16;
    landerGroup.add(sepRing);

    // 4 × 7500N YF-36 variable-thrust engine bells (authentic CMSA quad-engine layout)
    const nozzles = [];
    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2 + Math.PI / 4;
      const nx = Math.cos(a) * 0.82;
      const nz = Math.sin(a) * 0.82;
      const bell = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.36, 0.62, 20, 1, true), darkMetalMat);
      bell.position.set(nx, -0.20, nz);
      landerGroup.add(bell);
      nozzles.push(bell);
    }

    // Upper pressurized crew cabin (16-sided faceted white hull, y = 2.0 ~ 4.1)
    const crewCabin = new THREE.Mesh(new THREE.CylinderGeometry(1.48, 1.84, 2.10, 16), whiteHullMat);
    crewCabin.position.y = 3.05;
    crewCabin.castShadow = true; crewCabin.receiveShadow = true;
    landerGroup.add(crewCabin);

    // Twin forward-facing angled viewports + EVA front hatch
    for (const sx of [-0.46, 0.46]) {
      const winFrame = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.28, 0.12), darkMetalMat);
      winFrame.position.set(sx, 3.35, 1.56);
      winFrame.rotation.y = sx * 0.35;
      winFrame.rotation.x = -0.18;
      landerGroup.add(winFrame);
      const glass = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.20), windowMat);
      glass.position.set(0, 0, 0.065);
      winFrame.add(glass);
    }
    const evaHatch = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.92, 0.10), plainWhiteMat);
    evaHatch.position.set(0, 2.55, 1.68);
    landerGroup.add(evaHatch);

    // Top dome + docking collar & LED indicator ring (y = 4.10 ~ 4.50)
    const topCap = new THREE.Mesh(new THREE.CylinderGeometry(0.92, 1.48, 0.34, 16), plainWhiteMat);
    topCap.position.y = 4.27;
    landerGroup.add(topCap);

    const dockCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.74, 0.26, 28), darkMetalMat);
    dockCollar.position.y = 4.52;
    landerGroup.add(dockCollar);

    const dockLed = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.032, 10, 32), dockLedMat);
    dockLed.rotation.x = Math.PI / 2;
    dockLed.position.y = 4.65;
    landerGroup.add(dockLed);

    // High-gain Ka-band dish antenna on upper-left shoulder
    const dishMast = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.05, 0.72, 10), titaniumMat);
    dishMast.position.set(-1.18, 4.32, -0.35);
    dishMast.rotation.z = 0.28;
    landerGroup.add(dishMast);
    const dish = new THREE.Mesh(new THREE.CylinderGeometry(0.54, 0.06, 0.18, 20, 1, true), plainWhiteMat);
    dish.position.set(-1.34, 4.68, -0.35);
    dish.rotation.set(0.45, 0.2, 0.55);
    landerGroup.add(dish);

    // Stowed "Tansuo" lunar rover package on rear-left flank
    let roverPack = null;
    if (includeRover) {
      roverPack = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.76, 0.42), goldMat);
      roverPack.position.set(-1.72, 1.15, -0.58);
      roverPack.rotation.y = 0.42;
      landerGroup.add(roverPack);
    }

    // Helper: watertight endpoint-to-endpoint strut builder (guarantees exact mechanical joints!)
    function addStrut(parent, pA, pB, rTop, rBot, mat) {
      const dir = new THREE.Vector3().subVectors(pB, pA);
      const len = dir.length();
      const mesh = new THREE.Mesh(new THREE.CylinderGeometry(rTop, rBot, len, 10), mat);
      mesh.position.copy(pA).addScaledVector(dir, 0.5);
      mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
      mesh.castShadow = true;
      parent.add(mesh);
      return mesh;
    }

    // 4 Authentic Telescoping A-Frame Landing Legs (exact mechanical joints, zero floating pads!)
    // Local +Z of each pivot points radially OUTWARD from lander center!
    const legPivots = [];
    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2 + Math.PI / 4;
      const piv = new THREE.Group();
      piv.position.set(Math.cos(a) * 1.88, 0.95, Math.sin(a) * 1.88);
      piv.rotation.y = Math.PI / 2 - a; // Maps local +Z (0,0,1) -> (cos a, 0, sin a) radially outward!

      // Exact joint coordinates in pivot-local space (when deployed, footpad bottom rests at lander y = -1.65)
      const pHip     = new THREE.Vector3(0,  0.42, 0.02);   // Upper hull hinge
      const pLowerL  = new THREE.Vector3(-0.48, -0.62, -0.04); // Lower left A-frame lug
      const pLowerR  = new THREE.Vector3( 0.48, -0.62, -0.04); // Lower right A-frame lug
      const pKnee    = new THREE.Vector3(0, -1.15, 0.78);   // Telescoping shock-absorber collar
      const pFoot    = new THREE.Vector3(0, -2.52, 1.38);   // Ball-joint ankle above footpad

      // Upper telescoping cylinder (thick gold-wrapped shock housing: pHip -> pKnee)
      addStrut(piv, pHip, pKnee, 0.088, 0.082, goldMat);
      // Lower chrome/titanium piston rod (pKnee -> pFoot)
      addStrut(piv, pKnee, pFoot, 0.056, 0.052, titaniumMat);
      // Twin A-frame diagonal drag braces (pLowerL/R -> pKnee)
      addStrut(piv, pLowerL, pKnee, 0.040, 0.040, darkMetalMat);
      addStrut(piv, pLowerR, pKnee, 0.040, 0.040, darkMetalMat);
      // Secondary lateral stabilizer struts (pLowerL/R -> mid-lower leg)
      const pMidLow = new THREE.Vector3().lerpVectors(pKnee, pFoot, 0.42);
      addStrut(piv, pLowerL, pMidLow, 0.028, 0.028, titaniumMat);
      addStrut(piv, pLowerR, pMidLow, 0.028, 0.028, titaniumMat);

      // Joint clevis collar at knee & ankle ball joint
      const kneeCollar = new THREE.Mesh(new THREE.SphereGeometry(0.105, 12, 10), darkMetalMat);
      kneeCollar.position.copy(pKnee);
      piv.add(kneeCollar);
      const ankleBall = new THREE.Mesh(new THREE.SphereGeometry(0.085, 10, 8), darkMetalMat);
      ankleBall.position.copy(pFoot);
      piv.add(ankleBall);

      // Wide dish-shaped lunar footpad resting flat at y = -2.60 (lander y = 0.95 - 2.60 = -1.65!)
      const footPad = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.56, 0.14, 20), goldMat);
      footPad.position.set(pFoot.x, pFoot.y - 0.06, pFoot.z);
      footPad.castShadow = true;
      piv.add(footPad);

      // Integrated EVA boarding ladder aligned cleanly along leg 0 (pHip -> pFoot, offset slightly +Z)
      if (i === 0) {
        const ladTop = pHip.clone().add(new THREE.Vector3(0, -0.08, 0.16));
        const ladBot = pFoot.clone().add(new THREE.Vector3(0, 0.14, 0.16));
        addStrut(piv, ladTop.clone().add(new THREE.Vector3(-0.20, 0, 0)), ladBot.clone().add(new THREE.Vector3(-0.20, 0, 0)), 0.018, 0.018, plainWhiteMat);
        addStrut(piv, ladTop.clone().add(new THREE.Vector3( 0.20, 0, 0)), ladBot.clone().add(new THREE.Vector3( 0.20, 0, 0)), 0.018, 0.018, plainWhiteMat);
        for (let r = 1; r <= 8; r++) {
          const f = r / 9;
          const rL = new THREE.Vector3().lerpVectors(ladTop, ladBot, f).add(new THREE.Vector3(-0.20, 0, 0));
          const rR = new THREE.Vector3().lerpVectors(ladTop, ladBot, f).add(new THREE.Vector3( 0.20, 0, 0));
          addStrut(piv, rL, rR, 0.014, 0.014, plainWhiteMat);
        }
      }

      // Stowed folds cleanly UPWARD (+0.95 rad around X pulls +Z/-Y up against the hull!)
      piv.rotation.x = legsDeployed ? 0.0 : 0.96;
      landerGroup.add(piv);
      legPivots.push(piv);
    }

    // Twin Circular-Fan Flexible Solar Wings (authentic Lanyue configuration)
    const solarWings = [];
    for (const side of [-1, 1]) {
      const wingRoot = new THREE.Group();
      wingRoot.position.set(side * 1.72, 2.75, 0);
      const boom = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 1.65, 8), titaniumMat);
      boom.rotation.z = Math.PI / 2;
      boom.position.x = side * 0.82;
      wingRoot.add(boom);

      const disc = new THREE.Mesh(new THREE.CircleGeometry(1.42, 24), solarMat);
      disc.position.x = side * 2.18;
      disc.rotation.y = 0.12 * side;
      wingRoot.add(disc);

      const rim = new THREE.Mesh(new THREE.TorusGeometry(1.42, 0.028, 8, 28), titaniumMat);
      rim.position.x = side * 2.18;
      rim.rotation.y = 0.12 * side;
      wingRoot.add(rim);

      wingRoot.scale.setScalar(solarDeployed ? 1.0 : 0.01);
      wingRoot.visible = solarDeployed;
      landerGroup.add(wingRoot);
      solarWings.push(wingRoot);
    }

    // 2. 推进舱 (Propulsion Stage — jettisoned mid-descent!)
    let propStage = null;
    if (includePropulsion) {
      propStage = new THREE.Group();
      root.add(propStage);

      const propCyl = new THREE.Mesh(new THREE.CylinderGeometry(2.14, 2.24, 2.45, 36), whiteHullMat);
      propCyl.position.y = -1.45;
      propCyl.castShadow = true; propCyl.receiveShadow = true;
      propStage.add(propCyl);

      // 4 recessed propellant tanks visible at bottom skirt
      for (let i = 0; i < 4; i++) {
        const a = (i * Math.PI) / 2;
        const tk = new THREE.Mesh(new THREE.SphereGeometry(0.62, 16, 12), goldMat);
        tk.position.set(Math.cos(a) * 1.12, -2.55, Math.sin(a) * 1.12);
        propStage.add(tk);
      }

      // Propulsion stage main engine bell
      const propBell = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.88, 1.05, 28, 1, true), darkMetalMat);
      propBell.position.y = -3.12;
      propStage.add(propBell);
    }

    root.userData = {
      landerGroup,
      propStage,
      legPivots,
      solarWings,
      dockLedMat,
      nozzles,
      roverPack,
      setLegsDeploy(p) {
        for (const piv of legPivots) piv.rotation.x = THREE.MathUtils.lerp(0.96, 0.0, p);
      },
      setSolarDeploy(p) {
        const s = Math.max(0.01, p);
        for (const w of solarWings) {
          w.visible = p > 0.02;
          w.scale.set(s, s, s);
        }
      }
    };
    return root;
  }

  /**
   * 统一构建“梦舟”载人飞船 (CMSA 官方构型：服务舱 + 返回舱，总长 ~8.8m)
   * 局部坐标系：
   *   - 服务舱：y = -4.35 ~ -0.20 (高 4.15m)
   *   - 返回舱：y = -0.20 ~ +3.25 (高 3.45m, 底径 4.44m)
   *   - 顶部异体同构对接机构：y = +3.25 ~ +3.70
   */
  function createMengzhou(THREE, opts) {
    opts = opts || {};
    const includeService = opts.includeService !== false;
    const solarDeploy = opts.solarDeploy !== undefined ? opts.solarDeploy : 1.0;
    const withAirbags = !!opts.withAirbags;

    const root = new THREE.Group();
    const whiteTex = makeMarkingCanvas(THREE, '中国航天 · CMSA', '梦舟 · MENGZHOU');
    const whiteHullMat = new THREE.MeshStandardMaterial({ map: whiteTex, roughness: 0.34, metalness: 0.16 });
    const plainWhiteMat = new THREE.MeshStandardMaterial({ color: 0xe8edf4, roughness: 0.36, metalness: 0.14 });
    const heatshieldMat = new THREE.MeshStandardMaterial({ color: 0x2a2523, roughness: 0.72, metalness: 0.25 });
    const darkMetalMat = new THREE.MeshStandardMaterial({ color: 0x232a35, roughness: 0.42, metalness: 0.78 });
    const radiatorMat = new THREE.MeshStandardMaterial({ color: 0xcfd7e3, roughness: 0.26, metalness: 0.45 });
    const solarMat = makeSolarCellMaterial(THREE);
    const windowMat = new THREE.MeshStandardMaterial({
      color: 0x0e1a2b, emissive: 0xffd08a, emissiveIntensity: opts.cabinGlow ? 1.2 : 0.3,
      roughness: 0.10, metalness: 0.88
    });
    const dockLedMat = new THREE.MeshBasicMaterial({ color: 0xffb84d });

    // 1. 返回舱 (Crewed Reentry Capsule)
    const capsuleGroup = new THREE.Group();
    root.add(capsuleGroup);

    const capsuleBody = new THREE.Mesh(new THREE.CylinderGeometry(0.92, 2.22, 3.25, 36), whiteHullMat);
    capsuleBody.position.y = 1.48;
    capsuleBody.castShadow = true; capsuleBody.receiveShadow = true;
    capsuleGroup.add(capsuleBody);

    // Blunted ablative heatshield base
    const heatshield = new THREE.Mesh(new THREE.SphereGeometry(2.26, 32, 16, 0, Math.PI * 2, Math.PI * 0.72, Math.PI * 0.28), heatshieldMat);
    heatshield.scale.set(1, 0.42, 1);
    heatshield.position.y = 0.35;
    capsuleGroup.add(heatshield);

    // Crew viewports
    for (let i = 0; i < 3; i++) {
      const a = (i - 1) * 0.58;
      const win = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.12, 16), windowMat);
      win.rotation.x = Math.PI / 2 - 0.35;
      win.rotation.z = -a;
      win.position.set(Math.sin(a) * 1.56, 1.78, Math.cos(a) * 1.56);
      capsuleGroup.add(win);
    }

    // Active androgynous docking ring + 3 animated capture petals
    const dockRing = new THREE.Mesh(new THREE.CylinderGeometry(0.76, 0.90, 0.36, 28), darkMetalMat);
    dockRing.position.y = 3.28;
    capsuleGroup.add(dockRing);

    const dockLed = new THREE.Mesh(new THREE.TorusGeometry(0.66, 0.032, 10, 32), dockLedMat);
    dockLed.rotation.x = Math.PI / 2;
    dockLed.position.y = 3.46;
    capsuleGroup.add(dockLed);

    const petals = [];
    for (let i = 0; i < 3; i++) {
      const a = (i * Math.PI * 2) / 3;
      const piv = new THREE.Group();
      piv.position.set(Math.cos(a) * 0.62, 3.45, Math.sin(a) * 0.62);
      piv.rotation.y = -a + Math.PI / 2;
      const petal = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.28, 0.05), plainWhiteMat);
      petal.position.y = 0.14;
      petal.rotation.x = -0.35;
      piv.add(petal);
      capsuleGroup.add(piv);
      petals.push(piv);
    }

    // Optional 6 inflatable landing airbags (for Shot 6 Dongfeng landing!)
    let airbagGroup = null;
    if (withAirbags) {
      airbagGroup = new THREE.Group();
      const bagMat = new THREE.MeshStandardMaterial({ color: 0xd97b38, roughness: 0.78, metalness: 0.05 });
      for (let i = 0; i < 6; i++) {
        const a = (i * Math.PI * 2) / 6;
        const bag = new THREE.Mesh(new THREE.SphereGeometry(0.78, 16, 12), bagMat);
        bag.scale.set(1.05, 0.68, 1.05);
        bag.position.set(Math.cos(a) * 1.32, -0.58, Math.sin(a) * 1.32);
        airbagGroup.add(bag);
      }
      capsuleGroup.add(airbagGroup);
    }

    // 2. 服务舱 (Service Module)
    let serviceMod = null;
    const solarWings = [];
    if (includeService) {
      serviceMod = new THREE.Group();
      root.add(serviceMod);

      const smBody = new THREE.Mesh(new THREE.CylinderGeometry(2.12, 2.12, 3.95, 36), whiteHullMat);
      smBody.position.y = -2.25;
      smBody.castShadow = true; smBody.receiveShadow = true;
      serviceMod.add(smBody);

      const smRadiator = new THREE.Mesh(new THREE.CylinderGeometry(2.15, 2.15, 1.55, 36), radiatorMat);
      smRadiator.position.y = -3.15;
      serviceMod.add(smRadiator);

      // Main orbital maneuvering engine bell
      const smEngine = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.86, 1.05, 24, 1, true), darkMetalMat);
      smEngine.position.y = -4.65;
      serviceMod.add(smEngine);

      // Twin 4-panel solar wings
      for (const side of [-1, 1]) {
        const wing = new THREE.Group();
        wing.position.set(side * 2.15, -2.05, 0);
        const yoke = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.95, 8), darkMetalMat);
        yoke.rotation.z = Math.PI / 2;
        yoke.position.x = side * 0.48;
        wing.add(yoke);

        const panel = new THREE.Mesh(new THREE.BoxGeometry(5.6, 1.55, 0.04), solarMat);
        panel.position.x = side * 3.72;
        wing.add(panel);

        wing.scale.x = Math.max(0.02, solarDeploy);
        wing.visible = solarDeploy > 0.02;
        serviceMod.add(wing);
        solarWings.push(wing);
      }
    }

    root.userData = {
      capsuleGroup,
      serviceMod,
      solarWings,
      petals,
      dockLedMat,
      airbagGroup,
      setSolarDeploy(p) {
        const s = Math.max(0.02, p);
        for (const w of solarWings) {
          w.visible = p > 0.02;
          w.scale.x = s;
        }
      },
      setPetalsClamp(p) {
        for (const piv of petals) piv.children[0].rotation.x = THREE.MathUtils.lerp(-0.38, 0.12, p);
      }
    };
    return root;
  }

  /**
   * 统一构建“望宇”登月服航天员 (含双臂、手部、采样杆、头盔、生命保障背包与月面靴)
   * 脚底位于 y = 0，总身高约 1.85m
   */
  function createWangyuAstronaut(THREE, opts) {
    opts = opts || {};
    const group = new THREE.Group();
    const suitMat = new THREE.MeshStandardMaterial({ color: 0xf1f4f8, roughness: 0.62, metalness: 0.08 });
    const redMat = new THREE.MeshStandardMaterial({ color: 0xc82027, roughness: 0.45, metalness: 0.12 });
    const darkMat = new THREE.MeshStandardMaterial({ color: 0x2b313c, roughness: 0.55, metalness: 0.35 });
    const visorMat = new THREE.MeshStandardMaterial({ color: 0xf5b841, roughness: 0.08, metalness: 0.95 });

    // Legs & ribbed lunar boots
    for (const sx of [-0.15, 0.15]) {
      const thigh = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.095, 0.46, 12), suitMat);
      thigh.position.set(sx, 0.68, 0);
      group.add(thigh);
      const shin = new THREE.Mesh(new THREE.CylinderGeometry(0.092, 0.085, 0.44, 12), suitMat);
      shin.position.set(sx, 0.28, 0.02);
      group.add(shin);
      const boot = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.12, 0.28), darkMat);
      boot.position.set(sx, 0.06, 0.06);
      group.add(boot);
    }

    // Torso with Wangyu red/white heritage accent bands
    const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.21, 0.58, 16), suitMat);
    torso.position.y = 1.16;
    torso.castShadow = true;
    group.add(torso);

    const chestBand = new THREE.Mesh(new THREE.CylinderGeometry(0.245, 0.242, 0.06, 16), redMat);
    chestBand.position.y = 1.28;
    group.add(chestBand);

    const dcu = new THREE.Mesh(new THREE.BoxGeometry(0.20, 0.16, 0.10), darkMat);
    dcu.position.set(0, 1.18, 0.22);
    group.add(dcu);

    // PLSS Backpack
    const plss = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.54, 0.22), suitMat);
    plss.position.set(0, 1.22, -0.24);
    plss.castShadow = true;
    group.add(plss);
    const plssStripe = new THREE.Mesh(new THREE.BoxGeometry(0.37, 0.06, 0.23), redMat);
    plssStripe.position.set(0, 1.38, -0.24);
    group.add(plssStripe);

    // Helmet + gold visor
    const helmet = new THREE.Mesh(new THREE.SphereGeometry(0.20, 18, 16), suitMat);
    helmet.position.set(0, 1.63, 0.02);
    group.add(helmet);
    const visor = new THREE.Mesh(new THREE.SphereGeometry(0.165, 16, 14, -Math.PI * 0.42, Math.PI * 0.84, Math.PI * 0.22, Math.PI * 0.52), visorMat);
    visor.position.set(0, 1.63, 0.075);
    group.add(visor);

    // Articulated Arms + Gloves
    const leftArm = new THREE.Group();
    leftArm.position.set(-0.27, 1.38, 0);
    const lUpper = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.064, 0.34, 10), suitMat);
    lUpper.position.set(-0.04, -0.15, 0.04); lUpper.rotation.z = -0.24; lUpper.rotation.x = -0.35;
    leftArm.add(lUpper);
    const lFore = new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.055, 0.30, 10), suitMat);
    lFore.position.set(-0.08, -0.36, 0.18); lFore.rotation.x = -0.82;
    leftArm.add(lFore);
    const lGlove = new THREE.Mesh(new THREE.SphereGeometry(0.062, 10, 10), darkMat);
    lGlove.position.set(-0.08, -0.46, 0.31);
    leftArm.add(lGlove);
    group.add(leftArm);

    const rightArm = new THREE.Group();
    rightArm.position.set(0.27, 1.38, 0);
    const rUpper = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.064, 0.34, 10), suitMat);
    rUpper.position.set(0.05, -0.14, 0.06); rUpper.rotation.z = 0.28; rUpper.rotation.x = -0.52;
    rightArm.add(rUpper);
    const rFore = new THREE.Mesh(new THREE.CylinderGeometry(0.062, 0.055, 0.30, 10), suitMat);
    rFore.position.set(0.11, -0.28, 0.25); rFore.rotation.x = -1.12;
    rightArm.add(rFore);
    const rGlove = new THREE.Mesh(new THREE.SphereGeometry(0.062, 10, 10), darkMat);
    rGlove.position.set(0.12, -0.32, 0.40);
    rightArm.add(rGlove);
    group.add(rightArm);

    // Optional geological sampling tool in right hand
    if (opts.withSampler) {
      const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, 1.15, 8), darkMat);
      rod.position.set(0.12, -0.58, 0.44);
      rod.rotation.x = 0.18;
      rightArm.add(rod);
    }

    group.userData = { leftArm, rightArm };
    return group;
  }

  global.SpacecraftKit = {
    makeMarkingCanvas,
    makeGoldFoilMaterial,
    makeSolarCellMaterial,
    createLanyue,
    createMengzhou,
    createWangyuAstronaut
  };
})(window);
