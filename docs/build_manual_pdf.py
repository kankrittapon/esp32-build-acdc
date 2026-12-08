# -*- coding: utf-8 -*-
"""Build the Thai PDF manual for CureBox 100.

Requirements:
  * Microsoft Edge (headless print-to-pdf)
  * The SVG drawings in hardware/frame/drawings and hardware/pcb

Run from the repository root:
  python docs/build_manual_pdf.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMP = Path(os.environ.get("TEMP", r"C:\Users\zexqm\AppData\Local\Temp")) / "opencode" / "curebox_manual"
TMP.mkdir(parents=True, exist_ok=True)

SVGS = {
    "iso.svg": ROOT / "hardware/frame/drawings/iso.svg",
    "front.svg": ROOT / "hardware/frame/drawings/front.svg",
    "side.svg": ROOT / "hardware/frame/drawings/side.svg",
    "top.svg": ROOT / "hardware/frame/drawings/top.svg",
    "door.svg": ROOT / "hardware/frame/drawings/door.svg",
    "plenum.svg": ROOT / "hardware/frame/drawings/detail-plenum.svg",
    "rack.svg": ROOT / "hardware/frame/drawings/tray-rack.svg",
    "tray.svg": ROOT / "hardware/frame/drawings/tray-detail.svg",
    "panels.svg": ROOT / "hardware/frame/drawings/panel-layout.svg",
    "pcb-top.svg": ROOT / "hardware/pcb/svg/layout-top.svg",
    "schematic.svg": ROOT / "hardware/pcb/schematic.svg",
}
for dst, src in SVGS.items():
    if not src.exists():
        raise FileNotFoundError(src)
    shutil.copy2(src, TMP / dst)

CSS = r"""
@page { size: A4 portrait; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  font-family: Tahoma, "Leelawadee UI", sans-serif;
  color: #14202a;
  font-size: 9.6pt;
  line-height: 1.48;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}
