# 点元件看焊位 · SMT Solder Locator

**手焊 PCB 时，不用在 BOM、坐标表和板子之间来回找。** 点选一个物料，工具会在板图上高亮它对应的元件位号和焊盘。再点一个位号，就能放大看位置；焊背面时，板图会自动左右翻转。

适合手焊样板、小批量装配和返修时核对位置。网页端不用安装，导入的板卡文件在本机解析，不会上传。

*An offline PCB assembly helper. Pick a part from your BOM to locate its footprints, zoom to individual references, and view the mirrored back side.*

[在线试用 Demo-555](https://dreamchuxi.github.io/SMT-/) · [下载 Windows / Android 版](https://github.com/dreamchuxi/SMT-/releases/latest) · [安装说明](docs/INSTALL.md)

![License: MIT](https://img.shields.io/badge/License-MIT-066653.svg)
![Platforms](https://img.shields.io/badge/Platform-Web%20%7C%20Windows%20%7C%20Android-e1a63b.svg)

## 先试一块示例板

打开网页即可看到内置的虚构双面板 **Demo-555**，不用先准备自己的 PCB 文件。

1. 搜索并点选 **10 kΩ** 电阻，查看 R1、R2、R3 的位置。
2. 点 **R2**，放大查看单个焊位和整板定位小图。
3. 选择 **1 kΩ** 电阻，在正面的 R4 和背面的 R5 之间切换，试试背面镜像。

想测试自己的导入流程？[示例文件目录](examples/demo-board/)里有坐标表、BOM 和含飞针数据的 Gerber 复核包，可用「导入新板」手动导入。

## 导入自己的板

点页面顶部的 **「导入新板」**，选择文件后点「导入并使用」。先导入前两项就能定位；有飞针数据时，再加第三项查看真实焊盘。

| 文件 | 是否必选 | 用途 |
| :--- | :---: | :--- |
| SMT 定位表（CPL，`.csv` / `.xlsx`） | 必选 | 提供位号、X/Y 坐标、正背面和旋转角度；建议带封装列。 |
| BOM 物料表（`.csv` / `.xlsx`） | 必选 | 按位号对应到物料；建议带料号、阻容值和封装。 |
| PCB 板文件 | 可选 | 选择 `FlyingProbeTesting.json`，或包含该文件的 Gerber 复核 ZIP。ZIP 中如有可识别的板框、丝印和钻孔文件，也会读取。 |

- **只有 CPL + BOM：** 常见封装会生成示意焊盘，方便定位。示意不等于实际焊盘，焊接前请对照 PCB 原图和元件本体确认 1 脚、阴极或正极。普通 Gerber ZIP 如果没有飞针文件，可以先不选第三项。
- **KiCad 导出：** 如果你用的是 v1.0.0，导入前把定位 CSV 的 `Rot` 列改名为 `Rotation`；需要从定位表读取参数时，可把 `Val` 改为 `Value`。原列名兼容修复已在[修复分支](https://github.com/dreamchuxi/SMT-/tree/fix/kicad-cpl-rotation)通过测试，尚未合入 `main` 或发布到安装包。
- **多块板切换与备份：** 在顶部按板卡筛选。换设备或清除浏览器数据前，用「导出板卡库」备份 `boards.json`，再在另一端导入。

## 网页、Windows 和 Android 怎么选

- **在线使用：** 直接打开[网页版](https://dreamchuxi.github.io/SMT-/)。加载页面需要联网，板卡文件仍在本机处理。
- **下载后离线：** 下载仓库根目录的 [`index.html`](index.html)，在本机用浏览器打开，无需安装。
- **离线客户端：** 在 [Releases](https://github.com/dreamchuxi/SMT-/releases/latest) 下载 Windows 10 / 11 绿色版 ZIP 或 Android 8.0+ APK，具体步骤见[安装说明](docs/INSTALL.md)。

## 界面预览

**桌面端：** 按物料高亮多个焊位，也可点板上的位号反查物料。

![桌面端界面预览](docs/screenshot-desktop.png)

**移动端：** 支持单个位号放大、正背面切换和整板小图。

<p align="center">
  <img src="docs/screenshot-mobile.png" alt="移动端背面镜像定位预览" width="320" />
</p>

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
