# src/
> L2 | Parent: ../GEMINI.md

- app.template.html: 单文件离线应用主模板，内含界面布局、板卡管理与纯浏览器 ZIP/XLSX/CSV/Gerber 解析器，支持 KiCad 定位 CSV 的 Rot/Val，并屏蔽新旧板卡中不可靠的二极管极性提示。
- svg_renderer.js: 矢量焊盘投影引擎，实现任意矩形板坐标映射、背面水平镜像与避让式位号标签布局。
- build_app.py: 通用 Python 构建器 CLI，合并模板、投影引擎与板卡数据输出独立 index.html，暴露 parse_gerber_silk，兼容 KiCad 定位 CSV 的 Rot/Val，不推断二极管和 LED 极性。

[PROTOCOL]: Update this header on change, then check GEMINI.md
