"""
[INPUT]: 依赖 Pillow（PIL.Image / ImageDraw）与内置配色规范（深绿 #133e3b / 琥珀 #e1a63b）。
[OUTPUT]: 生成 desktop/icons/icon.ico 与 android/res/mipmap-*/ic_launcher.png 全套应用图标。
[POS]: desktop/ 的程序化图标生成脚本，保障双端视觉一致。
[PROTOCOL]: Update this header on change, then check GEMINI.md
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ICON_DIR = HERE / "icons"
ANDROID_RES_DIR = HERE.parent / "android" / "res"


def draw_icon(size: int) -> Image.Image:
    """绘制圆角深绿底 + QFP 芯片 + 琥珀色 1 脚圆点基准。"""
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = s * 0.18
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=r, fill=(19, 62, 59, 255))
    m = s * 0.26
    d.rounded_rectangle([m, m, s - m, s - m], radius=s * 0.05, fill=(244, 247, 242, 255))

    n = 4
    pw = max(2, int(s * 0.055))
    ph = s * 0.12
    inner = s - 2 * m
    pin_color = (64, 108, 97, 255)
    for i in range(n):
        t = m + inner * (i + 0.5) / n
        c = int(t - pw / 2)
        d.rectangle([c, m - ph, c + pw, m], fill=pin_color)
        d.rectangle([c, s - m, c + pw, s - m + ph], fill=pin_color)
        d.rectangle([m - ph, c, m, c + pw], fill=pin_color)
        d.rectangle([s - m, c, s - m + ph, c + pw], fill=pin_color)

    dr = s * 0.055
    cx = m + inner * 0.25
    cy = m + inner * 0.25
    d.ellipse([cx - dr, cy - dr, cx + dr, cy + dr], fill=(225, 166, 59, 255))
    d.rounded_rectangle([s * 0.12, s * 0.86, s * 0.88, s * 0.905], radius=s * 0.02, fill=(225, 166, 59, 255))
    return img


def main() -> None:
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    ico_sizes = [16, 24, 32, 48, 64, 128, 256]
    imgs = [draw_icon(sz) for sz in ico_sizes]
    imgs[-1].save(ICON_DIR / "icon.ico", sizes=[(sz, sz) for sz in ico_sizes])
    print("Generated:", ICON_DIR / "icon.ico")

    for name, sz in [("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)]:
        dst = ANDROID_RES_DIR / f"mipmap-{name}"
        dst.mkdir(parents=True, exist_ok=True)
        draw_icon(sz).save(dst / "ic_launcher.png")
    print("Generated Android mipmaps in:", ANDROID_RES_DIR)


if __name__ == "__main__":
    main()
