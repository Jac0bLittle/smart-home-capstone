// ESP32 drivers for the final-circuit parts (see include/config.h for pins).
// Each node env links only its own libraries (platformio.ini lib_deps), so every
// driver sits behind the matching NODE_* define. A sensor that does not answer at
// boot prints one warning and is reported as "not present"; the node then keeps
// using its sim/pot values, so a bare dev board still runs every test.
#ifdef ARDUINO_ARCH_ESP32
#include <Arduino.h>
#include <Wire.h>
#include "node.h"
#include "hal.h"

#if defined(NODE_CLIMATE)
  #include <Adafruit_SHT4x.h>
  #include <Adafruit_BME680.h>
#elif defined(NODE_LIGHTING)
  #include <BH1750.h>
  #include <Adafruit_NeoPixel.h>
#elif defined(NODE_SOLAR)
  #include <Adafruit_INA219.h>
#endif

static bool i2cPresent(uint8_t addr) {
  Wire.beginTransmission(addr);
  return Wire.endTransmission() == 0;
}

// ======================================================================= climate
#if defined(NODE_CLIMATE)
static const int FAN_CH = 4;                  // LEDC channel (0 = LED, 2/3 = servos)
static const uint32_t SHT_PERIOD_MS = 2000;
static const uint32_t BME_PERIOD_MS = 3000;

static Adafruit_SHT4x sht;
static Adafruit_BME680 bme(&Wire);
static bool hasSht = false, hasBme = false;
static uint32_t lastSht = 0, lastBme = 0, bmeEnd = 0;
static bool bmeBusy = false;

static void hwInit() {
  digitalWrite(PIN_HEATER, LOW);
  pinMode(PIN_HEATER, OUTPUT);                // heater off before anything else
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(PIN_FAN, FAN_PWM_HZ, 8);
  ledcWrite(PIN_FAN, 0);
#else
  ledcSetup(FAN_CH, FAN_PWM_HZ, 8);
  ledcAttachPin(PIN_FAN, FAN_CH);
  ledcWrite(FAN_CH, 0);
#endif
  Wire.begin(PIN_SDA, PIN_SCL);
  if (i2cPresent(0x44) && sht.begin(&Wire)) {
    sht.setPrecision(SHT4X_HIGH_PRECISION);
    sht.setHeater(SHT4X_NO_HEATER);
    hasSht = true;
    nlog("SHT40 found at 0x44");
  } else {
    nlog("WARNING: SHT40 (0x44) not found - temp/humidity use sim values");
  }
  uint8_t addr = i2cPresent(0x77) ? 0x77 : (i2cPresent(0x76) ? 0x76 : 0);
  if (addr && bme.begin(addr)) {
    bme.setTemperatureOversampling(BME680_OS_2X);
    bme.setHumidityOversampling(BME680_OS_2X);
    bme.setPressureOversampling(BME680_OS_4X);
    bme.setIIRFilterSize(BME680_FILTER_SIZE_3);
    bme.setGasHeater(320, 150);               // 320 C for 150 ms
    hasBme = true;
    nlog("BME680 found at 0x%02X", addr);
  } else {
    nlog("WARNING: BME680 (0x77/0x76) not found - pressure/gas use sim values");
  }
}

void halReadClimate(ClimateReading &r) {
  r = ClimateReading();
  r.hasSht = hasSht;
  r.hasBme = hasBme;
  uint32_t now = millis();
  if (hasSht && now - lastSht >= SHT_PERIOD_MS) {
    lastSht = now;
    sensors_event_t h, t;
    if (sht.getEvent(&h, &t)) {               // ~9 ms in high precision
      r.shtNew = true;
      r.tempC = t.temperature;
      r.humPct = h.relative_humidity;
    }
  }
  if (hasBme) {
    // Async: start a measurement, come back when it is done (the gas heater
    // alone takes 150 ms), so the control loop is never stalled.
    if (!bmeBusy && now - lastBme >= BME_PERIOD_MS) {
      unsigned long end = bme.beginReading();
      if (end) { bmeEnd = end; bmeBusy = true; }
      lastBme = now;
    } else if (bmeBusy && (int32_t)(millis() - bmeEnd) >= 0) {
      bmeBusy = false;
      if (bme.endReading()) {
        r.bmeNew = true;
        r.bmeTempC = bme.temperature;
        r.bmeHumPct = bme.humidity;
        r.pressHpa = bme.pressure / 100.0f;
        r.gasKohm = bme.gas_resistance / 1000.0f;
      }
    }
  }
}

void halHeater(bool on) { digitalWrite(PIN_HEATER, on ? HIGH : LOW); }

void halFan(int pct) {
  uint32_t duty = (uint32_t)clampi(pct, 0, 100) * 255 / 100;
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PIN_FAN, duty);
#else
  ledcWrite(FAN_CH, duty);
