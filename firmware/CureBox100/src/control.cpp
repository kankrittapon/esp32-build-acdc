#include "control.h"

#include <math.h>
#include <stdarg.h>

#include "sensors.h"
#include "settings.h"

// ---------------------------------------------------------------------------
// event log
// ---------------------------------------------------------------------------
static constexpr uint8_t EVENT_SLOTS = 20;
static constexpr uint8_t EVENT_LEN = 84;
static char events[EVENT_SLOTS][EVENT_LEN];
static uint8_t eventHead = 0;
static uint8_t eventTotal = 0;

void logEvent(const char *fmt, ...) {
  char msg[56];
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(msg, sizeof(msg), fmt, ap);
  va_end(ap);

  const uint32_t sec = millis() / 1000UL;
  snprintf(events[eventHead], EVENT_LEN, "[%02lu:%02lu] %s",
           (unsigned long)(sec / 60UL), (unsigned long)(sec % 60UL), msg);
  Serial.println(events[eventHead]);

  eventHead = (eventHead + 1) % EVENT_SLOTS;
  if (eventTotal < EVENT_SLOTS) eventTotal++;
}

uint8_t eventCount() { return eventTotal; }

const char *eventAt(uint8_t i) {
  if (i >= eventTotal) return "";
  const uint8_t first = (eventHead + EVENT_SLOTS - eventTotal) % EVENT_SLOTS;
  return events[(first + i) % EVENT_SLOTS];
}

// ---------------------------------------------------------------------------
// runtime state
// ---------------------------------------------------------------------------
static State state = State::Boot;
static uint8_t faultCode = 0;
static ProfileId profileId = ProfileId::Plaster;
static float targetTrim = 0.0f;
static float setpoint = 0.0f;
static float duty = 0.0f;
static float dutyEma = 0.0f;
static float pidInteg = 0.0f;
static float lastPidTemp = NAN;
static float startTemp = NAN;

static uint32_t stateSince = 0;
static uint32_t runStart = 0;
static uint32_t pausedTotalMs = 0;
static uint32_t pauseStart = 0;
static uint32_t holdMs = 0;
static uint32_t doneElapsedMs = 0;
static uint32_t doneHoldMs = 0;

static uint32_t lastPidMs = 0;
static uint32_t winStart = 0;
static uint16_t windowOnMs = 0;

static uint32_t chamberBadSince = 0;
static uint32_t limitBadSince = 0;
static uint32_t zeroDutySince = 0;
static uint32_t dutyHighSince = 0;

static bool heaterOn = false;
static int8_t servoState = -1;

static bool doorOpen = false;
static bool doorRaw = false;
static uint32_t doorChangeMs = 0;

static uint8_t beepRemaining = 0;
static bool beepOn = false;
static uint32_t beepNext = 0;
static uint16_t beepOnMs = 150;
static uint16_t beepOffMs = 120;
static uint32_t lastFaultBeep = 0;

static Status st;

// ---------------------------------------------------------------------------
// helpers
// ---------------------------------------------------------------------------
static const Profile &currentProfile() {
  return PROFILES[(uint8_t)profileId];
}

static void enterState(State s) {
  state = s;
  stateSince = millis();
}

static void requestBeeps(uint8_t count, uint16_t onMs, uint16_t offMs) {
  beepRemaining = count;
  beepOnMs = onMs;
  beepOffMs = offMs;
  beepOn = true;
  beepNext = millis();
}

static void buzzerLoop(uint32_t now) {
  if (beepRemaining == 0) {
    if (beepOn) {
      beepOn = false;
      digitalWrite(PIN_BUZZER, LOW);
    }
    return;
  }
  if (now < beepNext) return;
  if (beepOn) {
    digitalWrite(PIN_BUZZER, LOW);
    beepOn = false;
    beepRemaining--;
    beepNext = now + beepOffMs;
  } else {
    digitalWrite(PIN_BUZZER, HIGH);
    beepOn = true;
    beepNext = now + beepOnMs;
  }
}

static void writeFan(uint8_t pct) {
  const uint32_t d = (uint32_t)constrain(pct, 0, 100) * 255UL / 100UL;
  ledcWrite(LEDC_CH_FAN, d);
}

static void writeVentFan(uint8_t pct) {
  const uint32_t d = (uint32_t)constrain(pct, 0, 100) * 255UL / 100UL;
  ledcWrite(LEDC_CH_VENT, d);
}

