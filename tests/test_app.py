"""
[INPUT]: 根目录 index.html、examples/demo-board/ 示例文件与本地 Chromium/Edge 浏览器。
[OUTPUT]: 全链路离线交互断言（点击、镜像、放大、演示、三件套导入、降级导入、KiCad 坐标角度、二极管极性、删除与空态恢复）。
[POS]: tests/ 的主端到端验证脚本，不产生持久化脏文件。
[PROTOCOL]: Update this header on change, then check GEMINI.md
"""
from __future__ import annotations

import json
import os
import runpy
from tempfile import TemporaryDirectory
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML = REPO_ROOT / "index.html"
DEMO_DIR = REPO_ROOT / "examples" / "demo-board"

KICAD_CPL = b"Ref,Val,Package,PosX,PosY,Rot,Side\nD901,1N4148,SOD-123,10.4,12.2,90,bottom\n"
KICAD_BOM = b"Designator,Footprint\nD901,SOD-123\n"


POLARITY_CPL = b"""Ref,Val,Package,PosX,PosY,Rot,Side
D11,DIODE,SOD-123,10,10,0,top
D12,DIODE,SOD-123,15,15,90,bottom
LED11,RED,LED_0603,20,20,0,top
LED12,RED,LED_0603,25,25,90,bottom
R11,10k,0603,30,30,0,top
C11,10u,CASE-A,35,35,0,top
U11,555,SOIC-8,40,40,0,top
"""
POLARITY_BOM = b"Designator,Footprint\nD11,SOD-123\nD12,SOD-123\nLED11,LED_0603\nLED12,LED_0603\nR11,0603\nC11,CASE-A\nU11,SOIC-8\n"
DIODE_REFS = ("D11", "D12", "LED11", "LED12")
PROBE = json.dumps({"lengthUnit": "mil", "pins": {"rows": [
    [0, f"{ref}_{n}", 100 + 200*i + n, 110 + i*100, "", "SMD",
     "K_NET" if n == (1 if i % 2 == 0 else 2) else "A_NET", "", "R", 40, 40, 0, 0, 0]
    for i, ref in enumerate(DIODE_REFS) for n in (1, 2)
]}}).encode()


def assert_no_polarity(part):
    assert not part["marker"], (part["ref"], part["marker"], part["key"])
    assert "不推断" in part["note"], part["note"]


def verify_polarity_cli():
    load_board = runpy.run_path(str(REPO_ROOT / "src" / "build_app.py"))["load_board_from_files"]
    with TemporaryDirectory() as tmp:
        cpl, bom, probe = [Path(tmp) / name for name in ("pos.csv", "bom.csv", "probe.json")]
        for file, data in ((cpl, POLARITY_CPL), (bom, POLARITY_BOM), (probe, PROBE)):
            file.write_bytes(data)
        for pcb in (None, probe):
            parts = {p["ref"]: p for p in load_board("Polarity", cpl, bom, pcb)["parts"]}
            for ref in DIODE_REFS:
                assert_no_polarity(parts[ref])
            if pcb:
                for ref, key in zip(DIODE_REFS, ("1", "2", "1", "2")):
                    assert next(p["n"] for p in parts[ref]["pads"] if p["net"] == "K_NET") == key
            assert [parts[ref]["marker"] for ref in ("R11", "C11", "U11")] == ["", "+", "1"]
    print("[PASS] Python CLI: no guessed polarity; keep real pads and other markers")


