# CureBox 100 — Firmware (ESP32)

Firmware จริงสำหรับตู้อบ CureBox 100 ควบคุมด้วย ESP32 DevKit V1 30-pin
ทำงานร่วมกับ PCB `CureBox100` (140 × 100 mm) และ pin map ใน
`docs/03-design.md` §11

> **Safety first:** บอร์ดนี้เป็นฝั่ง SELV 12 V เท่านั้น ห้ามต่อ 220 V เข้า PCB
> ไฟบ้าน/SSR/ฮีตเตอร์/ฟิวส์ ต้องอยู่ในกล่องโลหะแยกที่มีสายดิน ตาม
> `docs/04-safety.md`

---

## 1. สิ่งที่ firmware ทำ

| งาน | รายละเอียด |
|---|---|
| PID + time-proportioning | ควบคุม SSR 300 W รอบละ 2 s, PID 1 Hz, ramp setpoint |
| โปรไฟล์ | Plaster 40 °C / 8 h / vent เปิด, Resin 55 °C / 4 h, Resin 60 °C / 2 h |
| Safety state machine | E01–E09, ตัด heater ทันที, latch fault, ยืนยัน reset |
| เซ็นเซอร์ | DS18B20 3 บัส (chamber / limit / ambient) + SHT31 (RH) |
| UI | OLED 128×64 + encoder หมุน/กด/กดค้าง |
| Web UI | dashboard, start/stop/reset, trim ±5 K, event log, ตั้ง WiFi/PID/calibration |
| OTA | ArduinoOTA hostname `curebox.local` |
| NVS | เก็บ WiFi, PID, calibration offset, ชั่วโมงการใช้งาน |
| Watchdog | task watchdog 30 s → reboot ถ้า loop ค้าง |

---

## 2. ฮาร์ดแวร์ขั้นต่ำสำหรับ bench test

- ESP32 DevKit V1 30-pin + สาย USB data
- PCB CureBox100 (หรือ breadboard ตาม pin map)
- DS18B20 3 ตัว + R 4.7k 3 ตัว (ถ้าไม่ต่อ limit/ambient จะขึ้น fault E02)
- SHT31 (ไม่บังคับ — ถ้าไม่มีจะเตือน E09)
- OLED SSD1306 128×64 I2C 0x3C
- encoder EC11 (A/B/SW)
- สวิตช์ประตูแบบ NC ต่อ GND (หรือใช้ jumper จำลอง)
- SSR + หลอดไฟ/ฮีตเตอร์ทดสอบ **ผ่านกล่องไฟที่มีสายดิน**
- พัดลม 12 V 2 ตัว + servo (ทดสอบปลายทาง)

> ก่อนจ่ายไฟจริง ให้ทำ checklist ใน `docs/04-safety.md` และ `docs/06-testing.md`
> ให้ครบก่อน

---

## 3. Build และ flash

