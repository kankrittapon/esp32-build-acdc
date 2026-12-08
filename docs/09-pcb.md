# 09 — PCB CureBox 100 (SELV controller)

บอร์ดควบคุมจริง **140 × 100 มม. 2 ชั้น THT** สำหรับ ESP32 DevKit V1 30-pin
ออกแบบด้วย KiCad 10 (pcbnew Python API) + FreeRouting 2.6.0

> บอร์ดนี้เป็น **SELV 12 V / 5 V / 3.3 V เท่านั้น**
> ไฟ 220 V, SSR, ฟิวส์, thermal fuse และฮีตเตอร์ อยู่ในกล่องโลหะแยก

---

## 1. สเปกบอร์ด

| รายการ | ค่า |
|---|---|
| ขนาด | 140 × 100 มม. (ขอบตัด 140.1 × 100.1) |
| ชั้นทองแดง | 2 (F.Cu / B.Cu) |
| ความหนา | 1.6 มม. FR-4 |
| ลายทองแดง | 1 oz |
| เคลือบผิว | HASL (lead-free หรือ HASL ก็ได้) |
| จำนวน footprint | 61 |
| จำนวน net | 30 |
| Track | 316 เส้น |
| Via | 8 ตัว |
| GND zone | 2 (F.Cu thermal, B.Cu solid) |
| Mounting hole | 4 × M3 (3.2 มม.) |
| DRC (KiCad) | **0 errors, 1 warning (library link), 0 unconnected** |

---

## 2. ไฟล์ในโฟลเดอร์

| ไฟล์ | ใช้ทำอะไร |
|---|---|
| `CureBox100.kicad_pcb` | บอร์ดจริง (เปิดใน KiCad ได้) |
| `CureBox100.kicad_pro` | project settings/DRC rules |
| `CureBox100.dsn` / `.ses` | Specctra ให้ FreeRouting (debug/route ใหม่) |
| `schematic.svg` | wiring diagram + connector pinout (สร้างจาก net table) |
| `svg/layout-top.svg` / `layout-bottom.svg` | ภาพตรวจ layout |
| `gerbers/*.gbr` | Gerber 9 ไฟล์ + job file |
| `gerbers/CureBox100.drl` | Excellon drill (mm) |
| `gerbers/CureBox100-drl_map.svg` | แผนผังรู |
| `bom.csv` | BOM สำหรับประกอบ |
| `netlist.csv` | net → ref/pad |
| `placement.csv` | ตำแหน่ง/rotation ประกอบ |
| `board.json` | metadata (ขนาด, ชั้น, จำนวน) |
| `reports/drc.rpt` | ผล DRC ล่าสุด |
| `generate_board.py` | generator/build/route/finish |
| `generate_schematic.py` | สร้าง schematic จาก net table |

> footprint ของ ESP32 ฝังอยู่ในไฟล์บอร์ดแล้ว จึงไม่ต้องมีโฟลเดอร์ไลบรารี `.pretty`
> และเป็นที่มาของ DRC warning `lib_footprint_issues` 1 รายการ

---

## 3. ภาพรวมวงจร

```
J1 12V ── F1 PTC 3A ── D1 SS34 ──┬── +12V ── U2 MP1584 ── +5V ── U1 VIN
                                  │                              │
                                  ├── TVS1 P6KE16A               ├── J2 SSR
                                  ├── C1 470µF/25V               ├── J5 servo
                                  ├── J3/J4 fans (12V)           ├── BZ1 buzzer
                                  └──────────────────────────────┴── +3V3

U1 ESP32 ── Q1 PN2222A ── J2 SSR_N
         ├─ Q2 IRLZ44N ── J3 FAN_N   (PWM 25 kHz)
         ├─ Q3 IRLZ44N ── J4 VENT_N (PWM 25 kHz)
         ├─ Q4 PN2222A ── BZ1
         ├─ GPIO13 ───── J5 servo
         ├─ GPIO4/32/33 ─ J9/J10/J11 DS18B20 (3 buses, 4.7k pull-ups)
         ├─ GPIO21/22 ── J6/J8/J14 I2C (4.7k pull-ups)
         ├─ GPIO17/18/19 ─ J7 encoder (10k pull-ups)
         └─ GPIO34 ───── J12 door (R17 10k pull-up)
```

---

## 4. ขั้วต่อและ pinout (pin 1 = square pad)

