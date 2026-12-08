# CureBox 100 — ตู้อบตุ๊กตาปูนปั้นและเรซิ่น (DIY)

> ตู้อบแบบ dual-mode ขนาด 100 ลิตร สำหรับ**ปูนปั้นชิ้นใหญ่** (อบแห้งที่ ~40 °C พร้อมระบายความชื้น)
> และ**งานเรซิ่นชิ้นเล็ก** (โพสต์คิวร์ที่ ~55–60 °C แบบปิดช่องระบาย)
> ควบคุมด้วย **ESP32** มีหน้าจอ OLED, rotary encoder, เว็บ UI และระบบความปลอดภัยแบบฮาร์ดแวร์ซ้อน

---

## 1. ภาพรวม

| รายการ | ค่า |
|---|---|
| ปริมาตรภายใน | 435 × 435 × 585 มม. ≈ **110.7 L** (ใช้จริง ≈ 95 L เมื่อหัก plenum ด้านหลัง) |
| ขนาดภายนอก | 549 × 549 × 699 มม. (ไม่รวมฐาน/ล้อ) |
| ฉนวน | XPS 25 มม. + ไม้อัด 12 มม. + อลูมิเนียมไลเนอร์ 0.3–0.5 มม. |
| ฮีตเตอร์ | PTC 220 V 300 W + พัดลม 120 มม. 12 V |
| ช่วงอุณหภูมิ | 30–65 °C (ตั้งได้), โปรไฟล์ปูน 40 °C, เรซิ่น 55/60 °C |
| ความแม่นยำ | ±1 °C ที่ steady state (PID + time-proportioning) |
| ความปลอดภัย | thermal fuse 77 °C + bimetal 70 °C + ฟิวส์ + RCD 30 mA + door switch + sensor-fault cutoff |
| ตัวควบคุม | ESP32 DevKit V1 30-pin (สำรอง: Raspberry Pi สำหรับกล้อง/time-lapse) |
| กำลังไฟ | ~330 W รวมพัดลม/อิเล็กทรอนิกส์ (1.5 A @ 220 V) |
| น้ำหนักประมาณ | 35–40 กก. |
| งบประมาณ | เริ่มต้น ~12,500 / แนะนำ ~15,700–17,400 / รวมชั้นวาง 2 ชั้น ~19,300–20,200 บาท (ดู `bom/BOM.md`) |

### โหมดการทำงาน

| โปรไฟล์ | อุณหภูมิ | ช่องระบาย | พัดลมหมุนเวียน | เวลา hold | ใช้กับ |
|---|---|---|---|---|---|
| **Plaster 40** | 40 °C (ramp 0.5 °C/นาที) | เปิด | 60 % | 8 ชม. | ปูนปั้น/ปูนพลาสเตอร์ |
| **Resin 55** | 55 °C (ramp 1 °C/นาที) | ปิด | 35 % | 4 ชม. | เรซิ่นชิ้นเล็ก/กลาง |
| **Resin 60** | 60 °C (ramp 1 °C/นาที) | ปิด | 35 % | 2 ชม. | เรซิ่น post-cure |

> **อ่านก่อนใช้งาน:** เครื่องนี้ใช้ไฟบ้าน 220 V และสร้างความร้อน จำเป็นต้องมีสายดิน, RCD 30 mA,
> ฟิวส์, thermal cutoff อิสระจากซอฟต์แวร์ และห้ามเปิดทิ้งไว้โดยไม่มีคนดูแล
> รายละเอียดใน [`docs/04-safety.md`](docs/04-safety.md)

---

## 2. โครงสร้างไฟล์

```
.
├─ README.md                     ← ไฟล์นี้
├─ docs/
│  ├─ 01-requirements.md         ← โจทย์, ข้อจำกัด, การตัดสินใจออกแบบ
│  ├─ 02-research.md             ← deep research + แหล่งอ้างอิง
│  ├─ 03-design.md               ← สถาปัตยกรรม, ความร้อน, การไหลของอากาศ
│  ├─ 04-safety.md               ← ความปลอดภัยไฟบ้าน + รายการตรวจ
│  ├─ 05-build.md                ← ขั้นตอนประกอบละเอียด
│  ├─ 06-testing.md              ← แผนทดสอบและเกณฑ์ผ่าน
│  ├─ 07-operation.md            ← วิธีใช้งาน, โปรไฟล์, บำรุงรักษา
│  ├─ 08-firmware.md             ← pin map, build, API, troubleshooting
│  ├─ 09-pcb.md                  ← วงจร, PCB, การประกอบ, การทดสอบ
│  ├─ 10-rack-panels.md          ← ชั้นวาง 2 ชั้น, ถาด, ผังแผง P01–P08
│  └─ CureBox100-manual-TH.pdf   ← คู่มือ/แบบประกอบฉบับรวม (PDF)
├─ hardware/
│  ├─ frame/                     ← แบบโครง dimensioned SVG, cut list, panel nesting
│  └─ pcb/                       ← schematic, layout, Gerber/Excellon, BOM, netlist
├─ firmware/CureBox100/          ← PlatformIO firmware + prebuilt .bin สำหรับ ESP32
└─ bom/                          ← BOM รวม, ราคา, แหล่งซื้อในไทย
```

### ไฟล์ที่พร้อมใช้ทันที

