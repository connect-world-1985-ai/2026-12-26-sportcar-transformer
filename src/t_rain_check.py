"""Is the rain really in every frame?  args: film drops.npz   Compares brightness on each expected drop with just beside it."""
import sys, subprocess, numpy as np
from concurrent.futures import ThreadPoolExecutor
D = np.load(sys.argv[2]); W, H = 2560, 1440
def score(A, d):
    x, y, z, tx, ty = d.T; l = np.hypot(tx, ty) + 1e-6; nx, ny = -ty / l, tx / l; g = lambda s: A[np.clip(np.rint(y + ny * s), 0, H - 1).astype(int), np.clip(np.rint(x + nx * s), 0, W - 1).astype(int)].astype(float); off = np.clip(16 / z, 5, 11)
    c = np.maximum.reduce([g(-1), g(0), g(1)]); return float((c - np.maximum(g(-off), g(off)) > 5).mean()), float((np.maximum.reduce([g(3*off-1), g(3*off), g(3*off+1)]) - np.maximum(g(2*off), g(4*off)) > 5).mean())
def job(a):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-threads', '2', '-ss', f'{a / 24:.5f}', '-i', sys.argv[1], '-frames:v', '40', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE); r = []
    for f in range(a, a + 40): r.append(score(np.frombuffer(p.stdout.read(W * H), np.uint8).reshape(H, W), D[f'f{f + 1}']))
    p.wait(); return r
with ThreadPoolExecutor(4) as ex: E = np.array(sum(ex.map(job, range(0, 480, 40)), []))
hit, chance = E.T
for i in range(0, 480, 20): print(f'{i + 1:3d}', ' '.join(f'{(h - c) * 100:4.0f}' for h, c in E[i:i + 20]))
ex = hit - chance; med = np.array([np.median(ex[max(0, i - 5):i + 6]) for i in range(480)]); print('MISSING RAIN:', [i + 1 for i in range(480) if ex[i] < .45 * med[i]], ' lowest typical level %.3f' % med.min())
