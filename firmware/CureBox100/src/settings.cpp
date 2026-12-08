#include "settings.h"
#include "config.h"

#include <Preferences.h>

Settings settings;

static Preferences prefs;

static void loadDefaults() {
  memset(&settings, 0, sizeof(settings));
  settings.kp = PID_KP_DEFAULT;
  settings.ki = PID_KI_DEFAULT;
  settings.kd = PID_KD_DEFAULT;
  settings.offChamber = 0.0f;
  settings.offLimit = 0.0f;
  settings.offAmbient = 0.0f;
  settings.totalMinutes = 0;
}

void settingsBegin() {
  loadDefaults();
  if (!prefs.begin("curebox", false)) {
    Serial.println("[cfg] NVS open failed, using defaults");
    return;
  }
  prefs.getString("ssid", settings.wifiSsid, sizeof(settings.wifiSsid));
  prefs.getString("pass", settings.wifiPass, sizeof(settings.wifiPass));
  settings.kp = prefs.getFloat("kp", settings.kp);
  settings.ki = prefs.getFloat("ki", settings.ki);
  settings.kd = prefs.getFloat("kd", settings.kd);
  settings.offChamber = prefs.getFloat("off1", 0.0f);
  settings.offLimit = prefs.getFloat("off2", 0.0f);
  settings.offAmbient = prefs.getFloat("off3", 0.0f);
  settings.totalMinutes = prefs.getULong("minutes", 0);
  prefs.end();
  Serial.printf("[cfg] loaded: ssid='%s' kp=%.2f ki=%.3f kd=%.2f\n",
                settings.wifiSsid, settings.kp, settings.ki, settings.kd);
}

void settingsSave() {
  if (!prefs.begin("curebox", false)) {
    Serial.println("[cfg] NVS open for write failed");
    return;
  }
  prefs.putString("ssid", settings.wifiSsid);
  prefs.putString("pass", settings.wifiPass);
  prefs.putFloat("kp", settings.kp);
  prefs.putFloat("ki", settings.ki);
  prefs.putFloat("kd", settings.kd);
  prefs.putFloat("off1", settings.offChamber);
  prefs.putFloat("off2", settings.offLimit);
  prefs.putFloat("off3", settings.offAmbient);
  prefs.putULong("minutes", settings.totalMinutes);
  prefs.end();
  Serial.println("[cfg] saved");
}

void settingsFactoryReset() {
  if (prefs.begin("curebox", false)) {
    prefs.clear();
    prefs.end();
  }
  loadDefaults();
  settingsSave();
}