- **แบบโครง:** [`hardware/frame/drawings/`](hardware/frame/drawings) — front/side/top/section/isometric/door
- **ชั้นวาง 2 ชั้น:** [`tray-rack.svg`](hardware/frame/drawings/tray-rack.svg), [`tray-detail.svg`](hardware/frame/drawings/tray-detail.svg)
- **ผังแผง P01–P08:** [`panel-layout.svg`](hardware/frame/drawings/panel-layout.svg)
- **คู่มือ PDF:** [`docs/CureBox100-manual-TH.pdf`](docs/CureBox100-manual-TH.pdf)
- **ตัดไม้/ฉนวน:** [`hardware/frame/cutlist.csv`](hardware/frame/cutlist.csv)
- **PCB:** [`hardware/pcb/`](hardware/pcb) — schematic SVG, layout, Gerber, drill, BOM, placement
- **Firmware:** [`firmware/CureBox100/`](firmware/CureBox100) — source, `platformio.ini`, README
- **Firmware พร้อมแฟลช:** [`firmware/CureBox100/prebuilt/`](firmware/CureBox100/prebuilt) — factory image + app image + SHA256
- **BOM:** [`bom/BOM.csv`](bom/BOM.csv)

---

## 3. เริ่มต้นเร็ว (Quick start)

1. **อ่านความปลอดภัย** [`docs/04-safety.md`](docs/04-safety.md) ให้ครบก่อนซื้อของ
2. ตรวจงบและสั่งของตาม [`bom/BOM.md`](bom/BOM.md) (แยก 3 ระดับ: ประหยัด / แนะนำ / อัปเกรด)
3. ประกอบโครงและแผงตาม [`docs/05-build.md`](docs/05-build.md)
4. ประกอบกล่องไฟและวัดค่าความปลอดภัยตาม [`docs/06-testing.md`](docs/06-testing.md) **ก่อนเสียบปลั๊กครั้งแรก**
5. อัปโหลด firmware ตาม [`docs/08-firmware.md`](docs/08-firmware.md)
6. ทดสอบ dry-run (ไม่มีชิ้นงาน) 2 ชม. → ทดสอบ safety cutoff (E01–E07 ตาม `docs/06-testing.md`) → จึงอบงานจริง

---

## 4. หลักการออกแบบที่สำคัญ

1. **แยกไฟบ้านออกจาก PCB:** PCB รับเฉพาะ 12 V/5 V/3.3 V (SELV) ส่วน 220 V, SSR, ฟิวส์,
   thermal fuse และสายดิน อยู่ในกล่องโลหะแยก มีพาร์ทิชันและระยะห่างตามข้อกำหนด
2. **Safety ไม่พึ่งซอฟต์แวร์:** ถึง ESP32 ค้างหรือ SSR ช็อร์ต ยังมี bimetal 70 °C
   (ตัดชั่วคราว reset เอง) และ thermal fuse 77 °C (ขาดถาวร) เป็นชั้นป้องกันฮีตเตอร์
3. **ปูนต้องระบายความชื้น ไม่ใช่แค่ร้อน:** โหมดปูนตั้ง 40 °C (ต่ำกว่าขีด USG 43–49 °C)
   เปิด flap ระบายตลอดรอบและให้พัดลมหมุนเวียน 60 % เพื่อไล่น้ำโดยไม่ทำให้ปูนแตก/เสื่อม
4. **เรซิ่นต้องเช็ค TDS:** อุณหภูมิ 60 °C ใช้ได้กับอีพ็อกซี่หลายชนิด แต่เรซิ่น UV บางตัวไม่ต้องอบ
   และอาจเสียรูปได้ ต้องตรวจ datasheet ของแบรนด์นั้นก่อนทุกครั้ง
5. **ตู้เดียวปรับโหมดได้:** ไม่ต้องซื้อสองตู้ ประหยัดพื้นที่และงบ แต่ต้องยอมรับว่าฉนวน 25 มม.
   ทำให้ heat-up ประมาณ 70–80 นาทีถึง 60 °C

---

## 5. ข้อจำกัดที่ทราบ

- เป็นงาน **DIY ไม่ใช่ผลิตภัณฑ์ที่ผ่านการรับรองมาตรฐาน** หากใช้ในเชิงพาณิชย์/โรงเรียน
  ควรให้ช่างไฟฟ้าตรวจและอาจต้องทดสอบตาม IEC 60335-1
- Gerber ที่ให้เป็นแบบ **2 ชั้น through-hole ทั้งหมด** เพื่อให้สั่งผลิตได้ในราคาถูก
  และบัดกรีเองได้ด้วยหัวแร้งธรรมดา (ไม่มี SMD)
- ค่าอุณหภูมิ/เวลาเป็น **ค่าเริ่มต้น** ต้องปรับตาม TDS ของวัสดุและทดสอบชิ้นงานจริงทุกครั้ง
- ราคาใน BOM เป็นราคาประเมินจากตลาดไทย (ธ.ค. 2569) ผันแปรตามร้านและค่าส่ง

---

## 6. License

- Hardware design, drawings, firmware: **MIT** (ดู `LICENSE`)
- เอกสาร: **CC BY-SA 4.0**
- ชื่อ "CureBox" ใช้ได้อิสระในงานส่วนตัว/การศึกษา

---

*จัดทำ: ธันวาคม 2569 — ตรวจสอบ TDS ของวัสดุและมาตรฐานไฟฟ้าท้องถิ่นก่อนใช้งานจริงเสมอ*
