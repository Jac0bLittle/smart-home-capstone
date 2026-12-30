#!/usr/bin/env python3
"""Heater safety cut-offs on the climate node via sim inputs (bare dev board, nothing wired).
A over_temp:   manual, heater on, sim temp 41 -> expect event/heater_cutoff over_temp and heater 0,
               and the heater must refuse to turn back on while still hot.
C hub_lost:    manual, heater on, fake hub status "offline" (not retained) -> expect hub_lost after ~60 s
               and heater 0; then "online" again.
B max_on_time: manual, heater on at 22 C -> expect max_on_time at ~15 min and heater 0.
Restore: heater 0, sim temp 22, mode auto, hub status online.
Usage (on the hub): TB_PASS=<tester password> python3 heater_sim_test.py [out_dir]"""
import csv, os, sys, threading, time
sys.path.insert(0, os.path.expanduser("~/smart-home-proto/testbench"))
from tb import base_args, connect, now_ms

OUT = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else "~/results/heater_sim")
os.makedirs(OUT, exist_ok=True)
N = "home/climate/node1/"
HUB = "home/hub/smarthome/status"
log = csv.writer(open(f"{OUT}/mqtt.csv", "w", newline="", buffering=1))
log.writerow(["epoch_ms", "time", "topic", "payload"])
res = open(f"{OUT}/results.txt", "w", buffering=1)
evs, lock = [], threading.Lock()


def say(s):
    line = f"{time.strftime('%H:%M:%S')} {s}"
    print(line, flush=True)
    res.write(line + "\n")


a = base_args("").parse_args([])
c, ok, rc = connect(a, f"heater-sim-{os.getpid()}")
if not ok:
    raise SystemExit(f"connect failed rc {rc}")


def on_message(cl, ud, m):
    p, t = m.payload.decode(errors="replace"), now_ms()
    if m.topic.endswith(("rssi_dbm", "humidity_pct", "uptime_s")):
        return
    log.writerow([t, time.strftime("%H:%M:%S"), m.topic, p])
    with lock:
        evs.append((t, m.topic, p))


c.on_message = on_message
for t in [N + "state/#", N + "event/#", N + "tele/temp_c", HUB]:
    c.subscribe(t, 1)
time.sleep(2)


def pub(sub, v):
    c.publish(N + "cmd/" + sub, v, qos=1)


def wait(topic, val, t0, timeout):
    end = time.time() + timeout
    while time.time() < end:
        with lock:
            for t, tp, p in evs:
                if t >= t0 and tp == N + topic and (val is None or p == val):
                    return t, p
        time.sleep(0.05)
    return None, None


def heater_on():
    pub("mode", "manual")
    time.sleep(1)
    t0 = now_ms()
    pub("heater", "1")
    t, _ = wait("state/heater", "1", t0, 10)
    say(f"  heater on: {'yes' if t else 'NO'}" + (f" ({t - t0:.0f} ms)" if t else ""))
    return t


verdict = {}

say("A over_temp: manual, heater on, sim temp 41")
pub("sim", "temp 22")
time.sleep(1)
if heater_on():
    t0 = now_ms()
    pub("sim", "temp 41")
    tc, why = wait("event/heater_cutoff", None, t0, 15)
    th, _ = wait("state/heater", "0", t0, 15)
    verdict["over_temp"] = why == "over_temp" and th is not None
    say(f"  cutoff={why} after {tc - t0 if tc else None} ms; heater 0 after {th - t0 if th else None} ms"
        f" -> {'PASS' if verdict['over_temp'] else 'FAIL'}")
    t0 = now_ms()
    pub("heater", "1")
    time.sleep(3)
    with lock:
        relit = any(t >= t0 and tp == N + "state/heater" and p == "1" for t, tp, p in evs)
    verdict["over_temp_lockout"] = not relit
    say(f"  heater on again while still 41 C: {'YES (bad)' if relit else 'refused (good)'}")
pub("heater", "0")
pub("sim", "temp 22")
time.sleep(3)

say("C hub_lost: manual, heater on, fake hub status offline (not retained)")
if heater_on():
    t0 = now_ms()
    c.publish(HUB, "offline", qos=1, retain=False)
    tc, why = wait("event/heater_cutoff", None, t0, 90)
    th, _ = wait("state/heater", "0", t0, 90)
    verdict["hub_lost"] = why == "hub_lost" and th is not None
    say(f"  cutoff={why} after {(tc - t0) / 1000 if tc else None} s; heater 0 after "
        f"{(th - t0) / 1000 if th else None} s (expect ~60) -> {'PASS' if verdict['hub_lost'] else 'FAIL'}")
c.publish(HUB, "online", qos=1, retain=False)
pub("heater", "0")
time.sleep(3)

say("B max_on_time: manual, heater on at 22 C, wait up to 17 min")
if heater_on():
    t0 = now_ms()
    tc, why = wait("event/heater_cutoff", None, t0, 17 * 60)
    th, _ = wait("state/heater", "0", t0, 17 * 60)
    verdict["max_on_time"] = why == "max_on_time" and th is not None
    say(f"  cutoff={why} after {(tc - t0) / 60000 if tc else None} min; heater 0 after "
        f"{(th - t0) / 60000 if th else None} min (expect 15) -> {'PASS' if verdict['max_on_time'] else 'FAIL'}")

pub("heater", "0")
pub("sim", "temp 22")
time.sleep(1)
pub("mode", "auto")
c.publish(HUB, "online", qos=1, retain=False)
time.sleep(3)
with lock:
    last = {tp: p for t, tp, p in evs}
say(f"restored: mode={last.get(N + 'state/mode')} heater={last.get(N + 'state/heater')} "
    f"setpoint={last.get(N + 'state/setpoint_c')}")
say(f"VERDICT {verdict}")
