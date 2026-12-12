import json
import re
import hashlib

def read_file(p):
    with open(p, 'r', encoding='utf-8') as f:
        return f.read()

s1  = read_file('artifacts/file_generation/ttl=63d/output/shot1_cz10_launch.html')
s15 = read_file('artifacts/file_generation/ttl=63d/output/shot1_5_tli_separation.html')
s2  = read_file('artifacts/file_generation/ttl=63d/output/shot2_lanyue_lunar_orbit.html')
s3  = read_file('artifacts/file_generation/ttl=63d/output/shot3_mengzhou_launch.html')

# Deduplicate shared embedded planetary textures across all 4 shots using pure token replacement
# Hydrated by parent right before setting iframe.srcdoc -> 100% compatible with sandbox="allow-scripts" (opaque origin)
reel_textures = {}
hash_to_key = {}

def hoist_textures(html):
    pat = re.compile(r'texLoader\.load\((["\'])(data:image/[^"\']+)\1\)')
    def repl(m):
        uri = m.group(2)
        h = hashlib.sha1(uri.encode('ascii')).hexdigest()[:10]
        if h not in hash_to_key:
            key = f"t{len(hash_to_key)}"
            hash_to_key[h] = key
            reel_textures[key] = uri
        key = hash_to_key[h]
        return f'texLoader.load("__REEL_TEX_TOKEN_{key}__")'
    return pat.sub(repl, html)

