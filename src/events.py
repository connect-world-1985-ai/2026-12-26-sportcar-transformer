"""Export timing data for the sound.  args: out.json"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, common, build, rig
common.reset(); M, O, TR, info = build.make(); cam, tgt, lens = rig.camera(info['P']); ev = []
for t, k, s, nm in info['ev']:
    f = int(np.clip(round(t), 1, rig.N)) - 1; d = TR[nm][0][f] - cam[f]; a = tgt[f] - cam[f]; r = np.cross(a, [0, 0, 1]); r /= np.linalg.norm(r); ev.append((float(t), k, float(s), nm, float(np.clip(d @ r / np.linalg.norm(d) * 1.4, -.9, .9))))
json.dump(dict(fps=rig.FPS, n=rig.N, fist=rig.FIST, slam=rig.SLAM, clench=rig.CLENCH, speed=[float(x) for x in info['v']], ev=ev), open(sys.argv[-1], 'w')); print('events', len(ev))
