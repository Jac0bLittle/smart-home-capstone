#!/usr/bin/env python3
"""Computer wake word + Vosk command recognition + MQTT controls."""
import argparse
import json
import logging
import os
import struct
import subprocess
import time
from pathlib import Path
from core import NUMBERS, parse_command, perform, validate_binding


def listen(config, wake):
    import sounddevice as sd
    from vosk import Model, KaldiRecognizer
    # Model cached between utterances. Audio closes before processing or speaking.
    if not hasattr(listen, 'model'):
        listen.model = Model(config['vosk_model'])
    detector = None
    try:
        if wake == 'porcupine':
            import pvporcupine
            key = os.environ.get('PICOVOICE_ACCESS_KEY')
            if not key:
                raise ValueError('Set PICOVOICE_ACCESS_KEY, or select --wake vosk')
            detector = pvporcupine.create(access_key=key, keywords=['computer'])
            rate, block = detector.sample_rate, detector.frame_length
        else:
            rate, block = 16000, 512
        rec = KaldiRecognizer(listen.model, rate)
        deadline = None
        with sd.RawInputStream(samplerate=rate, blocksize=block,
                               device=config.get('input_device'), dtype='int16', channels=1) as stream:
            print('Listening. Say Computer, pause briefly, then your command.', flush=True)
            while True:
                data, overflow = stream.read(block)
                if overflow:
                    rec.Reset()
                    deadline = None
                    logging.warning('Microphone overflow; discarded current command')
                    continue
                data = bytes(data)
                if detector and deadline is None:
                    pcm = struct.unpack('<' + 'h' * block, data)
                    if detector.process(pcm) >= 0:
                        rec.Reset()
                        deadline = time.monotonic() + 6
                        print('Ready for command.', flush=True)
                    continue
                if rec.AcceptWaveform(data):
                    result = json.loads(rec.Result()).get('text', '')
                    if not result:
                        continue
                    if detector:
                        return result
                    # Offline fallback requires the prefix in the SAME utterance.
                    if result.startswith('computer '):
                        return result[len('computer '):]
                    print('Ignored speech without Computer prefix.', flush=True)
                if deadline and time.monotonic() >= deadline:
                    return json.loads(rec.FinalResult()).get('text', '')
    finally:
        if detector:
            detector.delete()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', default='config.json')
    p.add_argument('--text', action='store_true', help='Type commands instead of using the microphone')
    p.add_argument('--list-devices', action='store_true')
    p.add_argument('--wake', choices=['porcupine', 'vosk'], default='porcupine')
    p.add_argument('--live', action='store_true', help='Explicitly enable MQTT writes')
    p.add_argument('--speak', action='store_true', help='Speak using installed espeak-ng')
    args = p.parse_args()
    if args.list_devices:
        import sounddevice as sd
        print(sd.query_devices())
        return
    config = json.loads(Path(args.config).read_text())
    config['live'] = args.live
    link = None
    if args.live:
        for action, binding in config['bindings'].items():
            validate_binding(binding, action)
        from mqtt_link import MqttLink
        link = MqttLink(config)
    try:
        while True:
            phrase = input('Command (quit to exit): ') if args.text else listen(config, args.wake)
            if args.text and phrase.strip().lower() == 'quit':
                break
            print('Heard:', phrase, flush=True)
            try:
                answer = perform(parse_command(phrase), config, link)
            except (ValueError, RuntimeError, TimeoutError, KeyError) as error:
                answer = str(error)
            print(answer, flush=True)
            if args.speak:
                try:
                    subprocess.run(['espeak-ng', answer], check=True, timeout=15)
                except (FileNotFoundError, subprocess.SubprocessError) as error:
                    logging.warning('Speech output unavailable: %s', error)
    except (KeyboardInterrupt, EOFError):
        print('\nStopped.')
    finally:
        if link:
            link.close()


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    try:
        main()
    except Exception as error:
        raise SystemExit(f'Startup failed: {error}')
