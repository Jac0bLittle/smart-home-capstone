#!/usr/bin/env python3
"""False-wake background test: log voice events, node state/cmd changes and SP92 input level.
SP92 input level can't be sampled: the voice service holds the capture device, and a
second reader only gets digital silence. Audio evidence instead comes from the voice
journal: every 'Ignored speech without Computer prefix' line is speech the mic picked up.
Run: nohup python3 ~/voice_falsewake.py > ~/voice_falsewake.out 2>&1 &
Stop: kill -INT <pid>  (writes summary.txt and the voice journal for the window)."""
import array, csv, datetime as dt, json, math, os, signal, subprocess, sys, threading, time
import paho.mqtt.client as mqtt

STAMP = dt.datetime.now().strftime('%Y-%m-%d_%H%M')
NAME = sys.argv[1] if len(sys.argv) > 1 else f'voice_falsewake_{STAMP}'
OUT = os.path.expanduser(f'~/results/{NAME}')
os.makedirs(OUT, exist_ok=True)
START = dt.datetime.now().astimezone()
stop = threading.Event()
lock = threading.Lock()
last_state = {}
counts = {'heard': 0, 'intent': 0, 'cmd': 0, 'state_change': 0}
intents = []

def now(): return dt.datetime.now().astimezone().isoformat(timespec='seconds')

ev_f = open(f'{OUT}/events.csv', 'w', newline='', buffering=1)
ev = csv.writer(ev_f); ev.writerow(['time', 'kind', 'topic', 'payload'])

def password():
    for line in open(os.path.expanduser('~/.mqtt_passwords')):
        k, _, v = line.strip().partition('=')
        if k == 'tester': return v
    sys.exit('no tester password')

def on_connect(c, u, f, rc, p=None):
    c.subscribe([('home/voice/smarthome/event/#', 0), ('home/+/node1/state/#', 0), ('home/+/node1/cmd/#', 0)])

def on_message(c, u, m):
    t = m.topic; p = m.payload.decode(errors='replace')
    with lock:
        if t.startswith('home/voice/'):
            kind = t.rsplit('/', 1)[-1]
            counts[kind] = counts.get(kind, 0) + 1
            if kind == 'intent':
                try: intents.append(json.loads(p))
                except Exception: intents.append({'raw': p})
        elif '/cmd/' in t:
            kind = 'cmd'; counts['cmd'] += 1
        else:
            if m.retain or last_state.get(t) == p or t.endswith(('/pan_deg', '/tilt_deg')):
                last_state[t] = p; return      # retained snapshot or unchanged telemetry-like state
            kind = 'state_change'; counts['state_change'] += 1
            last_state[t] = p
        ev.writerow([now(), kind, t, p])

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='falsewake-logger')
c.username_pw_set('tester', password())
c.on_connect = on_connect; c.on_message = on_message
c.connect('localhost', 1883, 30); c.loop_start()
open(f'{OUT}/start.txt', 'w').write(START.isoformat(timespec='seconds') + '\n')
signal.signal(signal.SIGINT, lambda *a: stop.set()); signal.signal(signal.SIGTERM, lambda *a: stop.set())
print('logging to', OUT, flush=True)
stop.wait()
c.loop_stop(); end = dt.datetime.now().astimezone()

# summary
hours = (end - START).total_seconds() / 3600
subprocess.run(f'journalctl -u smarthome-voice --since "{START:%Y-%m-%d %H:%M:%S}" --until "{end:%Y-%m-%d %H:%M:%S}" -o short-iso --no-pager > {OUT}/voice_journal.txt', shell=True)
heard_bins = {}
for line in open(f'{OUT}/voice_journal.txt', errors='replace'):
    if 'Ignored speech' in line:
        k = line[:16]                       # YYYY-MM-DDTHH:MM -> per-minute bins
        heard_bins[k] = heard_bins.get(k, 0) + 1
with open(f'{OUT}/speech_per_minute.csv', 'w') as f:
    f.write('minute,ignored_speech_lines\n' + ''.join(f'{k},{v}\n' for k, v in sorted(heard_bins.items())))
audio = len({k[:13] + str(int(k[14:16]) // 10) for k in heard_bins}) / 6   # 10-min blocks with speech heard
wakes = counts.get('heard', 0)
acted = [i for i in intents if i.get('action') and i.get('result') not in (None, 'rejected', 'unknown')]
with open(f'{OUT}/summary.txt', 'w') as s:
    s.write(f'start {START.isoformat(timespec="seconds")}\nend   {end.isoformat(timespec="seconds")}\n')
    s.write(f'hours run {hours:.2f}\naudio-present hours (10-min blocks where the mic picked up speech) {audio:.2f}\n')
    s.write(f'ignored-speech lines {sum(heard_bins.values())}\n')
    s.write(f'voice heard events {wakes}, intent events {counts.get("intent",0)}, cmd messages {counts["cmd"]}, state changes {counts["state_change"]}\n')
    s.write(f'false wakes per hour {wakes / hours if hours else 0:.2f}  (pass <= 1.0)\n')
    s.write('commands executed:\n' + ''.join(f'  {json.dumps(i)}\n' for i in acted) if acted else 'commands executed: none\n')
print(open(f'{OUT}/summary.txt').read(), flush=True)
