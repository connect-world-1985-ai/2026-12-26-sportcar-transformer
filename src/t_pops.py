"""Continuity test (numpy only inside Blender): no part may jump, spin or change size abruptly between two frames."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, common, build, rig
common.reset(); M, O, TR, info = build.make(); P = info['P']; bad = []; cam, tgt, lens = rig.camera(P)
for n, (p, q, s, vis, size) in TR.items():
    a = int(max(vis, 1)); r = p - P; d = np.linalg.norm(np.diff(r, axis=0), axis=1)[a:]; ac = np.linalg.norm(np.diff(r, 2, axis=0), axis=1)[a:]; an = np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(1)), 0, 1)))[a:]; ds = np.abs(np.diff(s))[a:]
    if d.max() > .75 or ac.max() > .32 or ds.max() > .14 or (an.max() > 50 and not n.startswith(('wheel', 's0', 's1', 's2'))): bad.append((n, 'move %.2f@%d' % (d.max(), d.argmax() + a + 1), 'jerk %.2f@%d' % (ac.max(), ac.argmax() + a + 1), 'rot %.0f@%d' % (an.max(), an.argmax() + a + 1), 'scale %.2f' % ds.max()))
c = cam - P; print('camera: max step %.2f m, max change %.3f' % (np.linalg.norm(np.diff(c, axis=0), axis=1).max(), np.linalg.norm(np.diff(c, 2, axis=0), axis=1).max()))
near = [(np.linalg.norm(p - cam, axis=1)[int(max(v, 1)):].min(), n, int(np.linalg.norm(p - cam, axis=1)[int(max(v, 1)):].argmin() + max(v, 1) + 1)) for n, (p, q, s, v, z) in TR.items()]; print('closest to lens', [(round(a, 2), n, f) for a, n, f in sorted(near)[:5]])
print(len(bad), 'suspicious parts of', len(TR)); [print(b) for b in bad[:30]]
