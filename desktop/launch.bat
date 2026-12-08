@echo off
rem 清除部分开发终端注入的 ELECTRON_RUN_AS_NODE，避免 exe 被误当作 node 运行而闪退
set ELECTRON_RUN_AS_NODE=
start "" "%~dp0点元件看焊位.exe"