#endif
}
#else
void halReadClimate(ClimateReading &r) { r = ClimateReading(); }
void halHeater(bool) {}
void halFan(int) {}
#endif

// ======================================================================= alarm
#if defined(NODE_ALARM)
static void hwInit() {
  digitalWrite(PIN_BUZZER, LOW);
  pinMode(PIN_BUZZER, OUTPUT);
}
void halBuzzer(bool on) { digitalWrite(PIN_BUZZER, on ? HIGH : LOW); }
#else
void halBuzzer(bool) {}
#endif

// ======================================================================= lighting
#if defined(NODE_LIGHTING)
static BH1750 luxMeter;
static bool hasLux = false;
static uint32_t lastLuxPoll = 0;
static Adafruit_NeoPixel strip(STRIP_LEDS, PIN_STRIP, NEO_GRB + NEO_KHZ800);
static uint32_t shownColor = 0xFFFFFFFF;      // impossible value: forces the first show()

static void hwInit() {
  strip.begin();
  strip.clear();
  strip.show();
  shownColor = 0;
  Wire.begin(PIN_SDA, PIN_SCL);
  uint8_t addr = i2cPresent(0x23) ? 0x23 : (i2cPresent(0x5C) ? 0x5C : 0);
  if (addr && luxMeter.begin(BH1750::CONTINUOUS_HIGH_RES_MODE, addr, &Wire)) {
    hasLux = true;
    nlog("BH1750 found at 0x%02X", addr);
  } else {
    nlog("WARNING: BH1750 (0x23/0x5C) not found - lux uses sim values");
  }
}

bool halReadLux(float &lux) {
  if (!hasLux) return false;
  uint32_t now = millis();
  if (now - lastLuxPoll < 200) return false;
  lastLuxPoll = now;
  if (!luxMeter.measurementReady()) return false;
  float v = luxMeter.readLightLevel();
  if (v < 0) return false;                    // read error
  lux = v;
  return true;
}

static int hexByte(const String &s, int i) {
  char buf[3] = {s[i], s[i + 1], 0};
  return (int)strtol(buf, nullptr, 16);
}

void halStrip(bool power, int brightnessPct, const String &hex) {
  int r = 0, g = 0, b = 0;
  if (power && hex.length() == 7 && hex[0] == '#') {
    int pct = clampi(brightnessPct, 0, 100);
    r = hexByte(hex, 1) * pct / 100;
    g = hexByte(hex, 3) * pct / 100;
    b = hexByte(hex, 5) * pct / 100;
    // Current cap: about 20 mA per channel at 255 plus ~1 mA idle per LED.
    float perLed = (r + g + b) / 255.0f * 20.0f;
    float budget = (float)STRIP_MAX_MA - STRIP_LEDS * 1.0f;
    if (perLed * STRIP_LEDS > budget && perLed > 0) {
      float k = budget / (perLed * STRIP_LEDS);
      r = (int)(r * k); g = (int)(g * k); b = (int)(b * k);
    }
  }
  uint32_t c = strip.Color(r, g, b);
  if (c == shownColor) return;                // only show() when something changed
  shownColor = c;
  strip.fill(c);
  strip.show();
}
#else
bool halReadLux(float &) { return false; }
void halStrip(bool, int, const String &) {}
#endif

// ======================================================================= solar
#if defined(NODE_SOLAR)
static Adafruit_INA219 ina[2] = {Adafruit_INA219(0x40), Adafruit_INA219(0x41)};
static bool hasIna[2] = {false, false};

static void hwInit() {
  Wire.begin(PIN_SDA, PIN_SCL);
  const char *names[2] = {"INA219 #1 tracked (0x40)", "INA219 #2 reference (0x41)"};
  const uint8_t addrs[2] = {0x40, 0x41};
  for (int i = 0; i < 2; i++) {
    if (i2cPresent(addrs[i]) && ina[i].begin(&Wire)) {
      ina[i].setCalibration_16V_400mA();      // TUNE: small panels; best resolution up to 400 mA
      hasIna[i] = true;
      nlog("%s found", names[i]);
    } else {
      nlog("WARNING: %s not found - panel readings use sim values", names[i]);
    }
  }
}

bool halReadPanel(int idx, float &volts, float &mA, float &mW) {
  if (idx < 0 || idx > 1 || !hasIna[idx]) return false;
  volts = ina[idx].getBusVoltage_V();
  mA = ina[idx].getCurrent_mA();
  mW = ina[idx].getPower_mW();
  if (mA < 0) mA = 0;                         // no reverse current on a panel; clamp noise
  if (mW < 0) mW = 0;
  return true;
}
#else
bool halReadPanel(int, float &, float &, float &) { return false; }
#endif

// ======================================================================= init
void halHwInit() {
#if defined(NODE_CLIMATE) || defined(NODE_ALARM) || defined(NODE_LIGHTING) || defined(NODE_SOLAR)
  hwInit();
#endif
}

#endif  // ARDUINO_ARCH_ESP32
