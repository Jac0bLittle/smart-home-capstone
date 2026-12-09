# Fritzing hardware connection diagrams

One Fritzing sketch per ESP32 node, with a PNG snapshot of each (Final Semester Report, Figures 11–14).

| Node | Fritzing file | Snapshot |
|---|---|---|
| Climate (BME680, SHT40, fan and 4 Ω heater through D4184 modules, 50 °C NC cutoff) | `TemperatureCircuit.fzz` | `fritzing_climate.png` |
| Security alarm (PIR, MC-38 reed switch with 10 kΩ pull-up, buzzer through D4184) | `AlarmCircuit.fzz` | `fritzing_alarm.png` |
| Exterior lighting (BH1750, PIR, 74AHCT125 level shifter, WS2812B strips) | `LightingCircuit.fzz` | `fritzing_lighting.png` |
| Solar tracker (four LDR dividers, two MG90S servos, two INA219 sensors) | `SolarCircuit.fzz` | `fritzing_solar.png` |

Open the `.fzz` files in [Fritzing](https://fritzing.org/download/).