def instrument_shot(html, shot_id):
    html = hoist_textures(html)
    hide_css = "<style>#director-dock,#audio-prompt,.orbit-hint{display:none!important;}</style>\n</head>"
    html = html.replace("</head>", hide_css, 1)

    if shot_id in ('shot1', 'shot2', 'shot3'):
        old_loop = """      let lastTs = performance.now();
      function animate(now) {
        requestAnimationFrame(animate);
        const dt = Math.min((now - lastTs) / 1000, 0.05);
        lastTs = now;
        if (state.isPlaying) {
          state.time += dt;
          if (state.time >= DURATION) state.time = 0;
        }
        updateScene(state.time);
        renderer.render(scene, camera);
      }"""
        new_loop = f"""      let __endedSent = false;
      let __preloadSent = false;
      state.isPlaying = false;
      state.time = 0.92;
      window.addEventListener('message', (ev) => {{
        const d = ev.data;
        if (!d || !d.type) return;
        if (d.type === 'REEL_PLAY') {{
          state.isPlaying = true; __endedSent = false; __preloadSent = false;
          if (typeof d.time === 'number') state.time = d.time;
          if (d.audio && typeof enableAudio === 'function') enableAudio();
        }} else if (d.type === 'REEL_PAUSE') {{
          state.isPlaying = false;
        }} else if (d.type === 'REEL_SEEK') {{
          if (typeof d.time === 'number') {{
            state.time = Math.max(0, Math.min(DURATION, d.time));
            __endedSent = false;
            __preloadSent = state.time >= DURATION - 3.8;
          }}
        }} else if (d.type === 'REEL_AUDIO') {{
          if (d.enabled && typeof enableAudio === 'function') enableAudio();
          else if (!d.enabled && typeof state.audioEnabled !== 'undefined') state.audioEnabled = false;
        }}
      }});
      let lastTs = performance.now();
      let __readySent = false;
      function animate(now) {{
        requestAnimationFrame(animate);
        const dt = Math.min((now - lastTs) / 1000, 0.05);
        lastTs = now;
        if (state.isPlaying) {{
          state.time += dt;
          if (state.time >= DURATION - 3.8 && !__preloadSent) {{
            __preloadSent = true;
            window.parent.postMessage({{ type: 'SHOT_PRELOAD_NEXT', shot: '{shot_id}' }}, '*');
          }}
          if (state.time >= DURATION - 0.55 && !__endedSent) {{
            __endedSent = true;
            window.parent.postMessage({{ type: 'SHOT_ENDED', shot: '{shot_id}' }}, '*');
          }}
          if (state.time >= DURATION) {{
            state.time = DURATION;
            state.isPlaying = false;
          }}
        }}
        updateScene(state.time);
        renderer.render(scene, camera);
        if (!__readySent) {{
          __readySent = true;
          window.parent.postMessage({{ type: 'SHOT_READY', shot: '{shot_id}' }}, '*');
        }}
        if (state.isPlaying) {{
          window.parent.postMessage({{ type: 'SHOT_TICK', shot: '{shot_id}', time: state.time, duration: DURATION }}, '*');
        }}
      }}"""
        assert old_loop in html, f"old_loop not found in {shot_id}"
        html = html.replace(old_loop, new_loop, 1)

    elif shot_id == 'shot1_5':
        old_tick = "elTimeReadout.textContent = `${t.toFixed(1).padStart(4, '0')} / ${DURATION.toFixed(1)}s`;"
        new_tick = old_tick + """
        if (isEmbedded && state.isPlaying) {
          window.parent.postMessage({ type: 'SHOT_TICK', shot: 'shot1_5', time: t, duration: DURATION }, '*');
          if (t >= DURATION - 3.8 && !window.__s15Preload) {
            window.__s15Preload = true;
            window.parent.postMessage({ type: 'SHOT_PRELOAD_NEXT', shot: 'shot1_5' }, '*');
          }
        }"""
        assert old_tick in html, "old_tick not found in shot1_5"
        html = html.replace(old_tick, new_tick, 1)

        old_ready_hook = "requestAnimationFrame(animate);"
        idx = html.rfind(old_ready_hook)
        assert idx != -1, "requestAnimationFrame not found in shot1_5"
        patch_s15 = """
      if (isEmbedded) {
        state.isPlaying = false;
        window.addEventListener('message', (ev) => {
          const d = ev.data;
          if (!d || !d.type) return;
          if (d.type === 'REEL_PLAY') {
            window.__s15Preload = false;
            if (typeof d.time === 'number') state.time = d.time;
            state.isPlaying = true;
          } else if (d.type === 'REEL_SEEK' && typeof d.time === 'number') {
            state.time = Math.max(0, Math.min(DURATION, d.time));
            window.__s15Preload = state.time >= DURATION - 3.8;
          }
        });
        setTimeout(() => window.parent.postMessage({ type: 'SHOT_READY', shot: 'shot1_5' }, '*'), 120);
      }
      requestAnimationFrame(animate);"""
        html = html[:idx] + patch_s15 + html[idx + len(old_ready_hook):]

    return html

s1_i  = instrument_shot(s1, 'shot1')
s15_i = instrument_shot(s15, 'shot1_5')
s2_i  = instrument_shot(s2, 'shot2')
s3_i  = instrument_shot(s3, 'shot3')

print(f"Deduplicated into {len(reel_textures)} shared planetary textures (sandbox-safe token hydration)")

def safe_json(obj):
    return json.dumps(obj).replace('</', '<\\/')

