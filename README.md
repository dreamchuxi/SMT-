# 点元件看焊位 · SMT Solder Locator

> **纯离线、零依赖的 PCB 手焊贴片定位工具** — 点一下手上的元器件，立刻在电路板上高亮全部焊盘与极性方向，支持网页直开、Windows 绿色版与 Android 离线 APK。
>
> *A zero-dependency, 100% offline interactive PCB hand-soldering locator for Web, Windows, and Android. Import any CPL + BOM (+ optional Gerber/FlyingProbe ZIP) directly in the browser.*

![License: MIT](https://img.shields.io/badge/License-MIT-066653.svg)
![Offline](https://img.shields.io/badge/Mode-100%25%20Offline-133e3b.svg)
![Platforms](https://img.shields.io/badge/Platform-Web%20%7C%20Windows%20%7C%20Android-e1a63b.svg)

---

## 界面预览

### 桌面端（点击物料高亮同料全部焊位 + 丝印与封装缩略图）

![桌面端界面预览](docs/screenshot-desktop.png)

### 移动端（局部放大 + 整板定位小图 + 背面自动左右镜像）

<p align="center">
  <img src="docs/screenshot-mobile.png" alt="移动端背面镜像定位预览" width="320" />
</p>

---

## 核心特性

- **点料即定位**：按物料编码聚合 BOM，自动渲染真实封装焊盘缩略图；点击物料即亮起本面全部对应位号。
- **逐位放大与演示**：点击单个位号自动缩放聚焦，右上角小图实时标示局部在整板中的位置；支持「上一处 / 下一处 / 自动逐个演示」解放双手。
- **极性与方向一目了然**：绿色标出当前器件焊盘，**橙色圆点与焊盘**标出芯片 1 脚、二极管/LED 阴极 `K` 或极性电容正极 `+`，同步显示网络名与坐标。
- **背面自动水平镜像**：切至电路板背面时自动左右镜像，与把实板「保持上边不变左右翻面」的真实焊接视角完全一致，无需人脑二次翻转。
- **纯浏览器导入任意新板**：内置无依赖 ZIP（`DecompressionStream`）、XLSX、RFC-4180 CSV 与 Gerber 解析器，直接导入 **CPL + BOM（+ 可选 Gerber 复核 ZIP）**，全部本地处理、不上传云端。
- **无 Gerber 也能降级使用**：只有 CPL + BOM 时，自动按 `0201–2512`、`SOT-23`、`SOT-223`、`SOIC-8`、`SMA` 等常见封装生成示意焊盘。
- **多板管理与离线备份**：支持同时管理多块板卡、按板卡筛选、移除/恢复内置示例板，以及一键导出/导入 `boards.json` 板卡库。

---

## 快速上手

### 方式一：网页版 / GitHub Pages（推荐，零安装）

1. 直接下载或克隆本仓库，用任意现代浏览器双击打开根目录的 [`index.html`](index.html) 即可离线使用。
2. 也可以在你的 GitHub 仓库中点击 **Settings → Pages → Build and deployment → Deploy from a branch → `main` / `/ (root)`**，几秒后即可获得手机与电脑随时打开的在线版（解析仍在本地浏览器完成，不上传你的 PCB 文件）。

### 方式二：下载独立客户端（Windows / Android）

前往本仓库右侧的 **Releases** 页面下载预打包版本：

- **Windows 10 / 11 绿色版**：`smt-solder-locator-win-x64.zip`（解压后双击 `点元件看焊位.exe` 或 `启动.bat`）
- **Android 8.0+ 离线版**：`smt-solder-locator-android.apk`（无需联网权限，支持系统文件选择器导入板卡）

详细安装与常见问题见 [`docs/INSTALL.md`](docs/INSTALL.md)。

### 方式三：使用内置示例文件体验导入

仓库 [`examples/demo-board/`](examples/demo-board/) 自带一套 100% 虚构的通用双面演示板（`Demo-555`，50 × 36 mm，16 个位号、含正背面）：

- `demo_cpl.csv` — SMT 坐标定位表
- `demo_bom.csv` — BOM 物料表
- `demo_gerber_review.zip` — 含 `FlyingProbeTesting.json`、正背面丝印（`.GTO`/`.GBO`）、板框（`.GKO`）与钻孔（`.DRL`）

点击页面顶部的 **「＋ 导入新板」** 选择以上三个文件即可立即验证完整导入流程。

---

## 支持的导入文件格式

| 文件 | 是否必选 | 支持格式 | 说明 |
| :--- | :---: | :--- | :--- |
| **SMT 定位表 (CPL)** | 必选 | `.xlsx` / `.csv` | 需含位号（`Designator`/`位号`）、`Mid X`、`Mid Y`、层（`Layer`/`Side`）、角度、封装等列 |
| **BOM 物料表** | 必选 | `.xlsx` / `.csv` | 需含位号（支持逗号分隔多位号）、型号、参数值、料号、封装、描述等列 |
| **PCB 板文件** | 可选 | `.zip` / `.json` | 立创 EDA 等导出的 Gerber 复核 ZIP（含 `FlyingProbeTesting.json` + `.GTO/.GBO/.GKO/.DRL`），或单独的 `FlyingProbeTesting.json` |

> [!TIP]
> 没有 PCB 板文件时直接留空即可，工具会自动依据封装字段生成示意焊盘并推算板框。

---

## 从源码构建与测试

直接运行 `index.html` **不需要任何依赖**。如需重新生成页面、运行自动化测试或自行定制内嵌板卡：

```bash
# 1. 安装开发依赖（可选）
pip install -r requirements-dev.txt

# 2. 重新生成通用示例板数据与根目录 index.html
python examples/demo-board/make_demo_data.py
python src/build_app.py

# 3. 也可以通过 CLI 将你自己的电路板直接烘焙进单文件 HTML（不含示例板）
python src/build_app.py --no-demo --name "我的主板" --cpl my_cpl.xlsx --bom my_bom.xlsx --pcb my_gerber.zip --out dist/my_board.html

# 4. 运行离线 Playwright 端到端自动化测试
python tests/test_app.py
```

### 桌面端与移动端外壳源码

- **Windows (Electron)**：见 [`desktop/`](desktop/)，进入目录执行 `npm install && npm start` 即可本地预览窗口；`desktop/make_icons.py` 生成全套图标，`desktop/patch_exe.js` 写入可执行文件图标与版本信息。
- **Android (WebView)**：见 [`android/`](android/)，零第三方依赖纯原生 WebView 壳，使用 [`android/build_apk.ps1`](android/build_apk.ps1)（配合 JDK + Android SDK build-tools）即可一键编译并签名 APK。

---

## 项目结构

```text
.
├── index.html                  # 编译好的单文件离线应用（亦为 GitHub Pages 入口）
├── src/
│   ├── app.template.html       # 主界面、交互逻辑与纯前端 CPL/BOM/Gerber 解析器
│   ├── svg_renderer.js         # PCB 焊盘投影、背面镜像与避让式标签渲染器
│   └── build_app.py            # 通用单文件构建器 CLI
├── examples/demo-board/        # 通用开源示例板（Demo-555）的生成器与导入样例
├── desktop/                    # Electron 桌面外壳源码、图标生成与打包脚本
├── android/                    # Android 离线 WebView 外壳源码与无 Gradle 构建脚本
├── tests/                      # Playwright 离线端到端测试与文档截图脚本
├── docs/                       # 界面预览截图与详细安装说明
├── requirements-dev.txt        # 可选 Python 开发/测试依赖
└── LICENSE                     # MIT 开源协议
```

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源，可自由使用、修改与分发。
