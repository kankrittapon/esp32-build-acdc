# 08 — Firmware และระบบควบคุม

Firmware จริง: [`../firmware/CureBox100/`](../firmware/CureBox100/) —
PlatformIO + Arduino core 2.0.x, ESP32 DevKit V1 30-pin

---

## 1. เป้าหมายการออกแบบ

| เป้าหมาย | วิธี |
|---|---|
| ควบคุมอุณหภูมิเสถียร | PID 1 Hz + SSR time-proportioning 2 s |
| ปลอดภัยเมื่อเซ็นเซอร์/SSR ผิด | state machine ตัด heater ทันที, fault latch |
| ใช้ได้โดยไม่ต้องมี WiFi | control loop + OLED/encoder ทำงาน local |
| ตรวจย้อนหลังได้ | event log 20 รายการ + runtime counter ใน NVS |
| อัปเดตระยะไกล | ArduinoOTA + web dashboard |
| ไม่ drift กับ PCB | pin map/net table เดียวกับ `hardware/pcb/` |

---

## 2. โครงสร้างโค้ด

```
firmware/CureBox100/
├── platformio.ini
└── src/
    ├── main.cpp       setup/loop, factory reset, watchdog, NVS save
    ├── config.h       pins, profiles, safety constants
    ├── settings.h/cpp NVS namespace "curebox"
    ├── sensors.h/cpp  DS18B20 x3 + SHT31
    ├── control.h/cpp  state machine, PID, outputs, event log
    ├── ui.h/cpp       SSD1306 + EC11
    └── webui.h/cpp    WiFi AP+STA, REST, dashboard, OTA
```

Loop หลัก:

```cpp
sensorsLoop();   // non-blocking DS18B20 conversion + SHT31
controlLoop();   // state machine, PID, SSR, fans, servo, buzzer
uiLoop();        // encoder/button + OLED 5 Hz
webuiLoop();     // HTTP + OTA
esp_task_wdt_reset();
```

---

## 3. Pin map (ตรงกับ PCB)

| GPIO | หน้าที่ | ขั้วต่อ | หมายเหตุ |
|---|---|---|---|
| 4 | DS18B20 chamber | J9.2 | 4.7k ไป 3V3 |
| 32 | DS18B20 limit (plenum) | J10.2 | 4.7k |
| 33 | DS18B20 ambient | J11.2 | 4.7k |
| 21 | SDA (SHT31/OLED/AUX) | J6.3 J8.3 J14.3 | 4.7k |
| 22 | SCL | J6.4 J8.4 J14.4 | 4.7k |
| 25 | SSR driver Q1 | J2.2 | active HIGH |
| 26 | Circulation fan Q2 | J3.2 | PWM 25 kHz |
| 27 | Vent fan Q3 | J4.2 | PWM 25 kHz |
| 13 | Servo flap | J5.2 | 50 Hz, 0.5–2.4 ms |
| 16 | Buzzer Q4 | BZ1 | active HIGH |
| 17 | Encoder A | J7.1 | 10k pull-up |
| 18 | Encoder B | J7.2 | 10k pull-up |
| 19 | Encoder SW | J7.3 | 10k pull-up |
| 34 | Door switch | J12.1 | input only, LOW = closed |

> GPIO34 เป็น input-only และไม่มี internal pull-up; บอร์ดมี R17 10k
> ไป 3V3 ให้แล้ว สวิตช์ประตูต้องเป็นแบบ **NC ต่อ GND** (ปิดประตู = LOW)

---

## 4. โปรไฟล์

แก้ที่ `config.h` → `PROFILES[]`

| Field | ความหมาย |
|---|---|
| `targetC` | อุณหภูมิเป้าหมาย |
| `holdSec` | เวลาถึงเป้าหมาย (ไม่รวมช่วง ramp) |
| `ventOpen` | เปิด flap ตลอดรอบหรือไม่ |
| `fanPct` | ความเร็วพัดลมหมุนเวียน 0–100 |
| `rampKPerMin` | เพดานการเพิ่ม setpoint (K/min) |

ค่าเริ่มต้น:

```cpp
{"PLASTER 40C", 40.0f, 8*3600,  true,  60, 0.5f}
{"RESIN 55C",   55.0f, 4*3600,  false, 35, 1.0f}
{"RESIN 60C",   60.0f, 2*3600,  false, 35, 1.0f}
```

- Setpoint เริ่มที่อุณหภูมิห้อง แล้ว ramp ขึ้นตาม `rampKPerMin`
- ผู้ใช้ trim ได้ ±5 K ระหว่าง RUN (encoder/เว็บ)
- Vent เปิดอัตโนมัติถ้าอุณหภูมิเกิน target + 3 K แม้โปรไฟล์จะปิด flap

---

## 5. State machine

```
BOOT ──selftest──► IDLE ──start──► RUNNING ──hold done──► DONE
                     ▲               │  ▲                  │
                     │               │  └─door closed──┐   │ <42 °C / ack
                     │               └─door open──► PAUSED_DOOR
                     │                                   │ >10 min
                     └──────── reset ────── FAULT ◄───────┘
```

