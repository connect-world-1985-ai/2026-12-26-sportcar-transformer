"""Soft contact shading per vertex, for the car pose and the robot pose.
run: blender -b --factory-startup -P making-of/tools/bake_ao.py -- making-of/assets"""
import bpy, sys, os, json, gzip, numpy as np, time
A = sys.argv[-1]; m = json.load(open(A + '/hero.json')); buf = gzip.decompress(open(A + '/hero.bin.gz', 'rb').read()); B = m['blob']; t = time.time()
def raw(k): return np.frombuffer(buf, np.uint8, B[k]['n'], B[k]['o'])
def dec(k, shape): b = raw(k); n = len(b) // 2; z = b[:n].astype(np.int32) | b[n:].astype(np.int32) << 8; return np.cumsum(((z >> 1) ^ -(z & 1)).reshape(shape), -1)
nP = len(m['parts']); pos = dec('pos', (3, m['nv'])).T * m['step']; b = raw('idx').reshape(3, -1).astype(np.int64); z = b[0] | b[1] << 8 | b[2] << 16; idx = np.cumsum((z >> 1) ^ -(z & 1))
P = dec('ap', (nP, 3, m['n'])) / 1000; Q = dec('aq', (nP, 4, m['n'])) / 16000.; S = dec('as', (nP, 3, m['n'])) / 8000; hide = np.unpackbits(raw('hide').reshape(nP, -1), axis=1)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; out = []
if not sc.world: sc.world = bpy.data.worlds.new('w')
sc.world.light_settings.distance = 1.6
bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.location.z = -.002
for f in (0, 479):
    V, T, n = [], [], 0; keep = []
    for i, p in enumerate(m['parts']):
        v0, nv, i0, ni, *_ = m['meshes'][p[1]]; v = pos[v0:v0 + nv] * S[i, :, f]; q = Q[i, :, f] / np.linalg.norm(Q[i, :, f]); u = q[1:]; v = v + 2 * np.cross(u, np.cross(u, v) + q[0] * v) + P[i, :, f]
        vis = not hide[i, f] and p[2] != 'rod'; V.append(v if vis else v * 0 + [0, 0, -50 - i]); T.append(idx[i0:i0 + ni].reshape(-1, 3) + n if vis else np.zeros((0, 3), int)); n += nv
    V = np.concatenate(V); T = np.concatenate(T); me = bpy.data.meshes.new('h'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(T.size); me.loops.foreach_set('vertex_index', T.ravel().astype(np.int32)); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, T.size, 3, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); me.update(); me.validate()
    o = bpy.data.objects.new('h', me); sc.collection.objects.link(o); ca = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = ca; me.materials.append(bpy.data.materials.new('m')); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); c = np.empty(len(me.vertices) * 4, np.float32); ca = me.color_attributes['ao']; ca.data.foreach_get('color', c); c = c.reshape(-1, 4)[:, 0]; print('frame', f + 1, 'mean', c.mean(), 'verts', len(c), len(V), '%.1fs' % (time.time() - t), flush=True); assert len(c) == len(V)
    out.append(np.round(np.clip(c, 0, 1) * 31).astype(np.uint8) * 8); bpy.data.objects.remove(o)
z = gzip.compress(np.concatenate(out).tobytes(), 9, mtime=0); open(A + '/ao.bin.gz', 'wb').write(z); print('ao gz', len(z))
