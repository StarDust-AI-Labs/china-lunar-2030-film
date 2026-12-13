#!/usr/bin/env python3
"""
2030 中国载人登月 3D 交互短片 —— 商业级离线逐帧渲染与音画合成导出 MP4 脚本（Playwright + FFmpeg）

功能：
  - 内置本地临时 HTTP 服务器，无需手动起服务
  - 自动拦截 Three.js CDN 请求并优先使用仓库内置 vendor/three.r128.min.js，完全离线稳定运行
  - 通过无头 Chromium 精确控制 Three.js 场景时间步进（完全不掉帧、不吃实时显卡）
  - 内置商业级离线多轨音效合成器（48kHz 立体声 WAV → AAC 192kbps 自动混流），同步火箭点火轰鸣、
    级间分离脉冲、环月对接金属锁紧音、月面下降变推力与触月静默、再入黑障气流与凯旋和弦
  - 内置常用画幅预设：--preset-aspect imax (1920x804) / 16:9 (1920x1080) / 4k-imax / 4k-16:9
  - 支持单镜导出，或按任务时序自动渲染全部 9 幕并无缝拼接为 228 秒完整带音轨成片

依赖安装：
  pip install playwright numpy
  playwright install chromium
  # 并确保系统已安装 ffmpeg（macOS: brew install ffmpeg / Ubuntu: sudo apt install ffmpeg）

常用示例：
  # 导出 228 秒全任务 7 幕完整成片（默认 IMAX 2.39:1 1920x804, 30fps, 含同步立体声音轨）
  python3 scripts/render_mp4.py

  # 导出 16:9 1080p 60fps 高帧率完整成片
  python3 scripts/render_mp4.py --preset-aspect 16:9 --fps 60

  # 导出单个镜头（如深夜载人发射 shot3 或动力登月 shot5）
  python3 scripts/render_mp4.py --shot shot3 --preset-aspect 16:9

  # 快速冒烟测试（仅渲染镜头 1 前 2 秒）
  python3 scripts/render_mp4.py --shot shot1 --duration 2.0 --fps 15
"""

import argparse
import functools
import http.server
import math
import shutil
import socketserver
import struct
import subprocess
import sys
import threading
import time
import wave
from pathlib import Path
from typing import List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOCAL_THREE = REPO_ROOT / "vendor" / "three.r128.min.js"

# 全部 9 幕镜头定义：(ID, 相对路径, 标准时长秒, 标题) — 总时长 228.0 秒
SHOTS: List[Tuple[str, str, float, str]] = [
    ("shot0",   "shots/shot0_cinema_opener.html",         9.0, "ACT 00 · 震撼冷开场 · 2030中国载人登月计划"),
    ("shot1",   "shots/shot1_cz10_launch.html",          33.0, "ACT 01 · 首次发射 · 揽月着陆器出征"),
    ("shot1_5", "shots/shot1_5_tli_separation.html",     24.0, "ACT 02 · 地月转移 · 船箭分离奔月"),
    ("shot2",   "shots/shot2_lanyue_lunar_orbit.html",   28.0, "ACT 03 · 38万公里 · 环月近月制动"),
    ("shot3",   "shots/shot3_mengzhou_launch.html",      22.0, "ACT 04 · 星夜二次发射 · 梦舟载人出征"),
    ("shot3_5", "shots/shot3_5_crew_tli_cabin.html",     10.0, "ACT 05 · 三名航天员齐聚梦舟奔月"),
    ("shot4",   "shots/shot4_lunar_orbit_docking.html",  28.0, "ACT 06 · 环月交会对接 · 航天员转移"),
    ("shot5",   "shots/shot5_lunar_descent_landing.html",36.0, "ACT 07 · 动力下降 · 月面软着陆与科考勘察"),
    ("shot6",   "shots/shot6_ascent_docking_return.html",38.0, "ACT 08 · 整舱起飞 · 穿舱转移 · 凯旋返回地球"),
]

SHOT_MAP = {s[0]: s for s in SHOTS}

ASPECT_PRESETS = {
    "imax":    (1920, 804),
    "16:9":    (1920, 1080),
    "4k-imax": (3840, 1608),
    "4k-16:9": (3840, 2160),
}


class QuietHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_local_server(directory: Path) -> Tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHTTPRequestHandler, directory=str(directory))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def ensure_dependencies():
    if shutil.which("ffmpeg") is None:
        print("错误：未检测到 ffmpeg，请先安装（macOS: brew install ffmpeg / Linux: sudo apt install ffmpeg）。", file=sys.stderr)
        sys.exit(1)
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        print("错误：未检测到 playwright，请先执行：\n  pip install playwright && playwright install chromium", file=sys.stderr)
        sys.exit(1)


def synthesize_shot_audio_wav(shot_id: str, duration: float, out_wav: Path, sr: int = 48000):
    """
    商业级纯物理音效（SFX-Only，不含背景音乐，方便后期自由配乐）：
      - 48kHz 立体声，高动态高响度（峰值接近 -1.0 dBFS）
      - 多频段火箭点火冲击波 + 超低频推力轰鸣（28–85Hz）+ 超音速尾焰爆裂声（crackle）
      - 级间分离/抛整流罩/抛逃逸塔/抛推进舱爆炸螺栓脉冲 + 气动泄压声
      - RCS 冷气脉冲、环月对接金属捕获锁紧声、载人舱环控底噪、月面落月冲击、再入黑障气流与开伞冲击
    """
    n = max(1, int(round(duration * sr)))
    try:
        import numpy as np
        t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float64)
        rng = np.random.default_rng(abs(hash(shot_id + "_sfx_v2")) % (2**32))
        white = rng.standard_normal(n)

        # Multi-band filtered noise banks for realistic aerospace acoustics
        sub_rumble = np.convolve(white, np.ones(96) / 96.0, mode="same")       # 20-120 Hz heavy rocket thrust
        mid_roar   = np.convolve(white, np.ones(18) / 18.0, mode="same")       # 200-1200 Hz exhaust turbulence
        high_hiss  = white - np.convolve(white, np.ones(6) / 6.0, mode="same") # 2.5k+ Hz steam / gas vent
        # Supersonic rocket crackle (sparse sharp asymmetric pops!)
        crackle_mask = (np.abs(white) > 2.35).astype(np.float64)
        crackle = np.convolve(white * crackle_mask, np.array([1.0, -0.6, 0.35, -0.15]), mode="same")

        left = np.zeros(n, dtype=np.float64)
        right = np.zeros(n, dtype=np.float64)

        def add_rocket_roar(env, intensity=1.0, crackle_amt=0.85, stereo_shift=32):
            sub_osc = np.sin(2.0 * math.pi * 36.0 * t) * 0.42 + np.sin(2.0 * math.pi * 58.0 * t + 0.5) * 0.30
            l_sig = (sub_rumble * 5.8 + sub_osc + mid_roar * 2.1 + crackle * crackle_amt + high_hiss * 0.25) * env * intensity
            r_sig = (np.roll(sub_rumble, stereo_shift) * 5.8 + sub_osc + np.roll(mid_roar, 17) * 2.1 + np.roll(crackle, 9) * crackle_amt + np.roll(high_hiss, 5) * 0.25) * env * intensity
            left[:] += l_sig
            right[:] += r_sig

        def add_pyro_bang(t_hit, amp=0.95, freq=115.0, decay=0.22):
            dt = np.maximum(0.0, t - t_hit)
            mask = (t >= t_hit) & (t < t_hit + 1.8)
            thump = np.sin(2.0 * math.pi * freq * np.exp(-dt * 4.5) * dt) * np.exp(-dt / decay)
            burst = (mid_roar * 2.2 + high_hiss * 0.9) * np.exp(-dt / (decay * 0.65))
            sig = (thump + burst) * mask * amp
            left[:] += sig
            right[:] += np.roll(sig, 7)

        def add_gas_puff(t_hit, dur=0.45, amp=0.42):
            env = np.clip((t - t_hit) / 0.03, 0.0, 1.0) * np.clip((t_hit + dur - t) / 0.12, 0.0, 1.0)
            left[:] += (high_hiss * 0.75 + mid_roar * 0.5) * env * amp
            right[:] += (np.roll(high_hiss, 13) * 0.75 + np.roll(mid_roar, 13) * 0.5) * env * amp

        def add_metal_latch(t_hit, amp=0.85):
            dt = np.maximum(0.0, t - t_hit)
            mask = (t >= t_hit) & (t < t_hit + 1.4)
            clunk = (np.sin(2.0 * math.pi * 145.0 * dt) * 0.65 + np.sin(2.0 * math.pi * 410.0 * dt) * 0.45 + np.sin(2.0 * math.pi * 920.0 * dt) * 0.25) * np.exp(-dt / 0.16)
            sig = (clunk + mid_roar * 0.6 * np.exp(-dt / 0.08)) * mask * amp
            left[:] += sig
            right[:] += np.roll(sig, 5)

        def add_cabin_hum(t0, t1, amp=0.14):
            env = np.clip((t - t0) / 0.4, 0.0, 1.0) * np.clip((t1 - t) / 0.4, 0.0, 1.0)
            hum = (sub_rumble * 1.6 + np.sin(2.0 * math.pi * 60.0 * t) * 0.18 + high_hiss * 0.08) * env * amp
            left[:] += hum
            right[:] += np.roll(hum, 19)

        if shot_id == "shot0":
            # Subtle deep-space sub-bass presence & crisp radio telemetry beep at title reveal (no BGM!)
            add_cabin_hum(0.0, duration, amp=0.10)
            add_gas_puff(0.8, 1.2, amp=0.12)
        elif shot_id == "shot1":
            # Pre-ignition LOX venting hiss -> massive 21-engine CZ-10 ignition roar -> booster & fairing pyros
            add_gas_puff(0.5, 5.5, amp=0.22)
            ign_burst = np.exp(-np.maximum(0.0, t - 6.2) / 0.45) * (t >= 6.2)
            roar_env = np.clip((t - 6.2) / 0.85, 0.0, 1.0) * (1.0 - np.clip((t - 25.6) / 1.0, 0.0, 1.0))
            add_rocket_roar(roar_env + ign_burst * 0.45, intensity=1.18, crackle_amt=1.15)
            add_pyro_bang(21.6, amp=0.90, freq=110.0) # Twin booster sep
            add_pyro_bang(23.4, amp=0.82, freq=185.0) # Fairing jettison
        elif shot_id == "shot1_5":
            burn = np.clip((t - 1.8) / 0.7, 0.0, 1.0) * (1.0 - np.clip((t - 11.6) / 0.8, 0.0, 1.0))
            add_rocket_roar(burn, intensity=0.72, crackle_amt=0.35)
            add_pyro_bang(12.2, amp=0.88, freq=160.0)
            add_gas_puff(13.0, 0.8, amp=0.38)
        elif shot_id == "shot2":
            add_gas_puff(2.2, 0.5, amp=0.32)
            add_gas_puff(4.0, 0.5, amp=0.32)
            loi = np.clip((t - 5.0) / 0.9, 0.0, 1.0) * (1.0 - np.clip((t - 19.2) / 1.1, 0.0, 1.0))
            add_rocket_roar(loi, intensity=0.76, crackle_amt=0.30)
            add_metal_latch(21.2, amp=0.55) # Solar wings deploy latch
        elif shot_id == "shot3":
            # Night launch: crisp LOX hiss -> thunderous 21-engine blast -> staging & LES jettison
            add_gas_puff(0.2, 3.2, amp=0.22)
            ign_burst = np.exp(-np.maximum(0.0, t - 3.6) / 0.4) * (t >= 3.6)
            roar_env = np.clip((t - 3.6) / 0.7, 0.0, 1.0) * (1.0 - np.clip((t - 17.5) / 0.9, 0.0, 1.0))
            add_rocket_roar(roar_env + ign_burst * 0.48, intensity=1.22, crackle_amt=1.20)
            add_pyro_bang(14.5, amp=0.90, freq=115.0)
            add_pyro_bang(16.0, amp=0.84, freq=200.0)
            add_metal_latch(18.5, amp=0.55)
        elif shot_id == "shot3_5":
            # Pressurized Mengzhou cabin life-support & gentle console telemetry ambiance
            add_cabin_hum(0.0, duration, amp=0.28)
            add_gas_puff(3.2, 0.4, amp=0.18)
        elif shot_id == "shot4":
            for pt in [2.5, 4.8, 7.2, 9.5]:
                add_gas_puff(pt, 0.42, amp=0.44)
            add_metal_latch(12.2, amp=0.95) # Hard dock capture lock!
            add_gas_puff(13.0, 1.2, amp=0.35) # Hatch pressure equalization hiss
            add_metal_latch(21.0, amp=0.75) # Undock release
            add_gas_puff(21.4, 0.9, amp=0.45)
        elif shot_id == "shot5":
            desc = (1.0 - np.clip((t - 17.4) / 0.35, 0.0, 1.0))
            add_rocket_roar(desc, intensity=0.82, crackle_amt=0.48)
            add_pyro_bang(5.6, amp=0.92, freq=150.0)   # Propulsion stage jettison!
            add_metal_latch(8.2, amp=0.68)            # Landing legs lock deployed
            add_pyro_bang(17.6, amp=0.96, freq=62.0, decay=0.35) # Soft touchdown thud
            add_cabin_hum(18.8, 21.4, amp=0.22)       # Orbital Mengzhou crewmember cut
            add_gas_puff(25.2, 0.6, amp=0.22)         # Rover survey activity
        else:  # shot6 (38.0s)
            asc = np.clip((t - 1.35) / 0.3, 0.0, 1.0) * (1.0 - np.clip((t - 8.6) / 0.4, 0.0, 1.0))
            add_rocket_roar(asc, intensity=0.95, crackle_amt=0.65)
            add_metal_latch(13.0, amp=0.90)           # 2nd orbit dock lock
            add_cabin_hum(14.6, 20.4, amp=0.28)       # Crew & sample transfer tunnel
            add_gas_puff(15.2, 0.8, amp=0.34)
            tei = np.clip((t - 20.6) / 0.4, 0.0, 1.0) * (1.0 - np.clip((t - 24.0) / 0.4, 0.0, 1.0))
            add_rocket_roar(tei, intensity=0.82, crackle_amt=0.38)
            reent = np.clip((t - 24.5) / 0.6, 0.0, 1.0) * (1.0 - np.clip((t - 30.8) / 0.6, 0.0, 1.0))
            add_rocket_roar(reent, intensity=1.12, crackle_amt=0.95) # Hypersonic plasma roar!
            add_pyro_bang(31.3, amp=0.92, freq=95.0, decay=0.32)     # Triple main chutes snap!
            wind = np.clip((t - 31.4) / 0.6, 0.0, 1.0) * (1.0 - np.clip((t - 37.2) / 0.7, 0.0, 1.0))
            left[:] += (mid_roar * 0.9 + high_hiss * 0.35) * wind * 0.55
            right[:] += (np.roll(mid_roar, 23) * 0.9 + np.roll(high_hiss, 23) * 0.35) * wind * 0.55

        # Gentle edge de-click + cinema soft limiter (high punchy loudness, zero digital clipping)
        fade_len = min(int(0.12 * sr), n // 4)
        if fade_len > 0:
            ramp = np.linspace(0.0, 1.0, fade_len)
            left[:fade_len] *= ramp; right[:fade_len] *= ramp
            left[-fade_len:] *= ramp[::-1]; right[-fade_len:] *= ramp[::-1]

        peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
        if peak > 0.92:
            left = np.tanh(left * (1.35 / peak)) * 0.92
            right = np.tanh(right * (1.35 / peak)) * 0.92
        else:
            left = np.tanh(left * 1.25) * 0.92
            right = np.tanh(right * 1.25) * 0.92

        interleaved = np.empty(n * 2, dtype=np.int16)
        interleaved[0::2] = np.clip(left * 32767.0, -32768, 32767).astype(np.int16)
        interleaved[1::2] = np.clip(right * 32767.0, -32768, 32767).astype(np.int16)

        with wave.open(str(out_wav), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(interleaved.tobytes())
    except ImportError:
        frames = bytearray()
        for i in range(n):
            frames += struct.pack("<hh", 0, 0)
        with wave.open(str(out_wav), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(bytes(frames))


def hide_ui_for_cinema(page, hide_hud: bool):
    """隐藏底部控制条、交互提示与音频弹窗，保留电影级画面与字幕。"""
    selectors = ["#director-dock", "#audio-prompt", "#orbit-hint"]
    if hide_hud:
        selectors.extend(["#hud-layer", "#telemetry-bar", "#cinema-brand"])
    css = ", ".join(selectors) + " { display: none !important; opacity: 0 !important; pointer-events: none !important; }"
    page.add_style_tag(content=css)


def render_single_shot(
    browser,
    base_url: str,
    shot_id: str,
    rel_path: str,
    duration: float,
    title: str,
    out_mp4: Path,
    width: int,
    height: int,
    fps: int,
    crf: int,
    preset: str,
    hide_hud: bool,
    jpeg_quality: Optional[int],
    local_three_bytes: Optional[bytes],
    with_audio: bool,
):
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    total_frames = max(1, int(math.ceil(duration * fps)))
    url = f"{base_url}/{rel_path}"

    print(f"\n[渲染开始] {title}")
    print(f"  源文件 : {rel_path}")
    print(f"  分辨率 : {width}x{height} @ {fps}fps | 时长 {duration:.1f}s ({total_frames} 帧) | 音轨: {'AAC 192k' if with_audio else '静音'}")
    print(f"  输出至 : {out_mp4}")

    tmp_wav: Optional[Path] = None
    if with_audio:
        tmp_wav = out_mp4.with_suffix(".tmp.wav")
        synthesize_shot_audio_wav(shot_id, duration, tmp_wav)

    context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
    page = context.new_page()

    if local_three_bytes is not None:
        def fulfill_three(route):
            route.fulfill(status=200, content_type="application/javascript", body=local_three_bytes)
        page.route("**/*three*.js*", fulfill_three)

    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof window.THREE !== 'undefined'", timeout=30000)
    page.wait_for_selector("canvas", timeout=30000)

    hide_ui_for_cinema(page, hide_hud=hide_hud)

    has_render_hook = page.evaluate("() => typeof window.__renderFrame === 'function'")
    if not has_render_hook:
        page.evaluate("() => window.postMessage({ type: 'REEL_PAUSE' }, '*')")

    if has_render_hook:
        page.evaluate("() => window.__renderFrame(0)")
    else:
        page.evaluate("() => window.postMessage({ type: 'REEL_SEEK', time: 0 }, '*')")
    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")

    img_codec = "mjpeg" if jpeg_quality is not None else "png"
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe",
        "-vcodec", img_codec,
        "-framerate", str(fps),
        "-i", "-",
    ]
    if tmp_wav is not None:
        ffmpeg_cmd.extend(["-i", str(tmp_wav)])
    ffmpeg_cmd.extend([
        "-c:v", "libx264",
        "-preset", preset,
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
    ])
    if tmp_wav is not None:
        ffmpeg_cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
    ffmpeg_cmd.extend(["-movflags", "+faststart", str(out_mp4)])

    proc = subprocess.Popen(
        ffmpeg_cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )

    t0 = time.time()
    try:
        for i in range(total_frames):
            t_sec = min(i / fps, duration)
            if has_render_hook:
                page.evaluate("(t) => window.__renderFrame(t)", t_sec)
            else:
                page.evaluate("(t) => window.postMessage({ type: 'REEL_SEEK', time: t }, '*')", t_sec)
                page.evaluate("() => new Promise(r => requestAnimationFrame(r))")

            if jpeg_quality is not None:
                frame_bytes = page.screenshot(type="jpeg", quality=jpeg_quality)
            else:
                frame_bytes = page.screenshot(type="png")

            proc.stdin.write(frame_bytes)

            if (i + 1) % max(1, fps * 2) == 0 or (i + 1) == total_frames:
                elapsed = time.time() - t0
                pct = (i + 1) / total_frames * 100.0
                fps_real = (i + 1) / max(elapsed, 1e-6)
                eta = (total_frames - (i + 1)) / max(fps_real, 1e-6)
                print(
                    f"  进度: {i + 1:4d}/{total_frames} ({pct:5.1f}%) | "
                    f"速率 {fps_real:4.1f} 帧/秒 | 预计剩余 {eta:5.1f}s",
                    end="\r",
                    flush=True,
                )
        print()
    finally:
        if proc.stdin:
            proc.stdin.close()
        stderr_out = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        ret = proc.wait()
        context.close()
        if tmp_wav is not None:
            tmp_wav.unlink(missing_ok=True)
        if ret != 0:
            raise RuntimeError(f"FFmpeg 编码失败（退出码 {ret}）：\n{stderr_out[-1000:]}")

    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[完成] {out_mp4.name} ({size_mb:.2f} MB，耗时 {time.time() - t0:.1f}s)")


def concat_mp4s(mp4_files: List[Path], final_mp4: Path):
    concat_list = final_mp4.parent / "_concat_list.txt"
    with concat_list.open("w", encoding="utf-8") as f:
        for p in mp4_files:
            escaped = str(p.resolve()).replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_list),
        "-c", "copy",
        "-movflags", "+faststart",
        str(final_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    concat_list.unlink(missing_ok=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg 拼接失败：\n{res.stderr[-1000:]}")
    size_mb = final_mp4.stat().st_size / (1024 * 1024)
    print(f"\n[全片合成完成] {final_mp4} ({size_mb:.2f} MB)")


def parse_args():
    parser = argparse.ArgumentParser(
        description="离线逐帧渲染《2030 中国载人登月》Three.js 3D 交互短片为标准带音轨 MP4 视频"
    )
    parser.add_argument(
        "--shot",
        default="all",
        choices=["all"] + [s[0] for s in SHOTS],
        help="要渲染的镜头（默认 all：渲染全部 9 幕并拼接为 228 秒完整成片）",
    )
    parser.add_argument(
        "--preset-aspect",
        default=None,
        choices=list(ASPECT_PRESETS.keys()),
        help="快捷画幅预设：imax (1920x804) / 16:9 (1920x1080) / 4k-imax / 4k-16:9",
    )
    parser.add_argument("--width", type=int, default=1920, help="视频宽度像素（需为偶数，默认 1920）")
    parser.add_argument("--height", type=int, default=804, help="视频高度像素（需为偶数，默认 804 对应 2.39:1 IMAX）")
    parser.add_argument("--fps", type=int, default=30, help="输出帧率（默认 30，高帧率可用 60）")
    parser.add_argument("--crf", type=int, default=18, help="H.264 CRF 画质参数（数值越小画质越高，默认 18）")
    parser.add_argument("--preset", default="medium", help="FFmpeg x264 编码预设（默认 medium）")
    parser.add_argument("--duration", type=float, default=None, help="可选：覆盖单镜渲染时长（秒），便于快速测试")
    parser.add_argument("--out-dir", default="output", help="输出目录（默认项目根目录下 output/）")
    parser.add_argument("--hide-hud", action="store_true", help="隐藏左上/右下角遥测参数与品牌角标（保留底部电影字幕）")
    parser.add_argument("--no-audio", action="store_true", help="禁用离线同步音轨合成，仅导出静音视频")
    parser.add_argument("--jpeg-quality", type=int, default=None, help="可选：使用 JPEG 管道加速截图（如 95）；默认使用无损 PNG")
    parser.add_argument("--three-js", default=None, help="可选：指定本地 three.min.js 路径（默认自动使用 vendor/three.r128.min.js）")
    parser.add_argument("--gpu", action="store_true", help="尝试启用硬件 GPU 加速（适合本地独立显卡环境）")
    return parser.parse_args()


def main():
    args = parse_args()
    width, height = ASPECT_PRESETS[args.preset_aspect] if args.preset_aspect else (args.width, args.height)
    if width % 2 != 0 or height % 2 != 0:
        print("错误：--width 和 --height 必须为偶数（H.264 yuv420p 要求）。", file=sys.stderr)
        sys.exit(1)

    ensure_dependencies()
    from playwright.sync_api import sync_playwright

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = REPO_ROOT / out_dir

    three_path = Path(args.three_js) if args.three_js else DEFAULT_LOCAL_THREE
    local_three_bytes = three_path.read_bytes() if three_path.is_file() else None
    if local_three_bytes is not None:
        print(f"[离线加速] 已加载本地 Three.js：{three_path}")

    targets = SHOTS if args.shot == "all" else [SHOT_MAP[args.shot]]

    httpd, port = start_local_server(REPO_ROOT)
    base_url = f"http://127.0.0.1:{port}"

    launch_args = [
        "--enable-webgl",
        "--ignore-gpu-blocklist",
        "--autoplay-policy=no-user-gesture-required",
    ]
    if args.gpu:
        launch_args.extend(["--use-gl=angle"])
    else:
        launch_args.extend(["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])

    rendered_files: List[Path] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=launch_args)
            try:
                for shot_id, rel_path, default_dur, title in targets:
                    dur = args.duration if args.duration is not None else default_dur
                    shot_mp4 = out_dir / f"{shot_id}_{width}x{height}_{args.fps}fps.mp4"
                    render_single_shot(
                        browser=browser,
                        base_url=base_url,
                        shot_id=shot_id,
                        rel_path=rel_path,
                        duration=dur,
                        title=title,
                        out_mp4=shot_mp4,
                        width=width,
                        height=height,
                        fps=fps if False else args.fps,
                        crf=args.crf,
                        preset=args.preset,
                        hide_hud=args.hide_hud,
                        jpeg_quality=args.jpeg_quality,
                        local_three_bytes=local_three_bytes,
                        with_audio=not args.no_audio,
                    )
                    rendered_files.append(shot_mp4)
            finally:
                browser.close()

        if args.shot == "all" and len(rendered_files) > 1:
            final_mp4 = out_dir / f"china_lunar_2030_full_{width}x{height}_{args.fps}fps.mp4"
            concat_mp4s(rendered_files, final_mp4)
    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    main()
