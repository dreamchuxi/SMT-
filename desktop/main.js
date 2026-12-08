/**
 * [INPUT]: 同目录 index.html 单文件离线焊台页面、icons/icon.ico、使用说明.txt。
 * [OUTPUT]: Windows/跨平台 Electron 桌面独立窗口。
 * [POS]: desktop/ 的 Electron 主进程入口。
 * [PROTOCOL]: Update this header on change, then check GEMINI.md
 */
const { app, BrowserWindow, Menu, shell } = require('electron');
const path = require('path');
const fs = require('fs');

// 被其他窗口遮挡时继续保持渲染，工位切换窗口回来立刻显示最新画面
app.commandLine.appendSwitch('disable-backgrounding-occluded-windows');
app.commandLine.appendSwitch('disable-renderer-backgrounding');

let win = null;

function resolveHtml() {
  const local = path.join(__dirname, 'index.html');
  if (fs.existsSync(local)) return local;
  return path.join(__dirname, '..', 'index.html');
}

function createWindow() {
  win = new BrowserWindow({
    width: 1500,
    height: 980,
    minWidth: 860,
    minHeight: 560,
    title: '点元件看焊位 · SMT 手焊定位工具',
    icon: path.join(__dirname, 'icons', 'icon.ico'),
    autoHideMenuBar: true,
    backgroundColor: '#f0f3ee',
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      spellcheck: false,
    },
  });
  win.loadFile(resolveHtml());

  const guidePath = fs.existsSync(path.join(__dirname, '使用说明.txt'))
    ? path.join(__dirname, '使用说明.txt')
    : path.join(__dirname, '..', 'docs', 'INSTALL.md');

  const menu = Menu.buildFromTemplate([
    {
      label: '文件',
      submenu: [
        { label: '重新加载', accelerator: 'F5', click: () => win && win.reload() },
        { type: 'separator' },
        { label: '退出', role: 'quit' },
      ],
    },
    {
      label: '视图',
      submenu: [
        { label: '放大', role: 'zoomIn' },
        { label: '缩小', role: 'zoomOut' },
        { label: '实际大小', role: 'resetZoom' },
        { type: 'separator' },
        { label: '全屏', role: 'togglefullscreen' },
      ],
    },
    {
      label: '帮助',
      submenu: [
        { label: '纯离线工具，导入的板卡保存在本机存储', enabled: false },
        { type: 'separator' },
        { label: '打开使用说明', click: () => shell.openPath(guidePath) },
      ],
    },
  ]);
  Menu.setApplicationMenu(menu);

  win.on('closed', () => {
    win = null;
  });
}

app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
