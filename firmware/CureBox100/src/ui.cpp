#include "ui.h"

#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Wire.h>

#include "config.h"
#include "control.h"
#include "settings.h"
#include "webui.h"

static Adafruit_SSD1306 display(128, 64, &Wire, -1);
static bool oledOk = false;

static ProfileId selected = ProfileId::Plaster;
static uint8_t page = 0;  // 0 = main, 1 = info
static State lastState = State::Boot;
static uint32_t lastDraw = 0;
static bool dirty = true;

// ---------------------------------------------------------------------------
// input
// ---------------------------------------------------------------------------
static uint8_t encPrev = 0;
static int8_t encAcc = 0;

static int8_t encoderDelta() {
  const uint8_t cur =
      (uint8_t)((digitalRead(PIN_ENC_A) << 1) | digitalRead(PIN_ENC_B));
  static const int8_t table[16] = {0, -1, 1,  0, 1, 0, 0, -1,
                                   -1, 0, 0,  1, 0, 1, -1, 0};
  encAcc += table[(encPrev << 2) | cur];
  encPrev = cur;

  int8_t d = 0;
  while (encAcc >= 4) {
    encAcc -= 4;
    d++;
  }
  while (encAcc <= -4) {
    encAcc += 4;
    d--;
  }
  return d;
}

enum class Btn : uint8_t { None, Click, Long, VeryLong };

static bool btnRawPrev = false;
static bool btnStable = false;
static uint32_t btnChangeMs = 0;
static uint32_t btnDownMs = 0;
static bool longFired = false;
static bool veryLongFired = false;

static Btn pollButton(uint32_t now) {
  const bool raw = (digitalRead(PIN_ENC_SW) == LOW);
  if (raw != btnRawPrev) {
    btnRawPrev = raw;
    btnChangeMs = now;
  }
  if (now - btnChangeMs > 30 && btnStable != raw) {
    btnStable = raw;
    if (btnStable) {
      btnDownMs = now;
      longFired = false;
      veryLongFired = false;
    } else {
      const uint32_t held = now - btnDownMs;
      if (held < 600 && !longFired) return Btn::Click;
    }
  }
  if (btnStable) {
    const uint32_t held = now - btnDownMs;
    if (!longFired && held > 1200) {
      longFired = true;
      return Btn::Long;
    }
    if (!veryLongFired && held > 3000) {
      veryLongFired = true;
      return Btn::VeryLong;
    }
  }
  return Btn::None;
}

// ---------------------------------------------------------------------------
// drawing helpers
// ---------------------------------------------------------------------------
static void text(uint8_t x, uint8_t y, const char *s, uint8_t size = 1) {
  display.setTextSize(size);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(x, y);
  display.print(s);
}

static void textRight(uint8_t y, const char *s) {
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  const int16_t w = (int16_t)strlen(s) * 6;
  display.setCursor(128 - w, y);
  display.print(s);
}

static void formatDuration(uint32_t sec, char *buf, size_t len) {
  const uint32_t h = sec / 3600UL;
  const uint32_t m = (sec % 3600UL) / 60UL;
  const uint32_t s = sec % 60UL;
  if (h > 0) {
    snprintf(buf, len, "%lu:%02lu:%02lu", (unsigned long)h, (unsigned long)m,
             (unsigned long)s);
  } else {
    snprintf(buf, len, "%02lu:%02lu", (unsigned long)m, (unsigned long)s);
  }
}

static void drawSplash() {
  display.clearDisplay();
  display.setTextSize(2);
  display.setCursor(12, 12);
  display.print("CureBox");
  display.setTextSize(1);
  display.setCursor(12, 36);
  display.print("100  curing oven");
  display.setCursor(12, 50);
  display.print("v" FW_VERSION);
  display.display();
}

static void drawIdle(const Status &s) {
  display.clearDisplay();
  text(0, 0, "CureBox 100");
  textRight(0, "IDLE");

  char line[24];
  snprintf(line, sizeof(line), "> %s", PROFILES[(uint8_t)selected].name);
  text(0, 10, line);
  snprintf(line, sizeof(line), "Target %.1fC  Hold %.1fh",
           (double)PROFILES[(uint8_t)selected].targetC,
           (double)(PROFILES[(uint8_t)selected].holdSec / 3600.0f));
  text(0, 20, line);

  const Profile &p = PROFILES[(uint8_t)selected];
  snprintf(line, sizeof(line), "Vent %s  Fan %u%%", p.ventOpen ? "OPEN" : "shut",
           p.fanPct);
  text(0, 30, line);

  if (s.chamberOk) {
    snprintf(line, sizeof(line), "Chamber %.1fC", (double)s.chamberC);
    text(0, 40, line);
    if (s.shtOk) {
      snprintf(line, sizeof(line), "RH %.0f%%", (double)s.rh);
      textRight(40, line);
    }
  } else {
    text(0, 40, "Chamber sensor --");
  }

  text(0, 50, "click START  hold INFO");
  textRight(56, webuiIp());
}

