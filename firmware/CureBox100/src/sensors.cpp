#include "sensors.h"
#include "config.h"
#include "settings.h"

#include <Adafruit_SHT31.h>
#include <DallasTemperature.h>
#include <OneWire.h>
#include <Wire.h>
#include <math.h>

static OneWire owChamber(PIN_DS_CHAMBER);
static OneWire owLimit(PIN_DS_LIMIT);
static OneWire owAmbient(PIN_DS_AMBIENT);

static DallasTemperature dsChamber(&owChamber);
static DallasTemperature dsLimit(&owLimit);
static DallasTemperature dsAmbient(&owAmbient);

static Adafruit_SHT31 sht;
static uint8_t shtAddr = 0x44;

static SensorSnapshot snap;
static uint32_t lastChamberOkMs = 0;
static uint32_t lastLimitOkMs = 0;
static uint32_t lastAmbientOkMs = 0;
static uint32_t lastShtOkMs = 0;

static uint32_t lastConvertStart = 0;
static uint32_t convertStart = 0;
static bool converting = false;
static bool firstCycle = true;
static bool firstReadDone = false;
static uint32_t lastShtPoll = 0;

static float readDs(DallasTemperature &ds, float offset, bool &ok,
                    uint32_t &lastOkMs) {
  const float raw = ds.getTempCByIndex(0);
  if (raw <= -100.0f || isnan(raw) || raw < -40.0f || raw > 100.0f) {
    ok = false;
    return NAN;
  }
  lastOkMs = millis();
  ok = true;
  return raw + offset;
}

static void pollSht() {
  if (shtAddr == 0) {
    snap.shtOk = false;
    return;
  }
  const float t = sht.readTemperature();
  const float h = sht.readHumidity();
  if (isnan(t) || isnan(h) || h < 0.0f || h > 100.0f) {
    snap.shtOk = false;
    return;
  }
  snap.shtTempC = t;
  snap.rh = h;
  snap.shtOk = true;
  lastShtOkMs = millis();
}

void sensorsBegin() {
  memset(&snap, 0, sizeof(snap));
  snap.chamberC = NAN;
  snap.limitC = NAN;
  snap.ambientC = NAN;
  snap.shtTempC = NAN;
  snap.rh = NAN;

  dsChamber.begin();
  dsLimit.begin();
  dsAmbient.begin();
  dsChamber.setWaitForConversion(false);
  dsLimit.setWaitForConversion(false);
  dsAmbient.setWaitForConversion(false);
  dsChamber.setResolution(12);
  dsLimit.setResolution(12);
  dsAmbient.setResolution(12);

  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(100000);

  if (sht.begin(0x44)) {
    shtAddr = 0x44;
  } else if (sht.begin(0x45)) {
    shtAddr = 0x45;
  } else {
    shtAddr = 0;
    Serial.println("[sensor] SHT31 not found (warning E09)");
  }
  if (shtAddr) {
    sht.heater(false);
    Serial.printf("[sensor] SHT31 at 0x%02X\n", shtAddr);
  }
}

void sensorsLoop() {
  const uint32_t now = millis();

  if (!converting && (firstCycle || now - lastConvertStart >= SENSOR_PERIOD_MS)) {
    dsChamber.requestTemperatures();
    dsLimit.requestTemperatures();
    dsAmbient.requestTemperatures();
    converting = true;
    firstCycle = false;
    convertStart = now;
  } else if (converting && now - convertStart >= SENSOR_CONV_MS) {
    const float chamber =
        readDs(dsChamber, settings.offChamber, snap.chamberOk, lastChamberOkMs);
    const float limit =
        readDs(dsLimit, settings.offLimit, snap.limitOk, lastLimitOkMs);
    const float ambient = readDs(dsAmbient, settings.offAmbient,
                                 snap.ambientOk, lastAmbientOkMs);
    if (snap.chamberOk) snap.chamberC = chamber;
    if (snap.limitOk) snap.limitC = limit;
    if (snap.ambientOk) snap.ambientC = ambient;
    converting = false;
    lastConvertStart = now;
    firstReadDone = true;
  }

  // validity windows (a single bad CRC must not raise a fault)
  if (lastChamberOkMs == 0 || now - lastChamberOkMs > 15000UL) {
    snap.chamberOk = false;
  }
  if (lastLimitOkMs == 0 || now - lastLimitOkMs > 15000UL) {
    snap.limitOk = false;
  }
  if (lastAmbientOkMs == 0 || now - lastAmbientOkMs > 15000UL) {
    snap.ambientOk = false;
  }
  if (lastShtOkMs == 0 || now - lastShtOkMs > 15000UL) {
    snap.shtOk = false;
  }

  if (now - lastShtPoll >= SENSOR_PERIOD_MS) {
    lastShtPoll = now;
    pollSht();
  }
}

const SensorSnapshot &sensorsSnapshot() { return snap; }

bool sensorsFirstReadDone() { return firstReadDone; }