def verify_polarity_ui(page):
    def upload(field, name, data, mime):
        page.locator(field).set_input_files({"name": name, "mimeType": mime, "buffer": data})

    def assert_display(ref):
        page.locator(f'#cards [data-code="{ref}"]').click()
        page.locator(f'#refs [data-ref="{ref}"]').click()
        target = page.locator(f'#mapHost g[data-ref="{ref}"]')
        assert target.locator('rect[fill="#c26100"]').count() == 0, ref
        assert target.locator('circle[fill="#ffcc60"]').count() == 0, ref
        assert target.locator('rect[fill="#087769"]').count() == 2, ref
        info = page.locator("#targetInfo").inner_text()
        assert "不推断" in info and "橙色 K" not in info and "旧阴极提示" not in info, info
        assert page.locator("#smallMap").is_visible()
        matrix = page.locator("#mapHost svg > g").first.get_attribute("transform")
        assert matrix.startswith("matrix(-1" if ref.endswith("12") else "matrix(1"), matrix

    for use_probe in (False, True):
        page.locator("#addBoard").click()
        upload("#fCpl", "polarity.csv", POLARITY_CPL, "text/csv")
        upload("#fBom", "bom.csv", POLARITY_BOM, "text/csv")
        if use_probe:
            upload("#fPcb", "probe.json", PROBE, "application/json")
        page.locator("#bName").fill(f"Polarity {use_probe}")
        page.locator("#impGo").click()
        page.wait_for_selector("#importNote.ok")
        for ref in DIODE_REFS:
            assert_display(ref)
        for ref in ("R11", "C11", "U11"):
            page.locator(f'#cards [data-code="{ref}"]').click()
            target = page.locator(f'#mapHost g[data-ref="{ref}"]')
            assert target.locator('rect[fill="#c26100"]').count() == (0 if ref == "R11" else 1)

    print("[PASS] Browser: front and mirrored back, with/without probe, no inferred K, zoom works")
    legacy = page.evaluate("""() => {
      const board = structuredClone(Object.values(imp).find(b => b.name === 'Polarity True'));
      board.name = 'Legacy Polarity';
      for (const part of board.parts.filter(p => ['二极管','指示灯'].includes(p.cat))) {
        Object.assign(part, {marker:'K', key:'2', note:'旧阴极提示：橙色 2 脚'});
      }
      return {legacy: board};
    }""")
    page.evaluate("(legacy) => localStorage.setItem(LIBKEY, JSON.stringify(legacy))", legacy)
    page.reload()
    for ref in DIODE_REFS:
        assert_display(ref)
    upload("#libIn", "boards.json", json.dumps(legacy).encode(), "application/json")
    page.wait_for_selector("#importNote.ok")
    for ref in DIODE_REFS:
        assert_display(ref)
    with page.expect_download() as download:
        page.locator("#libOut").click()
    parts = json.loads(download.value.path().read_bytes())["legacy"]["parts"]
    for part in parts:
        if part["ref"] in DIODE_REFS:
            assert_no_polarity(part)
    print("[PASS] Old local storage and imported backups show no old K; exported backup is clean")


def verify_kicad_cli() -> None:
    load_board = runpy.run_path(str(REPO_ROOT / "src" / "build_app.py"))["load_board_from_files"]
    with TemporaryDirectory() as tmp:
        cpl, bom = Path(tmp) / "kicad-pos.csv", Path(tmp) / "bom.csv"
        cpl.write_bytes(KICAD_CPL)
        bom.write_bytes(KICAD_BOM)
        part, = load_board("KiCad", cpl, bom)["parts"]
    assert part["rot"] == part["pads"][0]["angle"] == 90, part
    assert (part["value"], part["side"], part["x"], part["y"]) == ("1N4148", "B", 10.4, 12.2), part
    print("[PASS] KiCad native CSV fields in Python CLI")


