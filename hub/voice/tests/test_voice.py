import sys
import unittest
import threading
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import parse_command, expand, perform, validate_binding, Command
from mqtt_link import MqttLink


class VoiceTests(unittest.TestCase):
    def test_supported_commands(self):
        for spoken, action, value in [
            ('Turn on the lights!', 'lights_on', None),
            ('turn the lights off', 'lights_off', None),
            ('arm the alarm', 'alarm_arm', None),
            ('what is the temperature?', 'temperature_read', None),
            ('set temperature to twenty-four degrees', 'temperature_set', 24),
            ('set the temperature to 18', 'temperature_set', 18),
            ('set temperature to thirty degrees', 'temperature_set', 30)]:
            self.assertEqual(parse_command(spoken), Command(action, value))

    def test_rejects_dangerous_ambiguous_and_out_of_range(self):
        for spoken in ['disarm the alarm', 'turn on the heater', 'do not arm the alarm',
                       'turn on the lights and arm the alarm', 'set temperature to 31',
                       'set temperature to seventeen', 'set temperature to -20',
                       'turn on the light', 'random speech']:
            with self.subTest(spoken=spoken):
                self.assertIsNone(parse_command(spoken))

    def test_test_mode_never_calls_transport(self):
        class Forbidden:
            def command(self, *args):
                raise AssertionError('Test mode published a command')
        self.assertIn('Nothing sent', perform(Command('lights_on'), {}, Forbidden()))

    def test_blank_live_binding_rejected(self):
        with self.assertRaises(ValueError):
            validate_binding({'state_topic': ''}, 'lights_on')

    def test_temperature_json_remains_number(self):
        self.assertEqual(expand({'setpoint': '{value}'}, 24), {'setpoint': 24})

    def test_no_success_on_confirmation_timeout(self):
        class Timeout:
            def command(self, *args):
                raise TimeoutError('no state')
        b={'command_topic':'home/lights/cmd','command_encoding':'json', 'payload':True,
           'state_topic':'home/lights/state','state_encoding':'json','expected':True}
        with self.assertRaises(TimeoutError):
            perform(Command('lights_on'), {'live':True,'bindings':{'lights_on':b}}, Timeout())

    def test_retained_and_mismatched_state_cannot_confirm(self):
        link=MqttLink.__new__(MqttLink)
        link.condition=threading.Condition()
        link.config={'bindings':{}}
        link.temperatures={}
        link.pending={'binding':{'state_topic':'home/lights/state','state_encoding':'json',
                                 'state_path':'on'},'expected':True,'confirmed':False}
        def send(payload, retain=False, topic='home/lights/state'):
            link._message(None,None,SimpleNamespace(topic=topic,payload=payload,retain=retain))
        send(b'{"on":true}',True)
        self.assertFalse(link.pending['confirmed'])
        send(b'{"on":false}')
        self.assertFalse(link.pending['confirmed'])
        send(b'{"on":true}',topic='home/other/state')
        self.assertFalse(link.pending['confirmed'])
        send(b'not json')
        self.assertFalse(link.pending['confirmed'])
        send(b'{"on":true}')
        self.assertTrue(link.pending['confirmed'])

    def test_stale_temperature_rejected(self):
        link=MqttLink.__new__(MqttLink)
        link.condition=threading.Condition();link.connected=threading.Event();link.connected.set()
        link.config={}
        link.temperatures={'temp':(0,24.0)}
        with self.assertRaises(RuntimeError):link.read_temperature({'state_topic':'temp'})

if __name__=='__main__':unittest.main()
