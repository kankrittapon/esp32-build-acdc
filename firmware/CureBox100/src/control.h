#pragma once
#include <Arduino.h>

#include "config.h"

enum class State : uint8_t {
  Boot = 0,
  Idle,
  Running,
  PausedDoor,
  Done,
  Fault,
};

struct Status {
  State state;
  ProfileId profile;
  uint8_t faultCode;
  uint8_t warningCode;
  float chamberC;
  float limitC;
  float ambientC;
  float rh;
  bool chamberOk;
  bool limitOk;
  bool ambientOk;
  bool shtOk;
  bool doorOpen;
  bool heaterOn;
  float targetC;    // profile target + user trim
  float setpointC;  // ramped setpoint actually used by PID
  float dutyPct;
  uint32_t elapsedSec;
  uint32_t holdDoneSec;
  uint32_t holdTotalSec;
};

void controlBegin();
void controlLoop();

void controlStart(ProfileId profile);
void controlAbort();
void controlReset();
void controlAcknowledge();
void controlTrimBy(float delta);
void controlSetTrim(float trim);

const Status &controlStatus();
const char *stateName(State s);
const char *profileName(ProfileId p);
const char *faultText(uint8_t code);
const char *warningText(uint8_t code);

// Event log: 0 = oldest retained entry.
uint8_t eventCount();
const char *eventAt(uint8_t i);
void logEvent(const char *fmt, ...);