ติดตั้ง [PlatformIO](https://platformio.org/) (VS Code extension หรือ Core CLI)

```bash
cd firmware/CureBox100
pio run                 # compile
pio run -t upload       # flash ผ่าน USB
pio device monitor      # serial 115200
```

Library จะถูกติดตั้งอัตโนมัติตาม `platformio.ini`:

| Library | เวอร์ชัน |
|---|---|
| OneWire | ^2.3.8 |
| DallasTemperature | ^3.11.0 |
| Adafruit SHT31 | ^2.2.2 |
| Adafruit SSD1306 | ^2.5.9 |
| Adafruit GFX | ^1.11.9 |
| ArduinoJson | ^6.21.5 |

**Target:** Arduino core 2.0.x (platform espressif32 6.9.0) เพราะโค้ดใช้
`ledcSetup()` / `ledcAttachPin()`; ถ้าอัปเป็น core 3.x ต้องแก้เป็น `ledcAttach()`

> **ตรวจสอบแล้ว:** build ผ่านด้วย PlatformIO Core 6.2.0 + espressif32 6.9.0
> (Arduino-ESP32 2.0.17) — RAM 15.9 % (52,024 / 327,680 B),
> Flash 44.7 % (878,069 / 1,966,080 B), `firmware.bin` ≈ 864 KB

### ไม่อยาก build เอง

มีไฟล์พร้อมแฟลชใน [`prebuilt/`](prebuilt/README.md):

- `prebuilt/CureBox100-1.0.0-esp32dev.bin` — factory image (flash ที่ `0x0`)
- `prebuilt/firmware-app.bin` — app อย่างเดียวสำหรับ OTA
- `prebuilt/SHA256SUMS.txt` — ตรวจไฟล์ก่อนแฟลช

### กรณีไม่มี PlatformIO

ใช้ Arduino IDE 2.x: ตั้งบอร์ด **ESP32 Dev Module**, flash size 4 MB,
partition **Minimal SPIFFS (1.9 MB APP)**, ติดตั้ง library ข้างต้น แล้วเปิด
`src/main.cpp` (คัดลอกไฟล์ `.h/.cpp` ทั้งหมดไว้โฟลเดอร์เดียวกัน)

---

## 4. First boot

1. ต่อ USB เข้า PCB (ยังไม่ต่อ 12 V / ยังไม่ต่อ SSR) — ดู serial
2. บอร์ดจะพยายามต่อ WiFi ที่บันทึกไว้ 8 วินาที ถ้าไม่มีจะเปิด AP:
   - SSID: `CureBox100`
   - Password: `curebox123`
   - เปิด `http://192.168.4.1/`
3. ไปที่ **Settings → Wi-Fi** ใส่ SSID/รหัสบ้าน แล้วกด Save → บอร์ด reboot
4. ถ้าเชื่อม router สำเร็จ เปิด `http://curebox.local/` หรือ IP ที่แสดงบน OLED
5. ตั้งค่า PID/calibration ในหน้า Settings (ค่าเริ่มต้นใช้ได้ก่อน)
6. ถ้าต้องการล้างค่าทั้งหมด: กด encoder ค้างไว้ 5 วินาที **ตอนจ่ายไฟ**

> เปลี่ยนรหัส AP/OTA ใน `src/config.h` (`WIFI_AP_PASS`, `OTA_PASSWORD`)
> ก่อนติดตั้งถาวร

---

## 5. การใช้งานบนตัวเครื่อง

### ปุ่มเดียว + encoder

| สถานะ | หมุน | กดสั้น | กดค้าง 1.2 s | กดค้าง 3 s |
|---|---|---|---|---|
| IDLE | เลือกโปรไฟล์ | เริ่มอบ | หน้า INFO | — |
| RUN / PAUSE | trim ±0.5 K | สลับหน้า | — | ยกเลิก (abort) |
| DONE | — | รับทราบ → IDLE | INFO | — |
| FAULT | — | reset (ถ้า < 45 °C) | INFO | — |

- หน้า INFO แสดง IP, AP IP, สถานะ DS18B20/SHT31, ประตู, ชั่วโมงใช้งาน
- ปุ่มค้าง 3 s ขณะ RUN = abort; heater off ทันที (ถ้าร้อน > 45 °C จะเข้า DONE เพื่อเป่าพัดลมต่อ)

### โปรไฟล์

| โปรไฟล์ | Target | Hold | Vent | Fan |
|---|---|---|---|---|
| Plaster 40 | 40 °C | 8 h | เปิด | 60 % |
| Resin 55 | 55 °C | 4 h | ปิด (เปิดอัตโนมัติถ้าเกิน target +3 K) | 35 % |
| Resin 60 | 60 °C | 2 h | ปิด (เหมือนกัน) | 35 % |

- ตอน RUN หมุน encoder เพื่อ trim ได้ ±5 K จาก target ของโปรไฟล์
- hold timer จะนับเฉพาะเมื่ออุณหภูมิอยู่ภายใน −2 K ของ target
- จบ hold → DONE, heater off, พัดลม/vent เปิดระบายความร้อนจน < 42 °C หรือกดรับทราบ

---

## 6. Web UI / REST API

| Method | Path | Body / query | งาน |
|---|---|---|---|
| GET | `/` | — | dashboard |
| GET | `/api/status` | — | JSON สถานะทั้งหมด |
| GET | `/api/events` | — | event log 20 รายการล่าสุด |
| POST | `/api/start?profile=0` | `0/1/2` | เริ่มโปรไฟล์ |
| POST | `/api/stop` | — | abort |
| POST | `/api/reset` | — | reset fault |
| POST | `/api/ack` | — | รับทราบ DONE |
| POST | `/api/trim?value=0.5` | ±5 | ปรับ target ชั่วคราว |
| POST | `/api/config` | `{"ssid":"...","pass":"..."}` | บันทึก WiFi + reboot |
| POST | `/api/pid` | `{"kp":8,"ki":0.04,"kd":0}` | บันทึก PID |
| POST | `/api/cal` | `{"chamber":0,"limit":0,"ambient":0}` | offset calibration |

ตัวอย่าง:

```bash
curl -X POST "http://curebox.local/api/start?profile=1"
curl "http://curebox.local/api/status"
curl -X POST "http://curebox.local/api/trim?value=-0.5"
```

> API ไม่มี authentication — ใช้ใน LAN ที่เชื่อถือได้เท่านั้น
> ห้าม expose สู่ internet โดยตรง

---

## 7. State machine

```
BOOT ──selftest ok──► IDLE ──start──► RUNNING ──hold done──► DONE
                        ▲                 │  ▲                 │
                        │                 │  └─door closed──┐  │ <42 °C / ack
                        │                 └─door open──► PAUSED_DOOR
                        │                                    │ >10 min
                        └──────── reset ────── FAULT ◄───────┘
```

### Fault codes

| Code | ความหมาย | การทำงาน |
|---|---|---|
| E01 | DS18B20 chamber หลุด > 5 s | heater off, fan 100 %, vent เปิด |
| E02 | DS18B20 limit หลุด > 5 s | heater off |
| E03 | chamber > 70 °C | heater off, vent เปิด, buzzer |
| E04 | limit > 72 °C | heater off, vent เปิด, buzzer |
| E05 | ประตูเปิด > 10 นาทีขณะ RUN | abort |
| E06 | หลังเริ่ม 30 นาที duty EMA > 30 % แต่ ΔT < 2 K | ตรวจ heater/SSR/fan |
| E07 | duty 0 นาน 10 นาที แต่ temp > target + 5 K | สงสัย SSR stuck |
| E08 | duty > 95 % นาน 2 h (warning) | ตรวจฉนวน/ประตู |
| E09 | SHT31 ไม่ตอบ (warning) | ใช้ DS18B20 ต่อ |

Reset fault ได้เมื่อ: เซ็นเซอร์ทั้งสอง ok, ประตูปิด, chamber < 45 °C

---

## 8. PID tuning

ค่าเริ่มต้น: `Kp = 8`, `Ki = 0.04`, `Kd = 0`

ขั้นตอนแนะนำ:

1. อบด้วย Plaster 40 °C (ภาระความร้อนต่ำ) 1 รอบ
2. บันทึกกราฟ temp ทุก 1 นาที (web/Serial)
3. ถ้าถึง target ช้า → เพิ่ม `Kp` ทีละ 2
4. ถ้า overshoot > 2 K → ลด `Kp` หรือเพิ่ม `Kd` เล็กน้อย (2–5)
5. ถ้ามี steady-state error → เพิ่ม `Ki` ทีละ 0.01 (อย่าเกิน 0.1)
6. ถ้าแกว่งเป็นรอบช้า → ลด `Ki` ลง

ข้อจำกัด: heater 300 W + มวลความร้อน ~30 kJ/K ทำให้ระบบช้ามาก
(τ ≈ 3 h) การจูนที่ 40 °C อาจไม่เหมือน 60 °C — ควรทดสอบทั้งสองโหมด

---

## 9. Calibration เซ็นเซอร์

1. ใส่น้ำแข็ง + น้ำกลั่น (0 °C) จุ่ม DS18B20 chamber/limit/ambient พร้อมกัน
2. รอ 3 นาที อ่านค่าจาก `/api/status`
3. ตั้ง offset = 0 − ค่าที่อ่านได้ (เช่นอ่าน 0.6 → offset −0.6)
4. บันทึกผ่าน `/api/cal` หรือหน้า Settings
5. ตรวจซ้ำด้วยน้ำเดือด (100 °C ที่ระดับน้ำทะเล) — อย่าจุ่มสาย/หัวต่อ

SHT31 ไม่ต้อง calibrate; ใช้เทียบความชื้นเท่านั้น

---

## 10. OTA

- Hostname: `curebox.local`
- Password: `curebox100` (แก้ใน `config.h`)
- ใช้ Arduino IDE (Tools → Port → network) หรือ PlatformIO:

```bash
pio run -t upload --upload-port curebox.local
```

---

## 11. โครงสร้างโค้ด

```
firmware/CureBox100/
├── platformio.ini
├── prebuilt/          ไฟล์ .bin พร้อมแฟลช + SHA256
└── src/
    ├── main.cpp       setup/loop, watchdog, NVS save
    ├── config.h       pins, profiles, safety constants
    ├── settings.h/cpp NVS (WiFi, PID, offsets, runtime)
    ├── sensors.h/cpp  DS18B20 x3 + SHT31
    ├── control.h/cpp  state machine, PID, SSR, fan, vent, buzzer, event log
    ├── ui.h/cpp       OLED + encoder
    └── webui.h/cpp    WiFi, dashboard, REST API, OTA
```

---

## 12. Troubleshooting

| อาการ | ตรวจ |
|---|---|
| OLED ว่าง | I2C address 0x3C/0x3D, SDA=21 SCL=22, ไฟ 3.3 V |
| DS18B20 ขึ้น E01/E02 | pull-up 4.7k ไป 3V3, ขั้วต่อ J9/J10/J11, สายยาวเกิน 3 m |
| SHT31 ไม่เจอ | address 0x44/0x45, bus พร้อม OLED หรือไม่ |
| encoder หมุนกลับทาง | สลับ A/B หรือแก้ `encoderDelta()` เป็น `-d` |
| WiFi ไม่ต่อ | อยู่ในระยะ 2.4 GHz, รหัสถูก, กด reset แล้วเข้า AP |
| heater ไม่ทำงาน | SSR input 3–32 V, Q1, GPIO25, ฟิวส์, bimetal 70 °C |
| อุณหภูมิไม่ขึ้น | E06 → ตรวจ heater/SSR/fan/ฉนวน |
| อุณหภูมิเกินทั้งที่ duty 0 | E07 → SSR stuck: ตัดไฟทันที ตรวจ SSR |
| บอร์ด reboot วน | ดู serial, WiFi 8 s + watchdog, ไฟ 5 V พอ, สาย USB |
| build error เรื่อง path/encode | คัดลอกโฟลเดอร์ไป path ASCII แล้ว `pio run`; หรือใช้ prebuilt |

---

## 13. ข้อจำกัดที่รู้

- ไม่มี RTC; เวลาใน log เป็น uptime (นาที:วินาที) ไม่ใช่นาฬิกาจริง
- หลังไฟดับ timer ไม่ resume อัตโนมัติ (ต้องเริ่มใหม่ — ปลอดภัยกว่า)
- Web UI ไม่มี login; ใช้เฉพาะ LAN
- AP เปิดตลอด (fallback) — ปิดได้ใน `webuiBegin()` ถ้าไม่ต้องการ
- PID เป็น PI เป็นหลัก; `Kd` ใส่มาเพื่อจูนเพิ่มได้
- OLED แสดงภาษาอังกฤษ (font default ไม่มีThai)
