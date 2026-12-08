# 03 — สถาปัตยกรรมและรายละเอียดการออกแบบ

## 1. Block diagram

```
                         ┌──────────────────────────────┐
   220 V AC ── RCD ──► │ กล่องไฟโลหะ (แยกจาก PCB)      │
   (30 mA)             │  IEC inlet + switch + fuse 3.15A │
                        │        │                     │
                        │        ├──► SSR 25 A ──► bimetal 70°C ──► thermal fuse 77°C ──► PTC 300 W
                        │        │                                      (ฮีตเตอร์ + พัดลม 12V)
                        │        └──► 12 V 5 A PSU ──► PCB (SELV)
                        └──────────────────────────────┘
                                        │ 12 V / 5 V / 3.3 V
                                        ▼
                        ┌──────────────────────────────┐
                        │ PCB 140×100 mm (SELV)        │
                        │ ESP32 DevKit V1              │
                        │ sensors / OLED / encoder     │
                        │ MOSFET fans / SSR driver     │
                        │ servo / buzzer / door        │
                        └──────────────────────────────┘
                           │        │        │
                     DS18B20×3   SHT31    OLED + encoder
                     (3 buses)   (I2C)    (I2C + GPIO)
```

## 2. Dimensions (มม.)

| ส่วน | ค่า |
|---|---|
| Frame 2020 ภายนอก | 525 W × 525 D × 675 H |
| Plywood skin ภายนอก | 549 W × 549 D × 699 H |
| ช่องภายใน (หลังบุ XPS) | 435 W × 435 D × 585 H |
| Plenum ด้านหลัง | ลึก 60 → พื้นที่ใช้งานลึก 375 |
| ปริมาตรภายใน | 110.7 L |
| ปริมาตรใช้งาน | 95.4 L |
| ประตู | 495 W × 645 H × 37.5 T |
| หน้าต่างประตู | 300 × 400 (glass 6 มม.) |
| ช่องเปิดประตู | 435 × 585 |
| ช่องระบายเข้า | Ø50 ล่างซ้าย |
| ช่องระบายออก | Ø50 บนขวา + พัดลม 60 มม. |
| ฐาน | 600 × 600 × 18 marine ply + casters 50 |
| ความสูงรวม | ~800 (รวมฐาน/ล้อ) |

### Wall build-up (จากในออกนอก)

```
อลูมิเนียม 0.3–0.5 มม.  (liner / vapor barrier)
XPS 25 มม.               (ฉนวน)
ไม้อัด 12 มม.            (โครงเปลือก)
2020 extrusion           (โครงรับแรง, อยู่นอกฉนวน)
```

ความหนารวม 37.5 มม. + โครง 20 มม.

> จุดสำคัญ: 2020 อยู่ **นอก** ชั้น XPS เพื่อลด thermal bridge
> สกรูยึด liner ใช้สกรูสั้น + nylon washer หรือกาวซิลิโคน เพื่อไม่ให้เป็นสะพานความร้อนตลอดความหนา

## 3. โครง (2020) และการประกอบ

### Cut list 2020

| ชิ้น | จำนวน | ยาว (มม.) | ใช้ |
|---|---|---|---|
| Post แนวตั้ง | 4 | 635 | มุมทั้งสี่ |
| Rail แนวนอน | 8 | 485 | บน/ล่าง ด้านละ 2 |
| **รวม** | 12 | | 6.42 ม. (+เศษ ~10%) |

- Corner cube 3-way 8 ตัว + สกรู M5 × 10 + T-nut
- ข้อต่อกลาง (ถ้าต้องการความแข็ง) 4 ตัวที่ระดับครึ่งความสูง (optional)
- ยางกันสั่น/ขา M8 4 ตัว
- ฐาน 600×600×18 เคลือบ epoxy + ล้อ 50 มม. 4 ตัว (2 เบรก)

### ลำดับการประกอบ

