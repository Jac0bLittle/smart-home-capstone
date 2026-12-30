#!/usr/bin/env python3
"""Exact-24 h analysis of the Dec 28-30 false-wake soak on the Mango router.
Usage: python analyze_falsewake_24h.py <folder>   (folder = copy of hub ~/results/voice_falsewake_2026-12-28)
Writes <folder>/SUMMARY_24H.md and prints it.

Rules (decided during the run):
- Playback started 23:28:11 EST Dec 28 (real time). The hub clock ran ~13 s slow, so hub timestamps get +13 s.
- Films were paused 17:47:24-18:32:40 Dec 29 (45:16) for the voice timing / voice-over-movie tests.
  Wakes in the pause are counted separately, not as false wakes; the playlist clock stops during it.
- The cut is exactly 24 h of playback: 23:28:11 Dec 28 -> 00:13:27 Dec 30 real.
- Board moves for the far-side test (10:42:05-10:59:50 Dec 29, hub clock) are excluded from uptime and latency.
- The passive monitor's own cmd/ping and cmd/publish_all messages are not voice commands.
"""
import csv, datetime as dt, json, statistics as st, sys

TZ = dt.timezone(dt.timedelta(hours=-5))
HUB_SLOW = dt.timedelta(seconds=13)
T = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=TZ)
START = T('2026-12-28T23:28:11')
PAUSE = (T('2026-12-29T17:47:24'), T('2026-12-29T18:32:40'))
CUT = START + dt.timedelta(hours=24) + (PAUSE[1] - PAUSE[0])
MOVE = (T('2026-12-29T10:42:05') + HUB_SLOW, T('2026-12-29T10:59:50') + HUB_SLOW)  # annotated in hub time
PLAYLIST = [('You Can See Everything', '2:54:22'), ('Brokeback Mountain', '2:14:16'), ('Primetime', '1:49:49'),
            ('Thank You For Smoking', '1:32:07'), ('The Princess Bride', '1:38:38'),
            ('2001: A Space Odyssey', '2:28:51'), ('Bugonia', '1:58:19'), ('Call Me By Your Name', '2:12:00'),
            ('Eyes Wide Shut', '2:39:11'), ('mother!', '2:01:12'), ('I Saw the TV Glow', '1:40:07'),
            ('Fantastic Mr. Fox', '1:26:44')]
BOARDS = ['climate', 'alarm', 'lighting']


def secs(hms):
    h, m, s = map(int, hms.split(':'))
    return h * 3600 + m * 60 + s


def hub(s):
    """Parse a hub timestamp (either offset style) and convert to real time."""
    s = s.strip()
    if len(s) > 5 and s[-5] in '+-' and s[-3] != ':':
        s = s[:-2] + ':' + s[-2:]
    return dt.datetime.fromisoformat(s) + HUB_SLOW


def playback_s(t):
    """Seconds of playback at real time t, or None if inside the pause or outside the run."""
    if t < START or t >= CUT or PAUSE[0] <= t < PAUSE[1]:
        return None
    s = (t - START).total_seconds()
    if t >= PAUSE[1]:
        s -= (PAUSE[1] - PAUSE[0]).total_seconds()
    return s


def film_at(s):
    t0 = 0
    for name, d in PLAYLIST:
        if s < t0 + secs(d):
            return name
        t0 += secs(d)
    return 'after playlist'


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))]


