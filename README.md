# 2030 中国载人登月 · 3D 电影级交互短片工程（China 2030 Crewed Lunar Landing）

基于 Three.js 构建的中国 2030 年前载人登月官方任务架构（**“两次发射、环月对接”**）IMAX 2.39:1 宽银幕 3D 实时渲染工程。

## 目录结构

- `shots/` — 独立可运行的单镜交互式 HTML 文件：
  - `shot1_cz10_launch.html`（33.0s）：海南文昌 3 号工位晚霞首次发射 · 88.8m 长征十号（揽月无逃逸塔构型）→ 助推器分离 → 近地轨道抛整流罩
  - `shot1_5_tli_separation.html`（24.0s）：近地轨道芯三级双 YF-75E 氢氧发动机点火奔月加速（10.9 km/s）→ 85mm 长焦船箭分离 → 告别蔚蓝地球奔向月球
  - `shot2_lanyue_lunar_orbit.html`（28.0s）：38 万公里环月轨道巨月序幕 → 揽月入画 → RCS 调姿 → 近月制动逆向点火 → 展开太阳翼
  - `shot3_mengzhou_launch.html`（33.0s）：二次发射 · 92.5m 长征十号载人构型（含针状逃逸塔与梦舟载人飞船）→ 抛逃逸塔与梦舟展翼亮相
- `reels/` — 无缝连贯播放成片：
  - `lunar_film_reel_1_to_3.html`（118.0s）：四章双缓冲预加载无黑屏连播版本（跨章共享 WebP 纹理去重，4.46 MB）
- `scripts/` — 场景构建、晚霞地形升级、开源 4K 行星纹理处理、QA 修复与连播拼接脚本
- `docs/` — 镜头设计规格文档

## 开源行星数据来源

- **地球影像与云层**：Solar System Scope 8K Earth Textures（CC-BY 4.0）
- **月球影像与激光测高法线/置换**：NASA SVS CGI Moon Kit（LRO / LOLA `ldem_16.tif`）
