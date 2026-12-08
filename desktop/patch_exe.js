/**
 * [INPUT]: 命令行传入的 Windows 可执行文件路径与 desktop/icons/icon.ico。
 * [OUTPUT]: 替换图标并写入通用版本信息的 Windows 可执行文件。
 * [POS]: desktop/ 的打包收尾脚本，不依赖私有路径。
 * [PROTOCOL]: Update this header on change, then check GEMINI.md
 */
const ResEdit = require('resedit');
const fs = require('fs');
const path = require('path');

const exePath = process.argv[2];
if (!exePath) {
  console.error('Usage: node patch_exe.js <path-to-exe> [path-to-ico]');
  process.exit(1);
}
const icoPath = process.argv[3] || path.join(__dirname, 'icons', 'icon.ico');

const buf = fs.readFileSync(exePath);
const exe = ResEdit.NtExecutable.from(buf);
const res = ResEdit.NtExecutableResource.from(exe);

const iconFile = ResEdit.Data.IconFile.from(fs.readFileSync(icoPath));
const rawIcons = iconFile.icons.map((o) => ({
  isIcon: () => false,
  width: o.width,
  height: o.height,
  bitCount: o.bitCount,
  bin: o.data,
}));
ResEdit.Resource.IconGroupEntry.replaceIconsForResource(res.entries, 1, 1033, rawIcons);

const viList = ResEdit.Resource.VersionInfo.fromEntries(res.entries);
if (viList.length) {
  const vi = viList[0];
  vi.setStringValues(
    { lang: 1033, codepage: 1200 },
    {
      CompanyName: 'SMT Solder Locator',
      FileDescription: '点元件看焊位 · SMT 手焊定位工具',
      ProductName: '点元件看焊位',
      OriginalFilename: '点元件看焊位.exe',
    }
  );
  vi.setFileVersion(1, 0, 0, 0, 1033);
  vi.setProductVersion(1, 0, 0, 0, 1033);
  vi.outputToResourceEntries(res.entries);
}

exe.rearrangeSections();
res.outputResource(exe);
fs.writeFileSync(exePath, Buffer.from(exe.generate()));
console.log('patched:', exePath);