1. ประกอบ frame เป็นcube 525×525×675 ตรวจฉากด้วยตะแคง/วัดเส้นทแยง
2. ตัด plywood ตาม cut list; เจาะช่องประตู 435×585 ที่แผงหน้า
3. เคลือบ epoxy หน้า/ขอบ plywood ทุกแผง โดยเฉพาะด้านในและขอบล่าง; รอแห้งสนิท
4. ยึด plywood เข้ากับ frame ด้วยสกรู M5 + T-nut จากด้านนอก (สกรูไม่ทะลุ liner)
5. ใส่ XPS ในช่อง frame ทั้ง 5 ด้าน + วงแหวนหน้า; อุดร่องด้วยโฟมกาว/ซิลิโคนทนร้อน
6. ปิดรอยต่อด้วย aluminum foil tape 2 ชั้น (ทับแนว 30 มม.)
7. ติดตั้ง aluminum liner ด้วยกาวซิลิโคนทนร้อน + rivet/screw สั้นเฉพาะจุด
8. ติดตั้งประตู: hinge 3 ตัว + แผ่น backing aluminum + gasket + latch
9. ติดตั้ง plenum, heater, fan, vent, sensors
10. ติดตั้งกล่องไฟ + เดินสาย + ตรวจความปลอดภัย

## 4. การไหลของอากาศ (airflow)

```
        ┌──────────── ห้องอบ ────────────┐
        │   ▲ อากาศร้อนออกด้านบน         │
        │   │                             │
        │   │      ชิ้นงาน                │
        │   │                             │
        │   └── อากาศเย็นกลับด้านล่าง     │
        │                                 │
        │  ┌──── plenum หลัง 60 มม. ────┐ │
        │  │  ▲ ทางออก (perforated)      │ │
        │  │  █ พัดลม 120 มม.            │ │
        │  │  █ PTC 300 W                │ │
        │  │  ▼ ทางเข้า (ช่องล่าง)       │ │
        │  └─────────────────────────────┘ │
        └─────────────────────────────────┘
```

- พัดลมดูดอากาศจากห้องอบทางช่องล่างของ plenum → เป่าผ่าน PTC → ออกทางร่องด้านบน
- ผนังกั้น plenum เจาะรู Ø8 ระยะ 30 มม. แบบ stagger เพื่อกระจายลม
- อัตรา ~30–60 m³/h → mixing ดี, ไม่เป่าชิ้นงานตรง ๆ
- เซ็นเซอร์ chamber อยู่กลางห้อง ห่างผนัง 100 มม. ใส่ radiation shield
- เซ็นเซอร์ limit อยู่เหนือ PTC 50 มม. ใน plenum

## 5. ฮีตเตอร์และ plenum

| ส่วน | สเปก |
|---|---|
| Heater | PTC 220 V 300 W, finned, พร้อม terminal ceramic |
| พัดลม | 120 มม. 12 V 0.3 A, ลูกปืน sleeve/ball, วางฝั่งดูด (อุณหภูมิ < 50 °C) |
| Plenum | อลูมิเนียม 0.8 มม. พับ U, ผนังกั้นเจาะรู, ยึด עם rivet |
| ฉนวนหลัง plenum | XPS 25 + อลูมิเนียม foil; เว้นช่องอากาศ 10 มม. |
| Thermal fuse | 77 °C 10 A, แนบ body plenum ใกล้ทางออก |
| Bimetal | 70 °C NC 10 A, แนบ plenum, อนุกรม L |
| สายไฟ | 1.5 mm² ทน 105 °C, ปลอกซิลิโคน, หางปลา crimp + heat shrink |

> ห้ามวาง PTC สัมผัส XPS/ไม้โดยตรง; ต้องมีระยะอากาศ ≥ 30 มม. และแผ่นสะท้อนความร้อน

## 6. ประตูและหน้าต่าง

- โครงประตู: ไม้อัด 12 + XPS 25 + Alu 0.3; ขอบปิดด้วย aluminum U-profile
- กระจก: tempered 6 มม. 300×400, ยึดด้วย silicone ทนร้อน + frame inox
- กระจกชั้นเดียว loss ~24 W ที่ 60 °C; เพิ่มฝาปิดฉนวนแม่เหล็กสำหรับอบปูนนาน ๆ (optional)
- Gasket: silicone sponge 10×3 รอบช่องเปิด, ทน 200 °C
- Hinge: inox 3 ตัว + backing plate 2 มม.
- Latch: toggle clamp ปรับแรงกดได้ 1 ตัว + safety catch
- ประตูเปิดซ้าย 120°; ใส่ stopper กันกระแทก