def launch_browser(p):
    exe = os.environ.get("CHROMIUM_EXE")
    candidates = [
        exe,
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return p.chromium.launch(executable_path=c, headless=True)
    return p.chromium.launch(headless=True)


def run_tests() -> None:
    page_errors: list[str] = []
    with sync_playwright() as p:
        browser = launch_browser(p)
        page = browser.new_page(viewport={"width": 1440, "height": 960}, reduced_motion="reduce")
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        page.context.set_offline(True)
        page.goto(INDEX_HTML.as_uri())

        def ids() -> set[str]:
            return set(page.locator("#mapHost [data-target]").evaluate_all("(els)=>els.map(e=>e.dataset.target)"))

        # 1. Built-in Demo-555 loaded cleanly
        assert page.locator("#boardChips .chip").count() == 1
        assert page.locator("#cards button").count() == 11
        print("[PASS] Demo-555 loaded: 1 board, 11 BOM groups")

        # 2. Multi-ref part highlight + zoom + slideshow
        page.locator('#cards [data-code="DEMO-R10K"]').click()
        assert ids() == {"R1", "R2", "R3"}, ids()
        page.locator('#refs [data-ref="R2"]').click()
        assert ids() == {"R2"} and page.locator("#smallMap").is_visible()
        assert float(page.locator("#mapHost svg").get_attribute("viewBox").split()[2]) < 50
        page.locator("#play").click()
        before = ids()
        page.wait_for_timeout(2500)
        assert ids() != before, "slideshow did not advance"
        page.locator("#play").click()
        page.locator("#overview").click()
        assert ids() == {"R1", "R2", "R3"}
        print("[PASS] Multi-ref highlight, zoom, minimap, and slideshow")

        # 3. Cross-side Top/Bottom part (1k resistor R4 Top + R5 Bottom) & mirror transform
        page.locator('#cards [data-code="DEMO-R1K"]').click()
        assert page.locator("#faces button").count() == 2
        page.locator("#faces button").nth(1).click()
        assert ids() == {"R5"} and "背面" in page.locator("#face").inner_text()
        assert page.locator("#mapHost svg > g").first.get_attribute("transform") == "matrix(-1 0 0 -1 50 36)"
        print("[PASS] Cross-side navigation and backside horizontal mirror matrix")

        # 4. Click PCB label to reverse-lookup part
        page.locator('#cards [data-code="DEMO-U2"]').click()
        page.locator('#mapHost g[data-ref="U2"] text').click()
        assert ids() == {"U2"} and "NE555DR" in page.locator("#targetInfo").inner_text()
        print("[PASS] Reverse lookup from PCB SVG")

        # 5. Full 3-file import (CSV CPL + CSV BOM with quoted commas + Gerber review ZIP)
        page.locator("#addBoard").click()
        page.locator("#fCpl").set_input_files(str(DEMO_DIR / "demo_cpl.csv"))
        page.locator("#fBom").set_input_files(str(DEMO_DIR / "demo_bom.csv"))
        page.locator("#fPcb").set_input_files(str(DEMO_DIR / "demo_gerber_review.zip"))
        page.locator("#bName").fill("导入测试板-真实焊盘")
        page.locator("#impGo").click()
        page.wait_for_selector("#importNote.ok", timeout=30000)
        note = page.locator("#importNote").inner_text()
        assert "16 个位号" in note and "真实焊盘" in note and "50 × 36 mm" in note, note
        assert page.locator("#boardChips .chip").count() == 3  # 全部 + 示例板 + 导入板
        print("[PASS] 3-file import (CSV + ZIP real pads + outline)")

        # 6. Degraded 2-file import without Gerber/PCB file (synthetic pads)
        page.locator("#addBoard").click()
        page.locator("#fCpl").set_input_files(str(DEMO_DIR / "demo_cpl.csv"))
        page.locator("#fBom").set_input_files(str(DEMO_DIR / "demo_bom.csv"))
        page.locator("#bName").fill("无板文件测试")
        page.locator("#impGo").click()
        page.wait_for_selector("#importNote.ok", timeout=30000)
        note2 = page.locator("#importNote").inner_text()
        assert "16 个位号" in note2 and "示意焊盘" in note2, note2
        print("[PASS] 2-file degraded import (synthetic pads)")

        # 7. KiCad native headers: 90° must reach both synthetic pad centers and rendered angles.
        page.locator("#addBoard").click()
        page.locator("#fCpl").set_input_files({"name": "kicad-pos.csv", "mimeType": "text/csv", "buffer": KICAD_CPL})
        page.locator("#fBom").set_input_files({"name": "bom.csv", "mimeType": "text/csv", "buffer": KICAD_BOM})
        page.locator("#bName").fill("KiCad 背面定位测试")
        page.locator("#impGo").click()
        page.wait_for_selector("#importNote.ok", timeout=30000)
        assert "示意焊盘" in page.locator("#importNote").inner_text()
        assert "背面" in page.locator("#face").inner_text()
        part = page.locator('#mapHost g[data-ref="D901"]')
        transforms = part.locator(":scope > g[transform]").evaluate_all(
            "(els) => els.map((e) => e.getAttribute('transform'))"
        )
        assert transforms == ["translate(10.4 10.4) rotate(90)", "translate(10.4 14) rotate(90)"], transforms
        assert part.locator("title").text_content() == "D901 · 1N4148"
        print("[PASS] KiCad native CSV: bottom part, vertical pad centers, 90° rotation and value")

        verify_polarity_ui(page)

        # 8. Delete all boards -> clean empty state -> restore demo board
        while page.locator("#boardChips [data-del]").count() > 0:
            page.locator("#boardChips [data-del]").first.click()
        assert page.locator("#emptyState").is_visible()
        assert not page.locator("#mainLayout").is_visible()
        page.locator("#restoreDemo").click()
        assert page.locator("#mainLayout").is_visible()
        assert page.locator("#boardChips .chip").count() == 1
        print("[PASS] Delete all boards -> graceful empty state -> restore demo")

        # 9. Mobile responsive check (zero horizontal overflow)
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        print("[PASS] Mobile 390px viewport responsive check")

        assert not page_errors, f"Runtime JS errors: {page_errors}"
        browser.close()
    print("ALL E2E TESTS PASSED (0 runtime errors)")


if __name__ == "__main__":
    run_tests()
    verify_kicad_cli()
    verify_polarity_cli()
