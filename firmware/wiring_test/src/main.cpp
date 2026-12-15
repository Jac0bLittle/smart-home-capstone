// Wiring test for the Smart Home node breadboards (final circuit diagrams).
// Wi-Fi is never started, so this cannot reach the network or the MQTT broker.
//
// Pins:
//   I2C SDA 21 / SCL 22   BH1750, SHT40, BME680, INA219 x2
//   GPIO27  PIR (input)
//   GPIO26  reed switch (input, external 10k pull-up, HIGH = door open)
//           or climate fan gate Q2 (output, via 'f')
//   GPIO25  alarm buzzer Q3 / climate heater Q1 gate (output, LOW at boot)
//   GPIO16  WS2812 data via 74AHCT125
//   GPIO32/33/35/39  LDR1-4 (analog)
//   GPIO2   on-board LED heartbeat (1 Hz)

#include <Arduino.h>
#include <WiFi.h>
#include <Wire.h>
#include <Adafruit_NeoPixel.h>

static const int PIN_SDA = 21, PIN_SCL = 22;
static const int PIN_PIR = 27, PIN_REED_FAN = 26, PIN_GATE25 = 25;
static const int PIN_PIXELS = 16, NUM_PIXELS = 10;
static const int PIN_LED = 2;
static const int LDR_PINS[4] = {32, 33, 35, 39};

static Adafruit_NeoPixel pixels(NUM_PIXELS, PIN_PIXELS, NEO_GRB + NEO_KHZ800);

static bool liveReports = true;
static bool pin26Output = false, fanOn = false, gate25On = false;
static int lastPir = -1, lastReed = -1;
static uint32_t lastBeat = 0;
static bool beatOn = false;

static const char *i2cName(uint8_t a) {
  switch (a) {
    case 0x23: return "BH1750 (ADDR->GND)";
    case 0x5C: return "BH1750 (ADDR->3V3)";
    case 0x44: return "SHT40";
    case 0x76: return "BME680 (SDO->GND)";
    case 0x77: return "BME680";
    case 0x40: return "INA219 #1";
    case 0x41: return "INA219 #2 (A0 bridged)";
    default:   return "unknown";
  }
}

static void scanI2C() {
  Serial.println("I2C scan (SDA 21, SCL 22) ...");
  int found = 0;
  for (uint8_t a = 1; a <= 126; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.printf("  0x%02X  %s\n", a, i2cName(a));
      found++;
    }
  }
  if (!found) Serial.println("  nothing found: check 3V3, GND, SDA/SCL not swapped");
  else Serial.printf("  %d device(s) found\n", found);
}

static void printInputs() {
  Serial.printf("PIR(27)=%s", digitalRead(PIN_PIR) ? "HIGH (motion)" : "LOW");
  if (pin26Output) Serial.printf("  GPIO26 is OUTPUT (fan %s) - type r to read the reed\n", fanOn ? "ON" : "OFF");
  else Serial.printf("  reed(26)=%s\n", digitalRead(PIN_REED_FAN) ? "HIGH (door open)" : "LOW (door closed)");
}

static void printHelp() {
  Serial.println("Commands:");
  Serial.println("  ?  this list");
  Serial.println("  s  scan I2C (SDA 21, SCL 22)");
  Serial.println("  w  toggle live PIR/reed reports");
  Serial.println("  p  print PIR (27) and reed (26) now");
  Serial.println("  b  toggle GPIO25 (alarm buzzer Q3 / climate heater Q1; heater only from the 5 V rail)");
  Serial.println("  f  GPIO26 as OUTPUT, toggle climate fan Q2");
  Serial.println("  r  GPIO26 back to INPUT (reed)");
  Serial.println("  l  WS2812 test on GPIO16 (10 LEDs: red, green, blue, white)");
  Serial.println("  a  read LDR1-4 (GPIO32/33/35/39) in mV");
}