def main():
    f = sys.argv[1]
    in_run = lambda t: START <= t < CUT
    ev = [r for r in csv.DictReader(open(f'{f}/events.csv'))]
    for r in ev:
        r['t'] = hub(r['time'])
    intents = [dict(json.loads(r['payload']), t=r['t']) for r in ev if r['kind'] == 'intent' and in_run(r['t'])]
    play = [i for i in intents if playback_s(i['t']) is not None]
    paused = [i for i in intents if PAUSE[0] <= i['t'] < PAUSE[1]]
    voice_cmds = [r for r in ev if r['kind'] == 'cmd' and in_run(r['t']) and playback_s(r['t']) is not None
                  and not r['topic'].endswith(('/cmd/ping', '/cmd/publish_all'))]
    ran = [i for i in play if i.get('result') == 'ok']
    kinds = {}
    for i in play:
        kinds[i.get('result')] = kinds.get(i.get('result'), 0) + 1

    out = [f'# False-wake soak on the Mango, exactly 24 h of playback', '',
           f'Real time {START:%b %d %H:%M:%S} to {CUT:%b %d %H:%M:%S} EST, minus the pause '
           f'{PAUSE[0]:%H:%M:%S}-{PAUSE[1]:%H:%M:%S} ({PAUSE[1]-PAUSE[0]}) for the voice tests. '
           'Hub timestamps corrected +13 s.', '',
           f'**False wakes: {len(play)} in 24.00 h = {len(play)/24:.2f}/h** (target <= 1/h: '
           f'{"PASS" if len(play) <= 24 else "FAIL"}). Results: {kinds}.', '',
           f'**Commands executed from film audio: {len(ran)}**; voice cmd messages to boards: {len(voice_cmds)}.',
           f'Wakes during the pause (the deliberate voice tests): {len(paused)}.', '',
           '| # | Film | Played (h) | Wakes | Wakes/h | Ran |', '|---|---|---|---|---|---|']
    t0 = 0
    for k, (name, d) in enumerate(PLAYLIST, 1):
        a, b = t0, min(t0 + secs(d), 24 * 3600)
        t0 += secs(d)
        if a >= 24 * 3600:
            break
        w = [i for i in play if a <= playback_s(i['t']) < b]
        h = (b - a) / 3600
        part = ' (partial)' if b < a + secs(d) else ''
        out.append(f'| {k} | {name}{part} | {h:.2f} | {len(w)} | {len(w)/h:.1f} | '
                   f'{sum(i.get("result") == "ok" for i in w)} |')
    for i in ran:
        out.append(f'- RAN {i["t"]:%H:%M:%S} "{i["text"]}" -> {i["action"]} {i.get("value")}')
    hours = {}
    for i in play:
        hours[int(playback_s(i['t']) // 3600)] = hours.get(int(playback_s(i['t']) // 3600), 0) + 1
    out += ['', 'Wakes per playback hour: ' + ' '.join(str(hours.get(h, 0)) for h in range(24)),
            f'Hours with 0 wakes: {sum(hours.get(h, 0) == 0 for h in range(24))}/24; '
            f'hours over 1: {sum(hours.get(h, 0) > 1 for h in range(24))}/24; max in one hour: '
            f'{max(hours.values()) if hours else 0}.']

    # system health over the whole real span (pause included), board metrics minus the move window
    moved = lambda t: MOVE[0] <= t < MOVE[1]
    stt = [r for r in csv.DictReader(open(f'{f}/extra/status.csv'))]
    offl = [r for r in stt if r['status'] != 'online' and in_run(hub(r['ts'])) and not moved(hub(r['ts']))]
    offl_move = [r for r in stt if r['status'] != 'online' and moved(hub(r['ts']))]
    lat = [r for r in csv.DictReader(open(f'{f}/extra/latency.csv')) if in_run(hub(r['ts'])) and not moved(hub(r['ts']))]
    out += ['', '## Boards (1 ping per board per minute; far-side move window excluded)', '',
            f'Offline events outside the move window: {len(offl)}'
            + (': ' + '; '.join(f'{r["ts"]} {r["node"]} {r["status"]}' for r in offl) if offl else '')
            + f'. (During the planned move: {len(offl_move)}, expected.)', '',
            '| Board | Pings | Lost | Median ms | p95 ms | Max ms |', '|---|---|---|---|---|---|']
    allv = []
    for b in BOARDS:
        rs = [r for r in lat if r['node'] == b]
        v = [float(r['rtt_ms']) for r in rs if r['rtt_ms'] not in ('lost', '')]
        allv += v
        out.append(f'| {b} | {len(rs)} | {len(rs)-len(v)} | {st.median(v):.1f} | {pct(v,95):.1f} | {max(v):.1f} |')
    out.append(f'| all | {len(lat)} | {len(lat)-len(allv)} | {st.median(allv):.1f} | {pct(allv,95):.1f} | '
               f'{max(allv):.1f} |')

    vo = [r for r in csv.DictReader(open(f'{f}/extra/voice.csv')) if in_run(hub(r['ts']))]
    cpu = [float(r['cpu_pct_one_core']) for r in vo if r['cpu_pct_one_core']]
    rss = [float(r['rss_mb']) for r in vo]
    pids = sorted({r['pid'] for r in vo})
    hs = [r for r in csv.reader(open(f'{f}/hub_soak.csv')) if r and in_run(hub(r[0]))]
    temp = [float(r[1].replace("'C", '')) for r in hs]
    thr = sorted({r[2] for r in hs})
    mem = [float(r[3]) for r in hs]
    out += ['', '## Hub', '',
            f'Voice service PID(s) {pids} (no restarts if one); CPU % of one core median {st.median(cpu):.1f}, '
            f'p95 {pct(cpu,95):.1f}, max {max(cpu):.1f} ({len(cpu)} min samples); RSS {min(rss):.0f}-{max(rss):.0f} MB.',
            f'CPU temperature {min(temp):.1f}-{max(temp):.1f} C (median {st.median(temp):.1f}); '
            f'throttle flags seen {thr}; memory used {min(mem):.0f}-{max(mem):.0f} MB ({len(hs)} samples).']
    text = '\n'.join(out) + '\n'
    open(f'{f}/SUMMARY_24H.md', 'w').write(text)
    print(text)


if __name__ == '__main__':
    main()
