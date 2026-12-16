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
      piv.rotation.x = legsDeployed ? 0.0 : 0.46;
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
        for (const piv of legPivots) piv.rotation.x = THREE.MathUtils.lerp(0.46, 0.0, p);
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

      const smBody = new THREE.Mesh(new THREE.CylinderGeometry(2.12, 2.12, 3.95, 36), [whiteHullMat, darkMetalMat, darkMetalMat]);
      smBody.position.y = -2.25;
      smBody.castShadow = true; smBody.receiveShadow = true;
      serviceMod.add(smBody);

      const smRadiator = new THREE.Mesh(new THREE.CylinderGeometry(2.15, 2.15, 1.55, 36, 1, true), radiatorMat);
      smRadiator.position.y = -3.15;
      serviceMod.add(smRadiator);

      // Aft titanium structural bulkhead skirt + 4 vernier thruster pods
      const aftBulkhead = new THREE.Mesh(new THREE.CylinderGeometry(2.08, 1.82, 0.34, 36), darkMetalMat);
      aftBulkhead.position.y = -4.34;
      serviceMod.add(aftBulkhead);
      for (let k = 0; k < 4; k++) {
        const ka = k * Math.PI / 2 + Math.PI / 4;
        const vern = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.22, 0.32, 14), darkMetalMat);
        vern.position.set(Math.cos(ka) * 1.38, -4.55, Math.sin(ka) * 1.38);
        serviceMod.add(vern);
      }

      // Main orbital maneuvering engine bell (double-sided niobium-titanium alloy + inner dark throat)
      const smBellMat = darkMetalMat.clone();
      smBellMat.side = THREE.DoubleSide;
      const smEngine = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.94, 1.22, 28, 1, true), smBellMat);
      smEngine.position.y = -4.96;
      serviceMod.add(smEngine);
      const smThroat = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 0.22, 20), new THREE.MeshStandardMaterial({ color: 0x11151d, roughness: 0.4, metalness: 0.9 }));
      smThroat.position.y = -4.42;
      serviceMod.add(smThroat);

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

  function makeSuitChestTexture(THREE) {
    const c = document.createElement('canvas');
    c.width = 512; c.height = 512;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#eef2f7';
    ctx.fillRect(0, 0, 512, 512);
    // Subtle woven fabric grid & seam lines
    ctx.strokeStyle = 'rgba(100,116,139,0.16)';
    ctx.lineWidth = 2;
    for (let y = 0; y < 512; y += 32) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(512, y); ctx.stroke();
    }
    // Wangyu heritage red & gold ribbon accent across upper chest
    ctx.fillStyle = '#c81e24';
    ctx.fillRect(0, 108, 512, 26);
    ctx.fillStyle = '#d9a441';
    ctx.fillRect(0, 134, 512, 8);
    // Five-Star Red Flag patch on left chest
    const fx = 290, fy = 158;
    ctx.fillStyle = '#de2910';
    ctx.fillRect(fx, fy, 74, 48);
    ctx.fillStyle = '#ffde00';
    ctx.beginPath(); ctx.arc(fx + 18, fy + 16, 7, 0, Math.PI * 2); ctx.fill();
    for (let i = 0; i < 4; i++) {
      const a = -0.5 + i * 0.36;
      ctx.beginPath(); ctx.arc(fx + 33 + Math.cos(a) * 9, fy + 16 + Math.sin(a) * 11, 2.2, 0, Math.PI * 2); ctx.fill();
    }
    // Blue CMSA mission emblem on right chest
    ctx.fillStyle = '#1b4f9c';
    ctx.beginPath(); ctx.arc(178, 182, 24, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#f4c45c'; ctx.lineWidth = 3; ctx.stroke();
    const tex = new THREE.CanvasTexture(c);
    tex.encoding = THREE.sRGBEncoding;
    return tex;
  }

  function addBellowsJoint(parent, pos, radius, rings, matA, matB) {
    const g = new THREE.Group();
    g.position.copy(pos);
    for (let i = 0; i < rings; i++) {
      const ring = new THREE.Mesh(
        new THREE.TorusGeometry(radius, 0.016, 8, 16),
        i % 2 === 0 ? matA : matB
      );
      ring.rotation.x = Math.PI / 2;
      ring.position.y = (i - (rings - 1) / 2) * 0.032;
      g.add(ring);
    }
    parent.add(g);
    return g;
  }

  /**
   * 高精度“望宇”月面登月服航天员 (Wangyu EVA Spacesuit v2)
   * 含肩甲/肘膝波纹关节、头盔遮阳罩/双探照灯/金面窗、胸前DCM控制仪、双氧瓶生命保障背包与防滑月面靴
   * 脚底位于 y = 0，总身高约 1.86m
   */
  function createWangyuAstronaut(THREE, opts) {
    opts = opts || {};
    const group = new THREE.Group();
    const suitTex = makeSuitChestTexture(THREE);
    const suitChestMat = new THREE.MeshStandardMaterial({ map: suitTex, roughness: 0.56, metalness: 0.08 });
    const suitMat   = new THREE.MeshStandardMaterial({ color: 0xf0f4f8, roughness: 0.58, metalness: 0.08 });
    const jointMat  = new THREE.MeshStandardMaterial({ color: 0x3b4454, roughness: 0.52, metalness: 0.45 });
    const metalMat  = new THREE.MeshStandardMaterial({ color: 0x9aa6b8, roughness: 0.28, metalness: 0.82 });
    const redMat    = new THREE.MeshStandardMaterial({ color: 0xc81e24, roughness: 0.42, metalness: 0.14 });
    const goldMat   = new THREE.MeshStandardMaterial({ color: 0xdca53e, roughness: 0.22, metalness: 0.88 });
    const darkMat   = new THREE.MeshStandardMaterial({ color: 0x1e242e, roughness: 0.55, metalness: 0.38 });
    const visorMat  = new THREE.MeshStandardMaterial({ color: 0xf4b63d, roughness: 0.06, metalness: 0.96 });
    const lampMat   = new THREE.MeshBasicMaterial({ color: 0xfff8e6 });

    // 1. Sculpted Legs, Knee Bellows & Rounded Treaded Lunar Overboots
    for (const sx of [-0.155, 0.155]) {
      const hip = new THREE.Mesh(new THREE.SphereGeometry(0.115, 14, 12), suitMat);
      hip.position.set(sx, 0.88, 0); group.add(hip);

      const thigh = new THREE.Mesh(new THREE.CylinderGeometry(0.112, 0.098, 0.36, 16), suitMat);
      thigh.position.set(sx, 0.68, 0.01); thigh.castShadow = true; group.add(thigh);
      // Red Wangyu thigh accent ring
      const tBand = new THREE.Mesh(new THREE.CylinderGeometry(0.110, 0.106, 0.035, 16), redMat);
      tBand.position.set(sx, 0.72, 0.01); group.add(tBand);

      addBellowsJoint(group, new THREE.Vector3(sx, 0.49, 0.02), 0.088, 3, jointMat, suitMat);

      const calf = new THREE.Mesh(new THREE.CylinderGeometry(0.096, 0.088, 0.34, 16), suitMat);
      calf.position.set(sx, 0.29, 0.02); calf.castShadow = true; group.add(calf);

      // Rounded lunar overboot with treaded dark sole + toe cap
      const bootUpper = new THREE.Mesh(new THREE.CylinderGeometry(0.088, 0.098, 0.10, 14), suitMat);
      bootUpper.position.set(sx, 0.10, 0.03); group.add(bootUpper);
      const bootToe = new THREE.Mesh(new THREE.SphereGeometry(0.095, 14, 10), suitMat);
      bootToe.scale.set(0.95, 0.65, 1.38); bootToe.position.set(sx, 0.075, 0.09); group.add(bootToe);
      const bootSole = new THREE.Mesh(new THREE.BoxGeometry(0.175, 0.042, 0.29), darkMat);
      bootSole.position.set(sx, 0.021, 0.065); group.add(bootSole);
    }

    // 2. Sculpted Pelvis & Hard Upper Torso (HUT) with Waist Bearing Ring
    const pelvis = new THREE.Mesh(new THREE.SphereGeometry(0.225, 18, 14), suitMat);
    pelvis.scale.set(1.06, 0.72, 0.88); pelvis.position.set(0, 0.90, 0); group.add(pelvis);

    const waistRing = new THREE.Mesh(new THREE.TorusGeometry(0.215, 0.022, 10, 24), metalMat);
    waistRing.rotation.x = Math.PI / 2; waistRing.position.set(0, 0.96, 0); group.add(waistRing);

    const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.255, 0.215, 0.50, 22), suitChestMat);
    torso.position.set(0, 1.21, 0); torso.scale.set(1.04, 1.0, 0.88); torso.castShadow = true; group.add(torso);

    // Rounded upper shoulder yoke
    const yoke = new THREE.Mesh(new THREE.SphereGeometry(0.255, 20, 14), suitMat);
    yoke.scale.set(1.12, 0.45, 0.86); yoke.position.set(0, 1.44, 0); group.add(yoke);

    // Detailed Chest Display & Control Module (DCM) with lit telemetry screen & switches
    const dcm = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.16, 0.11), darkMat);
    dcm.position.set(0, 1.18, 0.225); dcm.rotation.x = -0.15; group.add(dcm);
    const dcmScreen = new THREE.Mesh(new THREE.PlaneGeometry(0.11, 0.07), new THREE.MeshBasicMaterial({ color: 0x38bdf8 }));
    dcmScreen.position.set(-0.03, 0.02, 0.058); dcm.add(dcmScreen);
    const dcmBtn = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.04, 0.02), redMat);
    dcmBtn.position.set(0.06, -0.02, 0.056); dcm.add(dcmBtn);

    // 3. Detailed PLSS Life-Support Backpack (layered housing + twin side O2 tanks + comms antenna)
    const plss = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.56, 0.22), suitMat);
    plss.position.set(0, 1.24, -0.25); plss.castShadow = true; group.add(plss);
    const plssTop = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.10, 0.18), jointMat);
    plssTop.position.set(0, 1.54, -0.24); group.add(plssTop);
    const plssRed = new THREE.Mesh(new THREE.BoxGeometry(0.39, 0.055, 0.23), redMat);
    plssRed.position.set(0, 1.38, -0.25); group.add(plssRed);
    const plssGold = new THREE.Mesh(new THREE.BoxGeometry(0.39, 0.02, 0.23), goldMat);
    plssGold.position.set(0, 1.34, -0.25); group.add(plssGold);
    for (const tx of [-0.21, 0.21]) {
      const tank = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.42, 12), metalMat);
      tank.position.set(tx, 1.20, -0.24); group.add(tank);
    }
    const ant = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.012, 0.42, 6), metalMat);
    ant.position.set(0.14, 1.76, -0.26); group.add(ant);

    // 4. Sculpted Helmet Assembly (neck ring, white sun-visor shell, recessed mirror-gold visor, dual headlamps!)
    const neckRing = new THREE.Mesh(new THREE.TorusGeometry(0.155, 0.024, 10, 24), metalMat);
    neckRing.rotation.x = Math.PI / 2; neckRing.position.set(0, 1.50, 0.01); group.add(neckRing);

    const helmetShell = new THREE.Mesh(new THREE.SphereGeometry(0.205, 24, 18), suitMat);
    helmetShell.position.set(0, 1.66, 0.01); helmetShell.castShadow = true; group.add(helmetShell);

    const visorFrame = new THREE.Mesh(new THREE.TorusGeometry(0.145, 0.018, 10, 24), darkMat);
    visorFrame.position.set(0, 1.66, 0.145); group.add(visorFrame);

    const visor = new THREE.Mesh(
      new THREE.SphereGeometry(0.174, 24, 18, Math.PI * 0.12, Math.PI * 0.76, Math.PI * 0.22, Math.PI * 0.54),
      visorMat
    );
    visor.position.set(0, 1.66, 0.052); group.add(visor);

    // Top camera pod & twin side LED helmet headlamps
    const camPod = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.05, 0.12), darkMat);
    camPod.position.set(0, 1.87, 0.04); group.add(camPod);
    for (const lx of [-0.195, 0.195]) {
      const lampHousing = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 0.07, 10), darkMat);
      lampHousing.rotation.x = Math.PI / 2; lampHousing.position.set(lx, 1.68, 0.06); group.add(lampHousing);
      const lens = new THREE.Mesh(new THREE.CircleGeometry(0.022, 10), lampMat);
      lens.position.set(lx, 1.68, 0.098); group.add(lens);
    }

    // 5. Articulated Multi-Segment Arms with Shoulder Bearings, Elbow Bellows & Sculpted Gloves
    function buildArm(side) {
      const arm = new THREE.Group();
      arm.position.set(side * 0.29, 1.40, 0);
      const shJoint = new THREE.Mesh(new THREE.SphereGeometry(0.092, 14, 12), suitMat);
      arm.add(shJoint);
      const shRing = new THREE.Mesh(new THREE.TorusGeometry(0.088, 0.014, 8, 16), redMat);
      shRing.rotation.y = Math.PI / 2; shRing.position.x = side * 0.02; arm.add(shRing);

      const upper = new THREE.Mesh(new THREE.CylinderGeometry(0.078, 0.068, 0.30, 14), suitMat);
      upper.position.set(side * 0.04, -0.15, 0.04);
      upper.rotation.z = side * 0.24; upper.rotation.x = side > 0 ? -0.45 : -0.32;
      arm.add(upper);

      const elbowPos = new THREE.Vector3(side * 0.08, -0.28, side > 0 ? 0.12 : 0.09);
      addBellowsJoint(arm, elbowPos, 0.064, 3, jointMat, suitMat);

      const fore = new THREE.Mesh(new THREE.CylinderGeometry(0.066, 0.056, 0.28, 14), suitMat);
      fore.position.set(side * 0.10, -0.35, side > 0 ? 0.26 : 0.22);
      fore.rotation.x = side > 0 ? -1.12 : -0.88;
      arm.add(fore);

      const wrist = new THREE.Mesh(new THREE.TorusGeometry(0.056, 0.012, 8, 14), metalMat);
      wrist.position.set(side * 0.11, -0.39, side > 0 ? 0.37 : 0.32);
      arm.add(wrist);

      const glove = new THREE.Mesh(new THREE.SphereGeometry(0.064, 12, 10), darkMat);
      glove.scale.set(0.9, 0.8, 1.25);
      glove.position.set(side * 0.11, -0.40, side > 0 ? 0.42 : 0.37);
      arm.add(glove);
      return arm;
    }

    const leftArm = buildArm(-1);
    const rightArm = buildArm(1);
    group.add(leftArm);
    group.add(rightArm);

    if (opts.withSampler) {
      const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 1.18, 10), metalMat);
      rod.position.set(0.11, -0.64, 0.44);
      rod.rotation.x = 0.16;
      rightArm.add(rod);
      const scoop = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.06, 0.12), goldMat);
      scoop.position.set(0.11, -1.20, 0.54);
      rightArm.add(scoop);
    }

    group.userData = { leftArm, rightArm };
    return group;
  }

  /**
   * 高精度“梦舟”舱内航天服航天员 (Seated / Floating Intravehicular Flight Suit)
   * 含流线型蓝白宇航服、安全带扣具、胸前国旗/任务徽章、铝制颈环、流线型头盔与深色防眩护目镜
   */
  function createCabinAstronaut(THREE, opts) {
    opts = opts || {};
    const seated = opts.seated !== false;
    const group = new THREE.Group();
    const suitTex = makeSuitChestTexture(THREE);
    const chestMat  = new THREE.MeshStandardMaterial({ map: suitTex, roughness: 0.48, metalness: 0.10 });
    const whiteMat  = new THREE.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.48, metalness: 0.08 });
    const blueMat   = new THREE.MeshStandardMaterial({ color: 0x1e40af, roughness: 0.44, metalness: 0.18 });
    const darkMat   = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.52, metalness: 0.42 });
    const metalMat  = new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.25, metalness: 0.85 });
    const visorMat  = new THREE.MeshStandardMaterial({ color: 0x1c2536, roughness: 0.24, metalness: 0.78, envMapIntensity: 1.0 });
    const skinMat   = new THREE.MeshStandardMaterial({ color: 0xd9ad88, roughness: 0.55 });

    // Torso with contoured chest, blue side panels & safety harness straps
    const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.21, 0.60, 22), chestMat);
    torso.scale.set(1.06, 1.0, 0.84);
    torso.position.set(0, 0.82, 0);
    group.add(torso);

    const yoke = new THREE.Mesh(new THREE.SphereGeometry(0.245, 18, 12), whiteMat);
    yoke.scale.set(1.12, 0.42, 0.82); yoke.position.set(0, 1.10, 0); group.add(yoke);

    // Blue harness straps across shoulders & waist buckle
    for (const sx of [-0.12, 0.12]) {
      const strap = new THREE.Mesh(new THREE.BoxGeometry(0.055, 0.54, 0.04), blueMat);
      strap.position.set(sx, 0.84, 0.195);
      group.add(strap);
    }
    const buckle = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.04, 16), metalMat);
    buckle.rotation.x = Math.PI / 2; buckle.position.set(0, 0.62, 0.215); group.add(buckle);

    // Anodized blue neck disconnect ring + sculpted helmet with sleek tinted open visor & face silhouette
    const neckRing = new THREE.Mesh(new THREE.TorusGeometry(0.145, 0.022, 10, 24), blueMat);
    neckRing.rotation.x = Math.PI / 2; neckRing.position.set(0, 1.15, 0.01); group.add(neckRing);

    const headGroup = new THREE.Group();
    headGroup.position.set(0, 1.32, 0.02);
    const helm = new THREE.Mesh(new THREE.SphereGeometry(0.195, 24, 18), whiteMat);
    headGroup.add(helm);
    const helmStripe = new THREE.Mesh(new THREE.BoxGeometry(0.042, 0.22, 0.28), blueMat);
    helmStripe.position.set(0, 0.10, -0.04); headGroup.add(helmStripe);
    const visorRim = new THREE.Mesh(new THREE.TorusGeometry(0.138, 0.018, 12, 28), blueMat);
    visorRim.position.set(0, 0.0, 0.138); headGroup.add(visorRim);
    // Sleek symmetrical tinted reflective aviation visor centered squarely on +Z (phi = PI/2)
    const visor = new THREE.Mesh(
      new THREE.SphereGeometry(0.168, 24, 18, Math.PI * 0.12, Math.PI * 0.76, Math.PI * 0.20, Math.PI * 0.58),
      opts.openVisor ? skinMat : visorMat
    );
    visor.position.set(0, 0.0, 0.052); headGroup.add(visor);
    // Subtle cyan console reflection highlight across visor brow
    const visorGlint = new THREE.Mesh(
      new THREE.SphereGeometry(0.171, 16, 10, Math.PI * 0.28, Math.PI * 0.44, Math.PI * 0.26, Math.PI * 0.16),
      new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.26 })
    );
    visorGlint.position.set(0, 0.0, 0.053); headGroup.add(visorGlint);
    // Ear-cup comms pods on helmet sides
    for (const ex of [-0.195, 0.195]) {
      const ear = new THREE.Mesh(new THREE.CylinderGeometry(0.042, 0.042, 0.04, 12), darkMat);
      ear.rotation.z = Math.PI / 2; ear.position.set(ex, 0.0, 0.0); headGroup.add(ear);
    }
    group.add(headGroup);

    // Legs (seated vs weightless floating)
    for (const lx of [-0.14, 0.14]) {
      const thigh = new THREE.Mesh(new THREE.CylinderGeometry(0.10, 0.09, 0.44, 14), whiteMat);
      const shin  = new THREE.Mesh(new THREE.CylinderGeometry(0.086, 0.078, 0.42, 14), whiteMat);
      const boot  = new THREE.Mesh(new THREE.SphereGeometry(0.085, 12, 10), darkMat);
      boot.scale.set(0.9, 0.65, 1.35);
      if (seated) {
        thigh.rotation.x = Math.PI / 2 - 0.12; thigh.position.set(lx, 0.46, 0.22);
        shin.position.set(lx, 0.20, 0.44);
        boot.position.set(lx, 0.02, 0.50);
      } else {
        thigh.position.set(lx, 0.32, 0);
        shin.position.set(lx, -0.08, 0.03);
        boot.position.set(lx, -0.30, 0.08);
      }
      group.add(thigh, shin, boot);
    }

    // Articulated arms with blue shoulder rings & dark flight gloves
    for (const sx of [-1, 1]) {
      const sh = new THREE.Mesh(new THREE.SphereGeometry(0.082, 12, 10), whiteMat);
      sh.position.set(sx * 0.27, 1.04, 0); group.add(sh);
      const up = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.062, 0.30, 12), whiteMat);
      up.position.set(sx * 0.30, 0.88, 0.08); up.rotation.x = -0.58; up.rotation.z = sx * 0.16; group.add(up);
      const fo = new THREE.Mesh(new THREE.CylinderGeometry(0.060, 0.052, 0.28, 12), whiteMat);
      fo.position.set(sx * 0.28, 0.74, 0.26); fo.rotation.x = -1.18; group.add(fo);
      const gl = new THREE.Mesh(new THREE.SphereGeometry(0.056, 10, 10), darkMat);
      gl.position.set(sx * 0.26, 0.68, 0.40); group.add(gl);
    }

    group.userData = { headGroup };
    return group;
  }


  /**
   * 高精度“探索号”载人月球车 (Tansuo Crewed Lunar Rover)
   * 含金箔热控底盘、4只防尘挡泥板与网状辐条月面轮、双航天员防滚架座椅、高增益抛物面天线与双目导航桅杆
   */
  function createTansuoRover(THREE) {
    const g = new THREE.Group();
    const goldMat   = makeGoldFoilMaterial(THREE);
    const whiteMat  = new THREE.MeshStandardMaterial({ color: 0xe8edf4, roughness: 0.40, metalness: 0.16 });
    const darkMat   = new THREE.MeshStandardMaterial({ color: 0x263040, roughness: 0.48, metalness: 0.72 });
    const metalMat  = new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.28, metalness: 0.85 });
    const redMat    = new THREE.MeshStandardMaterial({ color: 0xc8102e, roughness: 0.42, metalness: 0.15 });
    const solarMat  = makeSolarCellMaterial(THREE);
    const lampMat   = new THREE.MeshBasicMaterial({ color: 0xe0f2fe });

    // Contoured chassis frame + gold MLI thermal battery bay
    const frame = new THREE.Mesh(new THREE.BoxGeometry(1.75, 0.18, 2.55), darkMat);
    frame.position.set(0, 0.62, 0); frame.castShadow = true; g.add(frame);

    const frontBay = new THREE.Mesh(new THREE.BoxGeometry(1.42, 0.42, 0.82), goldMat);
    frontBay.position.set(0, 0.84, 0.82); frontBay.castShadow = true; g.add(frontBay);

    const rearBay = new THREE.Mesh(new THREE.BoxGeometry(1.46, 0.46, 0.74), whiteMat);
    rearBay.position.set(0, 0.86, -0.86); rearBay.castShadow = true; g.add(rearBay);

    // Rear angled solar/thermal radiator panel
    const panel = new THREE.Mesh(new THREE.BoxGeometry(1.36, 0.04, 0.66), solarMat);
    panel.position.set(0, 1.15, -0.88); panel.rotation.x = -0.22; g.add(panel);

    // Red China Aerospace trim stripe on nose
    const trim = new THREE.Mesh(new THREE.BoxGeometry(1.44, 0.06, 0.05), redMat);
    trim.position.set(0, 0.92, 1.24); g.add(trim);

    // 4 spoked lunar wheels with suspension arms & curved dust fenders
    const wheelCoords = [[-0.96, 0.42, 0.92], [0.96, 0.42, 0.92], [-0.96, 0.42, -0.92], [0.96, 0.42, -0.92]];
    for (const [wx, wy, wz] of wheelCoords) {
      const wg = new THREE.Group();
      wg.position.set(wx, wy, wz);
      const tire = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.28, 20), darkMat);
      tire.rotation.z = Math.PI / 2; tire.castShadow = true; wg.add(tire);
      const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.31, 14), metalMat);
      hub.rotation.z = Math.PI / 2; wg.add(hub);
      const rim = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.03, 8, 18), metalMat);
      rim.rotation.y = Math.PI / 2; rim.position.x = wx > 0 ? 0.14 : -0.14; wg.add(rim);
      g.add(wg);

      // Curved dust fender above each wheel
      const fender = new THREE.Mesh(
        new THREE.CylinderGeometry(0.49, 0.49, 0.32, 14, 1, true, -0.65, 1.3),
        whiteMat
      );
      fender.rotation.z = Math.PI / 2;
      fender.position.set(wx, wy + 0.06, wz);
      g.add(fender);

      // Suspension strut
      const strut = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.48, 8), metalMat);
      strut.position.set(wx * 0.78, 0.56, wz);
      strut.rotation.z = wx > 0 ? 0.45 : -0.45;
      g.add(strut);
    }

    // Twin crew seats + tubular roll cage
    for (const sx of [-0.42, 0.42]) {
      const seatBase = new THREE.Mesh(new THREE.BoxGeometry(0.56, 0.10, 0.54), darkMat);
      seatBase.position.set(sx, 0.78, -0.05); g.add(seatBase);
      const seatBack = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.68, 0.09), darkMat);
      seatBack.position.set(sx, 1.12, -0.32); seatBack.rotation.x = -0.14; g.add(seatBack);
    }
    const rollBar = new THREE.Mesh(new THREE.TorusGeometry(0.76, 0.032, 8, 22, Math.PI), metalMat);
    rollBar.position.set(0, 1.12, -0.40); g.add(rollBar);

    // Steering console & twin LED headlamps
    const consolePost = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.04, 0.52, 8), metalMat);
    consolePost.position.set(0, 0.96, 0.36); consolePost.rotation.x = -0.25; g.add(consolePost);
    const dash = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.22, 0.08), darkMat);
    dash.position.set(0, 1.22, 0.28); dash.rotation.x = -0.45; g.add(dash);
    for (const lx of [-0.52, 0.52]) {
      const lamp = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.08, 12), lampMat);
      lamp.rotation.x = Math.PI / 2; lamp.position.set(lx, 0.92, 1.25); g.add(lamp);
    }

    // High-gain parabolic Earth-link dish antenna
    const antMast = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.038, 1.42, 10), metalMat);
    antMast.position.set(-0.56, 1.56, 0.74); g.add(antMast);
    const dishMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, roughness: 0.34, metalness: 0.72, side: THREE.DoubleSide });
    const dish = new THREE.Mesh(
      new THREE.CylinderGeometry(0.42, 0.04, 0.12, 22, 1, true),
      dishMat
    );
    dish.position.set(-0.56, 2.22, 0.74);
    dish.rotation.x = 0.78; dish.rotation.z = -0.32;
    g.add(dish);
    const feedHorn = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.36, 8), goldMat);
    feedHorn.position.set(-0.46, 2.38, 0.92); feedHorn.rotation.x = 0.95; g.add(feedHorn);

    // Stereo panoramic camera mast
    const camMast = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.032, 1.05, 8), metalMat);
    camMast.position.set(0.54, 1.48, 0.84); g.add(camMast);
    const camHead = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.14, 0.16), whiteMat);
    camHead.position.set(0.54, 2.02, 0.84); g.add(camHead);
    for (const ex of [0.46, 0.62]) {
      const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.038, 0.038, 0.06, 10), darkMat);
      lens.rotation.x = Math.PI / 2; lens.position.set(ex, 2.02, 0.93); g.add(lens);
    }

    return g;
  }

  global.SpacecraftKit = {
    makeMarkingCanvas,
    makeGoldFoilMaterial,
    makeSolarCellMaterial,
    createLanyue,
    createMengzhou,
    createWangyuAstronaut,
    createCabinAstronaut,
    createTansuoRover
  };
})(window);
