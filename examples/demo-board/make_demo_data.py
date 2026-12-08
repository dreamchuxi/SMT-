"""
[INPUT]: 依赖标准库 json、csv、math、zipfile、pathlib，不读取任何私有硬件设计文件。
[OUTPUT]: 生成完全虚构的通用双面演示板（Demo-555）的 CPL/BOM CSV、Gerber 复核 ZIP 与内置 demo_boards.json。
[POS]: examples/demo-board 的数据生成脚本，供构建默认演示版与测试导入流程使用。
[PROTOCOL]: Update this header on change, then check GEMINI.md
"""
from __future__ import annotations

import csv
import json
import math
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARD_W = 50.0
BOARD_H = 36.0
HOLES = [(4.0, 4.0), (46.0, 4.0), (4.0, 32.0), (46.0, 32.0)]


def mm_to_mil(mm: float) -> float:
    return round(mm / 0.0254, 4)


def fmt_g(val: float) -> str:
    return str(int(round(val * 1e5)))


def g_rect(x1: float, y1: float, x2: float, y2: float) -> list[str]:
    return [
        f"G01X{fmt_g(x1)}Y{fmt_g(y1)}D02*",
        f"G01X{fmt_g(x2)}Y{fmt_g(y1)}D01*",
        f"G01X{fmt_g(x2)}Y{fmt_g(y2)}D01*",
        f"G01X{fmt_g(x1)}Y{fmt_g(y2)}D01*",
        f"G01X{fmt_g(x1)}Y{fmt_g(y1)}D01*",
    ]


def g_dot(cx: float, cy: float) -> list[str]:
    return [f"G01X{fmt_g(cx)}Y{fmt_g(cy)}D03*"]


def build_gerber(lines: list[str], title: str) -> str:
    head = [
        f"G04 {title}*",
        "%FSLAX35Y35*%",
        "%MOMM*%",
        "%LPD*%",
        "%ADD10C,0.18*%",
        "%ADD11C,0.55*%",
        "G54D10*",
    ]
    return "\n".join(head + lines + ["M02*", ""])


def build_drill(holes: list[tuple[float, float]]) -> str:
    out = ["M48", "METRIC,TZ", "T01C3.200", "%", "T01"]
    for x, y in holes:
        out.append(f"X{x:.2f}Y{y:.2f}")
    out.extend(["M30", ""])
    return "\n".join(out)


def rotate_offset(dx: float, dy: float, deg: float) -> tuple[float, float]:
    rad = math.radians(deg)
    c, s = math.cos(rad), math.sin(rad)
    return round(dx * c - dy * s, 4), round(dx * s + dy * c, 4)


def make_pads(cx: float, cy: float, rot: float, specs: list[tuple]) -> list[dict]:
    pads = []
    for num, dx, dy, w, h, shape, net, drill, dip in specs:
        rx, ry = rotate_offset(dx, dy, rot)
        pads.append(
            {
                "n": str(num),
                "x": round(cx + rx, 4),
                "y": round(cy + ry, 4),
                "net": net,
                "w": w,
                "h": h,
                "shape": shape,
                "angle": rot,
                "drill": drill,
                "dip": dip,
            }
        )
    return pads


def chip_2pad(cx: float, cy: float, rot: float, pitch: float, pw: float, ph: float, net1: str, net2: str) -> list[dict]:
    return make_pads(
        cx,
        cy,
        rot,
        [
            ("1", -pitch / 2, 0.0, pw, ph, "R", net1, 0.0, False),
            ("2", pitch / 2, 0.0, pw, ph, "R", net2, 0.0, False),
        ],
    )


