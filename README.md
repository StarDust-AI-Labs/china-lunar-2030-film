# 2030 中国载人登月 · 3D 电影级交互短片工程（China 2030 Crewed Lunar Landing）


[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/StarDust-AI-Labs/china-lunar-2030-film/blob/main/colab_render.ipynb) **一键云端 GPU 渲染（直存 Google Drive + 自动断电省积分）**
基于 Three.js 构建的中国 2030 年前载人登月官方任务架构（**“两次发射、环月对接”**）IMAX 2.39:1 宽银幕 3D 实时渲染工程，全片共 9 幕、总时长 228 秒（纯物理音效无背景音乐，方便自由配乐）。

## 目录结构

- `shared/spacecraft_kit.js` — 统一 CMSA 官方构型三维资产库：
  - **揽月月面着陆器（Lanyue）**：推进舱 + 26t 级登月舱（4×7500N YF-36 变推力引擎、4 条可展开着陆腿含 1 条一体化登月梯、双圆形/扇形太阳翼、探索号月球车挂载位）
  - **梦舟载人飞船（Mengzhou）**：8.8m 构型（服务舱 + 返回舱、3 瓣动态对接捕获机构、双 4 翼太阳电池阵、6 气囊着陆缓冲系统）
  - **望宇登月服航天员（Wangyu）**：含双臂、手套、月壤采样杆、金色面窗与生命保障背包
- `shots/` — 独立可运行的单镜交互式 HTML 文件（共 9 幕）：
  - `shot1_cz10_launch.html`（33.0s）：海南文昌晚霞首次发射 · 长征十号（揽月构型）→ 助推器分离 → 入轨前抛整流罩 → 近地轨道亮相
  - `shot1_5_tli_separation.html`（24.0s）：近地轨道芯三级双 YF-75E 点火奔月加速（10.9 km/s）→ 船箭分离 → 揽月展翼奔月
  - `shot2_lanyue_lunar_orbit.html`（28.0s）：38 万公里环月轨道巨月序幕 → 揽月入画 → RCS 调姿 → 近月制动逆向点火
  - `shot3_mengzhou_launch.html`（22.0s）：**文昌深夜二次载人发射** · 探照灯光束下的长征十号载人构型 → 抛逃逸塔 → 近地轨道梦舟展翼
  - `shot4_lunar_orbit_docking.html`（28.0s）：环月轨道交会对接 · 捕获瓣动态锁紧、柔和力学回弹与航天员转移
  - `shot5_lunar_descent_landing.html`（32.0s）：6 切镜头动力下降 · **中段抛弃推进舱** → 4×7500N 变推力接力 → 激光避障软着陆 → **环月轨道第三名航天员守望** → 沿登月梯月面出舱与五星红旗
  - `shot6_ascent_docking_return.html`（34.0s）：**揽月登月舱整舱月面起飞**（留存探索号月球车、红旗与科考仪）→ 环月二次对接 → 3D 体积噪声等离子体再入 → 东风戈壁起伏地形 6 气囊与三主伞凯旋着陆
- `reels/` — 无缝连贯播放成片：
  - `lunar_film_reel_full_mission.html`（228.0s）：全任务 7 幕双缓冲预加载无黑屏连播完整版（默认从第 1 幕起播，支持 `#start=N` 锚点直达，跨章共享 WebP 纹理去重）
  - `lunar_film_reel_1_to_3.html`（118.0s）：前四幕连播版本
- `scripts/` — 场景构建、商业级升级（`apply_commercial_upgrades.py`）、连播合成（`build_reel_full_mission.py`）及 **带同步音轨的离线 MP4 渲染脚本（`render_mp4.py`）**
- `vendor/` — 内置离线版 `three.r128.min.js`，供渲染脚本完全离线加载
- `docs/` — 镜头设计规格文档

## 本地浏览器预览（Three.js 实时渲染）

全部 4K 地球/月球纹理、统一航天器资产库与 Web Audio 合成音效均已内联打包进 HTML 文件。建议通过本地静态 HTTP 服务打开：

```bash
git clone https://github.com/StarDust-AI-Labs/china-lunar-2030-film.git
cd china-lunar-2030-film
python3 -m http.server 8080
```

在浏览器访问：
- **228 秒全任务完整成片**：`http://localhost:8080/reels/lunar_film_reel_full_mission.html`
- **独立单镜**：`http://localhost:8080/shots/shot1_cz10_launch.html`（其余镜头同理）

> 也可以在 GitHub 仓库的 **Settings → Pages** 中启用 `main` 分支根目录部署，直接通过网页链接在线播放。

## 渲染导出为带音轨 MP4 视频

### 方案一：离线逐帧渲染脚本（推荐，画质最稳、默认含 48kHz 同步音轨）

使用仓库内置的 `scripts/render_mp4.py`（Playwright + FFmpeg），完全离线渲染无抖动 H.264 视频并自动混流同步 AAC 192kbps 立体声音轨：

```bash
pip install playwright numpy
playwright install chromium
# macOS: brew install ffmpeg / Ubuntu: sudo apt-get install -y ffmpeg

# 渲染全部 9 幕并自动拼接为 228 秒完整带音轨 MP4（默认 IMAX 2.39:1 1920x804, 30fps）
python3 scripts/render_mp4.py

# 使用画幅预设导出 16:9 1080p 60fps 高帧率版本（支持 imax / 16:9 / 4k-imax / 4k-16:9）
python3 scripts/render_mp4.py --preset-aspect 16:9 --fps 60 --gpu

# 仅导出单个镜头（可选：shot1 / shot1_5 / shot2 / shot3 / shot4 / shot5 / shot6）
python3 scripts/render_mp4.py --shot shot5 --preset-aspect 16:9

# 隐藏遥测 HUD 参数，仅保留电影画面与左下角安全区字幕
python3 scripts/render_mp4.py --hide-hud

# 快速冒烟测试（仅渲染镜头 1 前 2 秒）
python3 scripts/render_mp4.py --shot shot1 --duration 2.0 --fps 15
```

导出结果默认保存在 `output/` 目录下（已在 `.gitignore` 中忽略）。

### 方案二：浏览器全屏实时录屏

启动本地 `http.server` 后在 Chrome 打开 `reels/lunar_film_reel_full_mission.html`，开启右上角音效并进入全屏（F11），使用 OBS Studio 捕获窗口与系统音频即可实时录制成片。

## 开源行星数据来源

- **地球影像与云层**：Solar System Scope 8K Earth Textures（CC-BY 4.0）
- **月球影像与激光测高法线/置换**：NASA SVS CGI Moon Kit（LRO / LOLA `ldem_16.tif`）