| Conn | ชนิด | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Pin 5 |
|---|---|---|---|---|---|---|
| **J1** | TB 5.08 2p | +12V_IN | GND | — | — | — |
| **J2** | JST-XH 2p | +5V | SSR_N | — | — | — |
| **J3** | JST-XH 2p | +12V | FAN_N | — | — | — |
| **J4** | JST-XH 2p | +12V | VENT_N | — | — | — |
| **J5** | JST-XH 3p | +5V | SERVO | GND | — | — |
| **J6** | JST-XH 4p | GND | +3V3 | SDA | SCL | — |
| **J7** | JST-XH 5p | ENC_A | ENC_B | ENC_SW | GND | +3V3 |
| **J8** | JST-XH 4p | GND | +3V3 | SDA | SCL | — |
| **J9** | JST-XH 3p | +3V3 | DS1 (chamber) | GND | — | — |
| **J10** | JST-XH 3p | +3V3 | DS2 (limit) | GND | — | — |
| **J11** | JST-XH 3p | +3V3 | DS3 (ambient) | GND | — | — |
| **J12** | JST-XH 2p | DOOR | GND | — | — | — |
| **J14** | JST-XH 4p | GND | +3V3 | SDA | SCL | — |

> J13 ไม่มีในแบบ (เว้นเลข); J14 = I2C AUX

### Test points

| TP | สัญญาณ | ใช้ตรวจ |
|---|---|---|
| TP1 | +12V | ไฟเข้าหลัง PTC/diode |
| TP2 | +5V | output MP1584 (ปรับก่อนเสียบ ESP32) |
| TP3 | +3V3 | rail ESP32 |
| TP4 | GND | จุดอ้างอิง |
| TP5 | SSR_N | output Q1 (ก่อนเข้า J2) |

---

## 5. อุปกรณ์สำคัญและขั้ว

| Ref | ค่า | ขั้ว/ทิศ |
|---|---|---|
| D1 | SS34 | แถบ = cathode → +12V |
| D2/D3 | 1N5819 | แถบ = cathode → +12V (flyback fan) |
| D5 | 1N4148 | แถบ = cathode → +5V (flyback buzzer) |
| TVS1 | P6KE16A | แถบ = cathode → +12V |
| C1 | 470 µF 25 V | แถบขาว = ลบ → GND |
| C2/C6 | 470 µF 10 V | แถบขาว = ลบ → GND |
| LED1 | 3 มม. | ขายาว = anode → R18 → +5V |
| Q1/Q4 | PN2222A | TO-92 แบนตาม silk |
| Q2/Q3 | IRLZ44N | TO-220 แบนตาม silk |
| U1 | ESP32 DevKit | USB ด้านล่าง (y+) |

### 5.1 อุปกรณ์กลไกที่ไม่อยู่ใน `bom.csv`

`bom.csv` สร้างจาก footprint บนบอร์ด จึงไม่รวมของต่อไปนี้ — เตรียมเพิ่ม:

| อุปกรณ์ | จำนวน | ใช้กับ |
|---|---|---|
| Female socket 2×15 (2.54 mm) | 1 | U1 — เสียบ ESP32 แทนการบัดกรีตรง |
| Header/socket 1×4 (2.54 mm) | 1 | U2 — MP1584 module |
| Standoff M3 × 10 mm + สกรู M3 | 4 + 4 | ยึดบอร์ดในกล่อง ABS |
| Jumper/สายไฟในกล่อง | — | ตาม `docs/05-build.md` |

> ถ้าไม่ใช้ socket U1 ให้บัดกรี ESP32 ลงบอร์ดตรง ๆ ได้ แต่เปลี่ยนยาก
> และต้องระวังความสูง/USB ให้ตรงช่องกล่อง

---

## 6. ประกอบและ bring-up

### 6.1 ก่อนบัดกรี

1. ตรวจ Gerber ด้วยโปรแกรมดู Gerber (JLCPCB viewer/KiCad GerbView)
2. ตรวจ drill hit และ board outline
3. ตรวจว่าไม่มี track ชนขอบ (DRC ผ่าน)

### 6.2 ลำดับบัดกรี

R → D → C → TO-92 → TO-220 → JST → terminal → socket → test point

### 6.3 ตรวจก่อนจ่ายไฟ

1. วัดความต้านทาน +12V ถึง GND ต้องไม่เป็น 0 Ω (ถ้า 0 = short)
2. ตรวจ diode/TVS/C1 ขั้ว
3. จ่าย 12 V จำกัดกระแส 100 mA ผ่าน adapter
4. วัด TP1 = 12 V, TP2 = 5.0–5.1 V, TP3 = 3.3 V
5. ถ้า TP2 ผิด → ถอด ESP32/OLED แล้วปรับ MP1584
6. ปิดไฟ → เสียบ ESP32 (USB ด้านล่าง), OLED, encoder, sensors
7. เปิดไฟ → ดู serial + OLED + web

