"""Split the film's soundtrack into five layers that add up to the original.
usage: python3 stems.py ../../src/sound.py events.json outdir"""
import sys, os, wave, numpy as np
src = open(sys.argv[1]).read(); ev, out = sys.argv[2:4]; os.makedirs(out, exist_ok=True)
marks = [('# ---- engine', 'rain'), ('# ---- metal', 'car'), ('# ---- the big moments', 'machine'), ('def horn(', 'impact'), ('# idle rumble', 'horns'), ('# ---- street reverb', 'machine')]
for m, name in marks: assert src.count(m) == 1, m; src = src.replace(m, f'_snap({name!r})\n' + m)
head, tail = src.split('# ---- street reverb'); ST = {}; prev = [0, 0]
def snap(name):
    m, w = G['mix'], G['wet']; a = ST.setdefault(name, [0, 0]); a[0] = a[0] + m - prev[0]; a[1] = a[1] + w - prev[1]; prev[:] = [m.copy(), w.copy()]
G = dict(_snap=snap, __name__='s'); sys.argv = ['sound.py', ev, os.path.join(out, 'check.wav')]; exec(head, G)
i = tail.index('n = int(1.9 * SR)'); j = tail.index('rv = np.stack'); exec(tail[i:j], G); hp, L, SR = G['hp'], G['L'], G['SR']; tot = 0
def fin(mix, wet): rv = np.stack([np.fft.irfft(np.fft.rfft(wet[:, c], G['m']) * np.fft.rfft(G['ir'][:, c], G['m']), G['m'])[:L] for c in (0, 1)], 1); o = mix + rv * .85; return np.stack([hp(o[:, c], 24) for c in (0, 1)], 1)
F = {k: fin(*v) for k, v in ST.items()}; tot = sum(F.values()); film = fin(G['mix'], G['wet']); print('layers add up to the film mix, max error %.1e' % np.abs(tot - film).max()); pk = max(np.abs(v).max() for v in F.values()); g = .95 / pk; norm = .89 / np.abs(np.tanh(film * 1.25)).max()
for k, o in F.items():
    o = o * g; f = int(.02 * SR); o[:f] *= np.linspace(0, 1, f)[:, None]; w = wave.open(os.path.join(out, k + '.wav'), 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((o * 32767).astype('<i2').tobytes()); w.close(); print(k, 'peak %.2f' % np.abs(o).max())
print('page gain before the limiter: %.4f, after: %.4f' % (1.25 / g, norm)); open(os.path.join(out, 'gain.txt'), 'w').write('%.5f %.5f' % (1.25 / g, norm))