## 7. ช่องระบายและ servo

- Inlet Ø50 ล่างซ้าย พร้อม filter ฟองน้ำ + ตะแกรง
- Outlet Ø50 บนขวา + พัดลม 60 มม. + flap
- Servo MG90S (metal gear) ขับ flap ผ่าน linkage; ปิดสนิทด้วย silicone lip
- โหมดปูน: flap เปิดตลอดรอบ (90°), พัดลมระบายดูดออก 60 %
- โหมดเรซิ่น: flap ปิด; เปิดอัตโนมัติเมื่ออุณหภูมิเกิน target + 3 K
  และเปิดระหว่าง cool-down/DONE จนต่ำกว่า 42 °C
- ตำแหน่ง servo ปรับได้ใน `config.h` (`SERVO_CLOSED_US` / `SERVO_OPEN_US`) เผื่อ tolerance ทางกล

## 8. เซ็นเซอร์

| Sensor | ตำแหน่ง | Pin | หน้าที่ |
|---|---|---|---|
| DS18B20 #1 | กลางห้องอบ, radiation shield | GPIO4 | ควบคุม PID |
| DS18B20 #2 | plenum เหนือ heater 50 มม. | GPIO32 | limit / overtemp |
| DS18B20 #3 | ภายนอก/กล่องไฟ (optional) | GPIO33 | ambient / diagnostics |
| SHT31 | กลางห้องอบ, shield | I2C 0x44 | RH + temp สำรอง |
| Door switch | ขอบประตู | GPIO34 | interlock |
| Thermal fuse | plenum | อนุกรม L | hardware cutoff |
| Bimetal | plenum | อนุกรม L | hardware cutoff |

- DS18B20 ใช้ 3 bus แยก (ไม่พึ่ง ROM address) → ปลอดภัยกว่าและ debug ง่าย
- สาย sensor ใช้สาย shielded 3-core, shield ต่อ GND ฝั่ง PCB เท่านั้น
- SHT31 ห้ามโดนน้ำ/เรซิ่นโดยตรง; ใส่ filter PTFE

## 9. ระบบไฟฟ้า

### ฝั่ง mains (ในกล่องโลหะ)

```
L ── IEC inlet ── switch ── fuse 3.15A ──┬── SSR ── bimetal 70 ── thermal fuse 77 ── PTC ── N
                                          │
                                          └── 12V PSU ──► PCB
N ────────────────────────────────────────┴───────────────────────────────────────────────
E ── earth stud ──► chassis, heater body, PSU case, SSR heatsink, door (bonding wire)
```

- สาย L/N 1.5 mm², earth 1.5 mm² เขียว-เหลือง
- SSR 25 A บน heatsink, paste thermal, ห่างผนัง 20 มม.
- ฟิวส์ 3.15 A slow-blow (heater 1.36 A + PSU 0.5 A)
- กล่อง 300×220×120 metal, พาร์ทิชันกลาง, cable gland PG9/PG11
- ช่องระบายอากาศกล่องไฟมี filter + หงายลง
- ติดป้าย "220V — Do not open" ภายนอก

### ฝั่ง SELV

| Rail | แหล่ง | ใช้ |
|---|---|---|
| 12 V | PSU 12 V 5 A | พัดลม 120/60, เข้า buck |
| 5 V | buck 3 A บน PCB | ESP32 VIN, servo, SSR driver, buzzer |
| 3.3 V | ESP32 AMS1117 | DS18B20, SHT31, OLED, encoder pullup |

- ฟิวส์ PTC 3 A (Bourns MF-RG300) บน PCB สำหรับ 12 V
- TVS P6KE16A (DO-15) ที่ input 12 V, reverse polarity diode SS34
- Bulk cap 470 µF ที่ 5 V และ 12 V
- บอร์ด SELV + ESP32 อยู่ในกล่อง **ABS 200×120×75** แยกจากกล่องไฟ
  (ถ้าใช้กล่องโลหะปิดสนิท WiFi จะอ่อนมาก ต้องเจาะช่องเสาอากาศ/ใช้กล่องพลาสติก)