static void drawRun(const Status &s) {
  display.clearDisplay();
  char line[28];
  snprintf(line, sizeof(line), "RUN %s", profileName(s.profile));
  text(0, 0, line);
  snprintf(line, sizeof(line), "%u%%", (unsigned)s.dutyPct);
  textRight(0, line);

  if (s.chamberOk) {
    snprintf(line, sizeof(line), "%.1f", (double)s.chamberC);
    text(0, 10, line, 2);
    const int16_t w = (int16_t)strlen(line) * 12;
    text((uint8_t)(w + 2), 18, "C");
  } else {
    text(0, 12, "--.-", 2);
  }

  snprintf(line, sizeof(line), "SP %.1f", (double)s.setpointC);
  text(78, 14, line);

  const uint32_t left =
      s.holdTotalSec > s.holdDoneSec ? s.holdTotalSec - s.holdDoneSec : 0;
  char a[12], b[12];
  formatDuration(left, a, sizeof(a));
  formatDuration(s.holdTotalSec, b, sizeof(b));
  snprintf(line, sizeof(line), "Hold %s / %s", a, b);
  text(0, 32, line);

  if (s.limitOk) {
    snprintf(line, sizeof(line), "Limit %.1fC", (double)s.limitC);
  } else {
    snprintf(line, sizeof(line), "Limit --");
  }
  text(0, 40, line);
  if (s.shtOk) {
    snprintf(line, sizeof(line), "RH %.0f%%", (double)s.rh);
    text(88, 40, line);
  }

  snprintf(line, sizeof(line), "Door %s  Fan %u%%", s.doorOpen ? "OPEN" : "shut",
           PROFILES[(uint8_t)s.profile].fanPct);
  text(0, 48, line);

  text(0, 56, "clk page  hold=ABORT");
}

static void drawPaused(const Status &s) {
  display.clearDisplay();
  text(0, 0, "PAUSED");
  textRight(0, "DOOR");

  char line[24];
  if (s.chamberOk) {
    snprintf(line, sizeof(line), "Chamber %.1fC", (double)s.chamberC);
  } else {
    snprintf(line, sizeof(line), "Chamber --");
  }
  text(0, 12, line, 1);
  text(0, 26, "Close door to resume");

  char a[12];
  formatDuration(s.holdDoneSec, a, sizeof(a));
  snprintf(line, sizeof(line), "Hold paused at %s", a);
  text(0, 38, line);

  text(0, 48, "Heater OFF  Vent OPEN");
  text(0, 56, "hold 3s = ABORT");
}

static void drawDone(const Status &s) {
  display.clearDisplay();
  text(0, 0, "DONE");
  textRight(0, profileName(s.profile));

  char line[24];
  if (s.chamberOk) {
    snprintf(line, sizeof(line), "%.1fC", (double)s.chamberC);
    text(0, 10, line, 2);
    const int16_t w = (int16_t)strlen(line) * 12;
    text((uint8_t)(w + 2), 18, "C");
  } else {
    text(0, 12, "--.-", 2);
  }

  text(0, 32, "Cooling to below 42C");

  char a[12];
  formatDuration(s.holdDoneSec, a, sizeof(a));
  snprintf(line, sizeof(line), "Hold completed %s", a);
  text(0, 42, line);

  text(0, 52, "click = finish");
  text(0, 56, "hold = INFO");
}

static void drawFault(const Status &s) {
  display.clearDisplay();
  char line[28];
  snprintf(line, sizeof(line), "FAULT E%02u", s.faultCode);
  text(0, 0, line);
  textRight(0, "STOP");

  snprintf(line, sizeof(line), "%s", faultText(s.faultCode));
  text(0, 12, line);

  if (s.chamberOk) {
    snprintf(line, sizeof(line), "Chamber %.1fC", (double)s.chamberC);
  } else {
    snprintf(line, sizeof(line), "Chamber sensor lost");
  }
  text(0, 22, line);

  if (s.limitOk) {
    snprintf(line, sizeof(line), "Limit %.1fC", (double)s.limitC);
  } else {
    snprintf(line, sizeof(line), "Limit sensor lost");
  }
  text(0, 30, line);

  if (s.chamberOk && s.chamberC < TEMP_START_MAX) {
    text(0, 42, "click = RESET");
  } else {
    text(0, 42, "COOLING - wait < 45C");
  }

  if (s.warningCode) {
    snprintf(line, sizeof(line), "E%02u warning", s.warningCode);
    text(0, 50, line);
  }
  text(0, 56, "hold = INFO");
}

