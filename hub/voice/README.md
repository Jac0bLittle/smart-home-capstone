# Smart Home voice control

This adds the voice component to Jacob Little's Smart Home capstone. It uses
Porcupine's built-in **Computer** wake word, Vosk for local speech recognition,
and the existing node MQTT interface. It does not require ESP32 firmware changes.
Vosk was selected for the first implementation because the command vocabulary is
small and the project needs local speech recognition. Whisper.cpp remains an
alternative if microphone testing shows Vosk is not accurate enough.

## Start here on your Raspberry Pi

1. This folder lives in the repository at `hub/voice`. On the Pi, clone or pull
   the repository and work inside `hub/voice`. Keep the files together.
2. Plug in the Jabra Speak 410 (or other USB microphone/speaker).
3. Open a terminal inside this folder. Run:

```bash
sudo apt update
sudo apt install python3-venv libportaudio2 unzip curl espeak-ng
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p models
curl --fail --location https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip -o models/english.zip
unzip models/english.zip -d models
cp config.example.json config.json
python voice.py --list-devices
```

The model download and Python package setup need internet access. After setup,
Vosk recognition is local. Porcupine requires your own Picovoice AccessKey;
validate a cold start without internet before the demonstration. A completely
local Vosk wake-prefix fallback is included.

4. `config.json` is your local copy and is git-ignored, so machine-specific
   paths and device numbers never get committed. In `config.json`, change `input_device` from `null` to the USB microphone's
   input device number. Leave it null only if the correct microphone is already
   the system default. Confirm the device supports 16 kHz mono recording. If it
   does not, configure ALSA's plug/default input to resample; this package does
   not implement a separate resampler. `--speak` uses the system's default output,
   so set the USB speakerphone as the default speaker in Raspberry Pi audio settings.
5. First test command parsing without any microphone or MQTT connection:

```bash
python voice.py --text
```

Type `turn on the lights`, `set temperature to twenty four degrees`, and
`disarm the alarm`. The first two show TEST ONLY. The last is rejected.
Nothing reaches MQTT unless you explicitly pass `--live`.

6. Test the microphone without controlling hardware, using the no-key fallback:

```bash
python voice.py --wake vosk
```

Say **Computer turn on the lights** as one sentence. This fallback requires the
prefix and command in the same recognized utterance. It is not a dedicated wake
word detector; measure its false wakes separately.

7. For the planned Porcupine wake word, obtain an AccessKey from your Picovoice
   account. Enter it without echoing it into shell history:

```bash
read -rsp 'Picovoice AccessKey: ' PICOVOICE_ACCESS_KEY; echo
export PICOVOICE_ACCESS_KEY
python voice.py --wake porcupine
```

Say **Computer**, pause briefly for the terminal's `Ready for command`, then say
**turn on the lights**. First recognition may take longer while the Vosk model
loads. Initial microphone tests should use printed responses. Add `--speak`
when you are ready to test the speaker.

## Connect it to the existing house

Use the existing broker on `jarvis`. Do not run the project's full `hub/install.sh`
again just to add voice, because it can replace the installed ACL.

The repository's `hub/mosquitto/smarthome.acl` and `make_passwords.sh` now
include the `voice` login, so a fresh hub install creates it automatically.
For the hub that is already running, back up `/etc/mosquitto/smarthome.acl`,
then append the contents of `voice.acl.snippet` once. Keep all existing users. Create a separate voice login
with the broker's existing password file:

```bash
sudo mosquitto_passwd /etc/mosquitto/passwd voice
sudo systemctl restart mosquitto
```

Do not use `mosquitto_passwd -c`, which would replace the password database.
The MQTT broker restart will briefly disconnect the existing nodes. Coordinate
that step with the team when the model is idle.

Set your voice login in the terminal:

```bash
export MQTT_HOST=localhost
export MQTT_PORT=1883
export MQTT_USER=voice
read -rsp 'Voice MQTT password: ' MQTT_PASS; echo
export MQTT_PASS
python voice.py --text --live
```

Use `MQTT_HOST=jarvis.local` when running on a different computer on the project
LAN. Broker credentials are never included in this package. Test typed live
commands first with the supervised model. Then run:

```bash
python voice.py --wake porcupine --live --speak
```

Only one voice process should run at a time because the MQTT client ID is fixed.
Use Ctrl+C to stop. If you see no fresh temperature reading after startup, wait
for the climate node's next live telemetry update (normally every 30 seconds).
The last live reading expires after 65 seconds.

## Supported commands and verified wire format

| Spoken command | Existing command topic | Payload | Confirmation |
|---|---|---|---|
| Turn on the lights | `home/lighting/node1/cmd/power` | plain `1` | `state/power` = numeric 1 |
| Turn off the lights | `home/lighting/node1/cmd/power` | plain `0` | `state/power` = numeric 0 |
| Arm the alarm | `home/alarm/node1/cmd/mode` | plain `armed` | `state/mode` = text armed |
| Set temperature to twenty four degrees | `home/climate/node1/cmd/setpoint_c` | plain `24` | `state/setpoint_c` = numeric 24 |
| What is the temperature | none | none | live `home/climate/node1/tele/temp_c` |

