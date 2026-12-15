// ESP32 wiring test for the Smart Home node breadboards.
// Wi-Fi stays OFF, so this never touches the network or the broker.
//
// Prints a line whenever an input changes, plus the GPIO34 voltage every 2 s.
// The on-board LED (GPIO2) lights while motion (GPIO27) is HIGH or BOOT is pressed.
// Serial commands (115200, end with Enter):
//   s     sweep both servos (GPIO18 pan, GPIO19 tilt) 0 -> 180 -> 90
//   p 45  move both servos to 45 degrees
//   l     blink the LED 5 times
//   ?     print all inputs now

#include <Arduino.h>
#include <WiFi.h>

static const int PIN_LED = 2, PIN_BOOT = 0, PIN_POT = 34;
static const int PIN_MOTION = 27, PIN_DOOR = 26;
static const int PIN_PAN = 18, PIN_TILT = 19;
static const int CH_PAN = 2, CH_TILT = 3;

static int lastMotion = -1, lastDoor = -1, lastBoot = -1;
static uint32_t lastAnalog = 0;

static void servo(int deg) {
  deg = constrain(deg, 0, 180);
  uint32_t us = 500 + (uint32_t)deg * 2000 / 180;        // 500-2500 us
  uint32_t duty = us * 65535UL / 20000UL;                // 16-bit, 20 ms frame
  ledcWrite(CH_PAN, duty);
  ledcWrite(CH_TILT, duty);
  Serial.printf("servos -> %d deg (%lu us)\n", deg, (unsigned long)us);
}

static void printAll() {
  Serial.printf("motion(27)=%d  door(26)=%d  boot(0)=%s  pot(34)=%d mV\n",
                digitalRead(PIN_MOTION), digitalRead(PIN_DOOR),
                digitalRead(PIN_BOOT) == LOW ? "pressed" : "up",
                (int)analogReadMilliVolts(PIN_POT));
}

void setup() {
  WiFi.mode(WIFI_OFF);
  Serial.begin(115200);
  delay(300);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  pinMode(PIN_MOTION, INPUT_PULLDOWN);
  pinMode(PIN_DOOR, INPUT_PULLDOWN);
  analogReadResolution(12);
  ledcSetup(CH_PAN, 50, 16);  ledcAttachPin(PIN_PAN, CH_PAN);
  ledcSetup(CH_TILT, 50, 16); ledcAttachPin(PIN_TILT, CH_TILT);
  Serial.println("\n== ESP32 wiring test (Wi-Fi off). Commands: s | p <deg> | l | ?");
  servo(90);
  printAll();
}

void loop() {
  int m = digitalRead(PIN_MOTION), d = digitalRead(PIN_DOOR), b = digitalRead(PIN_BOOT) == LOW;
  if (m != lastMotion) { Serial.printf("motion(27) -> %s\n", m ? "HIGH (motion)" : "LOW"); lastMotion = m; }
  if (d != lastDoor)   { Serial.printf("door(26)   -> %s\n", d ? "HIGH (open)" : "LOW (closed)"); lastDoor = d; }
  if (b != lastBoot)   { Serial.printf("boot(0)    -> %s\n", b ? "pressed" : "up"); lastBoot = b; }
  digitalWrite(PIN_LED, (m || b) ? HIGH : LOW);

  if (millis() - lastAnalog > 2000) {
    lastAnalog = millis();
    Serial.printf("pot(34) = %d mV\n", (int)analogReadMilliVolts(PIN_POT));
  }

  if (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line == "s") {
      for (int a = 0; a <= 180; a += 10) { servo(a); delay(150); }
      servo(90);
    } else if (line.startsWith("p ")) {
      servo(line.substring(2).toInt());
    } else if (line == "l") {
      for (int i = 0; i < 5; i++) { digitalWrite(PIN_LED, HIGH); delay(200); digitalWrite(PIN_LED, LOW); delay(200); }
    } else if (line == "?") {
      printAll();
    }
  }
  delay(20);
}
