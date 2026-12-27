"""Where every raindrop should be on screen, per frame.  args: out.npz   (pair with t_rain_check.py)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, shot
sc, *_ = shot.scene(); sc.render.resolution_x, sc.render.resolution_y = 2560, 1440; o = bpy.data.objects['rain']; cam = sc.camera
V = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', V); T = V.reshape(-1, 3, 3); n = 5200
T = np.concatenate([T[i * n:(i + 1) * n] for i in range(0, len(T) // n, 2)]); base = (T[:, 0] + T[:, 1]) / 2; mid = base + .3 * (T[:, 2] - base); one = np.ones((len(mid), 1)); out = {}
for f in range(1, sc.frame_end + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); v = np.array(cam.evaluated_get(dg).matrix_world.inverted()); w = np.array(o.evaluated_get(dg).matrix_world); P = np.array(cam.evaluated_get(dg).calc_matrix_camera(dg, x=2560, y=1440)); R = []
    for q in (base, mid, T[:, 2]):
        c = np.c_[q, one] @ w.T @ v.T; dz = -c[:, 2]; h = c @ P.T; R.append(np.c_[(h[:, 0] / h[:, 3] * .5 + .5) * 2560, (.5 - h[:, 1] / h[:, 3] * .5) * 1440, dz])
    b, m, t = R; k = (b[:, 2] > 1.5) & (t[:, 2] > 1.5) & (m[:, 2] < 14) & (m[:, 0] > 30) & (m[:, 0] < 2530) & (m[:, 1] > 30) & (m[:, 1] < 1410); out[f'f{f}'] = np.c_[m[k], (t - b)[k][:, :2]].astype(np.float32)
np.savez_compressed(sys.argv[-1], **out); print('DUMPED', len(out), 'mean drops', np.mean([len(x) for x in out.values()]).round())
