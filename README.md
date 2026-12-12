# 2030 中国载人登月 · 3D 电影级交互短片工程（China 2030 Crewed Lunar Landing）

基于 Three.js 构建的中国 2030 年前载人登月官方任务架构（**“两次发射、环月对接”**）IMAX 2.39:1 宽银幕 3D 实时渲染工程，全片共 7 幕、总时长 212 秒。

## 目录结构

- `shots/` — 独立可运行的单镜交互式 HTML 文件（共 7 幕）：
  - `shot1_cz10_launch.html`（33.0s）：海南文昌 3 号工位晚霞首次发射 · 88.8m 长征十号（揽月无逃逸塔构型）→ 助推器分离 → 近地轨道抛整流罩
  - `shot1_5_tli_separation.html`（24.0s）：近地轨道芯三级双 YF-75E 氢氧发动机点火奔月加速（10.9 km/s）→ 85mm 长焦船箭分离 → 告别蔚蓝地球奔向月球
  - `shot2_lanyue_lunar_orbit.html`（28.0s）：38 万公里环月轨道巨月序幕 → 揽月入画 → RCS 调姿 → 近月制动逆向点火 → 展开太阳翼
  - `shot3_mengzhou_launch.html`（33.0s）：二次发射 · 92.5m 长征十号载人构型（含针状逃逸塔与梦舟载人飞船）→ 抛逃逸塔与梦舟展翼亮相
  - `shot4_lunar_orbit_docking.html`（28.0s）：200 km 环月轨道交会对接 · “梦舟”与“揽月”对接及航天员转移（5 幕 IMAX 运镜与 ACES 调色）
  - `shot5_lunar_descent_landing.html`（32.0s）：动力下降 · 推进舱抛离、月面悬停避障软着陆与展开红旗
  - `shot6_ascent_docking_return.html`（34.0s）：月面起飞 · 环月二次对接“梦舟”、月地转移与凯旋返回地球
- `reels/` — 无缝连贯播放成片：
  - `lunar_film_reel_full_mission.html`（212.0s）：全任务 7 幕双缓冲预加载无黑屏连播完整版（跨章共享 WebP 纹理去重，4.6 MB）
  - `lunar_film_reel_1_to_3.html`（118.0s）：前四幕连播版本（4.5 MB）
- `scripts/` — 场景构建、晚霞地形升级、开源 4K 行星纹理处理、环月 ACES 调色、QA 修复、连播拼接及 **MP4 离线渲染脚本（`render_mp4.py`）**
- `vendor/` — 内置离线版 `three.r128.min.js`，供渲染脚本完全离线加载，避免 CDN 网络波动
- `docs/` — 镜头设计规格文档

## 本地浏览器预览（Three.js 实时渲染）

全部 4K 地球/月球纹理与 Web Audio 合成音效均已内联打包进 HTML 文件，浏览器预览时联网加载 Three.js r128（内置 jsDelivr + cdnjs 双 CDN 兜底）。由于连播版依赖 `iframe` 与 `postMessage` 进行跨章预加载，建议通过本地静态 HTTP 服务打开：

```bash
git clone https://github.com/StarDust-AI-Labs/china-lunar-2030-film.git
cd china-lunar-2030-film
python3 -m http.server 8080
```

在浏览器访问以下地址即可实时预览（点击右上角可开启 Web Audio 合成音效）：
- **212 秒全任务完整成片**：`http://localhost:8080/reels/lunar_film_reel_full_mission.html`
- **独立单镜**：`http://localhost:8080/shots/shot1_cz10_launch.html`（其余镜头同理）

> 也可以在 GitHub 仓库的 **Settings → Pages** 中启用 `main` 分支根目录部署，直接通过网页链接在线播放。

## 渲染导出为 MP4 视频

提供两种导出方案，按场景选用：

### 方案一：离线逐帧渲染脚本（推荐，画质最稳、不掉帧、支持离线）

使用仓库内置的 `scripts/render_mp4.py`（Playwright + FFmpeg），自动拦截 Three.js CDN 请求并加载 `vendor/three.r128.min.js` 实现完全离线渲染，以固定时间步进逐帧捕获 WebGL 画面并通过管道直接编码为 H.264 MP4（注：离线逐帧模式输出纯净视频画面，如需原声 Web Audio 音效可搭配方案二录屏或后期配乐）。

**1. 安装依赖**

```bash
pip install playwright
playwright install chromium

# 安装 FFmpeg（二选一）
# macOS:
brew install ffmpeg
# Ubuntu / Debian:
sudo apt-get install -y ffmpeg
```

**2. 运行渲染**

```bash
# 渲染全部 7 幕并自动拼接为 212 秒完整 MP4（默认 1920x804 IMAX 2.39:1, 30fps）
python3 scripts/render_mp4.py

# 导出 16:9 1080p 60fps 高帧率版本（带本地 GPU 硬件加速）
python3 scripts/render_mp4.py --width 1920 --height 1080 --fps 60 --gpu

# 仅导出某一个镜头（可选：shot1 / shot1_5 / shot2 / shot3 / shot4 / shot5 / shot6）
python3 scripts/render_mp4.py --shot shot4 --fps 60

# 隐藏遥测 HUD 参数，仅保留电影画面与字幕
python3 scripts/render_mp4.py --hide-hud

# 快速冒烟测试（仅渲染镜头 1 前 2 秒）
python3 scripts/render_mp4.py --shot shot1 --duration 2.0 --fps 15
```

导出结果默认保存在 `output/` 目录下（已在 `.gitignore` 中忽略）。

### 方案二：浏览器全屏实时录屏（最省事、直接包含完整音效）

1. 按上方步骤启动本地服务，在 Chrome 中打开 `lunar_film_reel_full_mission.html` 并开启右上角音效；
2. 浏览器进入全屏（F11），使用 **OBS Studio**（或 macOS 录屏）同时捕获浏览器窗口与系统音频，录制 212 秒即可直接获得声画同步的 MP4 成片。

## 开源行星数据来源

- **地球影像与云层**：Solar System Scope 8K Earth Textures（CC-BY 4.0）
- **月球影像与激光测高法线/置换**：NASA SVS CGI Moon Kit（LRO / LOLA `ldem_16.tif`）