static void writeServo(bool open) {
  const int8_t want = open ? 1 : 0;
  if (want == servoState) return;
  servoState = want;
  const uint16_t us = open ? SERVO_OPEN_US : SERVO_CLOSED_US;
  ledcWrite(LEDC_CH_SERVO, (uint32_t)us * 65536UL / 20000UL);
}

static void heaterOff() {
  digitalWrite(PIN_SSR, LOW);
  heaterOn = false;
  windowOnMs = 0;
}

static void heaterUpdate(uint32_t now) {
  if (state != State::Running) {
    heaterOff();
    return;
  }
  if (now - winStart >= SSR_WINDOW_MS) {
    winStart = now;
    windowOnMs = (uint16_t)(duty * (float)SSR_WINDOW_MS / 100.0f);
  }
  const bool on = (now - winStart) < windowOnMs;
  digitalWrite(PIN_SSR, on ? HIGH : LOW);
  heaterOn = on;
}

static uint32_t activeElapsedMs(uint32_t now) {
  if (state == State::Done) return doneElapsedMs;
  if (state != State::Running && state != State::PausedDoor) return 0;
  uint32_t active = now - runStart;
  uint32_t paused = pausedTotalMs;
  if (state == State::PausedDoor) paused += now - pauseStart;
  if (paused > active) return 0;
  return active - paused;
}

static void applyOutputs() {
  bool ventOpen = false;
  uint8_t fanPct = 0;
  uint8_t ventPct = 0;

  switch (state) {
    case State::Running:
      fanPct = currentProfile().fanPct;
      ventOpen = currentProfile().ventOpen ||
                 (sensorsSnapshot().chamberOk &&
                  sensorsSnapshot().chamberC > currentProfile().targetC +
                                               targetTrim + VENT_OVER_K);
      ventPct = ventOpen ? VENT_FAN_PCT : 0;
      break;
    case State::PausedDoor:
      fanPct = 60;
      ventOpen = true;
      ventPct = 80;
      break;
    case State::Done:
      fanPct = 40;
      ventOpen = true;
      ventPct = 60;
      break;
    case State::Fault:
      fanPct = 100;
      ventOpen = true;
      ventPct = 100;
      break;
    case State::Idle:
    case State::Boot:
    default:
      fanPct = 0;
      ventOpen = false;
      ventPct = 0;
      break;
  }
  writeFan(fanPct);
  writeVentFan(ventPct);
  writeServo(ventOpen);
}

static void raiseFault(uint8_t code) {
  if (state == State::Fault) return;
  faultCode = code;
  duty = 0.0f;
  pidInteg = 0.0f;
  heaterOff();
  enterState(State::Fault);
  requestBeeps(5, 200, 120);
  lastFaultBeep = millis();
  logEvent("FAULT E%02u %s", code, faultText(code));
}

// ---------------------------------------------------------------------------
// PID + hold timer
// ---------------------------------------------------------------------------
static void finishRun() {
  const uint32_t now = millis();
  doneElapsedMs = activeElapsedMs(now);
  doneHoldMs = holdMs;
  duty = 0.0f;
  pidInteg = 0.0f;
  heaterOff();
  enterState(State::Done);
  requestBeeps(3, 250, 180);
  logEvent("DONE %s - cooling", profileName(profileId));
}

static void pidStep(uint32_t now) {
  if (now - lastPidMs < PID_PERIOD_MS) return;
  float dt = (float)(now - lastPidMs) / 1000.0f;
  lastPidMs = now;
  if (dt < 0.2f || dt > 5.0f) dt = 1.0f;

  const SensorSnapshot &s = sensorsSnapshot();
  if (!s.chamberOk) return;

  const Profile &p = currentProfile();
  const float target = p.targetC + targetTrim;
  const float ramp = p.rampKPerMin / 60.0f;

  if (setpoint < target) {
    setpoint = min(target, setpoint + ramp * dt);
  } else if (setpoint > target) {
    setpoint = target;
  }

  const float err = setpoint - s.chamberC;
  const float pTerm = settings.kp * err;
  float dTerm = 0.0f;
  if (!isnan(lastPidTemp) && settings.kd > 0.0001f) {
    dTerm = settings.kd * (s.chamberC - lastPidTemp) / dt;
  }

  float out = pTerm + pidInteg - dTerm;
  const bool satHigh = (out >= 100.0f && err > 0.0f);
  const bool satLow = (out <= 0.0f && err < 0.0f);
  if (!satHigh && !satLow) {
    pidInteg += settings.ki * err * dt;
  }
  pidInteg = constrain(pidInteg, 0.0f, 100.0f);

  out = pTerm + pidInteg - dTerm;
  duty = constrain(out, 0.0f, 100.0f);
  lastPidTemp = s.chamberC;
  dutyEma += (duty - dutyEma) * 0.02f;

  if (setpoint >= target - 0.01f && s.chamberC >= target - TEMP_HOLD_TOL) {
    holdMs += (uint32_t)(dt * 1000.0f);
    if (holdMs >= p.holdSec * 1000UL) {
      finishRun();
    }
  }
}