### 6.4 ทดสอบ SSR

- ใช้หลอดไฟ 220 V แทนฮีตเตอร์
- Start → หลอดติด/ดับตาม duty
- Stop → ดับภายใน 2 s
- ถ้าติดค้าง → SSR/ Q1/สาย J2 ผิด → ห้ามต่อฮีตเตอร์

---

## 7. สั่งผลิต (JLCPCB/PCBWay)

| ตัวเลือก | ค่า |
|---|---|
| Layers | 2 |
| Dimensions | 140 × 100 มม. |
| Qty | 5 (ขั้นต่ำ) |
| Thickness | 1.6 มม. |
| Copper | 1 oz |
| Surface | HASL (หรือ HASL ปลอดสารตะกั่ว) |
| Color | เขียว/ดำก็ได้ |
| Assembly | ไม่ต้อง (THT บัดกรีเอง) |
| Gerber | zip จาก `gerbers/` |

- ราคาประมาณ $5–15 + ค่าส่ง (ขึ้นกับโปรโมชัน)
- ตรวจ "Gerber preview" ก่อนสั่งทุกครั้ง
- ไฟล์ `F_Fab`/`B_Fab` ใช้เป็น assembly drawing ไม่ต้องส่ง fab
- `B_Silkscreen` แทบว่างเพราะไม่มี silk ชั้นล่าง — ปกติ

---

## 8. DRC / ข้อจำกัดที่รู้

ผลล่าสุด (`reports/drc.rpt`):

```
Found 1 DRC violations
[lib_footprint_issues]: The current configuration does not include
the footprint library 'CureBox'
```

- เป็น **warning เชิง cosmetic**: footprint ของ ESP32 ฝังอยู่ในบอร์ดแล้ว
  แต่โปรเจกต์ไม่ได้ลงทะเบียน library nickname `CureBox`
- **ไม่กระทบ Gerber/การผลิต**; ถ้าต้องการ warning เป็น 0 ให้เพิ่ม
  `fp-lib-table` + `CureBox.pretty/ESP32_DevKit_V1_30pin.kicad_mod`
- FreeRouting รายงาน clearance violation 8 จุดระหว่าง optimize;
  หลัง import + GND zone + DRC ของ KiCad แล้ว **ไม่พบ clearance error**
  (FreeRouting ใช้ rules ต่างจาก KiCad)
- 0 unconnected pads

### ข้อจำกัด

- THT ทั้งบอร์ด (ตั้งใจให้บัดกรีเองได้)
- ไม่มีฟิวส์ 220 V บนบอร์ด (ถูกต้อง — อยู่กล่องไฟ)
- ไม่มี relay/SSR บนบอร์ด (ขับ SSR ผ่าน J2 เท่านั้น)
- ESP32 เป็น socket ไม่ได้บัดกรีตรง (เปลี่ยนง่าย)
- servo ใช้ 5 V จาก buck; ห้ามต่อ servo กำลังสูงเกิน MG90S
- I2C bus เดียวกัน 3 ขั้ว; ถ้าสายยาว > 50 ซม. อาจต้องลด clock

---

## 9. การแก้/สร้างใหม่

```bash
# ต้องใช้ KiCad Python + Java + FreeRouting jar ตาม generate_board.py
python generate_board.py --build     # สร้างบอร์ด + DSN
python generate_board.py --check     # ตรวจ overlap
python generate_board.py --route     # FreeRouting + import SES
python generate_board.py --finish    # zone, Gerber, DRC, reports
python generate_board.py --all       # ทั้งหมด
python generate_schematic.py         # schematic.svg จาก net table
```

> แก้ placement/route → ต้อง `--build --route --finish` ใหม่ทั้งชุด
> เพราะ DSN ไม่ refresh เอง

---

## 10. ความสัมพันธ์กับเอกสารอื่น

- Pin map/สถาปัตยกรรม: [`03-design.md`](03-design.md) §11
- ประกอบ/ทดสอบ: [`05-build.md`](05-build.md), [`06-testing.md`](06-testing.md)
- Firmware pin map: [`08-firmware.md`](08-firmware.md) §3
- BOM หลัก: [`../bom/BOM.md`](../bom/BOM.md)
