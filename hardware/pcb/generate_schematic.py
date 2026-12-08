#!/usr/bin/env python3
"""
CureBox 100 - schematic / wiring diagram generator.

Builds hardware/pcb/schematic.svg from the SAME net table used by
generate_board.py, so the schematic, PCB and firmware pin map cannot drift.

Run with KiCad's bundled Python:
  python generate_schematic.py
"""
import io
import os

import generate_board as gb

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "schematic.svg")

W, H = 1200, 1760

CONNECTOR_DESC = {
    "J1":  ("12V DC input", "from 12 V 5 A PSU"),
    "J2":  ("SSR control", "to SSR input + / -"),
    "J3":  ("Circulation fan", "12 V PWM, low-side"),
    "J4":  ("Vent fan", "12 V PWM, low-side"),
    "J5":  ("Servo - vent flap", "MG90S, 5 V"),
    "J6":  ("OLED I2C", "SSD1306 128x64"),
    "J7":  ("Rotary encoder", "A / B / switch"),
    "J8":  ("SHT31", "I2C 0x44, RH + backup T"),
    "J9":  ("DS18B20 chamber", "PID sensor, GPIO4"),
    "J10": ("DS18B20 limit", "plenum, GPIO32"),
    "J11": ("DS18B20 ambient", "optional, GPIO33"),
    "J12": ("Door switch", "LOW = closed"),
    "J14": ("Spare I2C", "external display / logger"),
}

GPIO_NOTE = {
    "3V3": "3.3 V out", "EN": "enable", "GND": "ground", "VIN": "5 V in",
    "36": "input only", "39": "input only", "34": "input only",
    "35": "input only", "RX": "UART0", "TX": "UART0",
}


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


class Svg:
    def __init__(self):
        self.parts = []
        self.parts.append(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d" font-family="Tahoma, Leelawadee UI, sans-serif">'
            % (W, H, W, H))
        self.parts.append("""<defs><style>
.box{fill:#fff;stroke:#111;stroke-width:1.2}
.sec{fill:#f6f9fc;stroke:#245a8d;stroke-width:1.2}
.pwr{fill:#fff7e6;stroke:#a86000;stroke-width:1.2}
.gnd{fill:#f2fff2;stroke:#0a6b0a;stroke-width:1.0}
.t{fill:#111;font-size:13px}
.tb{fill:#111;font-size:15px;font-weight:bold}
.th{fill:#fff;font-size:13px;font-weight:bold}
.net{fill:#0a5a2a;font-size:13px}
.small{fill:#333;font-size:11px}
.title{fill:#111;font-size:26px;font-weight:bold}
.warn{fill:#a00000;font-size:13px;font-weight:bold}
.line{stroke:#111;stroke-width:1.2;fill:none}
.arrow{stroke:#111;stroke-width:1.6;fill:none;marker-end:url(#ar)}
</style>
<marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
<path d="M 0 0 L 10 5 L 0 10 z" fill="#111"/></marker></defs>""")

    def raw(self, s):
        self.parts.append(s)

    def rect(self, x, y, w, h, cls="box", rx=3):
        self.raw('<rect x="%g" y="%g" width="%g" height="%g" rx="%g" class="%s"/>'
                 % (x, y, w, h, rx, cls))

    def text(self, x, y, s, cls="t", anchor="start"):
        self.raw('<text x="%g" y="%g" class="%s" text-anchor="%s">%s</text>'
                 % (x, y, cls, anchor, esc(s)))

    def line(self, x1, y1, x2, y2, cls="line"):
        self.raw('<line x1="%g" y1="%g" x2="%g" y2="%g" class="%s"/>'
                 % (x1, y1, x2, y2, cls))

    def save(self, path):
        self.parts.append("</svg>\n")
        with io.open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(self.parts))
        print("wrote", path)


def table(svg, x, y, title, headers, rows, colw, rowh=16, cls="box"):
    """headers: list of (label, width). rows: list of tuples."""
    widths = [w for _, w in headers]
    total = sum(widths)
    svg.rect(x, y, total, rowh * (len(rows) + 1) + 4, cls, 2)
    svg.raw('<rect x="%g" y="%g" width="%g" height="%g" fill="#245a8d"/>'
            % (x, y, total, rowh + 2))
    cx = x + 4
    for (label, w), ww in zip(headers, widths):
        svg.text(cx, y + rowh - 3, label, "th")
        cx += ww
    yy = y + rowh + 4
    for r in rows:
        cx = x + 4
        for cell, w in zip(r, widths):
            svg.text(cx, yy + rowh - 4, cell, "t")
            cx += w
        yy += rowh
        svg.line(x, yy - rowh + 1, x + total, yy - rowh + 1, "line")
    return total, rowh * (len(rows) + 1) + 4