.page {
  width: 210mm;
  height: 296mm;
  padding: 13mm 14mm 16mm;
  position: relative;
  overflow: hidden;
  page-break-after: always;
  background: #fff;
}
.page:last-child { page-break-after: auto; }
.topbar {
  display: flex;
  justify-content: space-between;
  font-size: 7.2pt;
  color: #5b7a8c;
  border-bottom: 0.5pt solid #c9dce8;
  padding-bottom: 1.6mm;
  margin-bottom: 4.5mm;
}
h1 { font-size: 25pt; line-height: 1.15; margin: 0; color: #123a5a; }
h2 { font-size: 17.5pt; line-height: 1.22; margin: 0 0 2mm; color: #1f4e79; }
h3 { font-size: 11pt; line-height: 1.3; margin: 3.2mm 0 1.2mm; color: #1f4e79; }
p { margin: 0 0 2mm; }
ul, ol { margin: 1mm 0 2mm 4.5mm; padding: 0; }
li { margin: 0 0 0.8mm; }
.lead { font-size: 10pt; color: #2a3b47; }
.small { font-size: 7.8pt; color: #4f6573; }
.tiny { font-size: 6.9pt; color: #607582; }
.mono { font-family: Consolas, monospace; font-size: 7.4pt; }
.badge {
  display: inline-block;
  background: #1f4e79;
  color: #fff;
  font-size: 7.2pt;
  padding: 0.8mm 2mm;
  border-radius: 1mm;
  margin: 0 1mm 1mm 0;
}
.badge.green { background: #0a8f6a; }
.badge.amber { background: #b06a00; }
.card {
  background: #eef5fa;
  border-left: 2.5pt solid #1f4e79;
  padding: 2.8mm 3.6mm;
  border-radius: 1mm;
  margin: 0 0 3mm;
}
.card h3 { margin-top: 0; }
.card.green { background: #eef8f4; border-left-color: #0a8f6a; }
.card.amber { background: #fff6e8; border-left-color: #b06a00; }
.card.red { background: #fdf0ee; border-left-color: #b03a2e; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 3.5mm; }
.grid3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 3mm; }
.grid4 { display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 2.5mm; }
.drawing {
  display: block;
  width: 100%;
  max-width: 100%;
  margin: 1.5mm auto 0;
  object-fit: contain;
}
.caption { font-size: 7.2pt; color: #5b7a8c; text-align: center; margin-top: 1mm; }
table { width: 100%; border-collapse: collapse; font-size: 8pt; line-height: 1.32; margin: 1.5mm 0 2.5mm; }
th { background: #e3eef7; color: #123a5a; text-align: left; padding: 1.4mm 1.8mm; border: 0.45pt solid #b9cfdf; font-weight: bold; }
td { padding: 1.2mm 1.8mm; border: 0.45pt solid #cfdde8; vertical-align: top; }
tr:nth-child(even) td { background: #f8fbfd; }
.warn { color: #b03a2e; font-weight: bold; }
.ok { color: #0a8f6a; font-weight: bold; }
.footer {
  position: absolute;
  left: 14mm;
  right: 14mm;
  bottom: 6.5mm;
  border-top: 0.45pt solid #c9dce8;
  padding-top: 1.2mm;
  display: flex;
  justify-content: space-between;
  font-size: 6.8pt;
  color: #6b8798;
}
.cover { padding: 0; }
.cover-top {
  background: linear-gradient(135deg, #123a5a 0%, #1f4e79 45%, #2e86ab 100%);
  color: #fff;
  padding: 18mm 16mm 12mm;
}
.cover-kicker { font-size: 8.5pt; letter-spacing: 1.4pt; color: #cfe8ff; margin-bottom: 5mm; }
.cover-top h1 { color: #fff; font-size: 38pt; letter-spacing: -0.5pt; }
.cover-sub { font-size: 17pt; line-height: 1.35; margin-top: 3mm; color: #eaf5ff; }
.cover-hero { display: block; width: 68%; max-height: 118mm; margin: -6mm auto 0; }
.cover-chips { display: flex; justify-content: center; gap: 2.2mm; margin: 2mm 14mm 0; flex-wrap: wrap; }
.chip { background: #eef5fa; border: 0.5pt solid #b9cfdf; border-radius: 1.5mm; padding: 2mm 3mm; font-size: 7.8pt; text-align: center; min-width: 30mm; }
.chip b { display: block; font-size: 10pt; color: #1f4e79; }
.cover-foot { position: absolute; left: 16mm; right: 16mm; bottom: 12mm; text-align: center; font-size: 7.8pt; color: #5b7a8c; line-height: 1.6; }
.cover-rule { width: 34mm; height: 1.2mm; background: #0a8f6a; margin: 4mm 0; }
.toc td { border: none; padding: 1.1mm 1.5mm; font-size: 8.2pt; background: transparent !important; }
.toc td.pg { text-align: right; color: #1f4e79; font-weight: bold; width: 8mm; }
.legend-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 5mm; font-size: 7.8pt; }
.legend-grid div { margin-bottom: 1mm; }
.callout { display: inline-block; width: 4.6mm; height: 4.6mm; line-height: 4.6mm; text-align: center; border: 0.6pt solid #1f4e79; border-radius: 50%; font-weight: bold; font-size: 7pt; color: #1f4e79; margin-right: 1mm; }
.flow { display: flex; align-items: stretch; gap: 1.5mm; margin: 2mm 0 3mm; }
.flow .box { flex: 1; border: 0.6pt solid #9fc0d6; background: #f4f9fc; border-radius: 1.2mm; padding: 2.2mm; text-align: center; font-size: 7.6pt; }
.flow .box b { display: block; color: #1f4e79; font-size: 8.4pt; margin-bottom: 0.5mm; }
.flow .arrow { align-self: center; color: #0a8f6a; font-size: 15pt; font-weight: bold; }
.checklist { columns: 2; column-gap: 6mm; font-size: 8pt; }
.checklist div { break-inside: avoid; margin-bottom: 1.2mm; }
.kpi { display: flex; gap: 3mm; margin: 2mm 0 3mm; }
.kpi .item { flex: 1; background: #eef5fa; border: 0.5pt solid #b9cfdf; border-radius: 1.5mm; padding: 2.5mm; text-align: center; }
.kpi .item b { display: block; font-size: 13pt; color: #1f4e79; }
.kpi .item span { font-size: 7.2pt; color: #5b7a8c; }
.note { background: #f8fbfd; border: 0.5pt dashed #9fc0d6; padding: 2.5mm 3mm; border-radius: 1mm; font-size: 7.8pt; margin: 2mm 0 3mm; }
.page-title-row { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 0.6pt solid #c9dce8; padding-bottom: 1.8mm; margin-bottom: 3mm; }
.page-title-row h2 { margin: 0; }
.page-title-row .tag { font-size: 7pt; color: #5b7a8c; text-align: right; }
"""


def img(name: str, caption: str = "", max_h: str = "205mm", width: str = "100%") -> str:
    cap = f'<div class="caption">{caption}</div>' if caption else ""
    return (
        f'<img class="drawing" style="max-height:{max_h};width:{width}" src="{name}">'
        f"{cap}"
    )


def table(headers: list[str], rows: list[list[str]], widths: list[str] | None = None) -> str:
    col = ""
    if widths:
        col = "<colgroup>" + "".join(f'<col style="width:{w}">' for w in widths) + "</colgroup>"
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table>{col}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def page(title: str, body: str, num: int, total: int = 18) -> str:
    return f"""
<div class="page">
  <div class="topbar"><span>CureBox 100 — คู่มือประกอบและแบบก่อสร้าง</span><span>{title}</span></div>
  {body}
  <div class="footer"><span>DIY Curing Oven • ฉบับภาษาไทย ธ.ค. 2569</span><span>หน้า {num} / {total}</span></div>
</div>
"""


pages: list[str] = []

# ---------------------------------------------------------------------------
# 1. Cover
# ---------------------------------------------------------------------------
pages.append("""
<div class="page cover">
  <div class="cover-top">
    <div class="cover-kicker">DIY CURING OVEN · BUILD MANUAL</div>
    <h1>CureBox 100</h1>
    <div class="cover-sub">ตู้อบตุ๊กตาปูนปั้น &amp; เรซิ่น<br>แบบทำเอง งบประหยัด</div>
    <div class="cover-rule"></div>
    <div style="font-size:9.5pt;color:#dcefff">549 × 549 × 699 มม. • ห้องอบ 435 × 435 × 585 • ESP32 • 40–60 °C</div>
  </div>
  <img class="cover-hero" src="iso.svg">
  <div class="cover-chips">
    <div class="chip"><b>2 ชั้น</b>ถาด 390×340</div>
    <div class="chip"><b>8 แผง</b>ผัง P01–P08</div>
    <div class="chip"><b>140×100</b>PCB SELV</div>
    <div class="chip"><b>~19,800</b>บาท (รวมชั้นวาง)</div>
  </div>
  <div class="cover-foot">
    แบบก่อสร้างจริง • ชั้นวาง 2 ชั้น • ผังแผง • BOM • Firmware<br>
    ฉบับภาษาไทย • ธันวาคม 2569 • ไฟล์ต้นฉบับ: README.md
  </div>
</div>
""")

# ---------------------------------------------------------------------------
# 2. Summary + TOC
# ---------------------------------------------------------------------------
toc_left = [
    ("1", "ปก", 1),
    ("2", "สรุปการออกแบบ / สารบัญ", 2),
    ("3", "ภาพรวมตู้ (Isometric)", 3),
    ("4", "ด้านหน้า / ประตู", 4),
    ("5", "ภาคตัดข้าง / Plenum", 5),
    ("6", "ผังด้านบน / Airflow", 6),
    ("7", "ประตู / กระจก / Gasket", 7),
    ("8", "Plenum / ฮีตเตอร์", 8),
    ("9", "ชั้นวาง 2 ชั้น", 9),
]
toc_right = [
    ("10", "ถาดวางตุ๊กตา 390×340", 10),
    ("11", "ผังแผง P01–P08", 11),
    ("12", "ตารางแผง / อะไรอยู่ตรงไหน", 12),
    ("13", "ตำแหน่งอุปกรณ์ / เส้นทางลม", 13),
    ("14", "BOM / งบประมาณ", 14),
    ("15", "ความปลอดภัย", 15),
    ("16", "PCB 140×100", 16),
    ("17", "Schematic / Wiring", 17),
    ("18", "Checklist / ปิดเล่ม", 18),
]
def toc_rows(items):
    return "".join(f"<tr><td>{n}</td><td>{t}</td><td class='pg'>{p}</td></tr>" for n, t, p in items)

pages.append(page("สรุปการออกแบบ", f"""
<h2>สรุปการออกแบบ</h2>
<p class="lead">ตู้อบเดียว ใช้ได้ทั้งปูนปั้นชิ้นใหญ่และเรซิ่นชิ้นเล็ก ด้วยโปรไฟล์ 3 แบบ
และชั้นวาง 2 ชั้นที่ถอดชั้นบนออกได้เมื่อต้องการพื้นที่สูง</p>

<div class="grid3">
  <div class="card green"><h3>Plaster 40</h3><p><b>40 °C</b> • 8 ชม.<br>vent เปิด • fan 60%<br><span class="small">ปูนปั้น / ปูนพลาสเตอร์</span></p></div>
  <div class="card"><h3>Resin 55</h3><p><b>55 °C</b> • 4 ชม.<br>vent ปิด • fan 35%<br><span class="small">เรซิ่นชิ้นเล็ก–กลาง</span></p></div>
  <div class="card amber"><h3>Resin 60</h3><p><b>60 °C</b> • 2 ชม.<br>vent ปิด • fan 35%<br><span class="small">post-cure เรซิ่น</span></p></div>
</div>

<h3>สิ่งที่เพิ่มในชุดนี้</h3>
<div class="grid2">
  <div class="card"><h3>ชั้นวาง 2 ชั้น</h3><p>โครง 2020 400×350×335 + ถาด 304 390×340 จำนวน 2 ใบ
  ระยะว่าง 265/250 มม. และโหมดชั้นเดียว 550 มม.</p></div>
  <div class="card"><h3>ผังแผง P01–P08</h3><p>บอกว่าอะไรอยู่ด้านนอก/ด้านใน/รูเจาะไหน
  รวมถึงตำแหน่งกล่องไฟ metal และกล่องควบคุม ABS</p></div>
</div>

<h3>สารบัญ</h3>
<div class="grid2">
  <table class="toc">{toc_rows(toc_left)}</table>
  <table class="toc">{toc_rows(toc_right)}</table>
</div>

<div class="note"><b>อ่านก่อน:</b> ไฟ 220 V ต้องมี RCD 30 mA, สายดิน, ฟิวส์ 3.15 A,
thermal fuse 77 °C และ bimetal 70 °C • ห้ามเปิดอบทิ้งไว้โดยไม่มีคนดูแล</div>
<div class="kpi">
  <div class="item"><b>549×549×699</b><span>มม. ภายนอก</span></div>
  <div class="item"><b>435×435×585</b><span>มม. ห้องอบ</span></div>
  <div class="item"><b>~330 W</b><span>กำลังไฟ</span></div>
  <div class="item"><b>35–40 kg</b><span>น้ำหนัก</span></div>
</div>
<p class="tiny" style="margin-top:2mm">แบบ Drawing ทุกไฟล์เป็น SVG — เปิดซูม/พิมพ์ A3 ได้จาก
<span class="mono">hardware/frame/drawings/</span> • PDF นี้จัดหน้า A4 เพื่ออ่าน/ประกอบหน้างาน</p>
""", 2))

# ---------------------------------------------------------------------------
# 3. Isometric
# ---------------------------------------------------------------------------
pages.append(page("ภาพรวมตู้", f"""
<h2>ภาพรวมตู้ — Isometric</h2>
<p class="lead">โครง 2020 + ไม้อัด 12 มม. + XPS 25 มม. + อลูมิเนียมไลเนอร์
ประตูเปิดด้านหน้า พร้อมกระจก tempered 6 มม.</p>
{img("iso.svg", "ภาพประกอบการประกอบ — หมายเลข 1–8 อธิบายด้านล่าง", "198mm")}
<div class="legend-grid">
  <div><span class="callout">1</span> ประตู + กระจก tempered 6 มม.</div>
  <div><span class="callout">2</span> บานพับ inox 3 ตัว + toggle latch</div>
  <div><span class="callout">3</span> ช่องระบายออก Ø50 + พัดลม 60 + servo flap</div>
  <div><span class="callout">4</span> กล่องควบคุม ABS 200×120×75 (ด้านขวา)</div>
  <div><span class="callout">5</span> กล่องไฟ metal 300×220×120 (ด้านหลัง)</div>
  <div><span class="callout">6</span> ฐาน 600×600×18 + ล้อ 50 มม. (เบรก 2)</div>
  <div><span class="callout">7</span> โครง 2020 525×525×675 + เปลือกไม้อัด</div>
  <div><span class="callout">8</span> Plenum ด้านหลัง 60 มม. + PTC 300 W + fan 120</div>
</div>
""", 3))

# ---------------------------------------------------------------------------
# 4. Front
# ---------------------------------------------------------------------------
pages.append(page("ด้านหน้า", f"""
<h2>ด้านหน้า — ประตูและกระจก</h2>
<p class="lead">ประตูขนาด 495×645 มม. หนา 37.5 มม. มีกระจก tempered 300×400 มม.
และ gasket 10×3 รอบช่องเปิด</p>
{img("front.svg", "Front elevation 1:1 — ประตู, กระจก, บานพับ, latch", "185mm")}
<div class="grid3">
  <div class="card"><h3>ประตู</h3><p>495×645×37.5 มม.<br>ไม้อัด 12 + XPS 25 + Al 0.5</p></div>
  <div class="card"><h3>กระจก</h3><p>tempered 6 มม. 300×400<br>frame inox + silicone ทนร้อน</p></div>
  <div class="card"><h3>การปิดผนึก</h3><p>gasket 10×3 + latch ปรับแรงกด<br>ทำ paper test ทุกขอบ</p></div>
</div>
<p class="small"><b>Checkpoint:</b> ปิดประตูแล้วดึงกระดาษที่ขอบทุกจุดต้องมีแรงต้าน;
บานพับ 3 ตัวรับน้ำหนักได้ ไม่ยาน; กระจกไม่แตะขอบโลหะโดยตรง</p>
""", 4))

# ---------------------------------------------------------------------------
# 5. Side section
# ---------------------------------------------------------------------------
pages.append(page("ภาคตัดข้าง", f"""
<h2>ภาคตัดข้าง — Plenum และชั้นวาง</h2>
<p class="lead">ผนัง 37.5 มม. (ไม้อัด 12 + XPS 25 + Al 0.5) • plenum 60 มม.
• ชั้นวาง 2 ชั้นพร้อมถาด 390×340</p>
{img("side.svg", "Side section A-A 1:1 — plenum, heater, fan 120, ชั้นวาง 2 ชั้น", "202mm")}
<div class="grid2">
  <div class="card"><h3>เส้นทางลม</h3><p>พัดลม 120 ดูดอากาศผ่านรู Ø8 ของผนัง plenum →
  ผ่านฮีตเตอร์ → เป่าลมร้อนเข้าห้องอบ → กลับเข้าด้านล่าง</p></div>
  <div class="card green"><h3>ชั้นวาง</h3><p>ถาดล่าง 35 มม. จากพื้น • ถาดบน 335 มม.
  • ระยะว่าง 265/250 มม. • ถอดชั้นบนได้ → 550 มม.</p></div>
</div>
<p class="small"><b>ข้อควรระวัง:</b> XPS ต้องไม่สัมผัสลมร้อนจากฮีตเตอร์โดยตรง;
มี metal shroud A07 คั่นและเว้น ≥ 30 มม. • สาย heater แยกจากสาย sensor ≥ 50 มม.</p>
""", 5))

# ---------------------------------------------------------------------------
# 6. Top plan
# ---------------------------------------------------------------------------
pages.append(page("ผังด้านบน", f"""
<h2>ผังด้านบน — Airflow และพื้นที่ใช้สอย</h2>
<p class="lead">พื้นที่ใช้ได้ 435 × 375 × 585 มม. (หัก plenum 60 มม.)
ชั้นวาง 400×350 วางได้พอดีโดยเว้นระยะรอบด้าน</p>
{img("top.svg", "Top plan 1:1 — plenum, heater, fan, ชั้นวาง 2 ชั้น, ช่องลม", "202mm")}
<div class="grid3">
  <div class="card"><h3>Inlet</h3><p>Ø50 ผนังซ้ายล่าง<br>สูง 80 มม. จากพื้น<br>+ filter กันแมลง</p></div>
  <div class="card"><h3>Outlet</h3><p>Ø50 ผนังขวาบน<br>ต่ำจากเพดาน 80 มม.<br>+ fan 60 + servo flap</p></div>
  <div class="card"><h3>Plenum</h3><p>ด้านหลัง 60 มม.<br>PTC 300 W + fan 120<br>รู Ø8 @30 stagger</p></div>
</div>
""", 6))

# ---------------------------------------------------------------------------
# 7. Door
# ---------------------------------------------------------------------------
pages.append(page("ประตู", f"""
<h2>ประตู — กระจกและ Gasket</h2>
<p class="lead">ประตูต้องเบาและแข็งพอ: ไม้อัด 12 + XPS 25 + Al 0.5
พร้อม backing plate 2 มม. ที่แนวบานพับ</p>
{img("door.svg", "Door detail — ประตู, กระจก, gasket, hinge/latch", "202mm")}
{table(["รายการ", "สเปก", "หมายเหตุ"], [
  ["ขนาดประตู", "495 × 645 × 37.5 มม.", "ไม้อัด 12 + XPS 25 + Al 0.5"],
  ["กระจก", "tempered 6 มม. 300×400", "ขอบเจียร + frame inox"],
  ["Gasket", "ซิลิโคน 10×3 มม. ยาว 3 ม.", "ทน 200 °C, อุดรอยต่อให้น้อยที่สุด"],
  ["บานพับ", "inox 3 ตัว", "backing plate 2 มม. ด้านใน"],
  ["Latch", "toggle ปรับแรงกดได้", "ทดสอบกระดาษทุกขอบ"],
], ["22%", "33%", "45%"])}
""", 7))

# ---------------------------------------------------------------------------
# 8. Plenum
# ---------------------------------------------------------------------------
pages.append(page("Plenum / ฮีตเตอร์", f"""
<h2>Plenum / ฮีตเตอร์</h2>
<p class="lead">ผนังกั้น plenum 60 มม. เจาะรู Ø8 ระยะ 30 มม. แบบ stagger
เพื่อให้ลมร้อนกระจายสม่ำเสมอและไม่เกิด hot spot</p>
{img("plenum.svg", "Plenum / heater detail 1:1 + wall detail 4:1", "200mm")}
<div class="grid2">
  <div class="card red"><h3>Safety chain</h3><p>L → ฟิวส์ 3.15 A → thermal fuse 77 °C →
  bimetal 70 °C → SSR → PTC 300 W → N<br>สายดินที่ตัวเครื่องและกล่องโลหะ</p></div>
  <div class="card"><h3>Sensor</h3><p>DS18B20 limit ที่ผนัง plenum ด้านนอก
  • thermal fuse/bimetal แนบผนังด้วย clamp + thermal paste</p></div>
</div>
<p class="small"><b>ห้าม:</b> วาง sensor ในลมร้อนตรง ๆ • ใช้ SSR โดยไม่มี heatsink
• บายพาส thermal fuse/bimetal • ให้ XPS สัมผัสฮีตเตอร์</p>
""", 8))

# ---------------------------------------------------------------------------
# 9. Rack
# ---------------------------------------------------------------------------
pages.append(page("ชั้นวาง 2 ชั้น", f"""
<h2>ชั้นวาง 2 ชั้น — Two-tier Rack</h2>
<p class="lead">ออกแบบให้ถอดชั้นบนออกได้ เพื่อสลับระหว่างโหมดเรซิ่น/ปูนชิ้นเล็ก
และโหมดปูนชิ้นใหญ่ในตู้เดียว</p>
{img("rack.svg", "Tray rack 1:1 — ตำแหน่งถาด, ระยะว่าง, โหมดชั้นเดียว", "190mm")}
{table(["โหมด", "การตั้งค่า", "ระยะว่าง", "ใช้กับ"], [
  ["สองชั้น", "ถาดล่าง + ถาดบน", "265 / 250 มม.", "เรซิ่น/ปูนชิ้นเล็ก–กลาง"],
  ["ชั้นเดียว", "ถอดถาดบน + โครงบน 4 สกรู", "550 มม.", "ปูนปั้นชิ้นใหญ่/สูง"],
], ["16%", "34%", "18%", "32%"])}
<p class="small"><b>โครง:</b> 2020 post 280 ×4 + rail 400 ×4 + rail 350 ×4 = 4.12 ม.
• corner cube 8 • M5/T-nut 32 • ถาด 304 390×340×15 จำนวน 2 ใบ • silicone foot 4</p>
""", 9))

# ---------------------------------------------------------------------------
# 10. Tray detail
# ---------------------------------------------------------------------------
pages.append(page("ถาดวางตุ๊กตา", f"""
<h2>ถาดวางตุ๊กตา 390 × 340</h2>
<p class="lead">ถาดเจาะรูสำหรับระบายลมร้อนและน้ำหนักเบา ขอบพับเพื่อความแข็งแรง
และป้องกันการบาดมือ</p>
{img("tray.svg", "Tray detail — section 2:1 + top view 1:2", "148mm")}
{table(["รายการ", "สเปก / ทางเลือก"], [
  ["มาตรฐาน", "304 stainless perforated 1.0 มม. รู Ø5 @10 พับ 15 + ย้อน 10"],
  ["ประหยัด", "อลูมิเนียม perforated 1.0 มม. หรือ mesh 304 3×3 มม."],
  ["รับน้ำหนัก", "≤ 5 กก./ถาด (กระจายสม่ำเสมอ)"],
  ["ช่องเปิด", "≥ 30% ของพื้นที่ • ห้ามปิดรูเกิน 70%"],
  ["ทำความสะอาด", "น้ำสบู่อ่อน + ฟองน้ำนุ่ม + เช็ดแห้ง; ห้ามแปรงลวด/กรด"],
], ["18%", "82%"])}
<div class="grid2">
  <div class="card green"><h3>การวางชิ้นงาน</h3>
    <ul>
      <li>วางให้ฐานชิ้นงานกว้างและกระจายน้ำหนัก ไม่ให้ถาดแอ่น</li>
      <li>เว้นช่องลมรอบชิ้นงาน ≥ 20 มม. โดยเฉพาะด้านหน้า/หลัง</li>
      <li>ชิ้นเล็กใช้ถาดรองหรือตะแกรงอีกชั้นกันตกหล่น</li>
      <li>ชิ้นสูงเกิน 250 มม. ให้ถอดชั้นบนหรือใช้โหมดชั้นเดียว</li>
    </ul>
  </div>
  <div class="card amber"><h3>ข้อห้าม</h3>
    <ul>
      <li>ห้ามวางชิ้นงานปิดรูตะแกรงเกิน 70% ของพื้นที่</li>
      <li>ห้ามใช้ถาดทึบ/แผ่นซิลิโคนรองปิดรูทั้งใบ</li>
      <li>ห้ามวางของหนักเกิน 5 กก. หรือของแหลมคมโดยตรง</li>
      <li>ห้ามจับถาด/ชิ้นงานด้วยมือเปล่าขณะห้องยังร้อน</li>
    </ul>
  </div>
</div>
<p class="small"><b>ติดตั้งในตู้:</b> วางโครงบน drip tray โดยให้ด้านหลังห่าง plenum 25 มม.
และด้านข้างห่างผนัง ~17.5 มม. • ตรวจถาดสอด/ถอดได้ก่อนปิดประตูทุกครั้ง</p>
""", 10))

# ---------------------------------------------------------------------------
# 11. Panel map
# ---------------------------------------------------------------------------
pages.append(page("ผังแผง", f"""
<h2>ผังแผง P01–P08</h2>
<p class="lead">แผงทั้ง 8 แผงของกล่องคลุม พร้อมตำแหน่งอุปกรณ์และรูเจาะ
(ไม่สเกล — ดูขนาดจริงในตารางแผงหน้า 12)</p>
{img("panels.svg", "Panel map — P01–P08: ด้านนอก/ด้านใน/รูเจาะ", "198mm")}
<div class="grid3">
  <div class="card"><h3>ห้ามเจาะ</h3><p>P01 TOP และ P02 BOTTOM<br>ไม่มีรูเจาะใด ๆ</p></div>
  <div class="card"><h3>ลมเข้า/ออก</h3><p>P03 inlet ต่ำ • P04 outlet สูง<br>+ fan 60 + servo flap</p></div>
  <div class="card"><h3>กล่องไฟ</h3><p>P05 ด้านหลัง<br>metal + สายดิน + glands</p></div>
</div>
""", 11))

# ---------------------------------------------------------------------------
# 12. Panel schedule
# ---------------------------------------------------------------------------
pages.append(page("ตารางแผง", f"""
<h2>ตารางแผง — อะไรอยู่ตรงไหน</h2>
<p class="lead">ใช้ตารางนี้ตรวจก่อนเจาะ/ประกอบทุกแผง • ขนาดเป็น มม.</p>
{table(["แผง", "ขนาด", "ด้านนอก", "ด้านใน", "รูเจาะ / ช่องเปิด"], [
  ["P01 TOP", "549×549×12", "ผิว epoxy เรียบ", "XPS 25 + Al 0.5", "ไม่มี — ห้ามเจาะ"],
  ["P02 BOTTOM", "549×549×12", "ฐาน 600×600 + ล้อ", "XPS + Al + drip tray", "ไม่มี — ห้ามเจาะ"],
  ["P03 LEFT", "525×675×12", "inlet Ø50 @80 + filter", "XPS + Al + ท่อ inlet", "Ø50 + สกรู M4"],
  ["P04 RIGHT", "525×675×12", "outlet Ø50 @80 + fan 60 + servo flap; controller ABS 200×120", "XPS + Al + servo bracket", "Ø50 + gland Ø20 + สกรู"],
  ["P05 BACK", "525×675×12", "กล่องไฟ metal 300×220; IEC + RCD + earth", "plenum 60 + PTC 300 + fan 120 + thermal fuse/bimetal", "M5 standoff + PG7/9/11 + probe Ø8"],
  ["P06 FRONT", "525×675×12", "ช่องประตู 435×585; hinge 3; latch; handle", "XPS ring + Al + backing plate", "ช่องประตู + สกรู"],
  ["P07 DOOR", "495×645×12", "glass 300×400×6 + frame inox + handle", "XPS + Al + gasket", "glass 300×400 + สกรู"],
  ["P08 BASE", "600×600×18", "casters 50 ×4 (brake 2) + M6", "—", "รู M6 4 จุด"],
], ["12%", "14%", "30%", "26%", "18%"])}
<div class="note"><b>แยกไฟ:</b> กล่องไฟ metal (P05) เก็บ 220 V, SSR, PSU, ฟิวส์, RCD
• กล่องควบคุม ABS (P04) เก็บเฉพาะ SELV 12/5 V • สายเมนส์กับ SELV แยก gland และเว้น ≥ 50 มม.</div>
<h3>ลำดับการเจาะ / ประกอบแผง</h3>
<div class="grid2">
  <div class="card"><h3>ก่อนหุ้มฉนวน</h3>
    <ol>
      <li>วัดและมาร์คศูนย์กลางจากขอบแผงเดียวกันทั้ง 2 ด้าน</li>
      <li>เจาะนำ Ø3 แล้วจึงใช้ hole saw เจาะรูใหญ่</li>
      <li>เจียร/deburr ทั้งสองด้าน; ทา epoxy ปิดขอบรู</li>
      <li>ลองประกอบท่อ/gland/บานพับก่อนหุ้ม Al</li>
    </ol>
  </div>
  <div class="card green"><h3>หลังหุ้มฉนวน/liner</h3>
    <ol>
      <li>เจาะรูผ่าน liner ให้ตรงกับรูเดิม; อย่าให้ขอบ Al ฉีก</li>
      <li>ใส่ grommet/ปลอกซิลิโคนทุกจุดที่สายผ่านโลหะ</li>
      <li>อุดซิลิโคนรอบท่อ/gland ทั้งด้านในและนอก</li>
      <li>ตรวจรอยรั่วด้วยไฟส่อง/น้ำสบู่ก่อนประกอบไฟ</li>
    </ol>
  </div>
</div>
<p class="small"><b>จำ:</b> P01/P02 ห้ามเจาะ • P03 inlet ต่ำ • P04 outlet สูง + controller • P05 plenum + กล่องไฟ
• P06/P07 ประตู • P08 ฐาน</p>
<div class="grid2">
  <div class="card"><h3>หมายเหตุการวัด</h3>
    <ul>
      <li>ใช้ขอบแผงเดียวกันเป็น datum ทั้งแนว X/Y; อย่าวัดต่อจากขอบที่เพิ่งตัด</li>
      <li>525×675 คือแผงข้าง/หน้า/หลัง • 549×549 คือ TOP/BOTTOM</li>
      <li>ช่องประตู 435×585 เผื่อ gasket 3 มม. รอบด้าน</li>
      <li>รูทั้งหมด ±1 มม.; รูยึดบานพับ ±0.5 มม.</li>
    </ul>
  </div>
  <div class="card green"><h3>ตรวจก่อนหุ้มฉนวน</h3>
    <ul>
      <li>☐ ลองประกอบแผงทั้ง 6 ด้านแล้วเจาะไม่ชนกัน</li>
      <li>☐ ประตูเปิด/ปิดได้ ไม่ติดกรอบ</li>
      <li>☐ ท่อ inlet/outlet สอดได้; gland ไม่บิด</li>
      <li>☐ กล่องไฟ/controller วางแล้วไม่คร่อมรอยต่อ</li>
    </ul>
  </div>
</div>
""", 12))

# ---------------------------------------------------------------------------
# 13. Locations / airflow
# ---------------------------------------------------------------------------
pages.append(page("ตำแหน่งอุปกรณ์", f"""
<h2>ตำแหน่งอุปกรณ์และเส้นทางลม</h2>
<div class="flow">
  <div class="box"><b>INLET</b>Ø50 ซ้ายล่าง<br>+ filter</div>
  <div class="arrow">→</div>
  <div class="box"><b>CHAMBER</b>435×435×585<br>ชั้นวาง 2 ชั้น</div>
  <div class="arrow">→</div>
  <div class="box"><b>PLENUM</b>60 มม.<br>PTC 300 W + fan 120</div>
  <div class="arrow">→</div>
  <div class="box"><b>OUTLET</b>Ø50 ขวาบน<br>fan 60 + servo flap</div>
</div>
{table(["อุปกรณ์", "ตำแหน่ง", "หน้าที่ / หมายเหตุ"], [
  ["DS18B20 #1", "ผนังข้างในห้องอบ", "chamber sensor — PID"],
  ["DS18B20 #2", "ผนัง plenum ด้านนอก", "limit sensor — E04"],
  ["DS18B20 #3", "ด้านหลัง/นอกตู้", "ambient (optional)"],
  ["SHT31", "ผนังข้างในห้องอบ", "RH — E09 ถ้าหาย"],
  ["Door switch", "กรอบประตูด้านบน", "LOW = ปิด • E05"],
  ["PTC 300 W", "plenum ด้านหลัง ล่าง", "มี shroud A07"],
  ["Fan 120", "plenum ด้านหลัง", "circulation"],
  ["Fan 60 + servo", "P04 ด้านบน", "vent out"],
  ["Controller ABS", "P04 ด้านขวา", "ESP32/PCB/OLED/encoder"],
  ["Mains box", "P05 ด้านหลัง", "220 V/SSR/PSU/RCD"],
], ["20%", "28%", "52%"])}
<h3>ขั้วต่อบน PCB — pin 1 = square pad</h3>
{table(["Conn", "ชนิด", "Pinout (1 → n)", "ต่อกับ"], [
  ["J1", "TB 5.08 2p", "+12V_IN, GND", "PSU 12 V"],
  ["J2", "JST-XH 2p", "+5V, SSR_N", "SSR ในกล่องไฟ"],
  ["J3", "JST-XH 2p", "+12V, FAN_N", "พัดลม 120 (PWM)"],
  ["J4", "JST-XH 2p", "+12V, VENT_N", "พัดลม 60 (PWM)"],
  ["J5", "JST-XH 3p", "+5V, SERVO, GND", "servo MG90S"],
  ["J6", "JST-XH 4p", "GND, +3V3, SDA, SCL", "SHT31 / I2C"],
  ["J7", "JST-XH 5p", "ENC_A, ENC_B, ENC_SW, GND, +3V3", "rotary encoder"],
  ["J8", "JST-XH 4p", "GND, +3V3, SDA, SCL", "OLED 0.96 นิ้ว"],
  ["J9", "JST-XH 3p", "+3V3, DS1, GND", "DS18B20 chamber"],
  ["J10", "JST-XH 3p", "+3V3, DS2, GND", "DS18B20 limit"],
  ["J11", "JST-XH 3p", "+3V3, DS3, GND", "DS18B20 ambient"],
  ["J12", "JST-XH 2p", "DOOR, GND", "door switch"],
  ["J14", "JST-XH 4p", "GND, +3V3, SDA, SCL", "I2C AUX"],
], ["8%", "18%", "44%", "30%"])}
<p class="small"><b>เดินสาย:</b> สาย sensor (SELV) แยกจากสายเมนส์ ≥ 50 มม.
• ทุกจุดผ่านโลหะใช้ grommet/ปลอกซิลิโคน • ทำ drip loop ก่อนเข้า gland
• J13 ไม่มีในแบบ (เว้นเลข)</p>
""", 13))

# ---------------------------------------------------------------------------
# 14. BOM
# ---------------------------------------------------------------------------
pages.append(page("BOM / งบประมาณ", f"""
<h2>BOM และงบประมาณ</h2>
<p class="lead">ราคากลางตลาดไทย ธ.ค. 2569 • ไม่รวมค่าส่ง/เครื่องมือ • เผื่อ 10% สำหรับของเสีย</p>
<div class="grid2">
  <div>
    <h3>เครื่องพื้นฐาน</h3>
    {table(["หมวด", "รวม (บาท)"], [
      ["โครง เปลือก ฉนวน", "9,280"],
      ["ไฟฟ้า + อิเล็กทรอนิกส์", "6,528"],
      ["<b>รวมวัสดุ</b>", "<b>15,808</b>"],
      ["เผื่อ 10%", "1,581"],
      ["<b>งบแนะนำ</b>", "<b>~17,400</b>"],
    ], ["65%", "35%"])}
  </div>
  <div>
    <h3>ชั้นวาง 2 ชั้น (add-on)</h3>
    {table(["รายการ", "รวม (บาท)"], [
      ["2020 4.5 ม.", "653"],
      ["Corner cube 8", "320"],
      ["ถาด 304 2 ใบ", "900"],
      ["Silicone foot 4", "40"],
      ["M5/T-nut 32", "160"],
      ["ขอบ/ริเวท/ซิลิโคน", "150"],
      ["<b>รวมชั้นวาง</b>", "<b>2,223</b>"],
    ], ["65%", "35%"])}
  </div>
</div>
<div class="kpi">
  <div class="item"><b>15,808</b><span>วัสดุพื้นฐาน</span></div>
  <div class="item"><b>18,031</b><span>+ ชั้นวาง</span></div>
  <div class="item"><b>~19,834</b><span>+ เผื่อ 10%</span></div>
  <div class="item"><b>~12,500</b><span>รุ่นประหยัด</span></div>
</div>
<div class="note"><b>Optional:</b> Raspberry Pi Zero 2 W + กล้อง 1,200–2,200 •
smoke detector 250–500 • ถังดับเพลิง ABC 350–700 • SSR/พัดลมสำรอง 400–800</div>
<h3>ทางเลือกประหยัด — ตัวอย่างที่ลดได้</h3>
{table(["รายการ", "แบบเต็ม", "แบบประหยัด", "ลดได้ (บาท)"], [
  ["อลูมิเนียม liner", "0.5 มม.", "0.3 มม.", "500–700"],
  ["PCB", "สั่งผลิต 2 ชั้น", "ทำเอง/perfboard", "400–600"],
  ["PSU 12 V", "5 A", "3 A", "100–150"],
  ["โครง", "2020", "เหล็กฉาก 25×25×1.5", "400–600"],
  ["ถาด", "304 perforated", "Al perforated / mesh", "400–700"],
  ["ความชื้น", "SHT31", "DHT22 (เลี้ยงนอกลมร้อน)", "200–250"],
  ["รวม", "", "", "~2,000–3,000"],
], ["22%", "22%", "34%", "22%"])}
<p class="tiny">ตัวเลข ~12,500 บาท ใน BOM ใช้ชุดประหยัดเต็มรูปแบบ (เปลี่ยนวัสดุหลายรายการพร้อมกัน);
ตารางนี้แสดงเฉพาะรายการที่ลดได้ง่ายและไม่กระทบ safety</p>
<div class="grid2">
  <div class="card"><h3>เทคนิคสั่งของ</h3>
    <ul>
      <li>2020 สั่งตัดยาว 11 ม. (รวมชั้นวาง) ให้ร้านตัด 635×4, 485×8, 280×4, 400×4, 350×4</li>
      <li>PCB สั่ง 5 แผ่น มักถูกกว่าสั่ง 1 แผ่นต่อหน่วย; เก็บสำรอง 1</li>
      <li>รวมของร้านเดียวลดค่าส่ง; ตรวจ SSR/PSU/RCD ของแท้</li>
    </ul>
  </div>
  <div class="card amber"><h3>ห้ามลด safety</h3>
    <ul>
      <li>ห้ามตัด RCD 30 mA, สายดิน, ฟิวส์, thermal fuse/bimetal</li>
      <li>ห้ามใช้ SSR ไม่มี heatsink หรือ PSU ปลอม</li>
      <li>ถ้าลดอลูเป็น 0.3 ต้องเพิ่มความระวังขอบคมและ thermal bridge</li>
    </ul>
  </div>
</div>
""", 14))

# ---------------------------------------------------------------------------
# 15. Safety
# ---------------------------------------------------------------------------
pages.append(page("ความปลอดภัย", f"""
<h2>ความปลอดภัย — Must do</h2>
<div class="grid2">
  <div class="card red"><h3>ไฟฟ้า 220 V</h3>
  <ul>
    <li>RCD 30 mA + สายดินทุกจุด</li>
    <li>ฟิวส์ 3.15 A + IEC inlet + switch</li>
    <li>SSR 25 A + heatsink; ระวัง fail-short</li>
    <li>Insulation L–E/N–E ≥ 1 MΩ (เป้า &gt; 2 MΩ)</li>
  </ul></div>
  <div class="card amber"><h3>ความร้อน</h3>
  <ul>
    <li>เพดาน setpoint 65 °C</li>
    <li>E03 &gt; 70 °C • E04 &gt; 72 °C</li>
    <li>Thermal fuse 77 °C + bimetal 70 °C</li>
    <li>XPS ต้องไม่เกิน 65 °C • มี Al liner</li>
  </ul></div>
  <div class="card"><h3>เครื่องกล</h3>
  <ul>
    <li>ประตู + gasket + latch แน่น</li>
    <li>บานพับ 3 ตัว + backing plate 2 มม.</li>
    <li>ล้อมีเบรก 2 ตัว • ฐานไม่โยก</li>
    <li>ชั้นวาง ≤ 5 กก./ชั้น • ขอบไม่มีคม</li>
  </ul></div>
  <div class="card green"><h3>การใช้งาน</h3>
  <ul>
    <li>ห้ามเปิดอบทิ้งไว้ไม่มีคนดูแล</li>
    <li>สวมถุงมือเมื่อยกถาด/ชิ้นงานร้อน</li>
    <li>ตรวจ E01–E09 ก่อนใช้งานจริง</li>
    <li>ไฟดับ: ไม่ resume อัตโนมัติ</li>
  </ul></div>
</div>
<div class="note"><b>ก่อนเสียบปลั๊กครั้งแรก:</b> ตรวจสายดิน, RCD test, insulation test,
ขั้ว L/N, ฟิวส์, thermal fuse/bimetal และวัดไฟ SELV 12/5/3.3 V โดยยังไม่ต่อ heater</div>
<h3>ลำดับ Safety chain (สาย L)</h3>
<div class="card red" style="font-size:8.6pt;text-align:center">
<b>IEC inlet</b> → ฟิวส์ 3.15 A → <b>thermal fuse 77 °C</b> → <b>bimetal 70 °C</b>
→ SSR 25 A → PTC 300 W → N<br>
<span class="small">สายดิน (PE) แยกไปที่ตัวเครื่อง/กล่องโลหะทุกจุด • RCD 30 mA อยู่ต้นทาง • SSR ต้องมี heatsink</span>
</div>
<h3>ถ้าเกิดเหตุ</h3>
{table(["เหตุ", "ทำทันที", "ห้าม"], [
  ["ไฟดูด / ไฟรั่ว", "ตัดไฟที่เบรก/RCD • โทร 1669 • ห้ามสัมผัสผู้ป่วยด้วยมือเปล่า", "ห้ามเปิดเครื่องซ้ำก่อนตรวจ"],
  ["ไฟไหม้", "ตัดไฟ • ใช้ถัง ABC/CO2 • ระบายควัน", "ห้ามฉีดน้ำ"],
  ["ฮีตเตอร์ร้อนค้าง", "ถอดปลั๊ก • รอเย็น • ตรวจ SSR (fail-short)", "ห้ามใช้งานต่อ"],
  ["ควัน/กลิ่นพลาสติก", "หยุดรอบ • เปิดประตู/ระบาย • ตรวจ XPS/สายไฟ", "ห้ามอบต่อ"],
  ["น้ำ/เรซิ่นหก", "ตัดไฟ • ซับให้แห้ง • ทดสอบ RCD", "ห้ามเสียบปลั๊กขณะเปียก"],
], ["22%", "48%", "30%"])}
<div class="grid2">
  <div class="card amber"><h3>ป้ายที่ต้องติดบนเครื่อง</h3>
    <ul>
      <li>⚡ 220 V — ตัดไฟก่อนเปิดฝา/ซ่อม</li>
      <li>🔥 ผิวร้อน — ห้ามสัมผัสขณะใช้งาน</li>
      <li>🛑 ห้ามเปิดอบทิ้งไว้โดยไม่มีคนดูแล</li>
      <li>⏱ กด TEST ที่ RCD เดือนละ 1 ครั้ง</li>
      <li>〰 สายดิน (PE) — ห้ามตัด/ห้ามถอด</li>
    </ul>
  </div>
  <div class="card green"><h3>ตรวจประจำเดือน</h3>
    <ul>
      <li>☐ RCD TEST ผ่าน + สายดินแน่น</li>
      <li>☐ ฟิวส์/thermal fuse/bimetal ไม่ไหม้</li>
      <li>☐ พัดลม 120/60 หมุนปกติ ไม่มีเสียงผิด</li>
      <li>☐ gasket แนบ, ประตูไม่ยาน</li>
      <li>☐ ทำความสะอาดฝุ่นใน plenum/รอบฮีตเตอร์</li>
    </ul>
  </div>
</div>
""", 15))

# ---------------------------------------------------------------------------
# 16. PCB
# ---------------------------------------------------------------------------
pages.append(page("PCB", f"""
<h2>PCB 140 × 100 — SELV 12/5 V</h2>
<p class="lead">บอร์ด 2 ชั้น THT สำหรับ ESP32 DevKit V1 30-pin
• 61 footprints • 30 nets • 316 tracks + 8 vias • GND zone 2 ชั้น</p>
{img("pcb-top.svg", "PCB top view — 140.1 × 100.1 มม.", "118mm")}
<div class="grid2">
  <div class="card"><h3>ผลตรวจ</h3><p>DRC: <b>0 errors</b> • 1 cosmetic warning
  (<span class="mono">lib_footprint_issues</span>) • <b>0 unconnected</b></p></div>
  <div class="card green"><h3>ไฟล์ผลิต</h3><p>Gerber 9 layers + Excellon drill + map + job
  • พร้อมส่ง fab • ดู <span class="mono">hardware/pcb/gerbers/</span></p></div>
</div>
<p class="small"><b>ข้อจำกัด:</b> ไฟ 220 V/SSR/ฟิวส์/thermal fuse อยู่ในกล่องโลหะแยก
• บอร์ดนี้รับเฉพาะ 12 V/5 V/3.3 V • TVS P6KE16A + PTC 3 A บนบอร์ด</p>
<h3>Test points — วัดก่อนเสียบ ESP32</h3>
{table(["TP", "สัญญาณ", "ค่าที่ควรได้", "ใช้ตรวจ"], [
  ["TP1", "+12V", "12.0–12.6 V", "ไฟเข้าหลัง PTC/diode"],
  ["TP2", "+5V", "5.0–5.1 V", "output MP1584 (ปรับก่อนเสียบ ESP32)"],
  ["TP3", "+3V3", "3.25–3.35 V", "rail ESP32"],
  ["TP4", "GND", "0 V", "จุดอ้างอิงมิเตอร์"],
  ["TP5", "SSR_N", "0 / 5 V ตามคำสั่ง", "output Q1 ก่อนเข้า J2"],
], ["8%", "14%", "26%", "52%"])} 
""", 16))

# ---------------------------------------------------------------------------
# 17. Schematic
# ---------------------------------------------------------------------------
pages.append(page("Schematic", f"""
<h2>Schematic / Wiring</h2>
<p class="lead">แผนภาพการต่อจาก net table จริง — ใช้ตรวจ pinout ก่อนเดินสาย</p>
{img("schematic.svg", "Schematic 1200×1760 — ขั้วต่อ, sensor, SSR, fan, servo", "205mm")}
<div class="note"><b>อ่านแบบเร็ว:</b> J1 12 V → F1 3 A → D1 → +12V → U2 MP1584 → +5V
• Q1 → J2 SSR • Q2 → J3 FAN • Q3 → J4 VENT • Q4 → BZ1
• DS18B20 J9/J10/J11 • I2C J6/J8/J14 • encoder J7 • door J12
<br><b>ตาราง pinout แบบอ่านง่ายอยู่หน้า 13</b> • ไฟล์ SVG ซูมบนจอได้ที่
<span class="mono">hardware/pcb/schematic.svg</span></div>
""", 17))

# ---------------------------------------------------------------------------
# 18. Checklist
# ---------------------------------------------------------------------------
pages.append(page("Checklist", f"""
<h2>Checklist ก่อนใช้งานจริง</h2>
<div class="grid3">
  <div class="card"><h3>โครง / ฉนวน</h3>
    <div class="checklist">
      <div>☐ frame ฉาก ±2 มม.</div>
      <div>☐ ขนาด 549×549×699</div>
      <div>☐ ประตูปิดสนิท gasket แนบ</div>
      <div>☐ XPS ไม่โผล่/ไม่มีช่องลม</div>
      <div>☐ liner ไม่มีคม/รั่ว</div>
      <div>☐ ชั้นวาง 265/250 มม.</div>
      <div>☐ ถาดรับ 5 กก. ไม่แอ่น</div>
    </div>
  </div>
  <div class="card amber"><h3>ไฟฟ้า / ความร้อน</h3>
    <div class="checklist">
      <div>☐ RCD 30 mA test ผ่าน</div>
      <div>☐ สายดิน L–E/N–E ≥ 1 MΩ</div>
      <div>☐ ฟิวส์ 3.15 A + thermal 77</div>
      <div>☐ bimetal 70 °C ทำงาน</div>
      <div>☐ SSR/heatsink แน่น</div>
      <div>☐ SELV 12/5/3.3 V ถูกต้อง</div>
      <div>☐ SHT31/DS18B20 ครบ</div>
    </div>
  </div>
  <div class="card green"><h3>Firmware / Test</h3>
    <div class="checklist">
      <div>☐ flash production build</div>
      <div>☐ E01/E02 sensor loss</div>
      <div>☐ E03/E04 overtemp</div>
      <div>☐ E05 door</div>
      <div>☐ E06 no rise</div>
      <div>☐ E07 SSR stuck (41–44 °C)</div>
      <div>☐ heat-up ≤45/≤90 นาที</div>
    </div>
  </div>
</div>
<div class="note"><b>หลังทดสอบ E01–E09:</b> flash production build กลับ,
ยืนยัน version/hash, แล้วจึงอบงานจริง • เก็บใบ sign-off ใน <span class="mono">docs/06-testing.md</span></div>
<h3>ไฟล์ต้นฉบับ</h3>
<p class="small">README.md • docs/01–10 • hardware/frame • hardware/pcb • firmware/CureBox100
• bom/BOM.md/CSV • prebuilt firmware + SHA256</p>
<h3>บันทึกการตรวจรับ / Sign-off</h3>
{table(["วัน/เวลา", "ผู้ตรวจ", "รายการที่ทดสอบ", "ผล", "ลายเซ็น"], [
  ["", "", "RCD 30 mA + insulation ≥ 1 MΩ", "☐ ผ่าน  ☐ ไม่ผ่าน", ""],
  ["", "", "E01–E09 ครบ + heat-up ≤ 45/90 นาที", "☐ ผ่าน  ☐ ไม่ผ่าน", ""],
  ["", "", "ชั้นวาง 5 กก./ชั้น + ประตู/gasket", "☐ ผ่าน  ☐ ไม่ผ่าน", ""],
], ["14%", "16%", "40%", "18%", "12%"])}
<h3>Quick start — 5 ขั้น</h3>
<div class="card green">
<ol>
  <li><b>จัดงาน:</b> วางชิ้นงานบนถาด กระจายน้ำหนัก ≤ 5 กก./ชั้น และให้ลมรอบด้าน</li>
  <li><b>เลือกโปรไฟล์:</b> Plaster 40 °C / 8 ชม. • Resin 55 °C / 4 ชม. • Resin 60 °C / 2 ชม.</li>
  <li><b>ปิดประตู:</b> ตรวจ latch/gasket แล้วกด Start; ห้ามเปิดประตูระหว่างรอบ</li>
  <li><b>รอจบรอบ:</b> ระบบจะปิด heater และเป่าลมระบายจนเย็นตามโปรไฟล์</li>
  <li><b>เปิดเมื่อ < 40 °C:</b> สวมถุงมือ ยกถาดออก บันทึกผล/ทำความสะอาด</li>
</ol>
</div>
<div class="note" style="text-align:center"><b>CureBox 100</b> — DIY curing oven
• 549×549×699 มม. • 40–60 °C • ESP32 • ชั้นวาง 2 ชั้น<br>
<span class="tiny">แบบและเอกสารนี้เป็นงาน DIY — ตรวจไฟบ้าน/สายดิน/RCD โดยช่างก่อนใช้งาน</span></div>
""", 18))

html = f"""<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<title>CureBox 100 — คู่มือประกอบและแบบก่อสร้าง</title>
<style>{CSS}</style>
</head>
<body>
{''.join(pages)}
</body>
</html>
"""

html_path = TMP / "manual.html"
html_path.write_text(html, encoding="utf-8")

pdf_path = TMP / "CureBox100-manual-TH.pdf"
edge_candidates = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]
edge = next((str(p) for p in edge_candidates if p.exists()), None)
if not edge:
    raise RuntimeError("Microsoft Edge not found")

cmd = [
    edge,
    "--headless=new",
    "--disable-gpu",
    "--no-pdf-header-footer",
    "--allow-file-access-from-files",
    f"--print-to-pdf={pdf_path}",
    html_path.resolve().as_uri(),
]
print("Running Edge...")
proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
print(proc.stdout.strip())
print(proc.stderr.strip()[-1200:])
if not pdf_path.exists():
    raise RuntimeError("PDF was not created")

out = ROOT / "docs/CureBox100-manual-TH.pdf"
shutil.copy2(pdf_path, out)
print(f"Wrote {out} ({out.stat().st_size:,} bytes)")
