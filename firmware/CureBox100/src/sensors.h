#pragma once
#include <Arduino.h>

struct SensorSnapshot {
  float chamberC;
  float limitC;
  float ambientC;
  float shtTempC;
  float rh;
  bool chamberOk;
  bool limitOk;
  bool ambientOk;
  bool shtOk;
};

void sensorsBegin();
void sensorsLoop();
const SensorSnapshot &sensorsSnapshot();
bool sensorsFirstReadDone();
