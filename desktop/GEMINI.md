# desktop/
> L2 | Parent: ../GEMINI.md

- main.js: Electron 主进程入口，加载离线 index.html 并配置窗口菜单与防遮挡渲染策略。
- package.json: Electron 桌面端元数据与开发依赖清单（MIT 协议）。
- launch.bat: Windows 启动包装脚本，启动前清除终端注入的 ELECTRON_RUN_AS_NODE。
- patch_exe.js: 基于 resedit 的 Windows 可执行文件图标与版本信息写入脚本。
- make_icons.py: 基于 Pillow 的程序化图标生成器，同步输出 desktop/icons/icon.ico 与 android/res/mipmap-*。
- icons/icon.ico: 生成好的多尺寸 Windows 应用图标。

[PROTOCOL]: Update this header on change, then check GEMINI.md