reel_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>2030 中国载人登月 · 丝滑连贯电影成片（镜头 1 → 1.5 → 2 → 3）</title>
  <style>
    :root {{
      --bg: #000;
      --ink: #f4f6fa;
      --muted: #8b9bb0;
      --gold: #e2b878;
      --bar-h: 9.2vh;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    html, body {{
      width: 100%; height: 100%; overflow: hidden;
      background: #000; color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", "Noto Sans SC", sans-serif;
      -webkit-font-smoothing: antialiased; user-select: none;
    }}
    .stage-frame {{
      position: fixed; inset: 0; width: 100%; height: 100%;
      border: 0; background: #000;
      transition: opacity 0.65s cubic-bezier(0.22, 1, 0.36, 1);
    }}
    #stage-a {{ z-index: 2; opacity: 1; }}
    #stage-b {{ z-index: 1; opacity: 0; pointer-events: none; }}

    #reel-fader {{
      position: fixed; inset: 0; z-index: 14; pointer-events: none;
      background: #000; opacity: 0; transition: opacity 0.45s ease;
    }}

    #chapter-bridge {{
      position: fixed; inset: 0; z-index: 18; pointer-events: none;
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      gap: 8px; opacity: 0; transition: opacity 0.55s ease;
      text-shadow: 0 4px 24px rgba(0,0,0,0.9);
    }}
    #chapter-bridge .cb-tag {{
      font-size: 11px; letter-spacing: 0.38em; text-transform: uppercase;
      color: var(--gold); font-weight: 500;
    }}
    #chapter-bridge .cb-title {{
      font-size: clamp(20px, 2.8vw, 34px); letter-spacing: 0.16em;
      color: #fff; font-weight: 300;
    }}

    #reel-audio-cta {{
      position: fixed; top: calc(var(--bar-h) + 14px); right: 24px;
      z-index: 25; padding: 7px 15px; border-radius: 999px;
      background: rgba(12, 16, 24, 0.80);
      border: 1px solid rgba(226, 184, 120, 0.55);
      backdrop-filter: blur(12px);
      color: #f6e1be; font-size: 12px; letter-spacing: 0.06em;
      cursor: pointer; transition: opacity 0.4s ease, transform 0.2s ease;
      box-shadow: 0 4px 20px rgba(0,0,0,0.6);
    }}
    #reel-audio-cta:hover {{ transform: scale(1.03); border-color: #f3d29b; }}
    #reel-audio-cta.hidden {{ opacity: 0; pointer-events: none; }}

    #master-dock {{
      position: fixed; bottom: 12px; left: 50%; transform: translateX(-50%);
      z-index: 30; display: flex; align-items: center; gap: 6px; flex-wrap: nowrap;
      padding: 6px 14px; border-radius: 999px;
      background: rgba(8, 12, 20, 0.80);
      border: 1px solid rgba(255,255,255,0.14);
      backdrop-filter: blur(16px);
      opacity: 0.36; transition: opacity 0.3s ease;
      max-width: 96vw; overflow-x: auto;
    }}
    #master-dock:hover {{ opacity: 1; }}
    .m-btn {{
      appearance: none; border: 1px solid transparent; background: transparent;
      color: rgba(235, 240, 248, 0.86); font-size: 11px; letter-spacing: 0.04em;
      padding: 4px 9px; border-radius: 999px; cursor: pointer; white-space: nowrap;
      transition: all 0.2s ease;
    }}
    .m-btn:hover {{ background: rgba(255,255,255,0.12); color: #fff; }}
    .m-btn.active {{
      background: rgba(226, 184, 120, 0.22);
      border-color: rgba(226, 184, 120, 0.58);
      color: #f8e3be;
    }}
    .m-btn.primary {{ background: rgba(255,255,255,0.14); color: #fff; font-weight: 500; }}
    .m-sep {{ width: 1px; height: 14px; background: rgba(255,255,255,0.16); }}
    #reel-progress-wrap {{
      position: relative; width: 130px; height: 10px;
      display: flex; align-items: center; cursor: pointer;
    }}
    #reel-progress-track {{
      width: 100%; height: 4px; background: rgba(255,255,255,0.18);
      border-radius: 999px; overflow: hidden;
    }}
    #reel-progress-fill {{
      height: 100%; width: 0%; background: var(--gold);
      transition: width 0.1s linear;
    }}
    #reel-time {{
      font-size: 10px; color: var(--muted); font-variant-numeric: tabular-nums;
      min-width: 78px; text-align: center;
    }}
  </style>
