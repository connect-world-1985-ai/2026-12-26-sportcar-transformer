"""Synthesised soundtrack, driven by the same choreography data as the picture. Needs numpy only.
usage: python3 sound.py events.json out.wav"""
import numpy as np, json, sys, wave
SR = 48000; E = json.load(open(sys.argv[1])); FPS, N = E['fps'], E['n']; DUR = N / FPS; L = int(DUR * SR); g = np.random.default_rng(5); T = np.arange(L) / SR
mix = np.zeros((L, 2)); wet = np.zeros((L, 2))
def lp(x, fc):      # FFT brickwall-ish filter with soft slope
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / np.sqrt(1 + (f / fc) ** 6), len(x))
def hp(x, fc): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X * (f / fc) ** 3 / np.sqrt(1 + (f / fc) ** 6), len(x))
bp = lambda x, a, b: hp(lp(x, b), a)
def put(x, t, gain=1., pan=0., send=.25):
    i = int(t * SR); 
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), L - i)
    if n <= 0: return
    a = (pan + 1) * np.pi / 4; s = np.stack([x[:n] * np.cos(a), x[:n] * np.sin(a)], 1) * gain * 1.2; mix[i:i + n] += s; wet[i:i + n] += s * send
fr = lambda f: (f - 1) / FPS; F = np.arange(1, N + 1); up = lambda v: np.interp(T, fr(F), v)
noise = lambda n: g.normal(size=n)
# ---- city rain bed and low hum
for ch in (0, 1): mix[:, ch] += bp(noise(L), 700, 9000) * .020 + bp(noise(L), 90, 420) * .016 + lp(noise(L), 55) * .05
for _ in range(900): n = int(.012 * SR); put(np.sin(2 * np.pi * g.uniform(1500, 5200) * np.arange(n) / SR) * np.exp(-np.arange(n) / SR * 420), g.uniform(0, DUR), g.uniform(.004, .016), g.uniform(-1, 1), .3)
# ---- engine: firing harmonics through gear changes, then blip-down under braking
v = np.array(E['speed']); f = F; rpm = np.interp(f, [1, 26, 27, 34, 62, 63, 70, 82, 92, 108, 126, 150, 172], [6400, 8300, 8300, 6300, 8500, 8500, 6700, 7700, 5200, 4100, 2300, 1300, 700]); r = up(rpm) * (1 + .004 * lp(noise(L), 12) * 25); ph = np.cumsum(r / 60 * 4 / SR) * 2 * np.pi       # V8: four bangs per revolution
throttle = up(np.interp(f, [1, 26, 28, 34, 62, 64, 70, 80, 86, 104, 126, 172], [1, 1, .35, 1, 1, .35, 1, .9, .3, .35, .25, 0])); eng = np.zeros(L)
for k, a in ((.25, .35), (.5, .8), (1, 1), (1.5, .45), (2, .6), (2.5, .25), (3, .36), (4, .24), (5, .15), (6, .10), (8, .05)): eng += a * np.sin(ph * k + .7 * k + .35 * np.sin(ph * .5))
eng = np.tanh(eng * 1.5) ; eng = eng + .30 * bp(noise(L), 200, 2600) * (1 + np.sin(ph)) ; near = np.interp(f, [1, 40, 60, 80, 104, 128, 200], [.75, .9, 1, 1, .75, .8, .6]); pan = up(np.interp(f, [1, 56, 80, 104, 128], [0, -.1, .45, .35, -.1]))
eng = lp(eng, 5200) * throttle ** .8 * up(near) * .23; mix[:, 0] += eng * np.cos((pan + 1) * np.pi / 4) * 1.3; mix[:, 1] += eng * np.sin((pan + 1) * np.pi / 4) * 1.3; wet += eng[:, None] * .3
wind = bp(noise(L), 250, 3200) * up(np.clip(v / 22, 0, 1) ** 2) * .055; mix += wind[:, None]
for a, b in ((27, 34), (63, 70)): n = int(.16 * SR); put(lp(noise(n), 900) * np.exp(-np.arange(n) / SR * 26), fr(a + 1), .55, .1, .5)       # gear-change crackle
# ---- tyre slide on wet road
sl = up(np.interp(f, [82, 92, 104, 126, 137, 141], [0, .5, 1, .8, .4, 0])); fq = 820 + 160 * np.sin(2 * np.pi * 2.1 * T) + 60 * lp(noise(L), 20) * 20; sq = np.sin(2 * np.pi * np.cumsum(fq) / SR) + .6 * np.sin(2 * np.pi * np.cumsum(fq * 1.49) / SR) + .4 * np.sin(2 * np.pi * np.cumsum(fq * 2.03) / SR); sq = sq * (1 + .6 * lp(noise(L), 60) * 8) * .035 + bp(noise(L), 900, 7000) * .10; mix += (sq * sl)[:, None]; wet += (sq * sl * .4)[:, None]
# ---- metal: modal hits, servos
def clank(size, bright=1.):
    n = int((.35 + size * 1.3) * SR); t = np.arange(n) / SR; b = 310 / (size + .28); x = np.zeros(n)
    for m in (1, 1.51, 2.27, 2.94, 3.76, 4.93, 6.21, 7.87): x += g.uniform(.4, 1) / m ** .6 * np.sin(2 * np.pi * b * m * g.uniform(.97, 1.03) * t + g.uniform(0, 6)) * np.exp(-t * (5 + 3.2 * m) / (size + .35))
    k = int(.03 * SR); x[:k] += noise(k) * np.exp(-np.arange(k) / SR * 180) * 2.2 * bright; return np.tanh(x * .8)
