"""Synthesize SFX track from events json. Usage: python3 audio.py events.json out.wav"""
import json, sys, wave
import numpy as np
SR = 44100
d = json.load(open(sys.argv[1]))
n = int(d['dur'] * SR) + SR
mix = np.zeros(n)
PENTA = [0, 2, 4, 7, 9]
def note(midi, dur, amp, kind='pluck'):
    f = 440 * 2 ** ((midi - 69) / 12); tt = np.arange(int(dur * SR)) / SR
    if kind == 'pluck':
        s = (np.sin(2*np.pi*f*tt) + 0.3*np.sin(4*np.pi*f*tt)) * np.exp(-tt * 9)
    else:
        s = (np.sin(2*np.pi*f*tt) + 0.5*np.sin(2*np.pi*f*1.5*tt) + 0.3*np.sin(4*np.pi*f*tt)) * np.exp(-tt * 3)
    s[:200] *= np.linspace(0, 1, 200)
    return s * amp
def add(t, s):
    i = int(t * SR); mix[i:i+len(s)] += s[:max(0, n-i)]
last = {}
rng = np.random.default_rng(1)
for t, kind, team, idx in d['events']:
    if kind == 'bounce':
        if t - last.get(team, -1) < 0.06: continue
        last[team] = t
        step = idx % 5; octv = idx // 5
        add(t, note(60 + 12*octv + PENTA[step] + (0 if team == 0 else 7), 0.35, 0.22))
    elif kind == 'break':
        for k, m in enumerate((84, 88, 91)):
            add(t + k*0.04, note(m, 0.9, 0.18, 'chime'))
        nz = rng.standard_normal(int(0.25*SR)) * np.exp(-np.arange(int(0.25*SR))/SR*18) * 0.12
        add(t, nz)
    elif kind == 'clack':
        add(t, rng.standard_normal(int(0.03*SR)) * np.exp(-np.arange(int(0.03*SR))/SR*120) * 0.3)
if d['done_t']:
    for k, m in enumerate((72, 76, 79, 84)):
        add(d['done_t'] + 0.3 + k*0.12, note(m, 1.2, 0.2, 'chime'))
mix = mix[:int(d['dur']*SR)]
mix = np.tanh(mix * 1.2) / 1.2
pcm = (mix / max(1e-6, np.abs(mix).max()) * 0.9 * 32767).astype(np.int16)
w = wave.open(sys.argv[2], 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes()); w.close()
