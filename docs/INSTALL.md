# 安装与使用说明

## 一、网页版（零安装，推荐）

直接双击仓库根目录的 `index.html` 即可在 Chrome / Edge / Safari / Firefox 中离线运行；也可在 GitHub 仓库开启 **GitHub Pages**，手机与电脑扫码直开。

## 二、Windows 10 / 11 桌面绿色版

1. 在 GitHub **Releases** 下载 `smt-solder-locator-win-x64.zip` 并解压到任意目录。
2. 双击 `点元件看焊位.exe` 运行。
3. 若从部分 Electron 架构开发终端内启动闪退，请双击同目录 `启动.bat`（自动清理终端注入的 `ELECTRON_RUN_AS_NODE` 环境变量）。
4. 首次运行若触发 Windows SmartScreen 拦截，点击「更多信息 → 仍要运行」。
5. 导入的板卡保存在本机应用数据目录，删除软件目录即可卸载。

## 三、Android 离线版（Android 8.0+ / API 26+）

1. 在 GitHub **Releases** 下载 `smt-solder-locator-android.apk` 并传至手机。
2. 点击 APK 安装（首次安装需授权文件管理器/浏览器「允许安装未知来源应用」）。
3. 应用不申请任何网络权限，完全离线运行；导入的板卡保存在应用内部存储中。

## 四、导入你自己的电路板

1. 点击顶部 **「＋ 导入新板（PCB / BOM / CPL）」**。
2. 选择对应文件（支持立创 EDA / 嘉立创标准导出，兼容 KiCad / Altium CSV 表格）：
   - **SMT 定位表（必选）**：CPL 坐标表（`.xlsx` 或 `.csv`），含位号、`Mid X`、`Mid Y`、层、旋转角度等列。
   - **BOM 表（必选）**：物料清单（`.xlsx` 或 `.csv`），含位号、型号/值、料号、封装等列。
   - **PCB 板文件（可选）**：含 `FlyingProbeTesting.json` 的 Gerber 复核 ZIP 包（推荐，可呈现真实焊盘形状、钻孔、丝印与板框）；未提供时将自动按封装生成示意焊盘。
3. 点击 **「导入并使用」** 即可在顶部板卡条随时切换、筛选、删除，并可通过 **「导出板卡库 / 导入板卡库」** 备份或迁移多块板卡。
