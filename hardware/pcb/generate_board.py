#!/usr/bin/env python3
"""
CureBox 100 - SELV control PCB generator (KiCad 10 / pcbnew API)

Generates a real 140 x 100 mm, 2-layer, through-hole carrier board for the
ESP32 DevKit V1 curing-oven controller:

  * ESP32 DevKit V1 30-pin socket (2 x 15, 2.54 mm pitch, 22.86 mm rows)
  * 12 V input protection (PTC, reverse-polarity diode, TVS, bulk caps)
  * MP1584 5 V buck module header
  * 3 x DS18B20 inputs with 4.7k pull-ups (separate buses)
  * SHT31 / OLED / spare I2C on one bus with 4.7k pull-ups
  * rotary encoder with 10k pull-ups
  * door switch input with 10k pull-up
  * SSR, circulation fan, vent fan and buzzer low-side drivers
  * 5 test points + power LED
  * 4 x M3 mounting holes

Usage (KiCad's bundled Python):
  python generate_board.py --build     create .kicad_pcb + Specctra DSN
  python generate_board.py --route     run FreeRouting + import SES
  python generate_board.py --finish    GND zones, fill, Gerber/DRC/reports
  python generate_board.py --all       all of the above
  python generate_board.py --check     placement overlap report only
"""

import argparse
import csv
import json
import os
import shutil
import subprocess

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = r"C:\Users\zexqm\AppData\Local\Programs\KiCad\10.0\share\kicad\footprints"
KICAD_CLI = r"C:\Users\zexqm\AppData\Local\Programs\KiCad\10.0\bin\kicad-cli.exe"
JAVA = r"C:\Program Files\Eclipse Adoptium\jdk-25.0.5.8-hotspot\bin\java.exe"
FREEROUTING = r"C:\Users\zexqm\AppData\Local\Temp\opencode\freerouting\freerouting-2.6.0.jar"
TMP = r"C:\Users\zexqm\AppData\Local\Temp\opencode\curebox"
BOARD = os.path.join(HERE, "CureBox100.kicad_pcb")
DSN = os.path.join(HERE, "CureBox100.dsn")
SES = os.path.join(HERE, "CureBox100.ses")
GERBERS = os.path.join(HERE, "gerbers")
SVGS = os.path.join(HERE, "svg")
REPORTS = os.path.join(HERE, "reports")

W, H = 140.0, 100.0


def mm(v):
    return pcbnew.FromMM(v)


