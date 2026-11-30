"""MQTT 3.1.1 connection with explicit, fresh node-state confirmation."""
import json
import math
import os
import threading
import time
from core import at_path


class MqttLink:
    def __init__(self, config):
        import paho.mqtt.client as mqtt
        self.config = config
        self.connected = threading.Event()
        self.condition = threading.Condition()
        self.pending = None
        self.temperatures = {}
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id='smart-home-voice', clean_session=True,
                                  protocol=mqtt.MQTTv311)
        username = os.environ.get('MQTT_USER')
        password = os.environ.get('MQTT_PASS')
        if not username or not password:
            raise ValueError('Set MQTT_USER and MQTT_PASS for the restricted voice account')
        self.client.username_pw_set(username, password)
        if config['mqtt'].get('tls', False):
            self.client.tls_set(ca_certs=config['mqtt'].get('ca_file'))
        self.client.on_connect = self._connect
        self.client.on_disconnect = self._disconnect
        self.client.on_subscribe = self._subscribed
        self.client.on_message = self._message
        self.client.connect_timeout = 5
        self.client.connect(os.environ.get('MQTT_HOST', config['mqtt']['host']), int(os.environ.get('MQTT_PORT', config['mqtt']['port'])), 30)
        self.client.loop_start()
        if not self.connected.wait(5):
            self.close()
            raise RuntimeError('Broker connection was not accepted within 5 seconds')

    def _connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            topics = {b['state_topic'] for b in self.config['bindings'].values()}
            client.subscribe([(t, 1) for t in topics])

    def _subscribed(self, client, userdata, mid, reason_codes, properties):
        if reason_codes and all(int(code.value) < 128 for code in reason_codes):
            self.connected.set()

    def _disconnect(self, client, userdata, flags, reason_code, properties):
        self.connected.clear()
        with self.condition:
            self.pending = None
            self.temperatures.clear()
            self.condition.notify_all()

    def _message(self, client, userdata, message):
        try:
            raw = message.payload.decode('utf-8')
            with self.condition:
                b = self.config['bindings'].get('temperature_read', {})
                # Retained values might be arbitrarily old. Wait for live telemetry.
                if message.topic == b.get('state_topic') and not message.retain:
                    value = json.loads(raw) if b['state_encoding'] == 'json' else raw
                    temperature = float(at_path(value, b.get('state_path', '')))
                    if math.isfinite(temperature):
                        self.temperatures[message.topic] = (time.monotonic(), temperature)
                pending = self.pending
                if pending and not message.retain and message.topic == pending['binding']['state_topic']:
                    binding = pending['binding']
                    value = json.loads(raw) if binding['state_encoding'] == 'json' else raw
                    value = at_path(value, binding.get('state_path', ''))
                    if value == pending['expected']:
                        pending['confirmed'] = True
                self.condition.notify_all()
        except (ValueError, KeyError, TypeError, UnicodeError):
            return

    def command(self, binding, payload, expected):
        with self.condition:
            if not self.connected.is_set():
                raise RuntimeError('Broker disconnected; command not sent')
            pending = {'binding': binding, 'expected': expected, 'confirmed': False}
            self.pending = pending
            try:
                # QoS 0 intentionally prevents stored unacknowledged commands replaying
                # after reconnection. Node state, rather than PUBACK, confirms execution.
                info = self.client.publish(binding['command_topic'], payload, qos=0, retain=False)
                if info.rc != 0:
                    raise RuntimeError('Broker unavailable; command delivery uncertain')
                # Existing firmware suppresses unchanged state updates. Request a
                # fresh snapshot after the command, including idempotent commands.
                refresh = binding.get('refresh_topic')
                if refresh:
                    self.client.publish(refresh, 'voice', qos=0, retain=False)
                deadline = time.monotonic() + self.config.get('confirmation_timeout_s', 4)
                while not pending['confirmed']:
                    if not self.connected.is_set():
                        raise RuntimeError('Connection lost; command outcome unknown')
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError('No matching node state received; command outcome unknown')
                    self.condition.wait(remaining)
            finally:
                self.pending = None

    def read_temperature(self, binding):
        with self.condition:
            entry = self.temperatures.get(binding['state_topic'])
            if not self.connected.is_set() or not entry or time.monotonic() - entry[0] > self.config.get('temperature_max_age_s', 65):
                raise RuntimeError('No fresh live temperature reading available')
            return entry[1]

    def close(self):
        self.client.disconnect()
        self.client.loop_stop()
