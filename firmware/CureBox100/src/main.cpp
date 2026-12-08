#include <Arduino.h>
#include <esp_task_wdt.h>

#include "config.h"
#include "control.h"
#include "sensors.h"
#include "settings.h"
#include "ui.h"
#include "webui.h"

static uint32_t lastSettingsSave = 0;

// Hold the encoder button while powering up for 5 s to wipe NVS settings.
static void factoryResetCheck() {
  pinMode(PIN_ENC_SW, INPUT_PULLUP);
  if (digitalRead(PIN_ENC_SW) != LOW) return;
  Serial.println("[cfg] encoder held at boot - keep 5 s for factory reset");
  const uint32_t t0 = millis();
  while (digitalRead(PIN_ENC_SW) == LOW) {
    if (millis() - t0 > 5000UL) {
      settingsFactoryReset();
      Serial.println("[cfg] FACTORY RESET done");
      break;
    }
    delay(50);
  }
}

static void watchdogStart() {
  // 30 s task watchdog: a hung control loop reboots the ESP32.
  if (esp_task_wdt_init(30, true) == ESP_OK) {
    Serial.println("[wdt] task watchdog 30 s");
  }
  esp_task_wdt_add(NULL);  // harmless if the core already registered loopTask
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(300);
  Serial.println();
  Serial.println("==============================================");
  Serial.printf(" %s v%s\n", FW_NAME, FW_VERSION);
  Serial.println(" SELV controller - 12 V input only");
  Serial.println("==============================================");

  factoryResetCheck();
  settingsBegin();
  sensorsBegin();
  controlBegin();
  uiBegin();
  webuiBegin();

  watchdogStart();
  lastSettingsSave = millis();
  logEvent("READY");
}

void loop() {
  sensorsLoop();
  controlLoop();
  uiLoop();
  webuiLoop();

  esp_task_wdt_reset();

  // persist the runtime counter once per hour (NVS wear friendly)
  if (millis() - lastSettingsSave > 3600000UL) {
    lastSettingsSave = millis();
    settingsSave();
  }

  delay(1);
}
