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
import tempfile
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
    "2k-imax": (2560, 1072),
    "2k-16:9": (2560, 1440),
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
    商业级纯物理音效（SFX-Only，不含任何背景音乐，方便后期自由配乐）：
      - 48kHz 立体声，高动态高响度（火箭点火段平均响度约 -9 ~ -11 dBFS，峰值约 -0.6 dBFS）
      - 所有噪声频段先做单位 RMS 归一化，每个物理事件独立软限幅，彻底杜绝瞬态爆音压低火箭轰鸣
      - 包含：开场电影低频冲击波、发射台液氧泄压声 + 倒计时无线电脉冲、21 台发动机点火冲击波与超音速尾焰爆裂声、
        级间分离/抛整流罩/抛逃逸塔爆炸螺栓、RCS 冷气推进、环月对接金属锁紧、月面落月冲击、再入黑障气流与开伞冲击
    """
    n = max(1, int(round(duration * sr)))
    try:
        import numpy as np
        t = np.linspace(0.0, duration, n, endpoint=False, dtype=np.float64)
        rng = np.random.default_rng(abs(hash(shot_id + "_sfx_v3")) % (2**32))
        white = rng.standard_normal(n)

        def norm_rms(arr):
            return arr / (float(np.std(arr)) + 1e-9)

        # Unit-RMS multi-band noise banks for realistic aerospace acoustics
        sub_rumble = norm_rms(np.convolve(white, np.ones(96) / 96.0, mode="same"))        # 20-120 Hz heavy thrust
        low_body   = norm_rms(np.convolve(white, np.ones(36) / 36.0, mode="same"))        # 120-450 Hz exhaust body
        mid_roar   = norm_rms(np.convolve(white, np.ones(12) / 12.0, mode="same"))        # 450-1800 Hz jet turbulence
        high_hiss  = norm_rms(white - np.convolve(white, np.ones(6) / 6.0, mode="same"))  # 2.5k+ Hz LOX steam / vent
        # Supersonic rocket crackle (sharp asymmetric shockwave pops, unit-RMS normalized)
        crackle_mask = (np.abs(white) > 2.20).astype(np.float64)
        crackle = norm_rms(np.convolve(white * crackle_mask, np.array([1.0, -0.55, 0.30, -0.15]), mode="same"))

        left = np.zeros(n, dtype=np.float64)
        right = np.zeros(n, dtype=np.float64)

        def add_rocket_roar(env, intensity=1.0, crackle_amt=0.55, stereo_shift=36):
            sub_osc = (
                np.sin(2.0 * math.pi * 38.0 * t) * 0.34
                + np.sin(2.0 * math.pi * 58.0 * t + 0.5) * 0.26
                + np.sin(2.0 * math.pi * 82.0 * t + 1.1) * 0.16
            )
            l_raw = (sub_rumble * 0.85 + low_body * 0.65 + sub_osc + mid_roar * 0.48 + crackle * crackle_amt + high_hiss * 0.16) * env * intensity
            r_raw = (
                np.roll(sub_rumble, stereo_shift) * 0.85
                + np.roll(low_body, 23) * 0.65
                + sub_osc
                + np.roll(mid_roar, 15) * 0.48
                + np.roll(crackle, 9) * crackle_amt
                + np.roll(high_hiss, 5) * 0.16
            ) * env * intensity
            # Per-event soft clip so roar stays thick and punchy without exploding peaks
            left[:] += np.tanh(l_raw * 0.92) * 0.95
            right[:] += np.tanh(r_raw * 0.92) * 0.95

        def add_pyro_bang(t_hit, amp=0.88, freq=115.0, decay=0.22):
            dt = np.maximum(0.0, t - t_hit)
            mask = (t >= t_hit) & (t < t_hit + 1.8)
            thump = np.sin(2.0 * math.pi * freq * np.exp(-dt * 4.5) * dt) * np.exp(-dt / decay)
            burst = (mid_roar * 0.72 + high_hiss * 0.45) * np.exp(-dt / (decay * 0.65))
            sig = np.tanh((thump + burst) * mask * amp * 1.15) * amp
            left[:] += sig
            right[:] += np.roll(sig, 7)

        def add_cinema_boom(t_hit, amp=0.82, freq=52.0, decay=0.85):
            dt = np.maximum(0.0, t - t_hit)
            mask = (t >= t_hit) & (t < t_hit + 3.2)
            atk = np.clip(dt / 0.035, 0.0, 1.0)
            body = (np.sin(2.0 * math.pi * freq * np.exp(-dt * 0.9) * dt) * 0.75 + sub_rumble * 0.42) * np.exp(-dt / decay) * atk
            sig = np.tanh(body * mask * amp * 1.25) * amp
            left[:] += sig
            right[:] += np.roll(sig, 17)

        def add_radio_beep(t_hit, freq=1000.0, dur=0.11, amp=0.30):
            dt = t - t_hit
            env = np.clip(dt / 0.008, 0.0, 1.0) * np.clip((dur - dt) / 0.015, 0.0, 1.0)
            tone = (np.sin(2.0 * math.pi * freq * np.maximum(0.0, dt)) * 0.85 + np.sin(2.0 * math.pi * freq * 2.0 * np.maximum(0.0, dt)) * 0.15) * env * amp
            left[:] += tone
            right[:] += tone

        def add_gas_puff(t_hit, dur=0.45, amp=0.42):
            env = np.clip((t - t_hit) / 0.03, 0.0, 1.0) * np.clip((t_hit + dur - t) / 0.12, 0.0, 1.0)
            l_s = np.tanh((high_hiss * 0.68 + mid_roar * 0.36) * env * amp * 1.1) * amp
            r_s = np.tanh((np.roll(high_hiss, 13) * 0.68 + np.roll(mid_roar, 13) * 0.36) * env * amp * 1.1) * amp
            left[:] += l_s
            right[:] += r_s

        def add_metal_latch(t_hit, amp=0.80):
            dt = np.maximum(0.0, t - t_hit)
            mask = (t >= t_hit) & (t < t_hit + 1.4)
            clunk = (
                np.sin(2.0 * math.pi * 145.0 * dt) * 0.65
                + np.sin(2.0 * math.pi * 410.0 * dt) * 0.45
                + np.sin(2.0 * math.pi * 920.0 * dt) * 0.25
            ) * np.exp(-dt / 0.16)
            sig = np.tanh((clunk + mid_roar * 0.45 * np.exp(-dt / 0.08)) * mask * amp * 1.1) * amp
            left[:] += sig
            right[:] += np.roll(sig, 5)

        def add_cabin_hum(t0, t1, amp=0.22):
            env = np.clip((t - t0) / 0.35, 0.0, 1.0) * np.clip((t1 - t) / 0.35, 0.0, 1.0)
            hum = (sub_rumble * 0.48 + np.sin(2.0 * math.pi * 62.0 * t) * 0.22 + np.sin(2.0 * math.pi * 124.0 * t) * 0.09 + high_hiss * 0.11) * env * amp
            left[:] += hum
            right[:] += np.roll(hum, 19)

        def add_space_bed(t0, t1, amp=0.14):
            """Subtle spacecraft avionics / gyro / deep-space mechanical resonance bed (zero dead air, zero BGM)."""
            env = np.clip((t - t0) / 0.45, 0.0, 1.0) * np.clip((t1 - t) / 0.45, 0.0, 1.0)
            gyro = np.sin(2.0 * math.pi * 46.0 * t) * 0.32 + np.sin(2.0 * math.pi * 92.0 * t + 0.7) * 0.12
            bed = (sub_rumble * 0.52 + low_body * 0.24 + gyro) * env * amp
            left[:] += bed
            right[:] += np.roll(bed, 29)

        def add_servo_whir(t0, dur=2.2, f0=220.0, f1=410.0, amp=0.34):
            """Electric actuator / solar wing / landing leg / lunar rover wheel motor whir."""
            dt = t - t0
            mask = (dt >= 0.0) & (dt <= dur)
            p = np.clip(dt / max(dur, 1e-3), 0.0, 1.0)
            env = np.clip(dt / 0.15, 0.0, 1.0) * np.clip((dur - dt) / 0.20, 0.0, 1.0) * mask
            freq = f0 + (f1 - f0) * p
            phase = 2.0 * math.pi * (f0 * np.maximum(0.0, dt) + 0.5 * (f1 - f0) / max(dur, 1e-3) * np.maximum(0.0, dt) ** 2)
            whir = (np.sin(phase) * 0.52 + np.sin(phase * 2.0) * 0.24 + mid_roar * 0.26) * env * amp
            left[:] += whir
            right[:] += np.roll(whir, 11)

        def add_radio_squelch(t_hit, freq=1320.0, amp=0.34):
            """Authentic S-band mission control radio burst: static squelch + Roger tone + tail."""
            dt = t - t_hit
            sq1 = np.clip(dt / 0.015, 0.0, 1.0) * np.clip((0.09 - dt) / 0.02, 0.0, 1.0) * (dt >= 0.0) * (dt <= 0.09)
            sq2 = np.clip((dt - 0.18) / 0.015, 0.0, 1.0) * np.clip((0.26 - dt) / 0.02, 0.0, 1.0) * (dt >= 0.18) * (dt <= 0.26)
            static = (high_hiss * 0.58 + mid_roar * 0.42) * (sq1 + sq2 * 0.85) * amp * 0.85
            left[:] += static
            right[:] += np.roll(static, 9)
            add_radio_beep(t_hit + 0.06, freq=freq, dur=0.11, amp=amp * 0.92)

        def add_laser_scan(t0, dur=2.6, amp=0.28):
            """Pulsed optical geological spectrometer scan chirp for Tansuo lunar rover."""
            for k in range(int(dur / 0.42)):
                tk = t0 + k * 0.42
                dt = t - tk
                mask = (dt >= 0.0) & (dt <= 0.22)
                env = np.clip(dt / 0.015, 0.0, 1.0) * np.clip((0.22 - dt) / 0.06, 0.0, 1.0) * mask
                sweep = np.sin(2.0 * math.pi * (860.0 * np.maximum(0.0, dt) + 1800.0 * np.maximum(0.0, dt) ** 2)) * env * amp
                left[:] += sweep
                right[:] += np.roll(sweep, 7)

        def add_eva_steps(t_list, amp=0.42):
            """Muffled pressurized EVA boot crunches on lunar regolith."""
            for ts in t_list:
                dt = np.maximum(0.0, t - ts)
                mask = (t >= ts) & (t < ts + 0.35)
                thud = np.sin(2.0 * math.pi * 72.0 * np.exp(-dt * 6.0) * dt) * np.exp(-dt / 0.075)
                crunch = (low_body * 0.55 + mid_roar * 0.45) * np.exp(-dt / 0.06)
                sig = np.tanh((thud * 0.72 + crunch * 0.55) * mask * amp * 1.2) * amp
                left[:] += sig
                right[:] += np.roll(sig, 8)

        def add_airbag_touchdown(t_hit, amp=0.88):
            """Pneumatic 6-airbag desert touchdown double-bounce thump + sand dust settle."""
            add_cinema_boom(t_hit, amp=amp, freq=58.0, decay=0.38)
            add_cinema_boom(t_hit + 0.55, amp=amp * 0.58, freq=50.0, decay=0.32)
            add_gas_puff(t_hit + 0.05, dur=1.4, amp=0.42)

        if shot_id == "shot0":
            # Cinema cold open: deep sub-bass title impact + lunar EVA comms + rising pre-launch tension swell
            add_space_bed(0.0, duration, amp=0.18)
            add_cinema_boom(0.25, amp=0.84, freq=48.0, decay=1.15)
            add_radio_squelch(1.35, freq=1280.0, amp=0.32)
            add_radio_beep(1.68, freq=1620.0, dur=0.11, amp=0.26)
            add_cabin_hum(0.0, duration, amp=0.20)
            add_eva_steps([3.1, 3.85, 4.6], amp=0.34)
            add_radio_squelch(5.15, freq=1180.0, amp=0.30)
            # Rising sub-bass pre-ignition tension bridging directly into Act 1 launchpad
            swell = np.clip((t - 6.4) / 2.6, 0.0, 1.0) ** 1.5
            add_rocket_roar(swell, intensity=0.48, crackle_amt=0.14)
        elif shot_id == "shot1":
            # Pad LOX venting + umbilical swing-arm clanks + T-5..T-0 countdown -> deluge -> 21-engine ignition (6.2s)
            # -> clamp release liftoff bang (8.2s) -> Max-Q roar (11.5-17s) -> staging (21.6s) -> fairing (23.4s) -> LEO 2nd-stage burn (26.2-33s)
            add_gas_puff(0.05, 6.2, amp=0.40)
            add_metal_latch(3.6, amp=0.58)                            # Umbilical tower arm retract
            add_metal_latch(4.8, amp=0.62)
            for bt in [1.2, 2.2, 3.2, 4.2, 5.2]:
                add_radio_beep(bt, freq=1000.0, dur=0.11, amp=0.38)
            add_radio_beep(6.2, freq=1520.0, dur=0.26, amp=0.45)      # T-0 IGNITION!
            deluge = np.clip((t - 4.6) / 1.4, 0.0, 1.0) * (1.0 - np.clip((t - 6.6) / 0.6, 0.0, 1.0))
            add_rocket_roar(deluge, intensity=0.54, crackle_amt=0.22)
            add_cinema_boom(6.2, amp=0.94, freq=42.0, decay=1.05)     # 21-engine ignition shockwave!
            add_pyro_bang(8.2, amp=0.86, freq=95.0, decay=0.28)       # Hold-down clamp release at T_LIFTOFF = 8.2s!
            ign_burst = np.exp(-np.maximum(0.0, t - 6.2) / 0.65) * (t >= 6.2)
            maxq_boost = np.clip((t - 11.2) / 1.6, 0.0, 1.0) * (1.0 - np.clip((t - 16.5) / 1.8, 0.0, 1.0)) * 0.28
            roar_env = np.clip((t - 6.2) / 0.45, 0.0, 1.0) * (1.0 - np.clip((t - 26.0) / 1.0, 0.0, 1.0))
            add_rocket_roar(roar_env + ign_burst * 0.45 + maxq_boost, intensity=0.84, crackle_amt=0.68)
            add_pyro_bang(21.6, amp=0.92, freq=110.0)                 # Twin booster sep (T_STAGING = 21.6s)
            add_gas_puff(21.7, 0.9, amp=0.46)
            add_pyro_bang(23.4, amp=0.86, freq=185.0)                 # Fairing jettison (T_FAIRING = 23.4s)
            stage2 = np.clip((t - 25.0) / 0.8, 0.0, 1.0) * (1.0 - np.clip((t - 32.4) / 0.6, 0.0, 1.0))
            add_rocket_roar(stage2, intensity=0.56, crackle_amt=0.22) # Continuous LEO 2nd-stage thrust
            add_radio_squelch(27.6, freq=1340.0, amp=0.32)
        elif shot_id == "shot1_5":
            # Frame-synced: LEO coast RCS (0-5.2s) -> TLI ignition & burn (5.25-12.0s) -> Stage sep bolt (13.4s) -> coast & solar wings
            add_space_bed(0.0, duration, amp=0.20)
            for pt in [0.8, 2.4, 4.0]:
                add_gas_puff(pt, 0.55, amp=0.44)
            add_radio_squelch(4.5, freq=1240.0, amp=0.30)
            add_cinema_boom(5.25, amp=0.86, freq=48.0, decay=0.75)    # T_TLI_START = 5.25s ignition thump!
            burn = np.clip((t - 5.25) / 0.45, 0.0, 1.0) * (1.0 - np.clip((t - 12.0) / 0.6, 0.0, 1.0))
            add_rocket_roar(burn, intensity=0.86, crackle_amt=0.38)   # Full TLI burn (5.25 - 12.0s)
            add_pyro_bang(13.4, amp=0.90, freq=155.0)                 # T_SEP_BOLT = 13.4s stage separation!
            add_metal_latch(13.55, amp=0.72)
            add_gas_puff(14.0, 0.95, amp=0.48)
            add_radio_squelch(15.2, freq=1320.0, amp=0.32)
            add_servo_whir(16.8, dur=3.4, f0=190.0, f1=340.0, amp=0.36)
            add_metal_latch(20.2, amp=0.68)
            add_gas_puff(21.4, 0.75, amp=0.42)
            add_radio_squelch(22.2, freq=1420.0, amp=0.30)
        elif shot_id == "shot2":
            # Frame-synced: Lunar approach (0-8.4s) -> RCS flip alignment (8.4-13.5s) -> LOI retro-burn (14.05-19.8s) -> Solar wings (21.0s)
            add_space_bed(0.0, duration, amp=0.20)
            add_radio_squelch(2.2, freq=1220.0, amp=0.28)
            add_gas_puff(4.8, 0.55, amp=0.40)
            for pt in [8.4, 9.8, 11.4, 12.8]:                         # T_RCS_ALIGN = 8.4s attitude flip!
                add_gas_puff(pt, 0.52, amp=0.46)
            add_radio_squelch(13.3, freq=1280.0, amp=0.30)
            add_cinema_boom(14.05, amp=0.84, freq=48.0, decay=0.70)   # T_LOI_START = 14.05s ignition!
            loi = np.clip((t - 14.05) / 0.45, 0.0, 1.0) * (1.0 - np.clip((t - 19.8) / 0.65, 0.0, 1.0))
            add_rocket_roar(loi, intensity=0.88, crackle_amt=0.34)    # Full LOI retro-burn (14.05 - 19.8s)
            add_servo_whir(21.0, dur=3.2, f0=210.0, f1=380.0, amp=0.38) # T_SOLAR_OPEN = 21.0s!
            add_metal_latch(24.2, amp=0.74)
            add_radio_squelch(24.8, freq=1420.0, amp=0.32)
            add_gas_puff(25.8, 0.65, amp=0.38)
        elif shot_id == "shot3":
            # Frame-synced night launch: LOX hiss + arm retract (2.2s) + T-3..T-0 -> 21-engine ignition (3.6s)
            # -> clamp release liftoff bang (5.2s) -> Max-Q roar (8.5-12.5s) -> staging (14.5s) -> LES (16.0s) -> LEO burn (17.8-22s)
            add_gas_puff(0.05, 3.6, amp=0.42)
            add_metal_latch(2.2, amp=0.60)
            for bt in [0.6, 1.6, 2.6]:
                add_radio_beep(bt, freq=1000.0, dur=0.11, amp=0.38)
            add_radio_beep(3.6, freq=1520.0, dur=0.24, amp=0.45)      # T_IGNITION = 3.6s!
            deluge = np.clip((t - 2.6) / 1.0, 0.0, 1.0) * (1.0 - np.clip((t - 4.0) / 0.5, 0.0, 1.0))
            add_rocket_roar(deluge, intensity=0.52, crackle_amt=0.20)
            add_cinema_boom(3.6, amp=0.95, freq=42.0, decay=0.95)     # 21-engine night ignition shockwave!
            add_pyro_bang(5.2, amp=0.88, freq=95.0, decay=0.26)       # Hold-down clamp release at T_LIFTOFF = 5.2s!
            ign_burst = np.exp(-np.maximum(0.0, t - 3.6) / 0.55) * (t >= 3.6)
            maxq_boost = np.clip((t - 8.2) / 1.2, 0.0, 1.0) * (1.0 - np.clip((t - 12.2) / 1.4, 0.0, 1.0)) * 0.28
            roar_env = np.clip((t - 3.6) / 0.42, 0.0, 1.0) * (1.0 - np.clip((t - 17.6) / 0.8, 0.0, 1.0))
            add_rocket_roar(roar_env + ign_burst * 0.46 + maxq_boost, intensity=0.86, crackle_amt=0.70)
            add_pyro_bang(14.5, amp=0.92, freq=115.0)                 # T_STAGING = 14.5s!
            add_gas_puff(14.6, 0.8, amp=0.46)
            add_pyro_bang(16.0, amp=0.86, freq=200.0)                 # T_FAIRING/LES = 16.0s!
            stage2 = np.clip((t - 17.0) / 0.6, 0.0, 1.0) * (1.0 - np.clip((t - 21.5) / 0.5, 0.0, 1.0))
            add_rocket_roar(stage2, intensity=0.56, crackle_amt=0.22)
            add_metal_latch(18.5, amp=0.70)
            add_radio_squelch(19.5, freq=1380.0, amp=0.32)
        elif shot_id == "shot3_5":
            # Pressurized Mengzhou cabin life-support + console telemetry pings + RCS micro-taps + radio squelch
            add_cabin_hum(0.0, duration, amp=0.36)
            add_space_bed(0.0, duration, amp=0.16)
            add_radio_squelch(1.1, freq=1240.0, amp=0.28)
            add_gas_puff(3.4, 0.50, amp=0.30)
            add_radio_beep(5.1, freq=1100.0, dur=0.08, amp=0.22)
            add_radio_squelch(6.8, freq=1420.0, amp=0.28)
            add_gas_puff(8.2, 0.45, amp=0.26)
        elif shot_id == "shot4":
            # Continuous orbital rendezvous RCS + proximity radar pings -> hard dock -> airlock hiss & hatch servo -> undock RCS
            add_space_bed(0.0, duration, amp=0.20)
            for pt in [0.8, 2.5, 4.4, 6.5, 8.6, 10.4]:
                add_gas_puff(pt, 0.48, amp=0.46)
            for rt in [1.6, 3.6, 5.6, 7.6, 9.6, 11.2]:
                add_radio_beep(rt, freq=1160.0 + (rt * 30.0), dur=0.08, amp=0.22)
            add_metal_latch(12.2, amp=0.92)                          # Hard dock capture lock!
            add_radio_squelch(12.8, freq=1480.0, amp=0.34)
            add_gas_puff(13.2, 1.8, amp=0.44)                        # Hatch pressure equalization hiss
            add_servo_whir(15.2, dur=2.4, f0=180.0, f1=310.0, amp=0.32) # Docking ring retract & hatch open
            add_cabin_hum(15.0, 20.8, amp=0.30)                      # Pressurized transfer vestibule
            add_radio_squelch(18.6, freq=1320.0, amp=0.28)
            add_metal_latch(21.0, amp=0.82)                          # Undock release
            add_gas_puff(21.4, 1.05, amp=0.50)
            add_gas_puff(23.6, 0.75, amp=0.44)
            add_gas_puff(25.8, 0.70, amp=0.40)
            add_radio_squelch(26.2, freq=1380.0, amp=0.28)
        elif shot_id == "shot5":
            # Powered descent -> prop stage sep -> leg deploy -> soft touchdown -> orbital watch -> EVA, rover & flag
            add_space_bed(17.5, duration, amp=0.16)
            desc = (1.0 - np.clip((t - 17.4) / 0.35, 0.0, 1.0))
            add_rocket_roar(desc, intensity=0.86, crackle_amt=0.42)
            add_pyro_bang(5.6, amp=0.88, freq=150.0)                 # Propulsion stage jettison!
            add_servo_whir(6.6, dur=1.8, f0=170.0, f1=320.0, amp=0.36) # Landing legs deploy actuator
            add_metal_latch(8.2, amp=0.76)                           # Landing legs lock deployed
            add_cinema_boom(17.55, amp=0.88, freq=56.0, decay=0.55)  # Soft touchdown thud
            add_radio_squelch(18.0, freq=1360.0, amp=0.34)           # Touchdown confirmed!
            add_cabin_hum(18.8, 22.0, amp=0.32)                      # Orbital Mengzhou crewmember cut
            add_radio_beep(20.6, freq=1220.0, dur=0.09, amp=0.24)
            # Lunar surface EVA: suit life-support, regolith footsteps, Tansuo rover motor & laser survey, flag lock
            add_cabin_hum(22.0, 35.6, amp=0.22)                      # EVA suit life-support fan/comms bed
            add_eva_steps([22.4, 23.1, 23.8, 24.5], amp=0.42)
            add_servo_whir(25.0, dur=3.8, f0=150.0, f1=260.0, amp=0.34) # Tansuo rover electric drive
            add_laser_scan(26.6, dur=3.0, amp=0.30)                  # Geological laser spectrometer scan
            add_radio_squelch(29.8, freq=1280.0, amp=0.32)
            add_eva_steps([30.8, 31.5, 32.2], amp=0.40)
            add_metal_latch(32.8, amp=0.68)                          # Five-Star Red Flag pole lock
            add_radio_squelch(33.8, freq=1480.0, amp=0.34)           # EVA salute & Earthrise comms
        else:  # shot6 (38.0s)
            # Lunar ascent -> orbital rendezvous RCS -> 2nd dock & sample transfer -> TEI -> hypersonic reentry -> chutes & airbag landing
            add_space_bed(8.4, 24.6, amp=0.18)
            add_cinema_boom(1.35, amp=0.84, freq=50.0, decay=0.55)
            asc = np.clip((t - 1.35) / 0.3, 0.0, 1.0) * (1.0 - np.clip((t - 8.6) / 0.4, 0.0, 1.0))
            add_rocket_roar(asc, intensity=0.96, crackle_amt=0.55)
            add_gas_puff(9.1, 0.55, amp=0.44)
            add_gas_puff(10.8, 0.55, amp=0.44)
            add_radio_beep(10.0, freq=1260.0, dur=0.09, amp=0.24)
            add_radio_beep(11.6, freq=1380.0, dur=0.09, amp=0.24)
            add_metal_latch(13.0, amp=0.90)                          # 2nd orbit dock lock
            add_radio_squelch(13.5, freq=1460.0, amp=0.32)
            add_cabin_hum(14.2, 20.4, amp=0.34)                      # Crew & sample transfer tunnel
            add_gas_puff(15.0, 0.95, amp=0.40)
            add_servo_whir(16.2, dur=2.0, f0=190.0, f1=310.0, amp=0.30) # Sample canister lock
            add_metal_latch(18.6, amp=0.72)                          # Return hatch sealed
            add_radio_squelch(19.2, freq=1320.0, amp=0.28)
            tei = np.clip((t - 20.6) / 0.4, 0.0, 1.0) * (1.0 - np.clip((t - 24.0) / 0.4, 0.0, 1.0))
            add_rocket_roar(tei, intensity=0.86, crackle_amt=0.36)
            reent = np.clip((t - 24.5) / 0.55, 0.0, 1.0) * (1.0 - np.clip((t - 30.8) / 0.6, 0.0, 1.0))
            add_rocket_roar(reent, intensity=1.12, crackle_amt=0.72) # Hypersonic plasma roar!
            add_pyro_bang(31.3, amp=0.90, freq=95.0, decay=0.32)     # Triple main chutes mortar & snap!
            wind = np.clip((t - 31.4) / 0.6, 0.0, 1.0) * (1.0 - np.clip((t - 36.6) / 0.7, 0.0, 1.0))
            left[:] += np.tanh((mid_roar * 0.55 + high_hiss * 0.28) * wind * 0.74) * 0.56
            right[:] += np.tanh((np.roll(mid_roar, 23) * 0.55 + np.roll(high_hiss, 23) * 0.28) * wind * 0.74) * 0.56
            add_airbag_touchdown(35.8, amp=0.88)                     # 6-airbag desert touchdown bounce!
            add_radio_squelch(36.7, freq=1520.0, amp=0.36)           # Mission complete recovery comms!

        # Gentle edge de-click + cinema soft limiter (high punchy loudness, zero peak-crush, zero clipping)
        fade_len = min(int(0.08 * sr), n // 4)
        if fade_len > 0:
            ramp = np.linspace(0.0, 1.0, fade_len)
            left[:fade_len] *= ramp; right[:fade_len] *= ramp
            left[-fade_len:] *= ramp[::-1]; right[-fade_len:] *= ramp[::-1]

        left = np.tanh(left * 1.05) * 0.92
        right = np.tanh(right * 1.05) * 0.92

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


def is_valid_mp4(mp4_path: Path, expected_dur: float) -> bool:
    """用 ffprobe 校验 MP4 是否完整有效（避免断点续渲误跳过上次中断留下的残缺文件）。"""
    if not mp4_path.is_file() or mp4_path.stat().st_size < 100_000:
        return False
    if shutil.which("ffprobe") is None:
        return True
    try:
        res = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(mp4_path),
            ],
            capture_output=True, text=True, timeout=10,
        )
        if res.returncode != 0 or not res.stdout.strip():
            return False
        dur = float(res.stdout.strip())
        return dur >= max(1.0, expected_dur * 0.85)
    except Exception:
        return False


def launch_best_browser(playwright_obj, want_gpu: bool, probe_url: str, local_three_bytes: Optional[bytes], require_gpu: bool = False):
    """
    自动探测当前环境可用的最快 Chromium WebGL + 截图组合，彻底杜绝 Colab 无头 GPU 下
    Page.screenshot 超时挂死的问题。
    """
    common_args = [
        "--no-sandbox",
        "--disable-gpu-sandbox",
        "--disable-dev-shm-usage",
        "--enable-webgl",
        "--enable-gpu-rasterization",
        "--ignore-gpu-blocklist",
        "--autoplay-policy=no-user-gesture-required",
    ]
    candidates = []
    if want_gpu:
        if sys.platform.startswith("linux"):
            import os as _os
            if _os.environ.get("DISPLAY"):
                # 0) Xvfb 虚拟显示器 + 有头模式 GPU（Colab NVIDIA L4/T4 优先试 EGL 与 Vulkan）
                candidates.append((
                    "GPU-Xvfb-EGL-Native",
                    dict(headless=False, args=common_args + [
                        "--use-gl=egl",
                    ]),
                ))
                candidates.append((
                    "GPU-Xvfb-Vulkan",
                    dict(headless=False, args=common_args + [
                        "--use-gl=angle", "--use-angle=vulkan", "--enable-features=Vulkan",
                    ]),
                ))
                candidates.append((
                    "GPU-Xvfb-EGL",
                    dict(headless=False, args=common_args + [
                        "--use-gl=angle", "--use-angle=gl-egl",
                    ]),
                ))
                candidates.append((
                    "GPU-Xvfb-GLES-EGL",
                    dict(headless=False, args=common_args + [
                        "--use-gl=angle", "--use-angle=gles-egl",
                    ]),
                ))
            # Headless native EGL candidate
            candidates.append((
                "GPU-EGL-Native (headless=new)",
                dict(headless=True, channel="chromium", args=common_args + [
                    "--use-gl=egl",
                ]),
            ))
            # 1) Full Chromium (--headless=new) + Vulkan (NVIDIA L4/T4 最快且截图不挂死)
            candidates.append((
                "GPU-Vulkan (headless=new)",
                dict(headless=True, channel="chromium", args=common_args + [
                    "--use-gl=angle", "--use-angle=vulkan", "--enable-features=Vulkan",
                ]),
            ))
            # 2) Full Chromium (--headless=new) + EGL
            candidates.append((
                "GPU-EGL (headless=new)",
                dict(headless=True, channel="chromium", args=common_args + [
                    "--use-gl=angle", "--use-angle=gl-egl",
                ]),
            ))
            # 3) Legacy headless shell + Vulkan
            candidates.append((
                "GPU-Vulkan (shell)",
                dict(headless=True, args=common_args + [
                    "--use-gl=angle", "--use-angle=vulkan", "--enable-features=Vulkan",
                ]),
            ))
        else:
            candidates.append((
                "GPU-ANGLE",
                dict(headless=True, args=common_args + ["--use-gl=angle"]),
            ))

    if not require_gpu:
        # Guaranteed safe fallback: SwiftShader software WebGL (never hangs Page.screenshot)
        candidates.append((
            "SwiftShader (稳定兜底)",
            dict(headless=True, args=common_args + [
                "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            ]),
        ))

    last_err = None
    for label, launch_kwargs in candidates:
        browser = None
        try:
            print(f"[引擎探测] 测试 {label} ...", flush=True)
            browser = playwright_obj.chromium.launch(**launch_kwargs)
            ctx = browser.new_context(viewport={"width": 640, "height": 360}, device_scale_factor=1)
            page = ctx.new_page()
            if local_three_bytes is not None:
                page.route(
                    "**/*three*.js*",
                    lambda route: route.fulfill(status=200, content_type="application/javascript", body=local_three_bytes),
                )
            page.goto(probe_url, wait_until="domcontentloaded", timeout=20000)
            page.wait_for_function("() => typeof window.THREE !== 'undefined'", timeout=15000)
            page.wait_for_selector("canvas", timeout=15000)
            page.wait_for_timeout(150)
            gl_info = page.evaluate("""() => {
                try {
                    const c = document.querySelector('canvas');
                    const gl = c && (c.getContext('webgl2') || c.getContext('webgl'));
                    if (!gl) return 'no-webgl';
                    const ext = gl.getExtension('WEBGL_debug_renderer_info');
                    const r = (ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)) || gl.getParameter(gl.RENDERER);
                    return r ? String(r) : 'unknown';
                } catch (e) { return 'err:' + e.message; }
            }""")
            gl_str = str(gl_info or "").strip()
            gl_low = gl_str.lower()
            if not gl_str or gl_low in ("none", "null", "unknown", "no-webgl") or gl_low.startswith("err:"):
                raise RuntimeError(f"WebGL 渲染器无效（{gl_str}）")
            if require_gpu and (
                "swiftshader" in gl_low
                or "llvmpipe" in gl_low
                or "software" in gl_low
                or "softpipe" in gl_low
            ):
                raise RuntimeError(f"未命中硬件 GPU（实际为 {gl_str}），拒绝浪费 GPU 计费")
            t_s = time.time()
            # 实测 1 帧截图，验证合成器读回不会超时挂死
            _ = page.screenshot(type="jpeg", quality=85, animations="disabled", timeout=10000)
            dt_ms = (time.time() - t_s) * 1000.0
            ctx.close()
            print(f"[引擎就绪] 选用 {label} | WebGL: {gl_info} | 首帧截图耗时 {dt_ms:.0f}ms", flush=True)
            return browser
        except Exception as e:
            last_err = e
            print(f"[引擎探测] {label} 不可用（{str(e).splitlines()[0][:120]}），自动尝试下一方案...", flush=True)
            if browser is not None:
                try:
                    browser.close()
                except Exception:
                    pass
    raise RuntimeError(f"所有 Chromium 渲染模式均不可用：{last_err}")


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
    url = f"{base_url}/{rel_path}?render=1"

    print(f"\n[渲染开始] {title}", flush=True)
    print(f"  源文件 : {rel_path}", flush=True)
    print(f"  分辨率 : {width}x{height} @ {fps}fps | 时长 {duration:.1f}s ({total_frames} 帧) | 音轨: {'AAC 192k' if with_audio else '静音'}", flush=True)
    print(f"  输出至 : {out_mp4}", flush=True)

    with tempfile.TemporaryDirectory(prefix=f"lunar_{shot_id}_") as tmp_dir:
        tmp_dir_path = Path(tmp_dir)
        tmp_wav: Optional[Path] = None
        if with_audio:
            tmp_wav = tmp_dir_path / f"{shot_id}.tmp.wav"
            synthesize_shot_audio_wav(shot_id, duration, tmp_wav)
            print("  [1/3] 音效合成完成，正在启动无头渲染页面...", flush=True)

        local_mp4 = tmp_dir_path / out_mp4.name
        ffmpeg_log = tmp_dir_path / "ffmpeg.log"

        context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
        page = context.new_page()

        if local_three_bytes is not None:
            def fulfill_three(route):
                route.fulfill(status=200, content_type="application/javascript", body=local_three_bytes)
            page.route("**/*three*.js*", fulfill_three)

        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("() => typeof window.THREE !== 'undefined'", timeout=30000)
        page.wait_for_selector("canvas", timeout=30000)

        gl_renderer = page.evaluate("""() => {
            try {
                const c = document.querySelector('canvas');
                const gl = c && (c.getContext('webgl2') || c.getContext('webgl'));
                if (!gl) return 'unknown';
                const ext = gl.getExtension('WEBGL_debug_renderer_info');
                return ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
            } catch (e) { return 'error:' + e.message; }
        }""")
        print(f"  [2/3] 页面与 WebGL 就绪（渲染器: {gl_renderer}）", flush=True)

        hide_ui_for_cinema(page, hide_hud=hide_hud)

        has_render_hook = page.evaluate("() => typeof window.__renderFrame === 'function'")
        if not has_render_hook:
            page.evaluate("() => window.postMessage({ type: 'REEL_PAUSE' }, '*')")

        if has_render_hook:
            page.evaluate("() => window.__renderFrame(0)")
        else:
            page.evaluate("() => window.postMessage({ type: 'REEL_SEEK', time: 0 }, '*')")
        page.wait_for_timeout(120)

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
        # Theatrical IMAX film grading: subtle S-curve contrast, gentle cinema vignette, fine 1.5% film grain
        cinema_vf = "eq=contrast=1.06:saturation=1.08:brightness=-0.01,vignette=PI/6.5,noise=alls=4:allf=t+u"
        ffmpeg_cmd.extend([
            "-vf", cinema_vf,
            "-c:v", "libx264",
            "-preset", preset,
            "-crf", str(crf),
            "-pix_fmt", "yuv420p",
        ])
        if tmp_wav is not None:
            ffmpeg_cmd.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
        ffmpeg_cmd.extend(["-movflags", "+faststart", str(local_mp4)])

        print("  [3/3] 开始逐帧渲染并实时编码...", flush=True)
        t0 = time.time()
        with ffmpeg_log.open("wb") as log_f:
            proc = subprocess.Popen(
                ffmpeg_cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=log_f,
            )
            try:
                log_step = max(1, fps // 2)  # 每 0.5 秒（15 帧）打印一次，Colab 实时可见
                for i in range(total_frames):
                    t_sec = min(i / fps, duration)
                    if has_render_hook:
                        page.evaluate("(t) => window.__renderFrame(t)", t_sec)
                    else:
                        page.evaluate("(t) => window.postMessage({ type: 'REEL_SEEK', time: t }, '*')", t_sec)
                        page.wait_for_timeout(20)

                    if jpeg_quality is not None:
                        frame_bytes = page.screenshot(type="jpeg", quality=jpeg_quality, animations="disabled", timeout=60000)
                    else:
                        frame_bytes = page.screenshot(type="png", animations="disabled", timeout=60000)

                    proc.stdin.write(frame_bytes)

                    if i == 0 or (i + 1) % log_step == 0 or (i + 1) == total_frames:
                        elapsed = time.time() - t0
                        pct = (i + 1) / total_frames * 100.0
                        fps_real = (i + 1) / max(elapsed, 1e-6)
                        eta = (total_frames - (i + 1)) / max(fps_real, 1e-6)
                        print(
                            f"  进度: {i + 1:4d}/{total_frames} ({pct:5.1f}%) | "
                            f"速率 {fps_real:4.1f} 帧/秒 | 预计剩余 {eta:5.1f}s",
                            flush=True,
                        )
            finally:
                if proc.stdin:
                    proc.stdin.close()
                ret = proc.wait()
                context.close()

        if ret != 0:
            stderr_out = ffmpeg_log.read_text(encoding="utf-8", errors="ignore")
            raise RuntimeError(f"FFmpeg 编码失败（退出码 {ret}）：\n{stderr_out[-1000:]}")

        shutil.copy2(local_mp4, out_mp4)

    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[完成] {out_mp4.name} ({size_mb:.2f} MB，耗时 {time.time() - t0:.1f}s)", flush=True)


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
    parser.add_argument("--gpu", action="store_true", help="尝试启用硬件 GPU 加速（适合本地独立显卡或 Colab L4/T4 环境）")
    parser.add_argument("--resume", action="store_true", help="跳过输出目录中已渲染完成的单幕 MP4，支持断点续渲")
    parser.add_argument("--require-gpu", action="store_true", help="强制要求硬件 GPU，若退回 CPU 软渲则立即退出避免浪费算力")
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

    rendered_files: List[Path] = []
    try:
        with sync_playwright() as p:
            probe_url = f"{base_url}/{targets[0][1]}?render=1"
            browser = launch_best_browser(p, want_gpu=args.gpu, probe_url=probe_url, local_three_bytes=local_three_bytes, require_gpu=args.require_gpu)
            try:
                for shot_id, rel_path, default_dur, title in targets:
                    dur = args.duration if args.duration is not None else default_dur
                    shot_mp4 = out_dir / f"{shot_id}_{width}x{height}_{args.fps}fps.mp4"
                    # 清理旧版遗留的 .tmp.wav 垃圾文件
                    old_wav = shot_mp4.with_suffix(".tmp.wav")
                    if old_wav.is_file():
                        old_wav.unlink(missing_ok=True)
                    if args.resume and is_valid_mp4(shot_mp4, dur):
                        print(f"\n[跳过已完成] {shot_mp4.name} ({shot_mp4.stat().st_size / (1024 * 1024):.2f} MB)", flush=True)
                        rendered_files.append(shot_mp4)
                        continue
                    elif args.resume and shot_mp4.is_file():
                        print(f"\n[清理残缺文件] 检测到未完成的 {shot_mp4.name}，将重新渲染...", flush=True)
                        shot_mp4.unlink(missing_ok=True)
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
