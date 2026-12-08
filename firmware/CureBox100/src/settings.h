#pragma once
#include <Arduino.h>

// Settings persisted in NVS (namespace "curebox").
struct Settings {
  char wifiSsid[33];
  char wifiPass[65];
  float kp;
  float ki;
  float kd;
  float offChamber;  // calibration offsets, degC
  float offLimit;
  float offAmbient;
  uint32_t totalMinutes;  // heater-on / run time counter
};

extern Settings settings;

void settingsBegin();
void settingsSave();
void settingsFactoryReset();