static void drawInfo(const Status &s) {
  display.clearDisplay();
  text(0, 0, "CureBox 100  v" FW_VERSION);

  char line[28];
  snprintf(line, sizeof(line), "IP %s", webuiIp());
  text(0, 8, line);
  snprintf(line, sizeof(line), "AP %s", webuiApIp());
  text(0, 16, line);

  snprintf(line, sizeof(line), "DS 4:%s 32:%s 33:%s",
           s.chamberOk ? "OK" : "--", s.limitOk ? "OK" : "--",
           s.ambientOk ? "OK" : "--");
  text(0, 26, line);

  if (s.shtOk) {
    snprintf(line, sizeof(line), "SHT31 OK  RH %.0f%%", (double)s.rh);
  } else {
    snprintf(line, sizeof(line), "SHT31 --");
  }
  text(0, 34, line);

  snprintf(line, sizeof(line), "Door %s  %s", s.doorOpen ? "OPEN" : "closed",
           s.heaterOn ? "HEAT" : "off");
  text(0, 42, line);
  snprintf(line, sizeof(line), "Total heater time %.1fh",
           (double)(settings.totalMinutes / 60.0f));
  text(0, 50, line);
  text(0, 56, "click / hold = back");
}

static void draw() {
  const Status &s = controlStatus();
  if (!oledOk) return;

  if (s.state == State::Boot) {
    drawSplash();
    return;
  }
  if (page == 1) {
    drawInfo(s);
    display.display();
    return;
  }

  switch (s.state) {
    case State::Idle: drawIdle(s); break;
    case State::Running: drawRun(s); break;
    case State::PausedDoor: drawPaused(s); break;
    case State::Done: drawDone(s); break;
    case State::Fault: drawFault(s); break;
    default: drawSplash(); break;
  }
  display.display();
}

// ---------------------------------------------------------------------------
// public
// ---------------------------------------------------------------------------
void uiBegin() {
  pinMode(PIN_ENC_A, INPUT_PULLUP);
  pinMode(PIN_ENC_B, INPUT_PULLUP);
  pinMode(PIN_ENC_SW, INPUT_PULLUP);
  encPrev = (uint8_t)((digitalRead(PIN_ENC_A) << 1) | digitalRead(PIN_ENC_B));

  oledOk = display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  if (!oledOk) {
    oledOk = display.begin(SSD1306_SWITCHCAPVCC, 0x3D);
  }
  if (!oledOk) {
    Serial.println("[ui] SSD1306 not found - continuing headless");
    return;
  }
  display.setRotation(0);
  display.cp437(true);
  drawSplash();
  delay(400);
  dirty = true;
}

void uiLoop() {
  const uint32_t now = millis();
  const Status &s = controlStatus();

  if (s.state != lastState) {
    lastState = s.state;
    page = 0;
    dirty = true;
  }

  const int8_t delta = encoderDelta();
  if (delta != 0) {
    dirty = true;
    if (s.state == State::Idle) {
      int p = (int)selected + delta;
      while (p < 0) p += PROFILE_COUNT;
      selected = (ProfileId)(p % PROFILE_COUNT);
    } else if (s.state == State::Running || s.state == State::PausedDoor) {
      controlTrimBy((float)delta * 0.5f);
    }
  }

  switch (pollButton(now)) {
    case Btn::Click:
      dirty = true;
      if (s.state == State::Idle) {
        controlStart(selected);
      } else if (s.state == State::Done) {
        controlAcknowledge();
      } else if (s.state == State::Fault) {
        controlReset();
      } else {
        page = (page + 1) % 2;
      }
      break;
    case Btn::Long:
      dirty = true;
      if (s.state == State::Idle || s.state == State::Done ||
          s.state == State::Fault) {
        page = (page + 1) % 2;
      }
      break;
    case Btn::VeryLong:
      dirty = true;
      if (s.state == State::Running || s.state == State::PausedDoor) {
        controlAbort();
      }
      break;
    default:
      break;
  }

  if (dirty || now - lastDraw > 200UL) {
    lastDraw = now;
    dirty = false;
    draw();
  }
}
