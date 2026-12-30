# Boot to MQTT connected, EN-button reboots, Dec 30 2026 (Mango network)

Jacob pressed EN about every 20 s. Each board reports `event/boot_ms` (ms from reset to MQTT connected) on every
connect, and `reconnect_watch.py` logged it (`reconnect_log.csv`; `notes.txt` has the start and end of each window).

| Board | Boots | Median | Range | Back online by itself |
|---|---|---|---|---|
| Lighting | 10 | 0.91 s | 0.57-1.65 s | 10/10 |
| Alarm | 13 | 1.27 s | 0.52-2.15 s | 13/13 |
| Climate | 11 | 0.57 s | 0.44-1.24 s | 11/11 |
| All | 34 | 0.74 s | 0.44-2.15 s | 34/34 |

The full power cut is in `results/power_cut_2026-12-30/`.