def v(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


# ---------------------------------------------------------------------------
# footprint library names
# ---------------------------------------------------------------------------
FP = {
    "R":      ("Resistor_THT.pretty", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"),
    "C":      ("Capacitor_THT.pretty", "C_Disc_D5.0mm_W2.5mm_P5.00mm"),
    "CP":     ("Capacitor_THT.pretty", "CP_Radial_D10.0mm_P5.00mm"),
    "CP5":    ("Capacitor_THT.pretty", "CP_Radial_D5.0mm_P2.00mm"),
    "D41":    ("Diode_THT.pretty", "D_DO-41_SOD81_P10.16mm_Horizontal"),
    "D35":    ("Diode_THT.pretty", "D_DO-35_SOD27_P7.62mm_Horizontal"),
    "D15":    ("Diode_THT.pretty", "D_DO-15_P10.16mm_Horizontal"),
    "TO220":  ("Package_TO_SOT_THT.pretty", "TO-220-3_Vertical"),
    "TO92":   ("Package_TO_SOT_THT.pretty", "TO-92_Inline"),
    "LED":    ("LED_THT.pretty", "LED_D3.0mm"),
    "BUZ":    ("Buzzer_Beeper.pretty", "Buzzer_12x9.5RM7.6"),
    "TP":     ("TestPoint.pretty", "TestPoint_Pad_D2.0mm"),
    "JST2":   ("Connector_JST.pretty", "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"),
    "JST3":   ("Connector_JST.pretty", "JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical"),
    "JST4":   ("Connector_JST.pretty", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical"),
    "JST5":   ("Connector_JST.pretty", "JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical"),
    "TB2":    ("TerminalBlock_CUI.pretty", "TerminalBlock_CUI_TB007-508-02_1x02_P5.08mm_Horizontal"),
    "FUSE":   ("Fuse.pretty", "Fuse_Bourns_MF-RG300"),
    "HDR4":   ("Connector_PinHeader_2.54mm.pretty", "PinHeader_1x04_P2.54mm_Vertical"),
    "HOLE":   ("MountingHole.pretty", "MountingHole_3.2mm_M3"),
}

# ref, type, value, x, y, rotation
PLACEMENT = [
    # ---- top strip: 12 V input + 5 V buck ---------------------------------
    ("J1",   "TB2",   "12V IN",        18.0,  8.0, 180),
    ("F1",   "FUSE",  "3A PTC",        30.0,  8.0,   0),
    ("D1",   "D41",   "SS34",          42.0,  8.0,   0),
    ("TVS1", "D15",   "P6KE16A",       56.0,  8.0,   0),
    ("U2",   "HDR4",  "MP1584 5V",     70.0,  6.0,   0),
    ("C1",   "CP",    "470uF 25V",     84.0,  6.5,   0),
    ("C2",   "CP",    "470uF 10V",     98.0,  6.5,   0),
    ("C3",   "C",     "100nF",        110.0,  6.5,   0),
    # ---- ESP32 socket -----------------------------------------------------
    ("U1",   "U1",    "ESP32 DevKit V1", 60.0, 22.0,  0),
    # ---- left edge: door, DS2, DS3, servo --------------------------------
    ("J12",  "JST2",  "DOOR",           7.0, 24.0, 270),
    ("R17",  "R",     "10k",           22.0, 26.0,   0),
    ("J10",  "JST3",  "DS2 LIMIT",      7.0, 33.0, 270),
    ("R10",  "R",     "4.7k",          22.0, 35.0,   0),
    ("J11",  "JST3",  "DS3 AMBIENT",    7.0, 44.0, 270),
    ("R11",  "R",     "4.7k",          22.0, 46.0,   0),
    ("J5",   "JST3",  "SERVO",          7.0, 55.0, 270),
    ("C6",   "CP",    "470uF 10V",     30.0, 57.0,   0),
    # ---- right edge: DS1, encoder, OLED, SHT31, aux I2C -------------------
    ("J9",   "JST3",  "DS1 CHAMBER",  130.0, 16.0, 270),
    ("R9",   "R",     "4.7k",         114.0, 18.0,   0),
    ("J7",   "JST5",  "ENCODER",      130.0, 27.5, 270),
    ("R14",  "R",     "10k",          112.0, 30.0,   0),
    ("R15",  "R",     "10k",          112.0, 34.0,   0),
    ("R16",  "R",     "10k",          112.0, 38.0,   0),
    ("J6",   "JST4",  "OLED",         130.0, 44.0, 270),
    ("R12",  "R",     "4.7k",         112.0, 46.0,   0),
    ("R13",  "R",     "4.7k",         112.0, 50.0,   0),
    ("J8",   "JST4",  "SHT31",        130.0, 58.0, 270),
    ("J14",  "JST4",  "I2C AUX",      130.0, 72.0, 270),
    ("C4",   "C",     "100nF",        104.0, 18.0,   0),
    ("C5",   "C",     "100nF",        104.0, 24.0,   0),
    ("C7",   "C",     "100nF",        104.0, 30.0,   0),
    # ---- bottom strip: drivers, outputs, buzzer, LED, test points ---------
    ("Q2",   "TO220", "IRLZ44N FAN",   14.0, 74.0,   0),
    ("Q1",   "TO92",  "PN2222A SSR",   30.0, 74.0,   0),
    ("Q4",   "TO92",  "PN2222A BUZ",  100.0, 74.0,   0),
    ("Q3",   "TO220", "IRLZ44N VENT", 116.0, 74.0,   0),
    ("R3",   "R",     "220R",           8.0, 81.0,   0),
    ("R4",   "R",     "100k",           8.0, 86.5,   0),
    ("R1",   "R",     "1k",            26.0, 81.0,   0),
    ("R2",   "R",     "10k",           26.0, 86.5,   0),
    ("R7",   "R",     "1k",            96.0, 81.0,   0),
    ("R8",   "R",     "10k",           96.0, 86.5,   0),
    ("R5",   "R",     "220R",         112.0, 81.0,   0),
    ("R6",   "R",     "100k",         112.0, 86.5,   0),
    ("BZ1",  "BUZ",   "5V buzzer",     78.0, 84.0,   0),
    ("D2",   "D41",   "1N5819 FAN",    10.0, 91.0,   0),
    ("D3",   "D41",   "1N5819 VENT",  104.0, 93.0,   0),
    ("D5",   "D35",   "1N4148 BUZ",    88.0, 92.0,   0),
    ("J3",   "JST2",  "FAN",           24.0, 95.5,   0),
    ("J2",   "JST2",  "SSR",           36.0, 95.5,   0),
    ("J4",   "JST2",  "VENT",          48.0, 95.5,   0),
    ("LED1", "LED",   "PWR",          122.0, 84.0,   0),
    ("R18",  "R",     "1k",           122.0, 89.0,   0),
    ("TP1",  "TP",    "+12V",          76.0, 98.0,   0),
    ("TP2",  "TP",    "+5V",           81.0, 98.0,   0),
    ("TP3",  "TP",    "+3V3",          86.0, 98.0,   0),
    ("TP4",  "TP",    "GND",           91.0, 98.0,   0),
    ("TP5",  "TP",    "SSR_N",         96.0, 98.0,   0),
    # ---- mounting holes ---------------------------------------------------
    ("H1",   "HOLE",  "M3",             5.0,  5.0,   0),
    ("H2",   "HOLE",  "M3",           135.0,  5.0,   0),
    ("H3",   "HOLE",  "M3",             5.0, 95.0,   0),
    ("H4",   "HOLE",  "M3",           135.0, 95.0,   0),
]

# ---------------------------------------------------------------------------
# net list (pad number -> net name)
# ---------------------------------------------------------------------------
NETS = {
    "J1":  {1: "+12V_IN", 2: "GND"},
    "F1":  {1: "+12V_IN", 2: "+12V_RAW"},
    "D1":  {1: "+12V", 2: "+12V_RAW"},          # pad 1 = cathode
    "TVS1": {1: "+12V", 2: "GND"},              # pad 1 = cathode
    "U2":  {1: "+12V", 2: "GND", 3: "+5V", 4: "GND"},
    "C1":  {1: "+12V", 2: "GND"},
    "C2":  {1: "+5V", 2: "GND"},
    "C3":  {1: "+5V", 2: "GND"},
    # ESP32 DevKit V1 30-pin socket, pin 1 top-left, USB at the bottom
    "U1": {
        1: "+3V3", 2: None, 3: None, 4: None, 5: "DOOR",
        6: None, 7: "DS2", 8: "DS3", 9: "SSR_BASE",
        10: "FAN_GATE", 11: "VENT_GATE", 12: None, 13: None, 14: "SERVO",
        15: "GND",
        16: "+5V", 17: "GND", 18: None, 19: None, 20: "DS1",
        21: "BUZ_GATE", 22: "ENC_A", 23: None, 24: "ENC_B", 25: "ENC_SW",
        26: "SDA", 27: None, 28: None, 29: "SCL", 30: None,
    },
    "J12": {1: "DOOR", 2: "GND"},
    "R17": {1: "+3V3", 2: "DOOR"},
    "J10": {1: "+3V3", 2: "DS2", 3: "GND"},
    "R10": {1: "+3V3", 2: "DS2"},
    "J11": {1: "+3V3", 2: "DS3", 3: "GND"},
    "R11": {1: "+3V3", 2: "DS3"},
    "J5":  {1: "+5V", 2: "SERVO", 3: "GND"},
    "C6":  {1: "+5V", 2: "GND"},
    "J9":  {1: "+3V3", 2: "DS1", 3: "GND"},
    "R9":  {1: "+3V3", 2: "DS1"},
    "J7":  {1: "ENC_A", 2: "ENC_B", 3: "ENC_SW", 4: "GND", 5: "+3V3"},
    "R14": {1: "+3V3", 2: "ENC_A"},
    "R15": {1: "+3V3", 2: "ENC_B"},
    "R16": {1: "+3V3", 2: "ENC_SW"},
    "J6":  {1: "GND", 2: "+3V3", 3: "SDA", 4: "SCL"},
    "R12": {1: "+3V3", 2: "SDA"},
    "R13": {1: "+3V3", 2: "SCL"},
    "J8":  {1: "GND", 2: "+3V3", 3: "SDA", 4: "SCL"},
    "J14": {1: "GND", 2: "+3V3", 3: "SDA", 4: "SCL"},
    "C4":  {1: "+3V3", 2: "GND"},
    "C5":  {1: "+3V3", 2: "GND"},
    "C7":  {1: "+3V3", 2: "GND"},
    "Q2":  {1: "Q2_G", 2: "FAN_N", 3: "GND"},
    "Q3":  {1: "Q3_G", 2: "VENT_N", 3: "GND"},
    "Q1":  {1: "GND", 2: "Q1_B", 3: "SSR_N"},   # PN2222A E-B-C
    "Q4":  {1: "GND", 2: "Q4_B", 3: "BUZ_N"},
    "R3":  {1: "FAN_GATE", 2: "Q2_G"},
    "R4":  {1: "Q2_G", 2: "GND"},
    "R1":  {1: "SSR_BASE", 2: "Q1_B"},
    "R2":  {1: "Q1_B", 2: "GND"},
    "R5":  {1: "VENT_GATE", 2: "Q3_G"},
    "R6":  {1: "Q3_G", 2: "GND"},
    "R7":  {1: "BUZ_GATE", 2: "Q4_B"},
    "R8":  {1: "Q4_B", 2: "GND"},
    "D2":  {1: "+12V", 2: "FAN_N"},             # cathode to +12V
    "D3":  {1: "+12V", 2: "VENT_N"},
    "BZ1": {1: "+5V", 2: "BUZ_N"},
    "D5":  {1: "+5V", 2: "BUZ_N"},
    "J3":  {1: "+12V", 2: "FAN_N"},
    "J2":  {1: "+5V", 2: "SSR_N"},
    "J4":  {1: "+12V", 2: "VENT_N"},
    "LED1": {1: "GND", 2: "LED_A"},             # pad 1 = cathode
    "R18": {1: "+5V", 2: "LED_A"},
    "TP1": {1: "+12V"},
    "TP2": {1: "+5V"},
    "TP3": {1: "+3V3"},
    "TP4": {1: "GND"},
    "TP5": {1: "SSR_N"},
}

ESP32_LEFT = ["3V3", "EN", "36", "39", "34", "35", "32", "33", "25",
              "26", "27", "14", "12", "13", "GND"]
ESP32_RIGHT = ["VIN", "GND", "15", "2", "4", "16", "17", "5", "18",
               "19", "21", "RX", "TX", "22", "23"]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def pth_layerset():
    ls = pcbnew.LSET()
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.F_Mask, pcbnew.B_Mask):
        ls.AddLayer(layer)
    return ls


def load_footprint(board, lib, name):
    fp = pcbnew.FootprintLoad(os.path.join(LIB, lib), name)
    if fp is None:
        raise RuntimeError("cannot load %s/%s" % (lib, name))
    board.Add(fp)
    return fp


def add_board_outline(board):
    pts = [(0, 0), (W, 0), (W, H), (0, H), (0, 0)]
    for i in range(4):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(v(*pts[i]))
        seg.SetEnd(v(*pts[i + 1]))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        board.Add(seg)


def add_text(board, txt, x, y, size=1.0, layer=pcbnew.F_SilkS, angle=0.0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetPosition(v(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(0.15))
    t.SetTextAngleDegrees(angle)
    board.Add(t)
    return t


def add_fp_line(fp, x1, y1, x2, y2, layer=pcbnew.F_SilkS, width=0.12):
    s = pcbnew.PCB_SHAPE(fp)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(v(x1, y1))
    s.SetEnd(v(x2, y2))
    s.SetLayer(layer)
    s.SetWidth(mm(width))
    fp.Add(s)


def add_fp_text(fp, txt, x, y, size=0.8, angle=0.0, layer=pcbnew.F_SilkS,
                hjust=pcbnew.GR_TEXT_H_ALIGN_CENTER):
    t = pcbnew.PCB_TEXT(fp)
    t.SetText(txt)
    t.SetPosition(v(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(0.12))
    t.SetTextAngleDegrees(angle)
    try:
        t.SetHorizJustify(hjust)
    except Exception:
        pass
    fp.Add(t)


def make_esp32_socket(board):
    """2 x 15 socket for ESP32 DevKit V1 30-pin, 22.86 mm rows, USB at y+."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference("U1")
    fp.SetValue("ESP32_DevKit_V1_30pin")
    fp.SetFPID(pcbnew.LIB_ID("CureBox", "ESP32_DevKit_V1_30pin"))
    board.Add(fp)

    for i in range(15):
        for side, num in ((0, i + 1), (1, i + 16)):
            p = pcbnew.PAD(fp)
            p.SetNumber(str(num))
            p.SetShape(pcbnew.PAD_SHAPE_RECT if num == 1 else pcbnew.PAD_SHAPE_CIRCLE)
            p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
            p.SetSize(pcbnew.VECTOR2I(mm(1.8), mm(1.8)))
            p.SetDrillSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
            p.SetLayerSet(pth_layerset())
            fp.Add(p)
            p.SetPosition(v(side * 22.86, i * 2.54))

    # module body
    x0, x1 = -1.27, 24.13
    y0, y1 = -5.5, 41.0
    add_fp_line(fp, x0, y0, x1, y0)
    add_fp_line(fp, x1, y0, x1, y1)
    add_fp_line(fp, x1, y1, x0, y1)
    add_fp_line(fp, x0, y1, x0, y0)
    # antenna zone
    add_fp_line(fp, x0 + 2.0, y0 + 2.5, x1 - 2.0, y0 + 2.5, width=0.15)
    add_fp_text(fp, "ANTENNA", 11.43, y0 + 1.2, size=0.7)
    # USB connector at the bottom
    add_fp_line(fp, 5.0, y1, 5.0, y1 + 3.2, width=0.18)
    add_fp_line(fp, 5.0, y1 + 3.2, 17.86, y1 + 3.2, width=0.18)
    add_fp_line(fp, 17.86, y1 + 3.2, 17.86, y1, width=0.18)
    add_fp_text(fp, "USB", 11.43, y1 + 1.6, size=0.8)
    add_fp_text(fp, "ESP32 DevKit V1 30-pin", 11.43, 17.0, size=0.9)
    # pin 1 marker
    add_fp_line(fp, -5.0, -1.6, -5.0, 1.6, width=0.2)
    add_fp_text(fp, "1", -5.0, -2.8, size=0.8)
    # pin labels outside the rows
    for i, label in enumerate(ESP32_LEFT):
        add_fp_text(fp, label, -2.9, i * 2.54, size=0.65, angle=90,
                    hjust=pcbnew.GR_TEXT_H_ALIGN_CENTER)
    for i, label in enumerate(ESP32_RIGHT):
        add_fp_text(fp, label, 25.76, i * 2.54, size=0.65, angle=90,
                    hjust=pcbnew.GR_TEXT_H_ALIGN_CENTER)
    return fp


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------
def build_board():
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.6))
    ds.m_MinClearance = mm(0.25)
    ds.m_TrackMinWidth = mm(0.3)
    ds.m_ViasMinSize = mm(0.8)
    ds.m_ViasMinAnnularWidth = mm(0.15)
    ds.m_HoleClearance = mm(0.25)
    ds.m_CopperEdgeClearance = mm(0.5)
    ds.m_MinSilkTextHeight = mm(0.55)
    ds.m_MinSilkTextThickness = mm(0.1)

    ns = ds.m_NetSettings
    nc = pcbnew.NETCLASS("Default")
    nc.SetClearance(mm(0.25))
    nc.SetTrackWidth(mm(0.5))
    nc.SetViaDiameter(mm(0.8))
    nc.SetViaDrill(mm(0.4))
    ns.SetDefaultNetclass(nc)
    ns.SetNetclass("Default", nc)

    add_board_outline(board)

    netmap = {}
    for ref, pins in NETS.items():
        for pin, name in pins.items():
            if name and name not in netmap:
                ni = pcbnew.NETINFO_ITEM(board, name)
                board.Add(ni)
                netmap[name] = ni

    footprints = {}
    for ref, typ, val, x, y, rot in PLACEMENT:
        if typ == "U1":
            fp = make_esp32_socket(board)
        else:
            lib, name = FP[typ]
            fp = load_footprint(board, lib, name)
            fp.SetReference(ref)
            fp.SetValue(val)
        fp.SetPosition(v(x, y))
        fp.SetOrientationDegrees(rot)
        footprints[ref] = fp

    for ref, pins in NETS.items():
        fp = footprints[ref]
        for pin, name in pins.items():
            if not name:
                continue
            pad = fp.FindPadByNumber(str(pin))
            if pad is None:
                raise RuntimeError("missing pad %s.%s" % (ref, pin))
            pad.SetNet(netmap[name])

    for ref, fp in footprints.items():
        if ref.startswith("H"):
            fp.Reference().SetVisible(False)
            fp.Value().SetVisible(False)
        elif ref.startswith(("R", "C", "D", "TVS")):
            fp.Value().SetVisible(False)

    # keep reference fields clear of neighbouring parts / the board edge
    def set_ref(ref, x, y, size):
        f = footprints[ref].Reference()
        f.SetPosition(v(x, y))
        f.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))

    set_ref("U1", 71.43, 68.0, 1.0)
    set_ref("C1", 84.0, 14.2, 0.9)
    set_ref("C2", 98.0, 14.2, 0.9)
    set_ref("D2", 10.0, 96.3, 0.8)
    for ref in ("R9", "R12", "R13", "R14", "R15", "R16"):
        y = footprints[ref].GetPosition().y / 1e6
        set_ref(ref, 124.2, y, 0.8)
    footprints["U1"].Value().SetVisible(False)

    # board-level silkscreen
    add_text(board, "CureBox 100", 34.0, 68.5, size=1.1)
    add_text(board, "SELV CONTROL - 12V DC ONLY", 34.0, 66.2, size=0.75)
    add_text(board, "J1 12V IN", 18.0, 15.2, size=0.8)
    add_text(board, "J3 FAN", 24.0, 90.0, size=0.7)
    add_text(board, "J2 SSR", 36.0, 90.0, size=0.7)
    add_text(board, "J4 VENT", 48.0, 90.0, size=0.7)
    add_text(board, "J5 SERVO", 11.6, 55.0, size=0.65, angle=90)
    add_text(board, "J12 DOOR", 11.6, 24.0, size=0.65, angle=90)
    add_text(board, "J10 DS2", 11.6, 33.0, size=0.65, angle=90)
    add_text(board, "J11 DS3", 11.6, 44.0, size=0.65, angle=90)
    add_text(board, "J9 DS1", 135.8, 16.0, size=0.65, angle=90)
    add_text(board, "J7 ENC", 135.8, 27.5, size=0.65, angle=90)
    add_text(board, "J6 OLED", 135.8, 44.0, size=0.65, angle=90)
    add_text(board, "J8 SHT31", 135.8, 58.0, size=0.65, angle=90)
    add_text(board, "J14 I2C", 135.8, 72.0, size=0.65, angle=90)

    board.Save(BOARD)
    print("saved", BOARD)
    print("footprints", len(board.GetFootprints()), "nets", board.GetNetCount())
    return board


# ---------------------------------------------------------------------------
# placement check
# ---------------------------------------------------------------------------
def check_placement():
    board = pcbnew.LoadBoard(BOARD)
    items = []
    for fp in board.GetFootprints():
        if fp.GetReference().startswith("H"):
            continue
        bb = fp.GetBoundingBox(False, False)
        items.append((fp.GetReference(), bb.GetLeft() / 1e6, bb.GetRight() / 1e6,
                      bb.GetTop() / 1e6, bb.GetBottom() / 1e6))
    bad = 0
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i], items[j]
            ox = min(a[2], b[2]) - max(a[1], b[1])
            oy = min(a[4], b[4]) - max(a[3], b[3])
            if ox > 0.15 and oy > 0.15:
                print("OVERLAP %-4s %-4s  %.2f x %.2f mm" % (a[0], b[0], ox, oy))
                bad += 1
    print("placement overlaps:", bad)


# ---------------------------------------------------------------------------
# route
# ---------------------------------------------------------------------------
def export_dsn(board):
    if not pcbnew.ExportSpecctraDSN(board, DSN):
        raise RuntimeError("DSN export failed")
    print("DSN", DSN, os.path.getsize(DSN))


def run_freerouting():
    os.makedirs(TMP, exist_ok=True)
    tdsn = os.path.join(TMP, "CureBox100.dsn")
    tses = os.path.join(TMP, "CureBox100.ses")
    shutil.copyfile(DSN, tdsn)
    if os.path.exists(tses):
        os.remove(tses)
    cmd = [JAVA, "-jar", FREEROUTING, "-de", tdsn, "-do", tses,
           "-mp", "100", "-mt", "8"]
    print("running", " ".join(cmd))
    r = subprocess.run(cmd, cwd=TMP, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    tail = "\n".join(r.stdout.splitlines()[-12:])
    print(tail)
    if r.stderr:
        print("STDERR:", r.stderr[-1500:])
    if not os.path.exists(tses):
        raise RuntimeError("FreeRouting did not produce SES")
    shutil.copyfile(tses, SES)
    print("SES", SES, os.path.getsize(SES))


def import_ses():
    board = pcbnew.LoadBoard(BOARD)
    for t in list(board.GetTracks()):
        board.Remove(t)
    if not pcbnew.ImportSpecctraSES(board, SES):
        raise RuntimeError("SES import failed")
    board.Save(BOARD)
    tracks = [t for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
    vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    print("imported tracks", len(tracks), "vias", len(vias))
    return board


# ---------------------------------------------------------------------------
# zones / finish
# ---------------------------------------------------------------------------
def configure_gnd_zone(board, z, layer):
    gnd = board.FindNet("GND")
    if gnd is None:
        raise RuntimeError("GND net not found")
    z.SetLayer(layer)
    z.SetNet(gnd)
    z.SetLocalClearance(mm(0.30))
    z.SetMinThickness(mm(0.25))
    z.SetThermalReliefGap(mm(0.25))
    z.SetThermalReliefSpokeWidth(mm(0.4))
    if layer == pcbnew.B_Cu:
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    else:
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)


def add_gnd_zone(board, layer):
    z = pcbnew.ZONE(board)
    configure_gnd_zone(board, z, layer)
    chain = pcbnew.SHAPE_LINE_CHAIN()
    m = 0.5
    for x, y in [(m, m), (W - m, m), (W - m, H - m), (m, H - m)]:
        chain.Append(v(x, y))
    chain.SetClosed(True)
    z.AddPolygon(chain)
    board.Add(z)
    return z


def run_cli(args):
    print(">", " ".join(args))
    r = subprocess.run(args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.stdout:
        print(r.stdout[-2500:])
    if r.stderr:
        print(r.stderr[-2500:])
    if r.returncode != 0:
        print("WARNING exit", r.returncode)
    return r


def finish():
    board = pcbnew.LoadBoard(BOARD)
    by_layer = {z.GetLayer(): z for z in board.Zones()}
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        if layer in by_layer:
            configure_gnd_zone(board, by_layer[layer], layer)
        else:
            add_gnd_zone(board, layer)
    board.BuildConnectivity()
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.Save(BOARD)
    print("zones", len(board.Zones()), "tracks", len(board.GetTracks()))
    relax_project_silk_rules()
    export_outputs(board)


def relax_project_silk_rules():
    """Allow 0.65 mm pin labels; the KiCad default 0.8 mm is too strict here."""
    pro = os.path.splitext(BOARD)[0] + ".kicad_pro"
    if not os.path.exists(pro):
        return
    try:
        with open(pro, "r", encoding="utf-8") as f:
            data = json.load(f)
        rules = data["board"]["design_settings"]["rules"]
        rules["min_text_height"] = 0.55
        rules["min_text_thickness"] = 0.08
        with open(pro, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print("relaxed silk text rules in", os.path.basename(pro))
    except Exception as e:
        print("could not update project rules:", e)


def export_outputs(board):
    for d in (GERBERS, SVGS, REPORTS):
        os.makedirs(d, exist_ok=True)
    layers = "F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,F.Fab,B.Fab,Edge.Cuts"
    run_cli([KICAD_CLI, "pcb", "export", "gerbers", "-o", GERBERS,
             "-l", layers, "--no-protel-ext", BOARD])
    run_cli([KICAD_CLI, "pcb", "export", "drill", "-o", GERBERS,
             "--format", "excellon", "--excellon-units", "mm",
             "--excellon-zeros-format", "decimal",
             "--generate-map", "--map-format", "svg", BOARD])
    run_cli([KICAD_CLI, "pcb", "export", "svg", "-o", os.path.join(SVGS, "layout-top.svg"),
             "-l", "F.Cu,F.SilkS,Edge.Cuts", "--page-size-mode", "2",
             "--exclude-drawing-sheet", "--mode-single", BOARD])
    run_cli([KICAD_CLI, "pcb", "export", "svg", "-o", os.path.join(SVGS, "layout-bottom.svg"),
             "-l", "B.Cu,B.SilkS,Edge.Cuts", "--page-size-mode", "2",
             "--mirror", "--exclude-drawing-sheet", "--mode-single", BOARD])
    run_cli([KICAD_CLI, "pcb", "drc", "-o", os.path.join(REPORTS, "drc.rpt"),
             "--severity-all", "--exit-code-violations", BOARD])
    write_csvs(board)


def write_csvs(board):
    rows = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        pos = fp.GetPosition()
        rows.append({
            "ref": ref,
            "value": fp.GetValue(),
            "footprint": str(fp.GetFPID().GetLibItemName()),
            "x_mm": round(pos.x / 1e6, 2),
            "y_mm": round((H * 1e6 - pos.y) / 1e6, 2),
            "rotation_deg": round(fp.GetOrientationDegrees(), 1),
            "side": board.GetLayerName(fp.GetLayer()),
        })
    rows.sort(key=lambda r: (r["ref"][0], int("".join(c for c in r["ref"] if c.isdigit()) or 0)))
    with open(os.path.join(HERE, "placement.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["ref", "value", "footprint", "x_mm", "y_mm", "rotation_deg", "side"])
        w.writeheader()
        w.writerows(rows)

    groups = {}
    for r in rows:
        key = (r["value"], r["footprint"])
        groups.setdefault(key, []).append(r["ref"])
    with open(os.path.join(HERE, "bom.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["item", "qty", "value", "footprint", "refs", "notes"])
        for i, ((val, fpname), refs) in enumerate(sorted(groups.items()), 1):
            w.writerow([i, len(refs), val, fpname, " ".join(refs), ""])

    with open(os.path.join(HERE, "netlist.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["net", "ref", "pad"])
        data = []
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                net = pad.GetNetname()
                if net:
                    data.append((net, fp.GetReference(), pad.GetNumber()))
        for row in sorted(data, key=lambda s: (s[0], s[1], s[2])):
            w.writerow(row)

    tracks = [t for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
    vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    summary = {
        "name": "CureBox 100 SELV controller",
        "board_mm": [W, H, 1.6],
        "layers": 2,
        "copper": ["F.Cu", "B.Cu"],
        "finish": "HASL lead-free",
        "solder_mask": "green",
        "silkscreen": "white",
        "min_track_mm": 0.3,
        "default_track_mm": 0.5,
        "min_clearance_mm": 0.25,
        "via_mm": [0.8, 0.4],
        "mounting_holes": "4 x M3 (3.2 mm)",
        "connectors": "JST-XH 2.50 mm; J1 5.08 mm terminal",
        "footprints": len(board.GetFootprints()),
        "nets": board.GetNetCount(),
        "tracks": len(tracks),
        "vias": len(vias),
        "zones": len(board.Zones()),
        "components": rows,
    }
    with open(os.path.join(HERE, "board.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print("reports written: placement.csv bom.csv netlist.csv board.json")


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--route", action="store_true")
    ap.add_argument("--finish", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.all:
        a.build = a.route = a.finish = True
    if a.build:
        b = build_board()
        export_dsn(b)
    if a.check:
        check_placement()
    if a.route:
        run_freerouting()
        import_ses()
    if a.finish:
        finish()


if __name__ == "__main__":
    main()
