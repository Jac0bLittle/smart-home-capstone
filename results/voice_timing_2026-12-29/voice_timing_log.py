#!/usr/bin/env python3
"""ms-resolution MQTT logger for the Dec 29 voice timing / voice-over-movie checks (read-only)."""
import csv, os, sys, time
sys.path.insert(0, os.path.expanduser("~/smart-home-proto/testbench"))
from tb import base_args, connect, now_ms
out = os.path.expanduser(sys.argv[1])
f = open(out, "a", newline="", buffering=1); w = csv.writer(f)
if f.tell() == 0: w.writerow(["epoch_ms", "topic", "payload"])
a = base_args("").parse_args([])
c, ok, rc = connect(a, f"voice-timing-{os.getpid()}")
if not ok: raise SystemExit(f"connect failed rc {rc}")
def on_message(cl, ud, m):
    if m.topic.endswith(("/tele/rssi_dbm", "/event/pong", "/cmd/ping")): return
    w.writerow([now_ms(), m.topic, m.payload.decode(errors="replace")])
c.on_message = on_message
for t in ["home/+/node1/state/#","home/+/node1/cmd/#","home/+/node1/event/#","home/voice/#"]:
    c.subscribe(t, 1)
while True: time.sleep(60)
