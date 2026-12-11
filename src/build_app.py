"""
[INPUT]: 依赖 src/app.template.html、src/svg_renderer.js，以及板卡 JSON 或用户指定的 CPL/BOM/Gerber 文件（含 KiCad 原生定位 CSV）。
[OUTPUT]: 生成单文件离线 HTML 应用（默认输出至仓库根目录 index.html）；暴露 parse_gerber_silk 供示例脚本复用。
[POS]: src/ 的通用离线构建器 CLI，不含任何硬编码私有硬件路径。
[PROTOCOL]: Update this header on change, then check GEMINI.md
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import zipfile
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
REPO_ROOT = SRC_DIR.parent
DEFAULT_DEMO_JSON = REPO_ROOT / "examples" / "demo-board" / "demo_boards.json"


def parse_gerber_silk(data: str) -> str:
    """将标准 Gerber 丝印层转换为无偏移的 SVG path/circle 片段（保留 EDA 右手坐标系）。"""
    m0 = re.search(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%", data)
    div = 10 ** (int(m0.group(2)) if m0 else 5)
    d: list[str] = []
    out: list[str] = []
    ap: dict[int, float] = {}
    width = 0.15
    prev: tuple[float, float] | None = None
    region = False

    def flush() -> None:
        if d:
            attrs = (
                'fill="currentColor" stroke="none" fill-rule="evenodd"'
                if region
                else f'fill="none" stroke="currentColor" stroke-width="{width}"'
            )
            out.append(f'<path {attrs} d="{" ".join(d)}"/>')
            d.clear()

    for raw in data.splitlines():
        t = raw.strip()
        if m := re.match(r"^%ADD(\d+)[CRO],([\d.]+)", t):
            ap[int(m[1])] = float(m[2])
        elif m := re.match(r"^(?:G54)?D(\d+)\*$", t):
            flush()
            width = ap.get(int(m[1]), width)
        elif t == "G36*":
            flush()
            region = True
        elif t == "G37*":
            flush()
            region = False
        elif m := re.match(r"^G0([123])X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])\*$", t):
            mode, x_s, y_s, ii, jj, op = m.groups()
            x, y = int(x_s) / div, int(y_s) / div
            if op == "2":
                d.append(f"M{x:g} {y:g}")
            elif op == "3":
                flush()
                out.append(f'<circle cx="{x:g}" cy="{y:g}" r="{width / 2:g}" fill="currentColor"/>')
            elif mode == "1":
                d.append(f"L{x:g} {y:g}")
            elif prev is not None:
                i = int(ii or 0) / div
                j = int(jj or 0) / div
                cx, cy = prev[0] + i, prev[1] + j
                r = math.hypot(i, j)
                start = math.atan2(-j, -i)
                end = math.atan2(y - cy, x - cx)
                delta = ((end - start) if mode == "3" else (start - end)) % (2 * math.pi)
                if math.dist(prev, (x, y)) < 1e-5:
                    d.append(f"A{r:g} {r:g} 0 0 {int(mode == '3')} {2 * cx - x:g} {2 * cy - y:g}")
                d.append(f"A{r:g} {r:g} 0 {int(delta > math.pi)} {int(mode == '3')} {x:g} {y:g}")
            prev = (x, y)
    flush()
    return "".join(out)


def _read_table(path: Path) -> list[list[str]]:
    if path.suffix.lower() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return [[str(c).strip() for c in row] for row in csv.reader(f) if any(str(c).strip() for c in row)]
    from openpyxl import load_workbook

    wb = load_workbook(path, read_only=True, data_only=True)
    return [["" if v is None else str(v).strip() for v in row] for row in wb.active.values if any(v is not None for v in row)]


def _pick_col(head: list[str], patterns: list[str]) -> int:
    for pat in patterns:
        for idx, h in enumerate(head):
            if re.search(pat, h, re.I):
                return idx
    return -1


def _mm(val: str) -> float:
    s = str(val).strip().replace(",", "")
    if s.lower().endswith("mil"):
        return round(float(s[:-3]) * 0.0254, 5)
    return float(re.sub(r"mm$", "", s, flags=re.I) or 0.0)


def load_board_from_files(name: str, cpl_path: Path, bom_path: Path, pcb_path: Path | None = None) -> dict:
    """从通用 CPL + BOM（+ 可选 Gerber 复核 ZIP / FlyingProbe JSON）构建板卡数据结构。"""
    cpl_rows = _read_table(cpl_path)
    bom_rows = _read_table(bom_path)

    b_head = bom_rows[0]
    b_ref = _pick_col(b_head, [r"designator|位号|ref"])
    b_model = _pick_col(b_head, [r"manufacturer\s*part|mpn|型号|part\s*number"])
    b_val = _pick_col(b_head, [r"^value$|参数|规格|comment"])
    b_code = _pick_col(b_head, [r"supplier\s*part|lcsc|立创|货号|编号"])
    b_name = _pick_col(b_head, [r"description|名称|描述|name"])
    b_fp = _pick_col(b_head, [r"footprint|封装"])
    bom_map: dict[str, dict] = {}
    for row in bom_rows[1:]:
        if b_ref < 0 or b_ref >= len(row):
            continue
        for ref in re.split(r"[,，;；\s]+", row[b_ref]):
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*\d+[A-Za-z]?", ref):
                bom_map[ref] = {
                    "model": row[b_model] if 0 <= b_model < len(row) else "",
                    "value": row[b_val] if 0 <= b_val < len(row) else "",
                    "code": row[b_code] if 0 <= b_code < len(row) else "",
                    "name": row[b_name] if 0 <= b_name < len(row) else "",
                    "fp": row[b_fp] if 0 <= b_fp < len(row) else "",
                }

    pads_by_ref: dict[str, list[dict]] = {}
    silk = {"T": "", "B": ""}
    holes: list[list[float]] = []
    board_size: list[float] | None = None

    if pcb_path is not None:
        if pcb_path.suffix.lower() == ".zip":
            with zipfile.ZipFile(pcb_path) as zf:
                names = {n.lower(): n for n in zf.namelist()}
                fpt_key = next((v for k, v in names.items() if k.endswith("flyingprobetesting.json")), None)
                fpt = json.loads(zf.read(fpt_key).decode("utf-8")) if fpt_key else None
                for side_key, pat in [("T", r"topsilk|\.gto$"), ("B", r"bottomsilk|\.gbo$")]:
                    hit = next((v for k, v in names.items() if re.search(pat, k)), None)
                    if hit:
                        silk[side_key] = parse_gerber_silk(zf.read(hit).decode("utf-8", errors="ignore"))
                drl = next((v for k, v in names.items() if re.search(r"npth[^/]*\.drl$|drill|\.drl$", k)), None)
                if drl:
                    holes = [[float(x), float(y)] for x, y in re.findall(r"X([\d.]+)Y([\d.]+)", zf.read(drl).decode("utf-8", errors="ignore"))]
                otl = next((v for k, v in names.items() if re.search(r"outline|\.gko$", k)), None)
                if otl:
                    txt = zf.read(otl).decode("utf-8", errors="ignore")
                    m0 = re.search(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%", txt)
                    div = 10 ** (int(m0.group(2)) if m0 else 5)
                    xs = [int(a) / div for a, _ in re.findall(r"X(-?\d+)Y(-?\d+)", txt)]
                    ys = [int(b) / div for _, b in re.findall(r"X(-?\d+)Y(-?\d+)", txt)]
                    if xs and ys:
                        board_size = [math.ceil(max(xs) * 2) / 2, math.ceil(max(ys) * 2) / 2]
        else:
            fpt = json.loads(pcb_path.read_text(encoding="utf-8"))

        if fpt:
            for a in fpt.get("pins", {}).get("rows", []):
                ref, num = str(a[1]).rsplit("_", 1)
                pads_by_ref.setdefault(ref, []).append(
                    {
                        "n": num,
                        "x": round(a[2] * 0.0254, 5),
                        "y": round(a[3] * 0.0254, 5),
                        "net": a[6] or "",
                        "w": round(a[9] * 0.0254, 5),
                        "h": round(a[10] * 0.0254, 5),
                        "shape": a[8] or "R",
                        "angle": a[13] or 0,
                        "drill": round(a[11] * 0.0254, 5),
                        "dip": a[5] == "DIP",
                    }
                )

    c_head = cpl_rows[0]
    c_ref = _pick_col(c_head, [r"designator|位号|ref"])
    c_x = _pick_col(c_head, [r"mid\s*x|^x$|中心\s*x|pos\s*x"])
    c_y = _pick_col(c_head, [r"mid\s*y|^y$|中心\s*y|pos\s*y"])
    c_side = _pick_col(c_head, [r"layer|side|面|层"])
    c_rot = _pick_col(c_head, [r"rotat|角度|旋转", r"^rot$"])
    c_smd = _pick_col(c_head, [r"^smd$|type|工艺"])
    c_fp = _pick_col(c_head, [r"footprint|封装|package"])
    c_val = _pick_col(c_head, [r"^value$|参数|规格|comment", r"^val$"])

    cat_map = {"C": "电容", "R": "电阻", "J": "连接器", "DRV": "驱动座", "D": "二极管", "LED": "指示灯", "F": "保险丝", "L": "电感", "Y": "晶振", "Q": "MOS 管", "U": "芯片", "OK": "光耦"}
    parts = []
    max_x, max_y = 0.0, 0.0
    for row in cpl_rows[1:]:
        if c_ref < 0 or c_ref >= len(row):
            continue
        ref = row[c_ref]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*\d+[A-Za-z]?", ref):
            continue
        x = _mm(row[c_x])
        y = _mm(row[c_y])
        side = "B" if (0 <= c_side < len(row) and re.match(r"^(b|bot|bottom|底|背)", row[c_side], re.I)) else "T"
        rot = float(row[c_rot]) if 0 <= c_rot < len(row) and row[c_rot] else 0.0
        smd = not (0 <= c_smd < len(row) and row[c_smd].lower().startswith("n"))
        b = bom_map.get(ref, {})
        fp = b.get("fp") or (row[c_fp] if 0 <= c_fp < len(row) else "")
        val = b.get("value") or (row[c_val] if 0 <= c_val < len(row) else "")
        model = b.get("model") or val
        code = b.get("code") or ref
        pref = re.match(r"[A-Z]+", ref, re.I)[0].upper()
        cat = cat_map.get(pref, "其他")
        if pref in ("D", "LED"):
            marker, key = "", ""
            note = "工具不推断二极管或 LED 的正负极。请对照原 PCB 设计、丝印与器件规格书确认 A / K。"
        else:
            marker, key = ("1", "1") if pref in ("U", "Q", "J", "DRV", "OK") else ("+", "1") if (pref == "C" and re.search(r"CASE|TANT|电解", fp, re.I)) else ("", "1")
            note = "器件 1 脚或极性端请对照橙色焊盘标记核对方向。" if marker else "无正负极。按封装和数值配料。"
        pads = pads_by_ref.get(ref) or [{"n": "1", "x": x, "y": y, "net": "", "w": 1.2, "h": 1.2, "shape": "R", "angle": rot, "drill": 0.0, "dip": not smd}]
        parts.append(
            {
                "ref": ref, "cat": cat, "model": model, "aliases": " / ".join(v for v in (val, code) if v),
                "value": val or model, "code": code, "name": b.get("name") or f"{cat} {fp}".strip(),
                "fp": fp, "x": x, "y": y, "side": side, "rot": rot, "smd": smd,
                "pads": pads, "marker": marker, "key": key,
                "note": note,
                "optional": False,
            }
        )
        max_x, max_y = max(max_x, x), max(max_y, y)

    size = board_size or [math.ceil((max_x + 1.0) * 2) / 2, math.ceil((max_y + 1.0) * 2) / 2]
    return {"name": name, "size": size, "holes": holes, "parts": parts, "silk": silk}


def build_html(boards: dict, out_path: Path) -> None:
    template = (SRC_DIR / "app.template.html").read_text(encoding="utf-8")
    renderer = (SRC_DIR / "svg_renderer.js").read_text(encoding="utf-8")
    payload = json.dumps(boards, ensure_ascii=False, separators=(",", ":")).replace("</", r"<\/")
    html = template.replace("/*DATA*/", payload).replace("/*SVG*/", renderer)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    print(f"Built {out_path} ({len(boards)} board(s), {out_path.stat().st_size:,} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser(description="构建单文件离线 SMT 手焊定位工具 HTML")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "index.html", help="输出 HTML 路径（默认仓库根目录 index.html）")
    parser.add_argument("--boards", type=Path, help="附加的 boards.json 板卡库")
    parser.add_argument("--no-demo", action="store_true", help="不内嵌默认 Demo-555 示例板（输出空白启动版）")
    parser.add_argument("--cpl", type=Path, help="通过 CLI 直接内嵌一块自定义板的 CPL（csv/xlsx）")
    parser.add_argument("--bom", type=Path, help="通过 CLI 直接内嵌一块自定义板的 BOM（csv/xlsx）")
    parser.add_argument("--pcb", type=Path, help="可选：Gerber 复核 ZIP 或 FlyingProbeTesting.json")
    parser.add_argument("--name", default="自定义电路板", help="CLI 自定义板名称")
    args = parser.parse_args()

    boards: dict = {}
    if not args.no_demo and DEFAULT_DEMO_JSON.exists():
        boards.update(json.loads(DEFAULT_DEMO_JSON.read_text(encoding="utf-8")))
    if args.boards:
        boards.update(json.loads(args.boards.read_text(encoding="utf-8")))
    if args.cpl and args.bom:
        boards["custom"] = load_board_from_files(args.name, args.cpl, args.bom, args.pcb)

    build_html(boards, args.out)


if __name__ == "__main__":
    main()