// ---------------------------------------------------------------------------
// safety checks
// ---------------------------------------------------------------------------
static void checkSafety(uint32_t now) {
  if (state == State::Fault) return;
  const SensorSnapshot &s = sensorsSnapshot();
  const Profile &p = currentProfile();

  // Absolute over-temperature protection runs in every active state, not just
  // RUN, because a stuck SSR can keep heating after the profile has finished.
  if (s.chamberOk && s.chamberC > TEMP_MAX_CHAMBER) {
    raiseFault(3);
    return;
  }
  if (s.limitOk && s.limitC > TEMP_MAX_LIMIT) {
    raiseFault(4);
    return;
  }

  if (state == State::Running || state == State::PausedDoor) {
    if (s.chamberOk) {
      chamberBadSince = 0;
    } else {
      if (chamberBadSince == 0) chamberBadSince = now;
      if (now - chamberBadSince > SENSOR_BAD_GRACE_MS) {
        raiseFault(1);
        return;
      }
    }
    if (s.limitOk) {
      limitBadSince = 0;
    } else {
      if (limitBadSince == 0) limitBadSince = now;
      if (now - limitBadSince > SENSOR_BAD_GRACE_MS) {
        raiseFault(2);
        return;
      }
    }
  }

  if (state != State::Running) return;

  if (s.chamberOk && !isnan(startTemp) &&
      (now - runStart) > HEAT_RISE_CHECK_MS && dutyEma > 30.0f &&
      (s.chamberC - startTemp) < HEAT_RISE_MIN_K) {
    raiseFault(6);
    return;
  }

  const float target = p.targetC + targetTrim;
  if (duty < 1.0f) {
    if (zeroDutySince == 0) zeroDutySince = now;
    if (now - zeroDutySince > SSR_STUCK_WINDOW_MS && s.chamberOk &&
        s.chamberC > target + SSR_STUCK_MARGIN_K) {
      raiseFault(7);
      return;
    }
  } else {
    zeroDutySince = 0;
  }

  if (dutyEma > DUTY_HIGH_PCT) {
    if (dutyHighSince == 0) dutyHighSince = now;
  } else {
    dutyHighSince = 0;
  }
}

// ---------------------------------------------------------------------------
// public API
// ---------------------------------------------------------------------------
void controlBegin() {
  pinMode(PIN_SSR, OUTPUT);
  digitalWrite(PIN_SSR, LOW);
  pinMode(PIN_BUZZER, OUTPUT);
  digitalWrite(PIN_BUZZER, LOW);

  ledcSetup(LEDC_CH_FAN, FAN_PWM_HZ, FAN_PWM_BITS);
  ledcAttachPin(PIN_FAN, LEDC_CH_FAN);
  ledcWrite(LEDC_CH_FAN, 0);

  ledcSetup(LEDC_CH_VENT, FAN_PWM_HZ, FAN_PWM_BITS);
  ledcAttachPin(PIN_VENT_FAN, LEDC_CH_VENT);
  ledcWrite(LEDC_CH_VENT, 0);

  ledcSetup(LEDC_CH_SERVO, 50, 16);
  ledcAttachPin(PIN_SERVO, LEDC_CH_SERVO);
  servoState = -1;
  writeServo(false);

  pinMode(PIN_DOOR, INPUT);
  doorRaw = (digitalRead(PIN_DOOR) == HIGH);
  doorOpen = doorRaw;
  doorChangeMs = millis();

  memset(&st, 0, sizeof(st));
  st.state = State::Boot;
  enterState(State::Boot);
  logEvent("BOOT %s v%s", FW_NAME, FW_VERSION);
}

