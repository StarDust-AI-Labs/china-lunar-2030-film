#!/usr/bin/env python3
"""
2030 中国载人登月 3D 交互短片 —— 离线逐帧渲染导出 MP4 脚本（Playwright + FFmpeg）

功能：
  - 内置本地临时 HTTP 服务器，无需手动起服务
  - 自动拦截 Three.js CDN 请求并优先使用仓库内置 vendor/three.r128.min.js，完全离线稳定运行
  - 通过无头 Chromium 精确控制 Three.js 场景时间步进（完全不掉帧、不吃实时显卡）
  - 实时通过管道将无损 PNG 帧送入 FFmpeg 编码为 H.264 MP4（不产生海量临时图片）
  - 支持单镜导出，或自动按任务时序渲染全部 7 幕并无缝拼接为 212 秒完整成片

依赖安装：
  pip install playwright
  playwright install chromium
  # 并确保系统已安装 ffmpeg（macOS: brew install ffmpeg / Ubuntu: sudo apt install ffmpeg）

常用示例：
  # 导出 212 秒全任务 7 幕完整成片（默认 1920x804 IMAX 2.39:1, 30fps）
  python3 scripts/render_mp4.py

  # 导出 16:9 1080p 60fps 高帧率完整成片
  python3 scripts/render_mp4.py --width 1920 --height 1080 --fps 60

  # 仅导出单个镜头（如镜头 1 或镜头 4）
  python3 scripts/render_mp4.py --shot shot1
  python3 scripts/render_mp4.py --shot shot4 --fps 60

  # 快速冒烟测试（仅渲染镜头 1 前 2 秒）
  python3 scripts/render_mp4.py --shot shot1 --duration 2.0 --fps 15
"""

import argparse
import functools
import http.server
import math
import shutil
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOCAL_THREE = REPO_ROOT / "vendor" / "three.r128.min.js"

# 全部 7 幕镜头定义：(ID, 相对路径, 标准时长秒, 标题)
SHOTS: List[Tuple[str, str, float, str]] = [
    ("shot1",   "shots/shot1_cz10_launch.html",         33.0, "ACT 01 · 首次发射 · 揽月着陆器出征"),
    ("shot1_5", "shots/shot1_5_tli_separation.html",    24.0, "ACT 02 · 地月转移 · 船箭分离奔月"),
    ("shot2",   "shots/shot2_lanyue_lunar_orbit.html",  28.0, "ACT 03 · 38万公里 · 环月近月制动"),
    ("shot3",   "shots/shot3_mengzhou_launch.html",     33.0, "ACT 04 · 二次发射 · 梦舟载人出征"),
    ("shot4",   "shots/shot4_lunar_orbit_docking.html", 28.0, "ACT 05 · 环月交会对接 · 航天员转移"),
    ("shot5",   "shots/shot5_lunar_descent_landing.html", 32.0, "ACT 06 · 动力下降 · 月面软着陆与红旗"),
    ("shot6",   "shots/shot6_ascent_docking_return.html", 34.0, "ACT 07 · 月面起飞 · 二次对接 · 凯旋返回地球"),
]

SHOT_MAP = {s[0]: s for s in SHOTS}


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
):
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    total_frames = max(1, int(math.ceil(duration * fps)))
    url = f"{base_url}/{rel_path}"

    print(f"\n[渲染开始] {title}")
    print(f"  源文件 : {rel_path}")
    print(f"  分辨率 : {width}x{height} @ {fps}fps | 时长 {duration:.1f}s ({total_frames} 帧)")
    print(f"  输出至 : {out_mp4}")

    context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
    page = context.new_page()

    if local_three_bytes is not None:
        def fulfill_three(route):
            route.fulfill(status=200, content_type="application/javascript", body=local_three_bytes)
        page.route("**/*three*.js*", fulfill_three)

    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_function("() => typeof window.THREE !== 'undefined'", timeout=30000)
    # 等待页面脚本初始化并挂载 WebGL 画布
    page.wait_for_selector("canvas", timeout=30000)

    hide_ui_for_cinema(page, hide_hud=hide_hud)

    # 检测当前镜头使用哪种时间步进接口
    has_render_hook = page.evaluate("() => typeof window.__renderFrame === 'function'")
    if not has_render_hook:
        # shot1_5 使用 REEL_PAUSE / REEL_SEEK postMessage 控制
        page.evaluate("() => window.postMessage({ type: 'REEL_PAUSE' }, '*')")

    # 预热首帧，确保着色器编译与贴图上传完成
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
        "-c:v", "libx264",
        "-preset", preset,
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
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
        description="离线逐帧渲染《2030 中国载人登月》Three.js 3D 交互短片为标准 MP4 视频"
    )
    parser.add_argument(
        "--shot",
        default="all",
        choices=["all"] + [s[0] for s in SHOTS],
        help="要渲染的镜头（默认 all：渲染全部 7 幕并拼接为 212 秒完整成片）",
    )
    parser.add_argument("--width", type=int, default=1920, help="视频宽度像素（需为偶数，默认 1920）")
    parser.add_argument("--height", type=int, default=804, help="视频高度像素（需为偶数，默认 804 对应 2.39:1 IMAX；16:9 请用 1080）")
    parser.add_argument("--fps", type=int, default=30, help="输出帧率（默认 30，高帧率可用 60）")
    parser.add_argument("--crf", type=int, default=18, help="H.264 CRF 画质参数（数值越小画质越高，默认 18）")
    parser.add_argument("--preset", default="medium", help="FFmpeg x264 编码预设（默认 medium）")
    parser.add_argument("--duration", type=float, default=None, help="可选：覆盖单镜渲染时长（秒），便于快速测试")
    parser.add_argument("--out-dir", default="output", help="输出目录（默认项目根目录下 output/）")
    parser.add_argument("--hide-hud", action="store_true", help="隐藏左上/右下角遥测参数与品牌角标（保留底部电影字幕）")
    parser.add_argument("--jpeg-quality", type=int, default=None, help="可选：使用 JPEG 管道加速截图（如 95）；默认使用无损 PNG")
    parser.add_argument("--three-js", default=None, help="可选：指定本地 three.min.js 路径（默认自动使用 vendor/three.r128.min.js）")
    parser.add_argument("--gpu", action="store_true", help="尝试启用硬件 GPU 加速（适合本地独立显卡环境）")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.width % 2 != 0 or args.height % 2 != 0:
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
                    shot_mp4 = out_dir / f"{shot_id}_{args.width}x{args.height}_{args.fps}fps.mp4"
                    render_single_shot(
                        browser=browser,
                        base_url=base_url,
                        shot_id=shot_id,
                        rel_path=rel_path,
                        duration=dur,
                        title=title,
                        out_mp4=shot_mp4,
                        width=args.width,
                        height=args.height,
                        fps=args.fps,
                        crf=args.crf,
                        preset=args.preset,
                        hide_hud=args.hide_hud,
                        jpeg_quality=args.jpeg_quality,
                        local_three_bytes=local_three_bytes,
                    )
                    rendered_files.append(shot_mp4)
            finally:
                browser.close()

        if args.shot == "all" and len(rendered_files) > 1:
            final_mp4 = out_dir / f"china_lunar_2030_full_{args.width}x{args.height}_{args.fps}fps.mp4"
            concat_mp4s(rendered_files, final_mp4)
    finally:
        httpd.shutdown()
        httpd.server_close()


if __name__ == "__main__":
    main()