def define_components() -> list[dict]:
    parts: list[dict] = []

    # 1. U1: AMS1117-3.3 (SOT-223, 3 pins + thermal tab 4)
    parts.append(
        {
            "ref": "U1",
            "cat": "芯片",
            "model": "AMS1117-3.3",
            "aliases": "SOT-223 / LDO 3.3V",
            "value": "3.3V LDO",
            "code": "DEMO-U1",
            "name": "3.3V 线性稳压器",
            "fp": "SOT-223",
            "x": 14.0,
            "y": 24.0,
            "side": "T",
            "rot": 0,
            "smd": True,
            "marker": "1",
            "key": "1",
            "note": "大散热片焊盘 4 朝上，左下角为 1 脚（GND）。先定位 4 脚再拖焊三脚。",
            "optional": False,
            "pads": make_pads(
                14.0,
                24.0,
                0,
                [
                    ("1", -2.30, -3.15, 1.15, 1.80, "R", "GND", 0.0, False),
                    ("2", 0.00, -3.15, 1.15, 1.80, "R", "3V3", 0.0, False),
                    ("3", 2.30, -3.15, 1.15, 1.80, "R", "5V_IN", 0.0, False),
                    ("4", 0.00, 3.15, 3.30, 1.80, "R", "3V3", 0.0, False),
                ],
            ),
        }
    )

    # 2. U2: NE555DR (SOIC-8)
    soic_specs = [
        ("1", -2.70, 1.905, 1.55, 0.62, "R", "GND", 0.0, False),
        ("2", -2.70, 0.635, 1.55, 0.62, "R", "TRIG", 0.0, False),
        ("3", -2.70, -0.635, 1.55, 0.62, "R", "OUT", 0.0, False),
        ("4", -2.70, -1.905, 1.55, 0.62, "R", "3V3", 0.0, False),
        ("5", 2.70, -1.905, 1.55, 0.62, "R", "CTRL", 0.0, False),
        ("6", 2.70, -0.635, 1.55, 0.62, "R", "TRIG", 0.0, False),
        ("7", 2.70, 0.635, 1.55, 0.62, "R", "DISCH", 0.0, False),
        ("8", 2.70, 1.905, 1.55, 0.62, "R", "3V3", 0.0, False),
    ]
    parts.append(
        {
            "ref": "U2",
            "cat": "芯片",
            "model": "NE555DR",
            "aliases": "SOIC-8 / Timer IC",
            "value": "NE555",
            "code": "DEMO-U2",
            "name": "通用时基振荡芯片",
            "fp": "SOIC-8",
            "x": 29.0,
            "y": 23.0,
            "side": "T",
            "rot": 0,
            "smd": True,
            "marker": "1",
            "key": "1",
            "note": "芯片缺口或圆点对左上角橙色 1 脚（GND），引脚间距 1.27 mm。",
            "optional": False,
            "pads": make_pads(29.0, 23.0, 0, soic_specs),
        }
    )

    # 3. D1: SS14 (SMA)
    parts.append(
        {
            "ref": "D1",
            "cat": "二极管",
            "model": "SS14",
            "aliases": "SMA / DO-214AC",
            "value": "40V 1A",
            "code": "DEMO-D1",
            "name": "肖特基防反接二极管",
            "fp": "SMA",
            "x": 14.0,
            "y": 13.0,
            "side": "T",
            "rot": 0,
            "smd": True,
            "marker": "K",
            "key": "2",
            "note": "带银色色环的一端为阴极 K，对准右侧橙色 2 脚。",
            "optional": False,
            "pads": chip_2pad(14.0, 13.0, 0, 4.0, 1.8, 1.7, "VIN_RAW", "5V_IN"),
        }
    )

    # 4. LED1: Green 0805
    parts.append(
        {
            "ref": "LED1",
            "cat": "指示灯",
            "model": "LED-0805-G",
            "aliases": "0805 / 翠绿指示灯",
            "value": "绿色 LED",
            "code": "DEMO-LED-G",
            "name": "电源指示灯（绿）",
            "fp": "0805",
            "x": 42.0,
            "y": 26.0,
            "side": "T",
            "rot": 0,
            "smd": True,
            "marker": "K",
            "key": "2",
            "note": "背面绿色 T 字横杠或倒三角指向阴极 K，对准橙色 2 脚。",
            "optional": False,
            "pads": chip_2pad(42.0, 26.0, 0, 2.0, 1.15, 1.30, "LED1_A", "GND"),
        }
    )

    # 5. LED2: Amber 0805
    parts.append(
        {
            "ref": "LED2",
            "cat": "指示灯",
            "model": "LED-0805-A",
            "aliases": "0805 / 琥珀指示灯",
            "value": "琥珀 LED",
            "code": "DEMO-LED-A",
            "name": "脉冲输出灯（橙）",
            "fp": "0805",
            "x": 42.0,
            "y": 20.0,
            "side": "T",
            "rot": 0,
            "smd": True,
            "marker": "K",
            "key": "2",
            "note": "背面极性标记指向阴极 K，对准右侧橙色 2 脚。",
            "optional": False,
            "pads": chip_2pad(42.0, 20.0, 0, 2.0, 1.15, 1.30, "LED2_A", "GND"),
        }
    )

    # 6. R1, R2, R3: 10k 0603 (3 places on Top)
    for ref, cx, cy, rot, n1, n2 in [
        ("R1", 21.5, 27.5, 0, "3V3", "DISCH"),
        ("R2", 21.5, 23.0, 0, "DISCH", "TRIG"),
        ("R3", 21.5, 18.5, 0, "3V3", "TRIG"),
    ]:
        parts.append(
            {
                "ref": ref,
                "cat": "电阻",
                "model": "0603WAF1002T5E",
                "aliases": "10k / 10kΩ / 0603",
                "value": "10kΩ",
                "code": "DEMO-R10K",
                "name": "贴片电阻 10kΩ ±1%",
                "fp": "0603",
                "x": cx,
                "y": cy,
                "side": "T",
                "rot": rot,
                "smd": True,
                "marker": "",
                "key": "1",
                "note": "无正负极。按丝印 103 / 1002 配料，先给单侧焊盘上锡固定。",
                "optional": False,
                "pads": chip_2pad(cx, cy, rot, 1.6, 0.85, 0.95, n1, n2),
            }
        )

    # 7. R4 (Top) & R5 (Bottom): 1k 0603 (cross-side demo!)
    parts.append(
        {
            "ref": "R4",
            "cat": "电阻",
            "model": "0603WAF1001T5E",
            "aliases": "1k / 1kΩ / 0603",
            "value": "1kΩ",
            "code": "DEMO-R1K",
            "name": "贴片电阻 1kΩ ±1%",
            "fp": "0603",
            "x": 36.5,
            "y": 26.0,
            "side": "T",
            "rot": 0,
            "smd": True,
            "marker": "",
            "key": "1",
            "note": "无正负极。与背面 R5 共用同一袋 1kΩ 物料。",
            "optional": False,
            "pads": chip_2pad(36.5, 26.0, 0, 1.6, 0.85, 0.95, "3V3", "LED1_A"),
        }
    )
    parts.append(
        {
            "ref": "R5",
            "cat": "电阻",
            "model": "0603WAF1001T5E",
            "aliases": "1k / 1kΩ / 0603",
            "value": "1kΩ",
            "code": "DEMO-R1K",
            "name": "贴片电阻 1kΩ ±1%",
            "fp": "0603",
            "x": 36.5,
            "y": 20.0,
            "side": "B",
            "rot": 0,
            "smd": True,
            "marker": "",
            "key": "1",
            "note": "位于电路板背面，无正负极；翻面时请保持上边不变左右翻转。",
            "optional": False,
            "pads": chip_2pad(36.5, 20.0, 0, 1.6, 0.85, 0.95, "OUT", "LED2_A"),
        }
    )

    # 8. C1, C2, C3: 100nF 0603 (3 places on Top)
    for ref, cx, cy, rot, n1, n2 in [
        ("C1", 14.0, 18.0, 0, "3V3", "GND"),
        ("C2", 29.0, 14.5, 0, "CTRL", "GND"),
        ("C3", 35.0, 14.5, 0, "3V3", "GND"),
    ]:
        parts.append(
            {
                "ref": ref,
                "cat": "电容",
                "model": "CL10B104KB8NNNC",
                "aliases": "100nF / 0.1uF / 0603",
                "value": "100nF",
                "code": "DEMO-C100N",
                "name": "多层陶瓷电容 100nF 50V",
                "fp": "0603",
                "x": cx,
                "y": cy,
                "side": "T",
                "rot": rot,
                "smd": True,
                "marker": "",
                "key": "1",
                "note": "无正负极。0603 陶瓷电容表面无丝印，拆袋后勿与其他容值混放。",
                "optional": False,
                "pads": chip_2pad(cx, cy, rot, 1.6, 0.85, 0.95, n1, n2),
            }
        )

    # 9. C4: 10uF Tantalum CASE-A (polarized capacitor)
    parts.append(
        {
            "ref": "C4",
            "cat": "电容",
            "model": "TAJA106K016RNJ",
            "aliases": "10uF / CASE-A / 钽电容",
            "value": "10uF 16V",
            "code": "DEMO-C10U",
            "name": "贴片钽电容 10uF 16V",
            "fp": "CASE-A",
            "x": 21.5,
            "y": 12.5,
            "side": "T",
            "rot": 0,
            "smd": True,
            "marker": "+",
            "key": "1",
            "note": "有极性！钽电容带横杠色带的一端是正极（+），对准左侧橙色 1 脚。",
            "optional": False,
            "pads": chip_2pad(21.5, 12.5, 0, 2.8, 1.3, 1.4, "5V_IN", "GND"),
        }
    )

    # 10. J1: 2P 2.54mm Power Header (DIP through-hole, Top)
    parts.append(
        {
            "ref": "J1",
            "cat": "连接器",
            "model": "HDR-2P-2.54",
            "aliases": "2.54mm 2P 电源端子",
            "value": "2P 电源座",
            "code": "DEMO-J1",
            "name": "2.54mm 直插 2P 电源座",
            "fp": "HDR-2P-2.54",
            "x": 6.5,
            "y": 18.0,
            "side": "T",
            "rot": 90,
            "smd": False,
            "marker": "1",
            "key": "1",
            "note": "直插 2P 排针/座，1 脚为方形焊盘（VIN_RAW），先点焊一脚调正再焊全。",
            "optional": False,
            "pads": make_pads(
                6.5,
                18.0,
                90,
                [
                    ("1", -1.27, 0.0, 1.9, 1.9, "R", "VIN_RAW", 1.0, True),
                    ("2", 1.27, 0.0, 1.9, 1.9, "C", "GND", 1.0, True),
                ],
            ),
        }
    )

    # 11. J2: SH1.0-4P Debug Connector (SMD, Bottom side — mirrored view!)
    parts.append(
        {
            "ref": "J2",
            "cat": "连接器",
            "model": "SH1.0-4P-SMD",
            "aliases": "SH1.0 4P 卧贴座",
            "value": "SH1.0 4P",
            "code": "DEMO-J2",
            "name": "SH1.0 背面调试座 4P",
            "fp": "SH1.0-4P",
            "x": 38.0,
            "y": 8.0,
            "side": "B",
            "rot": 0,
            "smd": True,
            "marker": "1",
            "key": "1",
            "note": "背面卧贴座，插口朝下板边；本图已做左右镜像，直接对照实板背面焊接。",
            "optional": False,
            "pads": make_pads(
                38.0,
                8.0,
                0,
                [
                    ("1", -1.5, 1.2, 0.60, 1.55, "R", "3V3", 0.0, False),
                    ("2", -0.5, 1.2, 0.60, 1.55, "R", "OUT", 0.0, False),
                    ("3", 0.5, 1.2, 0.60, 1.55, "R", "TRIG", 0.0, False),
                    ("4", 1.5, 1.2, 0.60, 1.55, "R", "GND", 0.0, False),
                ],
            ),
        }
    )

    return parts


