# SMT Solder Locator - 纯离线 PCB 手焊贴片定位工具
HTML5/CSS3/Vanilla JS + Python 3 (Build/Tests) + Electron (Windows) + Android WebView (Java)

<directory>
src/ - 单文件离线应用模板、SVG 焊盘投影引擎与通用 CLI 构建器
examples/demo-board/ - 100% 合成通用双面演示板（Demo-555）生成脚本与导入样例
desktop/ - Windows Electron 桌面壳源码、图标生成脚本与可执行文件元数据修补脚本
android/ - Android 原生 WebView 离线壳源码、清单与轻量 APK 构建脚本
tests/ - Playwright 离线端到端交互测试、KiCad 定位表、二极管极性回归与文档截图脚本
docs/ - 桌面/移动端预览截图与双端安装使用说明
</directory>

<config>
index.html - 编译产物与 GitHub Pages 入口，单文件零依赖离线运行
requirements-dev.txt - 可选 Python 构建与测试依赖（openpyxl / pillow / playwright）
LICENSE - MIT 开源协议
.gitignore - 排除构建产物、依赖目录、签名密钥与超限发布压缩包
</config>

[PROTOCOL]: Update this header on change, then check GEMINI.md
