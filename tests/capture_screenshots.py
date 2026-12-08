"""
[INPUT]: 根目录脱敏后的 index.html 与本地 Chromium/Edge 浏览器。
[OUTPUT]: 生成 docs/screenshot-desktop.png 与 docs/screenshot-mobile.png 供 README 展示。
[POS]: tests/ 的文档截图脚本，确保仓库截图与通用示例板完全一致。
[PROTOCOL]: Update this header on change, then check GEMINI.md
"""
from __future__ import annotations

from pathlib import Path
from playwright.sync_api import sync_playwright
from test_app import launch_browser

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML = REPO_ROOT / "index.html"
DOCS_DIR = REPO_ROOT / "docs"


def capture() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = launch_browser(p)

        # 1. Desktop overview screenshot highlighting multi-ref 10k resistor
        page = browser.new_page(viewport={"width": 1400, "height": 860}, device_scale_factor=1.5, reduced_motion="reduce")
        page.goto(INDEX_HTML.as_uri())
        page.locator('#cards [data-code="DEMO-R10K"]').click()
        page.wait_for_timeout(200)
        desktop_out = DOCS_DIR / "screenshot-desktop.png"
        page.screenshot(path=str(desktop_out), full_page=False)
        page.close()

        # 2. Mobile portrait screenshot showing backside mirrored connector J2
        mpage = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, reduced_motion="reduce")
        mpage.goto(INDEX_HTML.as_uri())
        mpage.locator('#cards [data-code="DEMO-J2"]').click()
        mpage.wait_for_timeout(200)
        mpage.evaluate("document.getElementById('stage').scrollIntoView({behavior:'instant',block:'start'})")
        mpage.wait_for_timeout(150)
        mobile_out = DOCS_DIR / "screenshot-mobile.png"
        mpage.screenshot(path=str(mobile_out), full_page=False)
        mpage.close()

        browser.close()
    print(f"Captured screenshots:\n- {desktop_out}\n- {mobile_out}")


if __name__ == "__main__":
    capture()