</head>
<body>
  <iframe id="stage-a" class="stage-frame" title="2030 载人登月连贯成片 A"></iframe>
  <iframe id="stage-b" class="stage-frame" title="2030 载人登月连贯成片 B"></iframe>
  <div id="reel-fader"></div>
  <div id="chapter-bridge">
    <div class="cb-tag" id="cb-tag">ACT 01 · WENCHANG PAD 3</div>
    <div class="cb-title" id="cb-title">长征十号 · 揽月首飞</div>
  </div>

  <button id="reel-audio-cta" type="button">🔊 点击开启全片发射与深空音效</button>

  <div id="master-dock">
    <button class="m-btn primary" id="m-play" type="button">暂停</button>
    <button class="m-btn" id="m-restart" type="button">从头连播</button>
    <div id="reel-progress-wrap" title="点击跳转全片时间轴">
      <div id="reel-progress-track"><div id="reel-progress-fill"></div></div>
    </div>
    <span id="reel-time">00.0 / 118.0s</span>
    <span class="m-sep"></span>
    <button class="m-btn active" data-idx="0" type="button">01 揽月晚霞发射</button>
    <button class="m-btn" data-idx="1" type="button">02 奔月变轨分离</button>
    <button class="m-btn" data-idx="2" type="button">03 环月近月制动</button>
    <button class="m-btn" data-idx="3" type="button">04 梦舟载人出征</button>
    <span class="m-sep"></span>
    <button class="m-btn" id="m-audio" type="button">🔇 音效</button>
  </div>

  <script>
    (function () {{
      'use strict';
      const REEL_TEX = {safe_json(reel_textures)};
      function hydrateHtml(tpl) {{
        return tpl.replace(/__REEL_TEX_TOKEN_(t\\d+)__/g, (_, k) => REEL_TEX[k] || '');
      }}

      const CHAPTERS = [
        {{ id: 'shot1',   tag: 'ACT 01 · WENCHANG SUNSET LAUNCH',  title: '首次发射 · “揽月”着陆器出征', duration: 33.0, offset: 0.0,  html: {safe_json(s1_i)} }},
        {{ id: 'shot1_5', tag: 'ACT 02 · TRANS-LUNAR INJECTION',   title: '地月转移 · 船箭分离奔月',     duration: 24.0, offset: 33.0, html: {safe_json(s15_i)} }},
        {{ id: 'shot2',   tag: 'ACT 03 · LUNAR ORBIT INSERTION',   title: '38 万公里 · 环月近月制动',    duration: 28.0, offset: 57.0, html: {safe_json(s2_i)} }},
        {{ id: 'shot3',   tag: 'ACT 04 · SECOND LAUNCH · CREWED',  title: '二次发射 · “梦舟”载人出征',   duration: 33.0, offset: 85.0, html: {safe_json(s3_i)} }}
      ];
      const TOTAL_DUR = 118.0;

      const frames = [document.getElementById('stage-a'), document.getElementById('stage-b')];
      const fader = document.getElementById('reel-fader');
      const bridge = document.getElementById('chapter-bridge');
      const cbTag = document.getElementById('cb-tag');
      const cbTitle = document.getElementById('cb-title');
      const btnPlay = document.getElementById('m-play');
      const btnRestart = document.getElementById('m-restart');
      const btnAudio = document.getElementById('m-audio');
      const audioCta = document.getElementById('reel-audio-cta');
      const progWrap = document.getElementById('reel-progress-wrap');
      const progFill = document.getElementById('reel-progress-fill');
      const timeLabel = document.getElementById('reel-time');
      const chapBtns = Array.from(document.querySelectorAll('[data-idx]'));

      let activeSlot = 0;
      let currentIdx = 0;
      let preloadedIdx = -1;
      let preloadedReady = false;
      let playing = true;
      let audioOn = false;
      let transitioning = false;
      let bridgeTimer = null;

      function activeFrame() {{ return frames[activeSlot]; }}
      function backFrame() {{ return frames[1 - activeSlot]; }}

      function postTo(fr, msg) {{
        if (fr && fr.contentWindow) fr.contentWindow.postMessage(msg, '*');
      }}

      function flashBridge(ch) {{
        cbTag.textContent = ch.tag;
        cbTitle.textContent = ch.title;
        bridge.style.opacity = '1';
        if (bridgeTimer) clearTimeout(bridgeTimer);
        bridgeTimer = setTimeout(() => {{ bridge.style.opacity = '0'; }}, 1450);
      }}

      function preloadChapter(nextIdx) {{
        if (preloadedIdx === nextIdx) return;
        preloadedIdx = nextIdx;
        preloadedReady = false;
        const bf = backFrame();
        bf.style.zIndex = '1';
        bf.style.opacity = '0';
        bf.style.pointerEvents = 'none';
        bf.srcdoc = hydrateHtml(CHAPTERS[nextIdx].html);
      }}

      function crossfadeToPreloaded(nextIdx, startTime = 0) {{
        if (transitioning) return;
        transitioning = true;
        currentIdx = nextIdx;
        chapBtns.forEach((b, i) => b.classList.toggle('active', i === nextIdx));

        const prevSlot = activeSlot;
        const nextSlot = 1 - activeSlot;
        const prevFr = frames[prevSlot];
        const nextFr = frames[nextSlot];

        const doSwap = () => {{
          activeSlot = nextSlot;
          preloadedIdx = -1;
          preloadedReady = false;

          nextFr.style.zIndex = '3';
          nextFr.style.pointerEvents = 'auto';
          prevFr.style.zIndex = '2';
          prevFr.style.pointerEvents = 'none';

          postTo(nextFr, {{ type: 'REEL_PLAY', time: startTime, audio: audioOn }});
          if (!playing) postTo(nextFr, {{ type: 'REEL_PAUSE' }});

          requestAnimationFrame(() => {{
            nextFr.style.opacity = '1';
            prevFr.style.opacity = '0';
          }});

          setTimeout(() => {{
            postTo(prevFr, {{ type: 'REEL_PAUSE' }});
            prevFr.srcdoc = '';
            nextFr.style.zIndex = '2';
            fader.style.opacity = '0';
            transitioning = false;
          }}, 700);
        }};

        if (preloadedIdx === nextIdx && preloadedReady) {{
          flashBridge(CHAPTERS[nextIdx]);
          doSwap();
        }} else {{
          fader.style.opacity = '1';
          flashBridge(CHAPTERS[nextIdx]);
          if (preloadedIdx !== nextIdx) preloadChapter(nextIdx);
          let done = false;
          const finish = () => {{
            if (done) return;
            done = true;
            doSwap();
          }};
          nextFr.onload = () => setTimeout(finish, 180);
          setTimeout(finish, 850);
        }}
      }}

      function loadInitial(idx) {{
        currentIdx = idx;
        chapBtns.forEach((b, i) => b.classList.toggle('active', i === idx));
        const af = activeFrame();
        af.style.zIndex = '2';
        af.style.opacity = '1';
        af.style.pointerEvents = 'auto';
        let started = false;
        const startNow = () => {{
          if (started) return;
          started = true;
          postTo(af, {{ type: 'REEL_PLAY', time: 0.92, audio: audioOn }});
          fader.style.opacity = '0';
        }};
        af.onload = () => setTimeout(startNow, 120);
        af.srcdoc = hydrateHtml(CHAPTERS[idx].html);
        setTimeout(startNow, 900);
      }}

      window.addEventListener('message', (ev) => {{
        const d = ev.data;
        if (!d || !d.type) return;

        if (d.type === 'SHOT_READY') {{
          const chPre = preloadedIdx >= 0 ? CHAPTERS[preloadedIdx] : null;
          if (chPre && d.shot === chPre.id) {{
            preloadedReady = true;
          }}
          const chCur = CHAPTERS[currentIdx];
          if (chCur && d.shot === chCur.id && playing) {{
            postTo(activeFrame(), {{ type: 'REEL_PLAY', audio: audioOn }});
          }}
        }} else if (d.type === 'SHOT_PRELOAD_NEXT') {{
          const chCur = CHAPTERS[currentIdx];
          if (chCur && d.shot === chCur.id) {{
            const nextIdx = (currentIdx + 1) % CHAPTERS.length;
            preloadChapter(nextIdx);
          }}
        }} else if (d.type === 'SHOT_TICK') {{
          const ch = CHAPTERS[currentIdx];
          if (ch && d.shot === ch.id) {{
            const globalT = Math.min(TOTAL_DUR, ch.offset + d.time);
            progFill.style.width = ((globalT / TOTAL_DUR) * 100).toFixed(2) + '%';
            timeLabel.textContent = `${{globalT.toFixed(1).padStart(5, '0')}} / ${{TOTAL_DUR.toFixed(1)}}s`;
          }}
        }} else if (d.type === 'SHOT_ENDED') {{
          const ch = CHAPTERS[currentIdx];
          if (!transitioning && ch && d.shot === ch.id) {{
            const nextIdx = (currentIdx + 1) % CHAPTERS.length;
            crossfadeToPreloaded(nextIdx, 0.55);
          }}
        }}
      }});

      function enableAudio() {{
        audioOn = true;
        btnAudio.textContent = '🔊 音效';
        btnAudio.classList.add('active');
        audioCta.classList.add('hidden');
        postTo(activeFrame(), {{ type: 'REEL_AUDIO', enabled: true }});
      }}
      audioCta.addEventListener('click', enableAudio);
      btnAudio.addEventListener('click', () => {{
        if (!audioOn) enableAudio();
        else {{
          audioOn = false;
          btnAudio.textContent = '🔇 音效';
          btnAudio.classList.remove('active');
          postTo(activeFrame(), {{ type: 'REEL_AUDIO', enabled: false }});
        }}
      }});

      btnPlay.addEventListener('click', () => {{
        playing = !playing;
        btnPlay.textContent = playing ? '暂停' : '播放';
        postTo(activeFrame(), {{ type: playing ? 'REEL_PLAY' : 'REEL_PAUSE', audio: audioOn }});
      }});
      btnRestart.addEventListener('click', () => {{
        playing = true;
        btnPlay.textContent = '暂停';
        crossfadeToPreloaded(0, 0.55);
      }});
      chapBtns.forEach(btn => {{
        btn.addEventListener('click', () => {{
          const idx = parseInt(btn.getAttribute('data-idx'), 10);
          playing = true;
          btnPlay.textContent = '暂停';
          crossfadeToPreloaded(idx, 0.55);
        }});
      }});

      progWrap.addEventListener('click', (e) => {{
        const rect = progWrap.getBoundingClientRect();
        const frac = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
        const targetGlobalT = frac * TOTAL_DUR;
        let targetIdx = 0;
        for (let i = 0; i < CHAPTERS.length; i++) {{
          if (targetGlobalT >= CHAPTERS[i].offset) targetIdx = i;
        }}
        const localT = targetGlobalT - CHAPTERS[targetIdx].offset;
        playing = true;
        btnPlay.textContent = '暂停';
        if (targetIdx === currentIdx && !transitioning) {{
          postTo(activeFrame(), {{ type: 'REEL_SEEK', time: localT }});
        }} else {{
          crossfadeToPreloaded(targetIdx, localT);
        }}
      }});

      loadInitial(0);
    }})();
  </script>
</body>
</html>
"""

out_reel = 'artifacts/file_generation/ttl=63d/output/lunar_film_reel_1_to_3.html'
with open(out_reel, 'w', encoding='utf-8') as f:
    f.write(reel_html)
print("Wrote", out_reel, f"({len(reel_html)/1024/1024:.2f} MB)")
