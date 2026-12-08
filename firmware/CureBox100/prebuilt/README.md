# Prebuilt firmware — CureBox 100 v1.0.0

ไฟล์ในโฟลเดอร์นี้สร้างจากซอร์สใน `../src` ด้วย

- PlatformIO Core 6.2.0
- `espressif32@6.9.0` (Arduino-ESP32 2.0.17)
- บอร์ด `esp32dev`, flash 4 MB, partition `min_spiffs.csv`

| ไฟล์ | ใช้ทำอะไร |
|---|---|
| `CureBox100-1.0.0-esp32dev.bin` | **Factory image** รวม bootloader + partition table + boot_app0 + app — flash ที่ offset `0x0` |
| `firmware-app.bin` | Application อย่างเดียว — ใช้ OTA หรืออัปโหลดด้วย PlatformIO |
| `SHA256SUMS.txt` | ค่า SHA-256 สำหรับตรวจไฟล์ |

> ⚠️ Factory image มีช่องว่างระหว่าง partition ถูกเติมด้วย `0xFF`
> ดังนั้นการ flash ที่ `0x0` จะ **ล้าง NVS** (WiFi, PID, calibration, ชั่วโมงใช้งาน)
> กลับเป็นค่าเริ่มต้น ถ้าไม่ต้องการล้าง ให้ใช้ OTA หรือ flash เฉพาะ `firmware-app.bin`

## 1. Flash ครั้งแรกผ่าน USB

ติดตั้ง esptool (มากับ PlatformIO หรือ `pip install esptool`) แล้วรัน
โดยเปลี่ยน `COM5` เป็นพอร์ตจริง:

```bash
esptool.py --chip esp32 --port COM5 --baud 921600 \
  write_flash 0x0 CureBox100-1.0.0-esp32dev.bin
```

หรือใช้ `python -m esptool` แทน `esptool.py` ก็ได้

หลัง flash: เปิด serial 115200 จะเห็น `[cfg]` / `[wifi]`; ถ้ายังไม่มี WiFi ที่บันทึกไว้
บอร์ดจะเปิด AP `CureBox100` / `curebox123`

## 2. อัปเดตผ่าน OTA

ใช้ `firmware-app.bin` กับ `espota.py` (มากับ Arduino/PlatformIO):

```bash
espota.py -i curebox.local -p 3232 -a curebox100 -f firmware-app.bin
```

หรือใช้ Arduino IDE → Tools → Port → network port `curebox.local`
แล้วอัปโหลด sketch ปกติ

## 3. ตรวจไฟล์

Windows:

```powershell
Get-FileHash .\CureBox100-1.0.0-esp32dev.bin -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

Linux/macOS:

```bash
sha256sum -c SHA256SUMS.txt
```

## 4. ถ้าต้องการ build เอง

```bash
cd ..
pio run
```

ดูรายละเอียดใน `../README.md` และ `../../docs/08-firmware.md`

> Firmware นี้ไม่มี credential WiFi ฝังอยู่ — ตั้งผ่านหน้าเว็บ Settings
> หรือแก้ `settings` หลัง boot ครั้งแรก