def build():
    svg = Svg()
    svg.rect(0, 0, W, H, "box", 0)
    svg.text(28, 38, "CureBox 100 - SCHEMATIC / WIRING DIAGRAM (SELV side)", "title")
    svg.text(28, 60, "PCB CureBox100.kicad_pcb - 140 x 100 mm - 2 layers - ESP32 DevKit V1 30-pin", "small")
    svg.text(28, 76, "12 V DC only. No mains voltage on this board.", "warn")
    svg.line(28, 86, W - 28, 86)

    # ---------------------------------------------------------------- power
    y = 104
    svg.text(28, y, "1) 12 V INPUT, PROTECTION AND 5 V BUCK", "tb")
    y += 14
    bx, bw, bh = 28, 132, 70
    boxes = [
        ("J1  12V IN", "1 +12V_IN\n2 GND", "pwr"),
        ("F1  3 A PTC", "resettable fuse", "pwr"),
        ("D1  SS34", "reverse polarity\ncathode -> +12V", "pwr"),
        ("+12V RAIL", "C1 470uF/25V\nTVS1 P6KE16A\nD2 D3 flyback", "box"),
        ("U2  MP1584", "IN+ 1  +12V\nIN- 2  GND\nOUT+ 3 +5V\nOUT- 4 GND", "box"),
        ("+5V RAIL", "C2 470uF/10V\nC3 100nF\nJ2.1 J5.1 BZ1.1", "box"),
    ]
    for i, (title, body, cls) in enumerate(boxes):
        x = bx + i * (bw + 22)
        svg.rect(x, y, bw, bh, cls)
        svg.text(x + 8, y + 20, title, "tb")
        for j, ln in enumerate(body.split("\n")):
            svg.text(x + 8, y + 40 + j * 15, ln, "small" if cls == "box" else "t")
        if i < len(boxes) - 1:
            svg.line(x + bw + 3, y + bh / 2, x + bw + 19, y + bh / 2, "arrow")
    svg.text(28, y + bh + 20,
             "J1.1 -> F1 -> D1 -> +12V -> U2.1 | U2.3 = +5V -> U1.16 (VIN), J2.1, J5.1, BZ1.1",
             "small")
    svg.text(28, y + bh + 36,
             "TVS1 cathode to +12V, anode to GND.  C1 on +12V, C2/C3 on +5V.  Set U2 output to 5.0-5.1 V before connecting U1.",
             "small")

    # ---------------------------------------------------------------- U1
    top = y + bh + 58
    svg.text(28, top, "2) ESP32 DevKit V1 30-pin socket (U1) - pin 1 top-left, USB at the bottom", "tb")
    top += 12
    left_rows = []
    for i, lab in enumerate(gb.ESP32_LEFT):
        pin = i + 1
        net = gb.NETS["U1"].get(pin)
        left_rows.append((str(pin), lab, net or "-", GPIO_NOTE.get(lab, "")))
    right_rows = []
    for i, lab in enumerate(gb.ESP32_RIGHT):
        pin = i + 16
        net = gb.NETS["U1"].get(pin)
        right_rows.append((str(pin), lab, net or "-", GPIO_NOTE.get(lab, "")))
    table(svg, 28, top, "left row", [("pin", 38), ("label", 52), ("net", 100), ("note", 95)],
          left_rows, None, 16)
    table(svg, 328, top, "right row", [("pin", 38), ("label", 52), ("net", 100), ("note", 95)],
          right_rows, None, 16)
    svg.text(28, top + 300,
             "Orientation: USB connector at the bottom edge (toward the J2/J3/J4 side).\n"
             "Square pad = pin 1 (3V3).  GPIO34/35/36/39 are input-only; GPIO0/2/5/12/15 are strapping pins.",
             "small")

    # ---------------------------------------------------------------- connectors
    cx0 = 650
    svg.text(cx0, top, "3) CONNECTORS - JST-XH 2.50 mm, pin 1 = square pad", "tb")
    order = ["J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "J9", "J10", "J11", "J12", "J14"]
    colx = [cx0, cx0 + 168, cx0 + 336]
    coly = [top + 14, top + 14, top + 14]
    for idx, ref in enumerate(order):
        col = idx % 3
        x = colx[col]
        yy = coly[col]
        title, note = CONNECTOR_DESC[ref]
        rows = []
        for pin, net in sorted(gb.NETS[ref].items()):
            rows.append((str(pin), net or "-"))
        rows.append(("", note))
        _, h = table(svg, x, yy, ref, [("pin", 32), ("net / note", 128)], rows, None, 15)
        svg.text(x, yy - 4, "%s - %s" % (ref, title), "small")
        coly[col] = yy + h + 26

    # ---------------------------------------------------------------- drivers
    dy = 930
    svg.text(28, dy, "4) LOW-SIDE DRIVERS", "tb")
    drv_rows = [
        ("Q1", "PN2222A", "GPIO25 / R1 1k -> B, R2 10k pulldown", "C -> J2.2 SSR_N, E -> GND", "SSR DC input"),
        ("Q2", "IRLZ44N", "GPIO26 / R3 220R -> G, R4 100k pulldown", "D -> J3.2 FAN_N, S -> GND", "D2 1N5819 flyback"),
        ("Q3", "IRLZ44N", "GPIO27 / R5 220R -> G, R6 100k pulldown", "D -> J4.2 VENT_N, S -> GND", "D3 1N5819 flyback"),
        ("Q4", "PN2222A", "GPIO16 / R7 1k -> B, R8 10k pulldown", "C -> BZ1.2 BUZ_N, E -> GND", "D5 1N4148 flyback"),
    ]
    table(svg, 28, dy + 12, "driver", [("ref", 40), ("part", 82), ("input", 250), ("output", 210), ("note", 150)],
          drv_rows, None, 17)
    svg.text(28, dy + 132,
             "J2 pin 1 = +5V, pin 2 = SSR_N.  SSR input is 3-32 V DC; the PCB only switches the DC control side.\n"
             "J3/J4 pin 1 = +12V, pin 2 = switched low side.  Fans must be 12 V 2-wire (no PWM input needed).",
             "small")

    # ---------------------------------------------------------------- passives
    py = 1120
    svg.text(28, py, "5) PASSIVES AND SUPPORT PARTS", "tb")
    vals = {ref: (typ, val) for ref, typ, val, x, y, rot in gb.PLACEMENT}
    skip = set(order) | set(["U1"]) | set("H%d" % i for i in range(1, 5))
    rows = []
    for ref in sorted(vals, key=lambda r: (r[0], int("".join(c for c in r if c.isdigit()) or 0))):
        if ref in skip:
            continue
        pins = gb.NETS.get(ref, {})
        if len(pins) > 2:
            conn = " | ".join("%d -> %s" % (k, v or "-") for k, v in sorted(pins.items()))
        elif len(pins) == 1:
            conn = "1 -> %s" % (pins[1] or "-")
        else:
            conn = "1 -> %s | 2 -> %s" % (pins.get(1) or "-", pins.get(2) or "-")
        rows.append((ref, vals[ref][1], conn))
    half = (len(rows) + 1) // 2
    table(svg, 28, py + 12, "passives", [("ref", 52), ("value", 120), ("connections", 300)],
          rows[:half], None, 15)
    table(svg, 520, py + 12, "passives (cont.)", [("ref", 52), ("value", 120), ("connections", 300)],
          rows[half:], None, 15)

    # ---------------------------------------------------------------- notes
    ny = py + 12 + 16 * (half + 1) + 40
    svg.text(28, ny, "6) NOTES", "tb")
    notes = [
        "This board is SELV only (12 V / 5 V / 3.3 V). The 220 V section - IEC inlet, 3.15 A fuse, SSR, bimetal 70 C,",
        "thermal fuse 77 C and the 300 W PTC heater - must stay in the separate earthed metal box.",
        "Use a 30 mA RCD, a 3.15 A slow-blow mains fuse, and a solid protective earth. Never leave the oven unattended.",
        "DS18B20: three separate 1-Wire buses (GPIO4 chamber, GPIO32 limit, GPIO33 ambient). 4.7k pull-up to +3V3 on each.",
        "SHT31 / OLED / spare I2C share GPIO21 (SDA) and GPIO22 (SCL) with 4.7k pull-ups. I2C address SHT31 = 0x44, OLED = 0x3C.",
        "Encoder: A/B/switch on GPIO17/18/19 with 10k pull-ups; common pin to GND. Servo on GPIO13 (50 Hz, 0.5-2.4 ms).",
        "Door switch on GPIO34 (input only): external 10k pull-up to +3V3, switch closes to GND -> LOW = closed.",
        "JST-XH pin 1 is the square pad on the PCB. Crimp the supplied JST-XH leads to match this table; do not force a",
        "pre-made Dupont connector into the board.  The ESP32 module plugs into the two 15-pin sockets, USB at the bottom.",
        "Net names in this diagram are identical to netlist.csv and to the firmware config.h.",
    ]
    for i, line in enumerate(notes):
        svg.text(28, ny + 22 + i * 18, line, "small")

    svg.text(W - 28, H - 18, "CureBox 100 - schematic generated from the PCB net table", "small", "end")
    svg.save(OUT)


if __name__ == "__main__":
    build()