- กล่องไฟ 220 V เป็นโลหะลงดินเท่านั้น; ห้ามเอาบอร์ด SELV ใส่กล่องเดียวกับ mains

## 10. State machine (firmware)

```
BOOT → SELFTEST → IDLE ⇄ RUNNING → DONE
                    │         │
                    │         ├─ door open → PAUSED_DOOR → (close) RUNNING
                    │         └─ fault → FAULT (latch)
                    └─ start profile
FAULT → (user reset, temp < 45°C) → IDLE
```

### Fault codes

| Code | สาเหตุ | การทำงาน |
|---|---|---|
| E01 | DS18B20 chamber หลุด/ค่า NaN | heater off, fan on, vent open |
| E02 | DS18B20 limit หลุด | heater off |
| E03 | chamber > 70 °C | heater off, vent open, buzzer |
| E04 | limit > 72 °C | heater off, vent open, buzzer |
| E05 | ประตูเปิด > 10 นาทีขณะ RUN/PAUSE | abort, heater off |
| E06 | 30 นาทีแรก duty EMA > 30 % แต่ ΔT < 2 K | heater off, ตรวจ heater/SSR/fan |
| E07 | output 0 แต่ temp เพิ่ม > 5 K เหนือ setpoint | สงสัย SSR stuck, heater off |
| E08 | duty > 95% นาน 2 ชม. | ตรวจฉนวน/ประตู/ฮีตเตอร์ |
| E09 | SHT31 ไม่ตอบ (ไม่ fatal) | ใช้ DS18B20 ต่อ, เตือน |

## 11. Pin map (ESP32 DevKit V1 30-pin)

| GPIO | ต่อกับ | หมายเหตุ |
|---|---|---|
| 4 | DS18B20 chamber | 4.7k pull-up 3.3V |
| 32 | DS18B20 limit | 4.7k pull-up |
| 33 | DS18B20 ambient | 4.7k pull-up |
| 21 | SDA (SHT31, OLED) | 4.7k pull-up |
| 22 | SCL | 4.7k pull-up |
| 25 | SSR driver (Q1) | active HIGH, 10k pulldown |
| 26 | Circulation fan (Q2) | PWM, 10k pulldown |
| 27 | Vent fan (Q3) | PWM, 10k pulldown |
| 13 | Servo vent flap | 50 Hz, 0.5–2.4 ms (ค่าเริ่มต้น) |
| 16 | Buzzer (Q4) | active HIGH |
| 17 | Encoder A | 10k pull-up |
| 18 | Encoder B | 10k pull-up |
| 19 | Encoder SW | 10k pull-up |
| 34 | Door switch | input only, external 10k pull-up, LOW = closed |
| 23 | Spare | ไม่ได้ต่อบน PCB |
| 35 | Spare (input only) | ไม่ได้ต่อบน PCB |
| 36/39 | Spare (input only) | ไม่ได้ต่อบน PCB |

**หลีกเลี่ยง:** GPIO0, 2, 5, 12, 15 (strapping/boot), GPIO1/3 (UART), GPIO6–11 (flash)

## 12. การคำนวณความร้อน

### Heat loss

```
U_wall = 1 / (R_si + R_ply + R_xps + R_se)
       = 1 / (0.12 + 0.012/0.13 + 0.025/0.029 + 0.04)
       = 1 / (0.12 + 0.092 + 0.862 + 0.04)
       = 0.90 W/m²K

A = 2(0.549×0.549) + 4(0.549×0.699) = 2.14 m²
UA = 0.90 × 2.14 = 1.93 W/K
เผื่อ thermal bridge/ประตู/กระจก ×1.45 → 2.80 W/K
```

| สภาวะ | ΔT | Loss |
|---|---|---|
| 40 °C / 30 °C ambient | 10 K | 28 W |
| 60 °C / 30 °C | 30 K | 84 W |
| 60 °C / 35 °C | 25 K | 70 W |
| 60 °C + กระจก/รั่ว | — | ~100 W |

### Heat-up

```
C ≈ 30 kJ/K (plywood 15 kg, XPS 1.5 kg, Alu 4 kg, frame 3 kg, air)
τ = C / UA = 30,000 / 2.8 ≈ 10,700 s ≈ 3.0 h
T(t) = 30 + (300/2.8)(1 − e^(−t/τ))
t(60°C) = τ ln(300/(300−30×2.8)) ≈ 1.0 h (ideal)
t(40°C) = τ ln(300/(300−10×2.8)) ≈ 0.3 h (ideal)
```