def build_silkscreens(parts: list[dict]) -> tuple[str, str]:
    top_lines: list[str] = []
    bot_lines: list[str] = []

    # Inner frame guide on top silkscreen
    top_lines.extend(g_rect(1.5, 1.5, BOARD_W - 1.5, BOARD_H - 1.5))

    for p in parts:
        xs = [t["x"] for t in p["pads"]]
        ys = [t["y"] for t in p["pads"]]
        x1, x2 = min(xs) - 0.6, max(xs) + 0.6
        y1, y2 = min(ys) - 0.6, max(ys) + 0.6
        target = top_lines if p["side"] == "T" else bot_lines
        target.extend(g_rect(x1, y1, x2, y2))
        if p["marker"]:
            key_pad = next(t for t in p["pads"] if t["n"] == p["key"])
            target.append("G54D11*")
            target.extend(g_dot(key_pad["x"], key_pad["y"] + (0.9 if p["ref"] == "U2" else 0.0)))
            target.append("G54D10*")

    return (
        build_gerber(top_lines, "Synthetic Demo Top Silkscreen"),
        build_gerber(bot_lines, "Synthetic Demo Bottom Silkscreen"),
    )


def build_flying_probe(parts: list[dict]) -> dict:
    comp_rows = []
    pin_rows = []
    for idx, p in enumerate(parts, 1):
        comp_rows.append(
            [
                idx,
                p["ref"],
                p["side"],
                mm_to_mil(p["x"]),
                mm_to_mil(p["y"]),
                p["rot"],
            ]
        )
        for pidx, pad in enumerate(p["pads"], 1):
            pin_rows.append(
                [
                    f"{idx}_{pidx}",
                    f"{p['ref']}_{pad['n']}",
                    mm_to_mil(pad["x"]),
                    mm_to_mil(pad["y"]),
                    p["side"],
                    "DIP" if pad["dip"] else "SMD",
                    pad["net"],
                    0,
                    pad["shape"],
                    mm_to_mil(pad["w"]),
                    mm_to_mil(pad["h"]),
                    mm_to_mil(pad["drill"]),
                    0,
                    pad["angle"],
                ]
            )
    return {
        "lengthUnit": "mil",
        "components": {"columns": ["id", "ref", "side", "x", "y", "rot"], "rows": comp_rows},
        "pins": {
            "columns": [
                "id",
                "pin",
                "x",
                "y",
                "side",
                "type",
                "net",
                "unused",
                "shape",
                "w",
                "h",
                "drill",
                "unused2",
                "angle",
            ],
            "rows": pin_rows,
        },
    }


