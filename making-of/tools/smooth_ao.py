"""Smooth the baked contact shading along the surface, so it shows no grid pattern. usage: python3 smooth_ao.py assets"""
import sys, json, gzip, numpy as np
A = sys.argv[1]; m = json.load(open(A + '/hero.json')); buf = np.frombuffer(gzip.decompress(open(A + '/hero.bin.gz', 'rb').read()), np.uint8); B = m['blob']; raw = lambda k: buf[B[k]['o']:B[k]['o'] + B[k]['n']]
b = raw('pos'); n = len(b) // 2; z = b[:n].astype(np.int32) | b[n:].astype(np.int32) << 8; pos = np.cumsum(((z >> 1) ^ -(z & 1)).reshape(3, -1), 1).T; b = raw('idx').reshape(3, -1).astype(np.int64); z = b[0] | b[1] << 8 | b[2] << 16; idx = np.cumsum((z >> 1) ^ -(z & 1)); src = A + '/ao_raw.bin.gz'
import os, shutil
if not os.path.exists(src): shutil.move(A + '/ao.bin.gz', src)
ao = np.frombuffer(gzip.decompress(open(src, 'rb').read()), np.uint8).reshape(2, -1).astype(float); topo = {}; off = 0; out = np.empty_like(ao)
for p in m['parts']:
    v0, nv, i0, ni, *_ = m['meshes'][p[1]]
    if p[1] not in topo: u, inv = np.unique(pos[v0:v0 + nv], axis=0, return_inverse=True); t = inv.ravel()[idx[i0:i0 + ni]].reshape(-1, 3); e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); L = np.linalg.norm((u[e[:, 0]] - u[e[:, 1]]) * m['step'], axis=1); topo[p[1]] = len(u), inv.ravel(), e, 1 / (1 + (L / .06) ** 2)
    N, inv, e, w = topo[p[1]]; c = np.bincount(inv, minlength=N)
    for k in (0, 1):
        x = np.bincount(inv, ao[k, off:off + nv], N) / c; W = np.bincount(e[:, 0], w, N) + 1e-9
        for _ in range(8): x = x * .4 + .6 * np.bincount(e[:, 0], w * x[e[:, 1]], N) / W * np.minimum(1, W) + .6 * x * (1 - np.minimum(1, W))
        out[k, off:off + nv] = x[inv]
    off += nv
z = gzip.compress((np.round(out / 248 * 85) * 3).clip(0, 255).astype(np.uint8).tobytes(), 9, mtime=0); open(A + '/ao.bin.gz', 'wb').write(z); print('verts', off, ao.shape, 'mean', out.mean(), 'gz', len(z))