Temperature setpoints accept whole degrees from 18 to 30 Celsius. This changes
the setpoint only, and leaves the node's existing climate mode unchanged.
Lighting power commands switch the existing firmware to manual mode. They do
not automatically restore motion mode after the hold timer. Use the existing
dashboard to return the lights to auto mode. Arming retains the firmware's
10-second exit delay.

The program sends a non-retained command, then `cmd/publish_all` to request a
fresh snapshot. This matters because lighting and alarm firmware may suppress
state publication when the requested state is already active. It confirms only
a matching, non-retained state received while waiting. A broker connection or
publish call alone does not produce a success response. Timeout means **outcome
unknown**, rather than proof that nothing happened. Do not retry automatically.

This first implementation publishes commands at QoS 0 deliberately, instead of
the report's QoS 1 plan, to avoid maintaining a QoS 1 retransmission queue in the
voice client. It verifies the returned state and does not retry. A dropped command
therefore times out. State subscriptions use QoS 1. This protocol has no request
IDs, so a concurrent dashboard command can produce the same matching state. Test
one operator at a time. For strong per-command attribution, the firmware needs
request IDs and correlated acknowledgments in a later revision.

The voice grammar rejects disarming, buzzer silencing and manual heater control.
The ACL omits heater and silence topics. **Mosquitto topic ACLs do not filter
payloads:** allowing the alarm's shared `cmd/mode` topic for arming also gives
that MQTT account technical permission to send `disarmed`. The voice application
never sends it. Broker-enforced arm-only permission would require a separate
arm-only topic or a validated gateway. Plain MQTT matches the current isolated
LAN design; it is not encrypted. Do not expose the broker to the internet.

## Run automatically, after the manual tests pass

The optional `smarthome-voice.service` assumes the package is installed in
`/opt/smarthome/voice`, its virtual environment is `.venv` in that folder, the
existing hub service user is `smarthome`, and its credentials are in
`/etc/smarthome/voice.env`. Copy `voice.env.example` to that location and fill in
real values locally. Keep it readable only by root (systemd reads it before
switching user). Model paths in config.json are relative to the service working
directory. The `smarthome` user must be able to read the package and model.

Install the unit only after those paths and audio access work:

```bash
sudo cp smarthome-voice.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now smarthome-voice
journalctl -u smarthome-voice -f
```

Use `sudo systemctl stop smarthome-voice` before another manual run.
If Porcupine fails offline, change the service's `--wake porcupine` to
`--wake vosk`, reload systemd and restart the service. Audio session access can
differ between a desktop terminal and a system service; verify the USB device
under the service account before the final demo.

## Acceptance tests

Run `python -m unittest discover -s tests -v` for software checks. Then use
`acceptance_trials.csv` to record 20 commands in quiet and another 20 with realistic
demo noise at one meter. Record the spoken command, recognized text, actual
node response, and elapsed time from the end of speech to confirmed response.
Targets from the team report: 18/20 quiet, 16/20 noisy, median response <=2 seconds,
and <=1 false wake per hour. The six-second listening deadline is a timeout,
not a measured two-second response guarantee. Run a separate one-hour false-wake
soak. Disconnect the internet and repeat after a full service restart. Check
wrong phrases, disarming, out-of-range values, node offline and broker restart.

## What has been tested here

Eight automated software tests pass: command parsing, rejected commands,
test-mode isolation, missing configuration, numeric setpoints, timeout behavior,
retained/mismatched state rejection and stale temperature rejection. A local MQTT
broker test with a protocol simulator passed lights on/off, repeated lights-on,
arming, setpoint and live temperature. This is a transport test, not an ESP32 test.

The installed Porcupine package includes the Computer wake word. The development
host does not have PortAudio, so microphone startup was not exercised here. The
Pi setup commands above install `libportaudio2`.

To repeat the optional local MQTT test, install `amqtt>=0.11,<0.12` into a test
virtual environment alongside Paho and run `python tools/check_mqtt.py`. It starts
an isolated broker on 127.0.0.1:18884 and a protocol simulator, never the real house.
It reads `config.example.json`, so it works from a clean clone.

The real USB audio device, Vosk recognition accuracy, Porcupine AccessKey,
Raspberry Pi service startup, installed broker ACL and actual house hardware
still require testing on your Pi. No deployment to the hub has been performed.

## Integration sources

Checked against repository commit `ce99efc96366e00ddccc44f3d237191d60bd5038`:
https://github.com/Jac0bLittle/smart-home-capstone
- `firmware/node/src/main.cpp`: MQTT routing and `publish_all`
- `firmware/node/src/node_lighting.cpp`: power command and manual mode
- `firmware/node/src/node_alarm.cpp`: arm command and exit delay
- `firmware/node/src/node_climate.cpp`: setpoint and 30-second temperature telemetry
- `hub/mosquitto/smarthome.conf`: active ACL path
- `hub/services/hubcommon.py`: existing environment variable names

Official library references:
- https://alphacephei.com/vosk/install
- https://alphacephei.com/vosk/models
- https://github.com/alphacep/vosk-api/blob/master/python/example/test_microphone.py
- https://picovoice.ai/docs/quick-start/porcupine-python/
- https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html