> ค่าจริงรวมการรั่ว/กระจก/มวลชิ้นงานจะช้ากว่า: ประมาณ 1.2–1.3 h ที่ 60 °C
> และ ~0.45 h ที่ 40 °C (สอดคล้องกับ 70–80 นาทีใน README)

> ตัวเลขจริงจะต่างตามการอัดแน่นของฉนวน/ประตู; วัดจริงใน commissioning
> หากช้ากว่า 90 นาที ที่ 60 °C ให้ตรวจรอยรั่ว/ฉนวนก่อนเพิ่มกำลัง heater

### Air changes

พัดลม 120 มม. ~50 m³/h ใน plenum → 450 ACH (air changes/hour) ในห้อง 0.11 m³
เพียงพอสำหรับ uniformity; ไม่ใช่การระบายออก (vent แยก)

## 13. Failure modes และการป้องกัน

| Failure | ผล | การป้องกัน |
|---|---|---|
| SSR short | heater on ตลอด | bimetal 70 + fuse 77 + E07 |
| SSR open | ไม่ร้อน | E06 (no rise) |
| Fan ตาย | hot spot, heater overheat | limit sensor + bimetal + E06 |
| Sensor หลุด | ควบคุมไม่ได้ | E01/E02, heater off |
| ประตูเปิด | ความร้อนหนี | E05 pause/abort |
| ไฟดับ | timer หยุด | ไม่ resume อัตโนมัติ; ตรวจงานแล้วเริ่มรอบใหม่ (ปลอดภัยกว่า) |
| น้ำหก | short | drip tray + RCD + IP54 |
| XPS ร้อนเกิน | หลอม/ fumes | Alu liner + limit 70 + fuse 77 |
| Servo ค้าง | vent ผิดโหมด | metal-gear servo + linkage ถอดได้ + ทดสอบ flap ทุก commissioning; ถ้า servo ค้างให้หยุดรอบแล้วจัด flap ด้วยมือ |
| ชั้นวาง overload | ถาดแอ่น/ชิ้นงานตก | ≤5 กก./ชั้น, กระจายน้ำหนัก, ตรวจรางรับ |
| ถาดปิดลม | ความร้อนไม่สม่ำเสมอ | ช่องเปิดตะแกรง ≥30%, ห้ามปิดรู >70% |
| WiFi ล่ม | ไม่กระทบ | control loop local |

## 14. ทำไมไม่ใช้ Raspberry Pi เป็นตัวควบคุมหลัก

ดู `docs/01-requirements.md` §3 — สรุป: ต้นทุน, real-time, boot, ความน่าเชื่อถือ
Raspberry Pi เป็น optional สำหรับกล้อง/time-lapse/dashboard เท่านั้น

## 15. โครงสร้างซอฟต์แวร์

โค้ดจริงอยู่ที่ `firmware/CureBox100/` (PlatformIO):

```
src/main.cpp       setup/loop, watchdog, NVS save
src/config.h       pins, profiles, safety constants
src/settings.h/cpp NVS: WiFi, PID, calibration offsets, runtime
src/sensors.h/cpp  DS18B20 x3 (3 buses) + SHT31
src/control.h/cpp  state machine, PID, SSR window, fan/vent/servo, buzzer, log
src/ui.h/cpp       OLED 128x64 + encoder
src/webui.h/cpp    WiFi AP+STA, dashboard, REST API, OTA
```

- loop ทำงาน non-blocking ด้วย millis()
- DS18B20 conversion แบบ async (request → รอ 800 ms → read)
- Web/OTA ทำงานใน loop เดียวกัน; งานหนัก (JSON) ทำใน handler
- NVS เก็บ WiFi/PID/offset/ชั่วโมงใช้งาน; factory reset = กด encoder ค้าง 5 วิตอน boot
- Watchdog: task WDT 30 วิ; reset ทุก loop
- รายละเอียดเพิ่มเติม: `docs/08-firmware.md` และ `firmware/CureBox100/README.md`