def write_outputs() -> None:
    parts = define_components()
    top_gto, bot_gbo = build_silkscreens(parts)
    outline_gko = build_gerber(g_rect(0.0, 0.0, BOARD_W, BOARD_H), "Synthetic Demo Board Outline")
    drill_drl = build_drill(HOLES)
    fpt = build_flying_probe(parts)

    # 1. demo_cpl.csv
    with (HERE / "demo_cpl.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Value", "Footprint", "Mid X", "Mid Y", "Layer", "Rotation", "SMD", "Pins"])
        for p in parts:
            w.writerow(
                [
                    p["ref"],
                    p["value"],
                    p["fp"],
                    f"{p['x']:.2f}mm",
                    f"{p['y']:.2f}mm",
                    "Top" if p["side"] == "T" else "Bottom",
                    p["rot"],
                    "Yes" if p["smd"] else "No",
                    len(p["pads"]),
                ]
            )

    # 2. demo_bom.csv (grouped by part code, showcasing comma-separated Designators!)
    grouped: dict[str, list[dict]] = {}
    for p in parts:
        grouped.setdefault(p["code"], []).append(p)
    with (HERE / "demo_bom.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Manufacturer Part", "Value", "Supplier Part", "Footprint", "Description", "Quantity"])
        for code, items in grouped.items():
            p0 = items[0]
            w.writerow(
                [
                    ", ".join(i["ref"] for i in items),
                    p0["model"],
                    p0["value"],
                    code,
                    p0["fp"],
                    p0["name"],
                    len(items),
                ]
            )

    # 3. demo_gerber_review.zip
    zip_path = HERE / "demo_gerber_review.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("FlyingProbeTesting.json", json.dumps(fpt, ensure_ascii=False, indent=2))
        zf.writestr("Gerber_TopSilkscreenLayer.GTO", top_gto)
        zf.writestr("Gerber_BottomSilkscreenLayer.GBO", bot_gbo)
        zf.writestr("Gerber_BoardOutlineLayer.GKO", outline_gko)
        zf.writestr("Drill_NPTH_Through.DRL", drill_drl)

    # 4. demo_boards.json (pre-built board payload matching app schema)
    from sys import path as sys_path

    repo_root = HERE.parent.parent
    src_dir = repo_root / "src"
    if (src_dir / "build_app.py").exists():
        sys_path.insert(0, str(src_dir))
        from build_app import parse_gerber_silk

        silk_svg = {"T": parse_gerber_silk(top_gto), "B": parse_gerber_silk(bot_gbo)}
    else:
        silk_svg = {"T": "", "B": ""}

    boards = {
        "demo": {
            "name": "示例板 Demo-555",
            "size": [BOARD_W, BOARD_H],
            "holes": [list(h) for h in HOLES],
            "parts": parts,
            "silk": silk_svg,
        }
    }
    (HERE / "demo_boards.json").write_text(json.dumps(boards, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated synthetic Demo-555 assets in {HERE} ({len(parts)} parts, {len(grouped)} BOM groups)")


if __name__ == "__main__":
    write_outputs()
