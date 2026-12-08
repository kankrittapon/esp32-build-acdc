#pragma once
// ---------------------------------------------------------------------------
// CureBox 100 - build configuration
// Target: ESP32 DevKit V1 30-pin, Arduino core 2.x, PlatformIO espressif32 6.x
// ---------------------------------------------------------------------------

#define FW_NAME "CureBox 100"
#define FW_VERSION "1.0.0"

#define SERIAL_BAUD 115200

// ---------------------------------------------------------------- pin map
// Must match docs/03-design.md section 11 and hardware/pcb/netlist.csv.
#define PIN_DS_CHAMBER 4   // DS18B20 #1 chamber, PID sensor
#define PIN_DS_LIMIT   32  // DS18B20 #2 plenum / heater limit
#define PIN_DS_AMBIENT 33  // DS18B20 #3 ambient (optional)
#define PIN_SDA        21
#define PIN_SCL        22
#define PIN_SSR        25  // Q1 PN2222A -> SSR DC input, active HIGH
#define PIN_FAN        26  // Q2 IRLZ44N -> circulation fan, PWM
#define PIN_VENT_FAN   27  // Q3 IRLZ44N -> vent fan, PWM
#define PIN_SERVO      13  // vent flap servo, 50 Hz
#define PIN_BUZZER     16  // Q4 PN2222A -> active buzzer, active HIGH
#define PIN_ENC_A      17
#define PIN_ENC_B      18
#define PIN_ENC_SW     19
#define PIN_DOOR       34  // input only; external 10k pull-up, LOW = closed

// ---------------------------------------------------------------- outputs
#define LEDC_CH_FAN     0
#define LEDC_CH_VENT    1
#define LEDC_CH_SERVO   2

#define FAN_PWM_HZ      25000
#define FAN_PWM_BITS    8

#define SERVO_CLOSED_US 500
#define SERVO_OPEN_US   2400
#define SERVO_OPEN_DEG  90

// ---------------------------------------------------------------- profiles
enum class ProfileId : uint8_t {
  Plaster = 0,
  Resin55 = 1,
  Resin60 = 2,
  Count = 3,
};

struct Profile {
  const char *name;      // OLED / web name
  float targetC;
  uint32_t holdSec;
  bool ventOpen;         // flap open for the whole run
  uint8_t fanPct;        // circulation fan
  float rampKPerMin;     // setpoint ramp, K/min
};

constexpr Profile PROFILES[] = {
    // name          target  hold            vent   fan  ramp
    {"PLASTER 40C", 40.0f, 8UL * 3600UL,  true,  60,  0.5f},
    {"RESIN 55C",   55.0f, 4UL * 3600UL,  false, 35,  1.0f},
    {"RESIN 60C",   60.0f, 2UL * 3600UL,  false, 35,  1.0f},
};

constexpr uint8_t PROFILE_COUNT = (uint8_t)ProfileId::Count;

// ---------------------------------------------------------------- safety
#define TEMP_MAX_CHAMBER   70.0f   // E03
#define TEMP_MAX_LIMIT     72.0f   // E04
#define TEMP_START_MAX     45.0f   // cannot start / reset above this
#define TEMP_DONE_COOL     42.0f   // DONE -> IDLE below this
#define TEMP_HOLD_TOL      2.0f    // hold timer only counts within -2 K of target
#define TEMP_TRIM_LIMIT    5.0f    // user trim around profile target

#define DOOR_DEBOUNCE_MS       60UL
#define DOOR_MAX_OPEN_MS       (10UL * 60UL * 1000UL)  // E05
#define SENSOR_BAD_GRACE_MS    5000UL                  // E01/E02
#define HEAT_RISE_CHECK_MS     (30UL * 60UL * 1000UL)  // E06
#define HEAT_RISE_MIN_K        2.0f
#define SSR_STUCK_WINDOW_MS    (10UL * 60UL * 1000UL)  // E07
#define SSR_STUCK_MARGIN_K     5.0f
#define DUTY_HIGH_PCT          95.0f                   // E08 warning
#define DUTY_HIGH_TIME_MS      (2UL * 60UL * 60UL * 1000UL)

// ---------------------------------------------------------------- control
#define PID_PERIOD_MS      1000UL
#define SSR_WINDOW_MS      2000UL
#define SENSOR_PERIOD_MS   2000UL
#define SENSOR_CONV_MS     800UL
#define VENT_FAN_PCT       60
#define VENT_OVER_K        3.0f     // open flap above target + 3 K

#define WIFI_AP_SSID       "CureBox100"
#define WIFI_AP_PASS       "curebox123"
#define WIFI_HOSTNAME      "curebox"
#define OTA_PASSWORD       "curebox100"

// ---------------------------------------------------------------- defaults
#define PID_KP_DEFAULT     8.0f
#define PID_KI_DEFAULT     0.04f
#define PID_KD_DEFAULT     0.0f
