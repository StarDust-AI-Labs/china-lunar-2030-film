def polish_html(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        code = f.read()

    # 1. Replace axis-aligned ocean waves with 4 non-orthogonal rotated wave directions (zero grid!)
    old_waves = """            vec2 p = vWorldPos.xz * 0.022;
            float w1 = sin(p.x * 1.2 + uTime * 0.85) * cos(p.y * 1.05 - uTime * 0.62);
            float w2 = sin(p.x * 3.4 - uTime * 1.35 + p.y * 2.6) * 0.36;
            float w3 = cos(p.x * 7.2 + uTime * 1.9 - p.y * 5.8) * 0.14;
            vec3 n = normalize(vec3((w1 + w2 + w3) * 0.052, 1.0, (w1 - w2 + w3) * 0.052));"""

    new_waves = """            vec2 p = vWorldPos.xz * 0.018;
            float a1 = dot(p, vec2(0.94, 0.34)) * 1.4 + uTime * 0.92;
            float a2 = dot(p, vec2(-0.42, 0.91)) * 2.3 - uTime * 1.18;
            float a3 = dot(p, vec2(0.76, -0.65)) * 4.1 + uTime * 1.65;
            float a4 = dot(p, vec2(-0.88, -0.47)) * 7.6 - uTime * 2.10;
            float w1 = sin(a1) * 0.55 + sin(a2) * 0.35;
            float dx = cos(a1) * 0.42 - cos(a2) * 0.28 + cos(a3) * 0.19 - cos(a4) * 0.10;
            float dz = cos(a1) * 0.18 + cos(a2) * 0.44 - cos(a3) * 0.16 - cos(a4) * 0.08;
            vec3 n = normalize(vec3(dx * 0.048, 1.0, dz * 0.048));"""

    assert old_waves in code, f"Missing old_waves in {filepath}"
    code = code.replace(old_waves, new_waves, 1)

    # 2. Replace low-poly ConeGeometry mountains with smooth organic multi-octave Hainan coastal mountain range
    old_mtn_start = "      // Distant Hainan Coastal Mountain Silhouettes (铜鼓岭 & layered twilight ridges along inland/north horizon)"
    old_mtn_end = "      // Main Wenchang Pad 3 concrete apron"
    m1 = code.find(old_mtn_start)
    m2 = code.find(old_mtn_end)
    assert m1 != -1 and m2 != -1, f"Missing mountain block in {filepath}"

    new_mtn = """      // Distant Sculpted Organic Hainan Coastal Mountain Silhouettes (铜鼓岭 & inland ridges, keeping East sea open!)
      function buildCoastalMountainRange(radius, startAng, endAng, segs, maxH, seed, tintHex, mistHex) {
        const geo = new THREE.BufferGeometry();
        const positions = [];
        const uvs = [];
        const indices = [];
        for (let i = 0; i <= segs; i++) {
          const u = i / segs;
          const ang = THREE.MathUtils.lerp(startAng, endAng, u);
          const env = Math.sin(u * Math.PI); // Smoothly tapers to sea level at both ends
          const ridge =
            0.48 * Math.pow(0.5 + 0.5 * Math.sin(u * Math.PI * 5.0 + seed), 1.35) +
            0.28 * (0.5 + 0.5 * Math.sin(u * Math.PI * 11.0 + seed * 2.1)) +
            0.16 * (0.5 + 0.5 * Math.sin(u * Math.PI * 23.0 - seed * 1.4)) +
            0.08 * (0.5 + 0.5 * Math.sin(u * Math.PI * 41.0 + seed * 3.7));
          const h = maxH * env * Math.pow(ridge, 1.15);
          const cx = Math.cos(ang) * radius;
          const cz = Math.sin(ang) * radius;
          positions.push(cx, -14, cz);
          uvs.push(u, 0);
          positions.push(cx, h, cz);
          uvs.push(u, 1);
          if (i < segs) {
            const b = i * 2;
            indices.push(b, b + 1, b + 2, b + 1, b + 3, b + 2);
          }
        }
        geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
        geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
        geo.setIndex(indices);
        const mat = new THREE.ShaderMaterial({
          side: THREE.DoubleSide,
          transparent: true,
          depthWrite: true,
          uniforms: {
            uBaseCol: { value: new THREE.Color(tintHex) },
            uMistCol: { value: new THREE.Color(mistHex) }
          },
          vertexShader: `
            varying vec2 vUv;
            void main() {
              vUv = uv;
              gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
            }
          `,
          fragmentShader: `
            uniform vec3 uBaseCol;
            uniform vec3 uMistCol;
            varying vec2 vUv;
            void main() {
              // Soft twilight atmospheric haze lifting gently from the sea-mist base
              vec3 col = mix(uMistCol, uBaseCol, smoothstep(0.05, 0.85, vUv.y));
              gl_FragColor = vec4(col, 0.96);
            }
          `
        });
        return new THREE.Mesh(geo, mat);
      }
      // Inland mountain range (West / South-West / North-West, keeping open South China Sea sunset completely unobstructed!)
      worldGroup.add(buildCoastalMountainRange(3400, 1.85, 4.45, 180, 195, 1.2, 0x201a30, 0x623b4a));
      worldGroup.add(buildCoastalMountainRange(4350, 1.55, 4.72, 200, 265, 3.8, 0x2f233b, 0x86494c));

      // Main Wenchang Pad 3 concrete apron"""

    code = code[:m1] + new_mtn + code[m2 + len(old_mtn_end):]

    # 3. Replace smooth green blob foliage with jagged dark twilight tropical canopy + iconic Hainan coconut palm silhouettes!
    old_foliage_start = "      const palmCount = 460;"
    old_foliage_end = "      worldGroup.add(shrubInst);"
    f1 = code.find(old_foliage_start)
    f2 = code.find(old_foliage_end)
    assert f1 != -1 and f2 != -1, f"Missing foliage block in {filepath}"

    new_foliage = """      const palmCount = 460;
      // Organic jagged botanical canopy geometry (zero smooth clay spheres!)
      const clusterGeo = new THREE.IcosahedronGeometry(3.4, 2);
      const cPos = clusterGeo.attributes.position;
      for (let vi = 0; vi < cPos.count; vi++) {
        const vx = cPos.getX(vi), vy = cPos.getY(vi), vz = cPos.getZ(vi);
        const n = 0.72 + 0.38 * Math.sin(vx * 2.1 + vz * 1.7) * Math.cos(vy * 2.6 - vx * 1.3)
                       + 0.16 * Math.sin(vx * 4.7 - vy * 3.9 + vz * 4.1);
        cPos.setXYZ(vi, vx * n, vy * (vy > 0 ? n * 0.92 : 0.65), vz * n);
      }
      clusterGeo.computeVertexNormals();

      const darkCanopyMat = new THREE.MeshStandardMaterial({ color: 0x0d1b12, roughness: 1.0, metalness: 0.0, envMapIntensity: 0.08 });
      const midCanopyMat  = new THREE.MeshStandardMaterial({ color: 0x152719, roughness: 0.98, metalness: 0.0, envMapIntensity: 0.10 });

      const canopyInst = new THREE.InstancedMesh(clusterGeo, darkCanopyMat, palmCount);
      const shrubInst  = new THREE.InstancedMesh(clusterGeo, midCanopyMat, palmCount);

      // Iconic slender Hainan Coconut Palm silhouettes rising gracefully above the coastal scrub
      const coconutCount = 130;
      const trunkGeo = new THREE.CylinderGeometry(0.14, 0.34, 9.5, 5);
      trunkGeo.translate(0, 4.75, 0);
      const trunkMat = new THREE.MeshStandardMaterial({ color: 0x1e1814, roughness: 0.98, metalness: 0.0, envMapIntensity: 0.06 });
      const frondGeo = new THREE.ConeGeometry(3.8, 1.8, 7);
      const frondMat = new THREE.MeshStandardMaterial({ color: 0x102216, roughness: 0.98, metalness: 0.0, envMapIntensity: 0.08 });
      const trunkInst = new THREE.InstancedMesh(trunkGeo, trunkMat, coconutCount);
      const frondInst = new THREE.InstancedMesh(frondGeo, frondMat, coconutCount);

      const cDummy = new THREE.Object3D();
      const sDummy = new THREE.Object3D();
      let placed = 0;
      let palmsPlaced = 0;
      for (let i = 0; i < 1400 && placed < palmCount; i++) {
        // Dense overlapping treeline bands framing the coastal horizon outside 215m safety perimeter
        const tBand = (i / 1400) * Math.PI * 2;
        const jitter = ((i * 73.13) % 1.0);
        const rad = 215 + jitter * jitter * 340;
        const px = -110 + Math.cos(tBand * 7.0 + jitter * 1.2) * rad;
        const pz = 50 + Math.sin(tBand * 7.0 + jitter * 1.2) * rad;
        if (Math.hypot(px, pz) < 208) continue;
        if (px > 140 && pz < 110) continue; // Keep South China Sea coastline open on the east

        const sx = 2.1 + ((i * 0.618) % 2.2);
        const sy = 0.80 + ((i * 0.382) % 0.85); // Realistic 4-8m coastal canopy vs 88.8m CZ-10 rocket!
        const sz = 2.1 + ((i * 0.414) % 2.2);
        cDummy.position.set(px, sy * 1.8 - 1.3, pz);
        cDummy.rotation.set(0.1 * (i % 3), i * 1.37, 0.08 * (i % 2));
        cDummy.scale.set(sx, sy, sz);
        cDummy.updateMatrix();
        canopyInst.setMatrixAt(placed, cDummy.matrix);

        // Overlapping secondary crown tuft so the treeline reads as a seamless organic coastal forest
        sDummy.position.set(px + Math.cos(i) * 4.8, sy * 2.2 - 0.8, pz + Math.sin(i) * 4.8);
        sDummy.rotation.set(0.05, i * 2.1, 0.05);
        sDummy.scale.set(sx * 0.78, sy * 1.05, sz * 0.78);
        sDummy.updateMatrix();
        shrubInst.setMatrixAt(placed, sDummy.matrix);

        // Interleave graceful slender Hainan coconut palms along the treeline
        if (placed % 3 === 0 && palmsPlaced < coconutCount) {
          const ph = 0.82 + ((i * 0.271) % 0.45);
          const leanX = Math.sin(i * 1.9) * 0.16;
          const leanZ = Math.cos(i * 2.3) * 0.16;
          cDummy.position.set(px + 2.2, -1.2, pz - 1.8);
          cDummy.rotation.set(leanX, i * 1.1, leanZ);
          cDummy.scale.set(1.0, ph, 1.0);
          cDummy.updateMatrix();
          trunkInst.setMatrixAt(palmsPlaced, cDummy.matrix);

          sDummy.position.set(px + 2.2 + leanZ * 7.0, 9.2 * ph - 1.4, pz - 1.8 - leanX * 7.0);
          sDummy.rotation.set(leanX * 0.4, i * 1.7, leanZ * 0.4);
          sDummy.scale.set(0.9 + (i % 3) * 0.16, 0.85, 0.9 + (i % 2) * 0.16);
          sDummy.updateMatrix();
          frondInst.setMatrixAt(palmsPlaced, sDummy.matrix);
          palmsPlaced++;
        }
        placed++;
      }
      canopyInst.count = placed;
      shrubInst.count = placed;
      trunkInst.count = palmsPlaced;
      frondInst.count = palmsPlaced;
      canopyInst.instanceMatrix.needsUpdate = true;
      shrubInst.instanceMatrix.needsUpdate = true;
      trunkInst.instanceMatrix.needsUpdate = true;
      frondInst.instanceMatrix.needsUpdate = true;
      worldGroup.add(canopyInst);
      worldGroup.add(shrubInst);
      worldGroup.add(trunkInst);
      worldGroup.add(frondInst);"""

    code = code[:f1] + new_foliage + code[f2 + len(old_foliage_end):]

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(code)
    print(f"Polished {filepath} ({len(code):,} bytes)")

polish_html('artifacts/file_generation/ttl=63d/output/shot1_cz10_launch.html')
polish_html('artifacts/file_generation/ttl=63d/output/shot3_mengzhou_launch.html')