def thud(f0, dec, n=1.4): t = np.arange(int(n * SR)) / SR; return np.sin(2 * np.pi * (f0 * t + f0 * .9 * (1 - np.exp(-t * 22)) / 22)) * np.exp(-t * dec)
def servo(d, a, b, rough=.10): t = np.arange(int(d * SR)) / SR; u = t / d; q = a + (b - a) * (u * u * (3 - 2 * u)); p = 2 * np.pi * np.cumsum(q) / SR; e = np.minimum(1, np.minimum(t / .02, (d - t) / .03)); return (np.sign(np.sin(p)) * .28 + np.sin(p * 2.01 + 1.8 * np.sin(p * .5)) * .5 + rough * bp(noise(len(t)), 1200, 6000) * 2) * e
hits = sorted(E['ev']); last = -9
for t, kind, size, name, px in hits:
    if t >= N: continue
    if kind == 'lock':
        if size < .3 and g.random() < .55: continue
        gain = .09 + .34 * size; put(clank(size, 1.2), fr(t) - .01, gain * g.uniform(.7, 1.15), px, .35)
        if size >= .5: put(thud(62 + 30 * g.random(), 11, .5), fr(t) - .01, .16 * size, px, .1)
    elif size >= .35 or g.random() < .25: a = g.uniform(130, 520); d = g.uniform(.28, .85); put(servo(d, a, a * g.choice([.5, .67, 1.6, 2.2, 2.8])), fr(t), .030 + .040 * size * g.random(), px, .3)
t0 = fr(112); n = int((fr(300) - t0) * SR); tt = np.arange(n) / SR; u = tt / tt[-1]          # deep morphing growl under the whole change
q = 46 + 34 * u + 7 * np.sin(2 * np.pi * .9 * tt) + 5 * np.sign(np.sin(2 * np.pi * 2.6 * tt)); p = 2 * np.pi * np.cumsum(q) / SR; gr = np.tanh(2.6 * (np.sin(p) + .6 * np.sin(p * 2 + 2.4 * np.sin(p * .25)) + .4 * np.sin(p * 3.02 + 3 * np.sin(2 * np.pi * 7 * tt)))); put(lp(gr, 900) * np.minimum(1, u * 8) * np.minimum(1, (1 - u) * 6), t0, .17, 0, .3)
for f0 in (108, 134, 160, 186, 214, 240, 266, 288):      # signature stuttering pitch drops
    d = .55; t = np.arange(int(d * SR)) / SR; st = np.floor(t * 15) / 15; q = 950 * 2 ** (-st * g.uniform(2.2, 4.0)) * g.uniform(.6, 1.2); x = np.sin(2 * np.pi * np.cumsum(q) / SR + 2.2 * np.sin(2 * np.pi * np.cumsum(q * .5) / SR)) * (((t * 15) % 1) < .72) * np.exp(-t * 2.2); put(np.tanh(lp(x, 4200) * 1.6), fr(f0), .10, g.uniform(-.5, .5), .5)
for f in range(112, 262, 3):                           # sparks
    if g.random() < .6: n = int(g.uniform(.05, .22) * SR); put(hp(noise(n), 3500) * (g.random(n) < .25) * np.exp(-np.arange(n) / n * 4), fr(f), .10, g.uniform(-.6, .6), .3)