static void ledTest() {
  const uint32_t colours[4] = {pixels.Color(255, 0, 0), pixels.Color(0, 255, 0),
                               pixels.Color(0, 0, 255), pixels.Color(255, 255, 255)};
  const char *names[4] = {"red", "green", "blue", "white"};
  for (int c = 0; c < 4; c++) {
    Serial.printf("  WS2812: %s\n", names[c]);
    pixels.fill(colours[c]);
    pixels.show();
    delay(1000);
  }
  pixels.clear();
  pixels.show();
  Serial.println("  WS2812: off");
  Serial.println("Wrong colours or flicker = check 74AHCT125 power (5 V), OE pin to GND, 330 ohm, common GND");
}

static void readLdrs() {
  for (int i = 0; i < 4; i++)
    Serial.printf("  LDR%d (GPIO%d) = %d mV\n", i + 1, LDR_PINS[i], (int)analogReadMilliVolts(LDR_PINS[i]));
}

void setup() {
  WiFi.mode(WIFI_OFF);                    // never start Wi-Fi
  pinMode(PIN_GATE25, OUTPUT);
  digitalWrite(PIN_GATE25, LOW);          // buzzer / heater off at boot
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_PIR, INPUT);
  pinMode(PIN_REED_FAN, INPUT);           // external 10k pull-up
  analogReadResolution(12);

  Serial.begin(115200);
  delay(300);
  Serial.println("\n== Smart Home breadboard wiring test (Wi-Fi off) ==");

  Wire.begin(PIN_SDA, PIN_SCL);
  pixels.begin();
  pixels.setBrightness(25);
  pixels.clear();
  pixels.show();

  scanI2C();
  printInputs();
  printHelp();
}

void loop() {
  uint32_t now = millis();
  if (now - lastBeat >= 500) {            // 1 Hz heartbeat
    lastBeat = now;
    beatOn = !beatOn;
    digitalWrite(PIN_LED, beatOn);
  }

  int pir = digitalRead(PIN_PIR);
  if (pir != lastPir) {
    if (liveReports && lastPir != -1) Serial.printf("PIR(27) -> %s\n", pir ? "HIGH (motion)" : "LOW");
    lastPir = pir;
  }
  if (!pin26Output) {
    int reed = digitalRead(PIN_REED_FAN);
    if (reed != lastReed) {
      if (liveReports && lastReed != -1) Serial.printf("reed(26) -> %s\n", reed ? "HIGH (door open)" : "LOW (door closed)");
      lastReed = reed;
    }
  }

  if (Serial.available()) {
    char c = Serial.read();
    switch (c) {
      case '?': printHelp(); break;
      case 's': scanI2C(); break;
      case 'w':
        liveReports = !liveReports;
        Serial.printf("live reports %s\n", liveReports ? "ON" : "OFF");
        break;
      case 'p': printInputs(); break;
      case 'b':
        gate25On = !gate25On;
        digitalWrite(PIN_GATE25, gate25On ? HIGH : LOW);
        Serial.printf("GPIO25 (buzzer Q3 / heater Q1) -> %s\n", gate25On ? "HIGH (on)" : "LOW (off)");
        break;
      case 'f':
        if (!pin26Output) { pinMode(PIN_REED_FAN, OUTPUT); pin26Output = true; fanOn = false; }
        fanOn = !fanOn;
        digitalWrite(PIN_REED_FAN, fanOn ? HIGH : LOW);
        Serial.printf("GPIO26 OUTPUT (fan Q2) -> %s\n", fanOn ? "HIGH (on)" : "LOW (off)");
        break;
      case 'r':
        if (pin26Output) digitalWrite(PIN_REED_FAN, LOW);
        pinMode(PIN_REED_FAN, INPUT);
        pin26Output = false; fanOn = false; lastReed = -1;
        Serial.println("GPIO26 back to INPUT (reed)");
        printInputs();
        break;
      case 'l': ledTest(); break;
      case 'a': readLdrs(); break;
      default: break;                     // ignore newlines and unknown keys
    }
  }
  delay(10);
}
