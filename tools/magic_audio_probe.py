"""Verify native BlackHole input by following a short test tone through Magic to Blender."""

import argparse
import json
import subprocess
import time
from urllib.request import urlopen

from live_rehearsal_capture import blackhole, cue


def snapshot():
    with urlopen('http://127.0.0.1:9210/api/state', timeout=4) as source:
        return json.load(source)


def values(state, field, default):
    if state.get('scene') == 'SYNTH-BORG':
        return state['osc']['received'], state['values']['vj_' + field]
    row = ((state.get('osc') or {}).get('addresses') or {}).get('/vj/' + field) or {}
    return row.get('n', 0), row.get('v', [default])[0]


def verify(dashboard):
    device = blackhole()
    city = dashboard is None
    if city:
        if snapshot().get('scene') != 'SYNTH-BORG':
            raise ValueError('Start SYNTH-BORG before the input check.')
    else:
        cue(dashboard, 'build')
    time.sleep(1.0)
    baseline = snapshot()
    baseline_count, baseline_bass = values(baseline, 'bass', 0.0)
    player = subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-re', '-f', 'lavfi', '-i',
                               'sine=frequency=56:sample_rate=48000:duration=7', '-af', 'volume=4', '-ac', '2',
                               '-f', 'audiotoolbox', '-audio_device_index', device, '-'], stdout=subprocess.DEVNULL)
    try:
        samples = []
        for _ in range(10):
            time.sleep(0.45)
            state = snapshot()
            count, bass = values(state, 'bass', 0.0)
            _, level = values(state, 'level', 0.50)
            samples.append((count, bass, level))
        peak = max(bass for _, bass, _ in samples)
        counter = 'new_osc_packets' if city else 'new_bass_messages'
        result = {'baseline_bass': baseline_bass, 'tone_bass_peak': peak,
                  'tone_level_peak': max(level for _, _, level in samples),
                  counter: max(count for count, _, _ in samples) - baseline_count}
    finally:
        if player.poll() is None:
            player.terminate()
            player.wait(timeout=5)
        if not city:
            cue(dashboard, 'safe')
    ok = result[counter] > 0 and peak - baseline_bass > 0.02
    if city:
        end = time.monotonic() + 8
        while True:
            state = snapshot()
            _, bass = values(state, 'bass', 0)
            if bass <= baseline_bass + 0.02 or time.monotonic() >= end:
                break
            time.sleep(0.2)
        result.update(after_bass=bass, version=state['version'],
                      errors=state['osc']['errors'] - baseline['osc']['errors'],
                      frames=state['syphon']['frames'] - baseline['syphon']['frames'])
        ok = ok and bass <= baseline_bass + 0.02 and result['errors'] == 0 and result['frames'] > 0
    print(json.dumps(result, indent=2))
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dashboard', default='http://127.0.0.1:8766')
    parser.add_argument('--borg', action='store_true', help='Check the live city without changing the dashboard.')
    args = parser.parse_args()
    return verify(None if args.borg else args.dashboard)


if __name__ == '__main__':
    raise SystemExit(main())
