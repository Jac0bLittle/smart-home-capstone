"""Command parsing and application logic, independent of microphone libraries."""
import json
import re
from dataclasses import dataclass

NUMBERS = dict(zip(['eighteen', 'nineteen', 'twenty', 'twenty one', 'twenty two',
                    'twenty three', 'twenty four', 'twenty five', 'twenty six',
                    'twenty seven', 'twenty eight', 'twenty nine', 'thirty'], range(18, 31)))

@dataclass(frozen=True)
class Command:
    action: str
    value: int | None = None


def parse_command(text):
    if re.search(r'-\s*\d', text):
        return None
    text = re.sub(r'[^a-z0-9 ]', ' ', text.lower())
    text = ' '.join(text.split())
    fixed = {'turn on the lights': 'lights_on', 'turn the lights on': 'lights_on',
             'turn off the lights': 'lights_off', 'turn the lights off': 'lights_off',
             'arm the alarm': 'alarm_arm', 'what is the temperature': 'temperature_read'}
    if text in fixed:
        return Command(fixed[text])
    match = re.fullmatch(r'set (?:the )?temperature to ([a-z0-9 ]+?)(?: degrees)?', text)
    if match:
        phrase = match[1]
        number = int(phrase) if phrase.isdigit() else NUMBERS.get(phrase)
        if number is not None and 18 <= number <= 30:
            return Command('temperature_set', number)
    return None


def at_path(payload, path):
    """Extract dot-separated JSON keys, or use the entire scalar payload."""
    if not path:
        return payload
    for key in path.split('.'):
        payload = payload[key]
    return payload


def expand(value, number):
    """The exact JSON string {value} becomes a numeric setpoint."""
    if value == '{value}':
        return number
    if isinstance(value, dict):
        return {k: expand(v, number) for k, v in value.items()}
    if isinstance(value, list):
        return [expand(v, number) for v in value]
    return value


def wire_payload(value, encoding):
    if encoding == 'json':
        return json.dumps(value, separators=(',', ':'))
    if encoding == 'text':
        return str(value)
    raise ValueError('encoding must be json or text')


def validate_binding(binding, action):
    required = ['state_topic', 'state_encoding']
    if action != 'temperature_read':
        required += ['command_topic', 'command_encoding', 'payload', 'expected']
    for key in required:
        if key not in binding or binding[key] is None or binding[key] == '':
            raise ValueError(f'{action}: configure {key} from the real node firmware')
    for key in ['state_topic', 'command_topic']:
        if key in binding and any(c in binding[key] for c in ['+', '#', '\x00']):
            raise ValueError('Use exact MQTT topics, without wildcards')


def perform(command, config, transport=None):
    if command is None:
        return 'I did not recognize a supported command.'
    if not config.get('live', False):
        return f'TEST ONLY: {command.action}, value={command.value}. Nothing sent.'
    binding = config['bindings'][command.action]
    validate_binding(binding, command.action)
    if command.action == 'temperature_read':
        value = transport.read_temperature(binding)
        return f'The temperature is {value:g} degrees Celsius.'
    payload = expand(binding['payload'], command.value)
    expected = expand(binding['expected'], command.value)
    transport.command(binding, wire_payload(payload, binding['command_encoding']), expected)
    return {'lights_on': 'The lights are on.', 'lights_off': 'The lights are off.',
            'alarm_arm': 'The alarm is armed.',
            'temperature_set': f'The setpoint is {command.value} degrees Celsius.'}[command.action]