void controlStart(ProfileId profile) {
  if (state != State::Idle) return;
  const SensorSnapshot &s = sensorsSnapshot();

  if (!s.chamberOk || !s.limitOk) {
    requestBeeps(2, 120, 90);
    logEvent("START denied: sensor missing");
    return;
  }
  if (doorOpen) {
    requestBeeps(2, 120, 90);
    logEvent("START denied: door open");
    return;
  }
  if (s.chamberC >= TEMP_START_MAX) {
    requestBeeps(2, 120, 90);
    logEvent("START denied: chamber %.1fC >= %.0fC", s.chamberC,
             (double)TEMP_START_MAX);
    return;
  }

  profileId = profile;
  targetTrim = 0.0f;
  setpoint = s.chamberC;
  startTemp = s.chamberC;
  lastPidTemp = s.chamberC;
  pidInteg = 0.0f;
  duty = 0.0f;
  dutyEma = 0.0f;
  holdMs = 0;
  pausedTotalMs = 0;
  pauseStart = 0;
  chamberBadSince = 0;
  limitBadSince = 0;
  zeroDutySince = 0;
  dutyHighSince = 0;
  runStart = millis();
  lastPidMs = runStart;
  winStart = runStart;
  windowOnMs = 0;
  enterState(State::Running);
  requestBeeps(1, 90, 80);
  logEvent("START %s target %.0fC hold %.1fh", profileName(profile),
           (double)currentProfile().targetC,
           (double)(currentProfile().holdSec / 3600.0f));
}

void controlAbort() {
  if (state != State::Running && state != State::PausedDoor) return;
  const uint32_t now = millis();
  logEvent("ABORT by user");
  doneElapsedMs = activeElapsedMs(now);
  doneHoldMs = holdMs;
  duty = 0.0f;
  pidInteg = 0.0f;
  heaterOff();
  if (sensorsSnapshot().chamberOk &&
      sensorsSnapshot().chamberC > TEMP_START_MAX) {
    enterState(State::Done);
  } else {
    enterState(State::Idle);
  }
  requestBeeps(2, 150, 120);
}

void controlReset() {
  if (state != State::Fault) return;
  const SensorSnapshot &s = sensorsSnapshot();
  if (!s.chamberOk || !s.limitOk) {
    requestBeeps(2, 120, 90);
    logEvent("RESET denied: sensor missing");
    return;
  }
  if (s.chamberC >= TEMP_START_MAX) {
    requestBeeps(2, 120, 90);
    logEvent("RESET denied: cooling %.1fC", s.chamberC);
    return;
  }
  if (doorOpen) {
    requestBeeps(2, 120, 90);
    logEvent("RESET denied: door open");
    return;
  }
  logEvent("FAULT E%02u reset", faultCode);
  faultCode = 0;
  duty = 0.0f;
  pidInteg = 0.0f;
  enterState(State::Idle);
}

void controlAcknowledge() {
  if (state != State::Done) return;
  enterState(State::Idle);
  logEvent("DONE acknowledged - IDLE");
}

void controlTrimBy(float delta) {
  if (state != State::Running && state != State::PausedDoor) return;
  targetTrim = constrain(targetTrim + delta, -TEMP_TRIM_LIMIT, TEMP_TRIM_LIMIT);
}

void controlSetTrim(float trim) {
  if (state != State::Running && state != State::PausedDoor) return;
  targetTrim = constrain(trim, -TEMP_TRIM_LIMIT, TEMP_TRIM_LIMIT);
}

