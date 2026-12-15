// Hardware layer. hal_esp32.cpp implements it on the board; native/hal_native.cpp
// implements it on a PC so the same node logic can run against a real broker.
#pragma once
#include <Arduino.h>
#include <Client.h>

void     halInit();
bool     halBootButton();             // true while BOOT is held
bool     halDigital(int pin);         // input with pull-down
void     halInputPulldown(int pin);
int      halAnalogMv(int pin);        // millivolts, ADC1 pins only
void     halLed(int pct);             // on-board LED, 0-100 %
void     halServo(int idx, int deg);  // idx 0 = pan, 1 = tilt
uint32_t halFreeHeap();
void     halInputPlain(int pin);      // input with no internal pull (external resistor fitted)

// ---- Final-circuit hardware ----
// hal_esp32_hw.cpp drives the real parts; hal_native.cpp reports every sensor as
// "not present" and ignores outputs, so the virtual nodes behave exactly as before.
// halInit() probes the I2C sensors for this node and prints one warning per missing part.
struct ClimateReading {
  bool hasSht = false, hasBme = false;   // sensor answered at boot
  bool shtNew = false, bmeNew = false;   // fresh values in this call
  float tempC = 0, humPct = 0;           // SHT40
  float bmeTempC = 0, bmeHumPct = 0, pressHpa = 0, gasKohm = 0;   // BME680
};
void halReadClimate(ClimateReading &r);   // non-blocking; call often
bool halReadLux(float &lux);              // BH1750; true when a fresh reading is returned
bool halReadPanel(int idx, float &volts, float &mA, float &mW);   // INA219: 0 = tracked, 1 = reference
void halHeater(bool on);
void halFan(int pct);
void halBuzzer(bool on);
void halStrip(bool power, int brightnessPct, const String &hexColor);   // "#RRGGBB"

void     netBegin(const char *hostname);
bool     netWifiUp();
void     netWifiRetry();
int      netRssi();
void     netOnConnected();            // called right after the MQTT socket opens
void     netForceDrop();              // test hook: close the MQTT socket to measure reconnect
Client  &netClient();
const char *netMqttHost();
int      netMqttPort();
const char *netMqttPass();