| State | Heater | Fan | Vent | หมายเหตุ |
|---|---|---|---|---|
| BOOT | off | off | closed | รอ sensor read แรก ≤ 12 s |
| IDLE | off | off | closed | เลือกโปรไฟล์ |
| RUNNING | PID | profile | profile/auto | hold timer เดินเมื่อ ±2 K |
| PAUSED_DOOR | off | 60 % | open | hold หยุด, >10 min → E05 |
| DONE | off | 40 % | open | จน < 42 °C, กด ack หรือครบ 30 min |
| FAULT | off | 100 % | open | latch, buzzer ทุก 15 s |

### Hold timer

นับเฉพาะเมื่อ:

```
setpoint ≥ target − 0.01 K
และ chamber ≥ target − 2 K
```

ดังนั้นถ้าอุณหภูมิตก (ประตูเปิด/ความร้อนไม่พอ) เวลาจะหยุดนับ ไม่ตัดจบ prematurely

---

## 6. PID และ SSR

- Sample time 1 s; output 0–100 %
- `Kp = 8`, `Ki = 0.04`, `Kd = 0` (ค่าเริ่มต้น; จูนได้ทางเว็บ)
- Derivative on measurement (ลด spike เมื่อ setpoint เปลี่ยน)
- Anti-windup: หยุด integrate เมื่อ output อิ่มตัวข้างเดียวกัน
- Integral clamp 0–100
- SSR ใช้ **time-proportioning window 2 s**:
  `onTime = duty × 2000 ms`; เปิดที่ต้น window, ปิดเมื่อครบ onTime
- ที่ duty 100 % ฮีตเตอร์ติดต่อเนื่อง; ที่ 0 % ปิดสนิท

> ระบบมีความจุความร้อนสูง (τ ≈ 3 h) จึงใช้ PI เป็นหลัก; `Kd` ใส่ไว้
> สำหรับจูนละเอียด แต่ค่าปกติ 0 ก็เพียงพอ

---

## 7. เซ็นเซอร์

### 7.1 DS18B20

- 3 บัสแยก (OneWire 3 อินสแตนซ์) — ไม่ต้องพึ่ง ROM address
- 12-bit resolution, request → รอ 800 ms → read (non-blocking)
- อ่านทุก ~2.8 s
- ค่าใช้ได้: −40…100 °C; ถ้า −127/NaN = หลุด
- ถือว่า "ok" ถ้าอ่านสำเร็จภายใน 15 s ล่าสุด
- Fault E01/E02 เมื่อขาดต่อเนื่อง > 5 s ขณะ RUN (ตรวจพบจริง ~5–8 s ตามรอบอ่าน)

### 7.2 SHT31

- I2C 0x44 (fallback 0x45), 100 kHz
- อ่านทุก 2 s; ใช้แสดง RH และ temp สำรอง
- ไม่ fatal: ขาด → warning E09, ใช้ DS18B20 ควบคุมต่อ

### 7.3 Calibration

- offset ต่อเซ็นเซอร์ใน NVS (`off1/off2/off3`)
- ตั้งผ่าน `/api/cal` หรือหน้า Settings
- วิธี calibrate: ice bath 0 °C / boiling 100 °C (ดู `06-testing.md`)

---

## 8. UI (OLED + encoder)

- SSD1306 128×64, I2C 0x3C (fallback 0x3D)
- หน้า MAIN แสดง state, temp ตัวใหญ่, setpoint, duty, hold, limit, RH, door
- หน้า INFO แสดง IP/AP, สถานะ sensor, ชั่วโมงใช้งาน
- Encoder quadrature state table + detent ÷4
- ปุ่ม debounce 30 ms; click < 600 ms; long 1.2 s; very long 3 s
- Thai ไม่แสดงบน OLED (font default) — ใช้ภาษาอังกฤษ

---

## 9. Web UI / REST API

- WiFi mode `AP_STA`:
  - พยายามต่อ STA 8 s; ถ้าไม่สำเร็จยังเปิด AP `CureBox100`
  - AP password `curebox123` (แก้ใน `config.h`)
- mDNS `curebox.local`
- Dashboard หน้าเดียว (HTML/CSS/JS ฝังใน PROGMEM, ไม่ใช้ CDN)
- อัปเดตทุก 2 s ด้วย fetch `/api/status`
- Event log 20 รายการจาก `/api/events`

API ทั้งหมดอยู่ใน `webui.cpp`; สรุป:

| Path | Method | งาน |
|---|---|---|
| `/api/status` | GET | JSON สถานะ |
| `/api/events` | GET | log text |
| `/api/start?profile=N` | POST | เริ่ม |
| `/api/stop` | POST | abort |
| `/api/reset` | POST | reset fault |
| `/api/ack` | POST | รับทราบ DONE |
| `/api/trim?value=K` | POST | trim ±5 |
| `/api/config` | POST | WiFi + reboot |
| `/api/pid` | POST | PID |
| `/api/cal` | POST | offset |

> ไม่มี authentication; ใช้เฉพาะ LAN ที่เชื่อถือได้

---

## 10. NVS

Namespace `curebox`:

| Key | ชนิด | ค่า |
|---|---|---|
| `ssid`, `pass` | string | WiFi |
| `kp`, `ki`, `kd` | float | PID |
| `off1..off3` | float | calibration |
| `minutes` | ulong | ชั่วโมงสะสม (นาที) |

- โหลดตอน boot; บันทึกเมื่อตั้งค่าผ่านเว็บ และทุก 1 ชม. สำหรับ runtime
- Factory reset: กด encoder ค้าง 5 s ตอนจ่ายไฟ → ล้าง NVS ทั้งหมด

---

## 11. Safety / fault

| Code | เงื่อนไข | Detection |
|---|---|---|
| E01 | chamber ขาด > 5 s (รวมรอบอ่าน ~5–8 s) | `chamberOk == false` |
| E02 | limit ขาด > 5 s (รวมรอบอ่าน ~5–8 s) | `limitOk == false` |
| E03 | chamber > 70 °C | ทุก loop |
| E04 | limit > 72 °C | ทุก loop |
| E05 | door open > 10 min | timer |
| E06 | 30 min, duty EMA > 30 %, ΔT < 2 K | หลัง start |
| E07 | duty < 1 % 10 min แต่ temp > target+5 | หลังถึงเป้า |
| E08 | duty EMA > 95 % 2 h | warning |
| E09 | SHT31 หาย | warning |

การตอบสนอง: `raiseFault()` → heater off ทันที, fan 100 %, vent เปิด,
buzzer 5 beeps, latch จนกว่าจะ reset (ต้อง < 45 °C + sensor OK + ประตูปิด)

> Hardware safety chain (bimetal 70 °C + thermal fuse 77 °C + ฟิวส์ 3.15 A)
> ทำงานอิสระจาก firmware — firmware เป็นชั้นที่สอง ไม่ใช่ชั้นเดียว

---

## 12. Build / flash / test

```bash
cd firmware/CureBox100
pio run
pio run -t upload
pio device monitor
```

> ถ้า path ของโปรเจกต์มีอักษรไทย/อักขระพิเศษ แล้ว build error ให้คัดลอกโฟลเดอร์
> ไป path ASCII ก่อน (เช่น `C:\curebox-fw`) หรือใช้ prebuilt ใน `prebuilt/`

- Arduino core 2.0.x (platform espressif32 6.9.0) — `ledcSetup()` API
- Partition `min_spiffs.csv` (พอสำหรับ OTA)
- Library versions ใน `platformio.ini`
- **Build verified:** PlatformIO Core 6.2.0 / espressif32 6.9.0 (Arduino-ESP32
  2.0.17) — RAM 15.9 % (52,024 B), Flash 44.7 % (878,069 B), `firmware.bin` ≈ 864 KB
- **Prebuilt:** `firmware/CureBox100/prebuilt/` มี factory image (flash offset `0x0`)
  และ app image สำหรับ OTA พร้อม `SHA256SUMS.txt`

### Test build

ก่อนทดสอบ safety ให้แก้ค่าชั่วคราวใน `config.h`:

| Constant | ปกติ | test |
|---|---|---|
| `TEMP_MAX_CHAMBER` | 70 | 45 |
| `TEMP_MAX_LIMIT` | 72 | 46 |
| `DOOR_MAX_OPEN_MS` | 10 min | 30 s |
| `HEAT_RISE_CHECK_MS` | 30 min | 3 min |
| `SSR_STUCK_WINDOW_MS` | 10 min | 60 s |

หลังทดสอบ **flash production build กลับ** และตรวจ version ใน `/api/status`

---

## 13. Serial log ตัวอย่าง

```
==============================================
 CureBox 100 v1.0.0
 SELV controller - 12 V input only
==============================================
[cfg] loaded: ssid='home' kp=8.00 ki=0.040 kd=0.00
[sensor] SHT31 at 0x44
[wifi] STA 192.168.1.50  AP 192.168.4.1
[00:00] BOOT CureBox 100 v1.0.0
[00:00] Web UI http://192.168.1.50/  AP http://192.168.4.1/
[00:02] SELFTEST ok: chamber 30.4C limit 30.1C
[00:02] READY
[00:14] Door closed
[00:20] START PLASTER target 40C hold 8.0h
[01:05] PAUSED: door open
[01:06] RESUME: door closed
[08:20] DONE PLASTER - cooling
[08:45] Cool-down complete - IDLE
```

---

## 14. ข้อจำกัด / งานต่อยอด

- ไม่มี RTC/NTP → log เป็น uptime; เพิ่ม NTP ได้ถ้าต่อ WiFi
- ไม่ resume หลังไฟดับ (ตั้งใจให้ปลอดภัย)
- ไม่มี authentication (LAN only)
- PID ค่าเดียวใช้ทั้ง 40/55/60 °C; ถ้าต้องการละเอียดทำ gain scheduling
- ยังไม่มีการบันทึกกราฟลง SD/Flash; เพิ่ม LittleFS ได้
- ภาษาไทยบน OLED ต้องเพิ่มฟอนต์ bitmap
- รองรับ 3 โปรไฟล์คงที่; เพิ่ม custom profile ผ่าน NVS/เว็บได้ในอนาคต