# ---- the big moments
def slam(f, k):
    t = fr(f); put(thud(38, 2.6, 2.2), t, .95 * k, 0, .35); put(thud(74, 7, 1), t, .5 * k, 0, .3); n = int(1.4 * SR); e = np.arange(n) / SR; put(lp(noise(n), 1500) * np.exp(-e * 7), t, .55 * k, 0, .6); put(clank(1.5), t, .40 * k, .1, .5); put(bp(noise(n), 1500, 9000) * np.exp(-e * 3.4) * np.minimum(1, e * 18), t + .03, .16 * k, 0, .5)
    for _ in range(int(26 * k)): put(clank(.06), t + .25 + g.random() ** 1.5 * 1.1, .018, g.uniform(-.8, .8), .3)
slam(E['fist'], .72); slam(E['slam'], 1.0); put(clank(.5), fr(E['clench']), .22, -.4, .5); put(thud(55, 6, .8), fr(E['clench']), .35, -.3, .3); put(servo(.5, 240, 620), fr(E['clench']) - .5, .05, -.4, .3)
n = int(1.1 * SR); e = np.arange(n) / SR; put(bp(noise(n), 300, 5000) * (e / 1.1) ** 3, fr(E['slam']) - 1.1, .20, 0, .5)      # inhale before the stomp
def ignite(f, k): t = fr(f); d = 1.2; s = np.arange(int(d * SR)) / SR; q = 120 + 520 * (1 - np.exp(-s * 5)); p = 2 * np.pi * np.cumsum(q) / SR; put((np.sin(p) + .5 * np.sin(p * 2.01) + .35 * np.sin(p * 3.02)) * np.exp(-s * 2.6) * np.minimum(1, s * 60), t, .10 * k, 0, .6)
for f, k in ((352, .5), (357, .7), (364, 1.0), (430, 1.5)): ignite(f, k)
def horn(f, d, notes, k):
    s = np.arange(int(d * SR)) / SR; x = np.zeros(len(s)); env = np.minimum(1, s / .10) * np.minimum(1, (d - s) / (d * .55))
    for nt in notes:
        for dt in (-.17, 0, .13): p = 2 * np.pi * nt * 2 ** (dt / 12) * s; x += sum(np.sin(p * h + dt * h) / h ** 1.05 for h in range(1, 13))
    put(np.tanh(lp(x, 1400) * .35) * env, fr(f), k, 0, .5)
horn(300, 1.7, (55, 82.4), .20); horn(E['slam'], 3.0, (36.7, 55, 73.4), .34); horn(428, 2.15, (36.7, 55, 73.4, 110), .36); put(thud(36, 2.0, 2), fr(430), .55, 0, .3)
# idle rumble of the standing machine
a = up(np.interp(f if False else F, [296, 330, 480], [0, 1, 1])); p = 2 * np.pi * np.cumsum(23 + 2 * np.sin(2 * np.pi * .38 * T)) / SR; idle = lp(np.tanh(1.8 * (np.sin(p) + .7 * np.sin(2 * p) + .5 * np.sin(3 * p))) + .15 * noise(L), 260) * a * .085; mix += idle[:, None]
# ---- street reverb, bus glue, short ends
n = int(1.9 * SR); e = np.arange(n) / SR; ir = np.stack([bp(noise(n), 180, 5200) * np.exp(-e * 3.6) for _ in (0, 1)], 1); ir[:int(.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); m = 1 << int(np.ceil(np.log2(L + n)))
rv = np.stack([np.fft.irfft(np.fft.rfft(wet[:, c], m) * np.fft.rfft(ir[:, c], m), m)[:L] for c in (0, 1)], 1); out = mix + rv * .85; out = np.stack([hp(out[:, c], 24) for c in (0, 1)], 1); out = np.tanh(out * 1.25) ; out *= .89 / np.abs(out).max(); k = int(.02 * SR); out[:k] *= np.linspace(0, 1, k)[:, None]; k = int(.35 * SR); out[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
w = wave.open(sys.argv[2], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype('<i2').tobytes()); w.close(); rms = lambda a, b: 20 * np.log10(np.sqrt((out[int(fr(a) * SR):int(fr(b) * SR)] ** 2).mean()) + 1e-9)
print('peak %.2f' % np.abs(out).max(), 'dur %.2f' % (len(out) / SR), 'rms dB drive %.1f slide %.1f morph %.1f fist %.1f slam %.1f quiet %.1f end %.1f' % (rms(1, 80), rms(90, 130), rms(140, 290), rms(196, 206), rms(338, 350), rms(372, 394), rms(430, 470)))
