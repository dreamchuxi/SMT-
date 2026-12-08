# android/
> L2 | Parent: ../GEMINI.md

- AndroidManifest.xml: Android 8.0+ (API 26–34) 离线应用清单，无网络权限，包名 com.smtlocator.app。
- res/values/strings.xml: 应用显示名称资源（点元件看焊位）。
- res/mipmap-*/ic_launcher.png: 五档屏幕密度应用图标（由 desktop/make_icons.py 生成）。
- src/com/smtlocator/app/MainActivity.java: 离线 WebView 宿主 Activity，支持 localStorage 持久化与系统文件选择器桥接。
- build_apk.ps1: 参数化无 Gradle APK 编译对齐签名脚本（javac + d8 + aapt2 + zipalign + apksigner）。

[PROTOCOL]: Update this header on change, then check GEMINI.md