void controlLoop() {
  const uint32_t now = millis();

  // door debounce
  const bool raw = (digitalRead(PIN_DOOR) == HIGH);
  if (raw != doorRaw) {
    doorRaw = raw;
    doorChangeMs = now;
  }
  if (now - doorChangeMs > DOOR_DEBOUNCE_MS && doorOpen != doorRaw) {
    doorOpen = doorRaw;
    logEvent("Door %s", doorOpen ? "OPEN" : "closed");
  }

  if (state != State::Boot && state != State::Fault) {
    checkSafety(now);
  }

  switch (state) {
    case State::Boot:
      if (sensorsFirstReadDone() || now - stateSince > 12000UL) {
        const SensorSnapshot &s = sensorsSnapshot();
        if (s.chamberOk && s.limitOk) {
          enterState(State::Idle);
          logEvent("SELFTEST ok: chamber %.1fC limit %.1fC", s.chamberC,
                   s.limitC);
        } else {
          raiseFault(s.chamberOk ? 2 : 1);
        }
      }
      break;

    case State::Idle:
      duty = 0.0f;
      setpoint = currentProfile().targetC + targetTrim;
      break;

    case State::Running:
      if (doorOpen) {
        pauseStart = now;
        enterState(State::PausedDoor);
        requestBeeps(2, 120, 90);
        logEvent("PAUSED: door open");
        break;
      }
      if (state == State::Running) pidStep(now);
      break;

    case State::PausedDoor:
      if (!doorOpen) {
        pausedTotalMs += now - pauseStart;
        enterState(State::Running);
        lastPidMs = now;
        logEvent("RESUME: door closed");
      } else if (now - pauseStart > DOOR_MAX_OPEN_MS) {
        raiseFault(5);
      }
      break;

    case State::Done:
      duty = 0.0f;
      if ((sensorsSnapshot().chamberOk &&
           sensorsSnapshot().chamberC < TEMP_DONE_COOL) ||
          now - stateSince > 30UL * 60UL * 1000UL) {
        enterState(State::Idle);
        logEvent("Cool-down complete - IDLE");
      }
      break;

    case State::Fault:
      duty = 0.0f;
      if (now - lastFaultBeep > 15000UL) {
        lastFaultBeep = now;
        requestBeeps(3, 200, 120);
      }
      break;
  }

  heaterUpdate(now);
  applyOutputs();
  buzzerLoop(now);

  // ------------------------------------------------------------- status
  const SensorSnapshot &s = sensorsSnapshot();
  st.state = state;
  st.profile = profileId;
  st.faultCode = faultCode;
  st.warningCode = 0;
  if (!s.shtOk) st.warningCode = 9;
  else if (dutyHighSince != 0 && now - dutyHighSince > DUTY_HIGH_TIME_MS)
    st.warningCode = 8;

  st.chamberC = s.chamberC;
  st.limitC = s.limitC;
  st.ambientC = s.ambientC;
  st.rh = s.rh;
  st.chamberOk = s.chamberOk;
  st.limitOk = s.limitOk;
  st.ambientOk = s.ambientOk;
  st.shtOk = s.shtOk;
  st.doorOpen = doorOpen;
  st.heaterOn = heaterOn;
  st.targetC = currentProfile().targetC + targetTrim;
  st.setpointC =
      (state == State::Idle || state == State::Boot || state == State::Fault)
          ? st.targetC
          : setpoint;
  st.dutyPct = duty;
  st.elapsedSec = activeElapsedMs(now) / 1000UL;
  st.holdDoneSec = (state == State::Done ? doneHoldMs : holdMs) / 1000UL;
  st.holdTotalSec = currentProfile().holdSec;

  // runtime counter (NVS wear friendly: caller saves periodically)
  static uint32_t lastMinuteCount = 0;
  if (state == State::Running && now - lastMinuteCount > 60000UL) {
    lastMinuteCount = now;
    settings.totalMinutes++;
  }
}

const Status &controlStatus() { return st; }

const char *stateName(State s) {
  switch (s) {
    case State::Boot: return "BOOT";
    case State::Idle: return "IDLE";
    case State::Running: return "RUN";
    case State::PausedDoor: return "PAUSE";
    case State::Done: return "DONE";
    case State::Fault: return "FAULT";
  }
  return "?";
}

const char *profileName(ProfileId p) {
  switch (p) {
    case ProfileId::Plaster: return "PLASTER";
    case ProfileId::Resin55: return "RESIN55";
    case ProfileId::Resin60: return "RESIN60";
    default: return "?";
  }
}

const char *faultText(uint8_t code) {
  switch (code) {
    case 1: return "Chamber sensor lost";
    case 2: return "Limit sensor lost";
    case 3: return "Chamber over 70C";
    case 4: return "Plenum over 72C";
    case 5: return "Door open over 10 min";
    case 6: return "No heat rise 30 min";
    case 7: return "SSR stuck (0 duty)";
    case 8: return "Duty over 95% for 2h";
    case 9: return "SHT31 missing";
    default: return "No fault";
  }
}

const char *warningText(uint8_t code) {
  switch (code) {
    case 8: return "High duty for 2 h - check insulation/door/heater";
    case 9: return "SHT31 missing - humidity unavailable";
    default: return "";
  }
}
