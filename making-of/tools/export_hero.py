"""Export the film's hero for the web page: geometry, 480 frames of part motion, bones, camera.
run: blender -b --factory-startup -P making-of/tools/export_hero.py -- making-of/assets"""
import sys, os, json, gzip, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, os.path.join(ROOT, 'src'))
import bpy, numpy as np, common, build, fx, rig, robot, materials
out = os.path.join(ROOT, sys.argv[-1]); os.makedirs(out, exist_ok=True); t = time.time(); common.reset(); N = rig.N
REC = {}; _b, _f = build.bake, fx.bake_free
def bake(o, p, q, s, vis): REC[o.name] = (np.array(p), np.array(q), np.repeat(np.asarray(s, float)[:, None], 3, 1), np.arange(1, N + 1) < vis if vis > 1 else np.zeros(N, bool))
def bake_free(o, P, Q, S, vis, linear=False): REC[o.name] = (np.array(P), np.array(Q), np.array(S), np.asarray(vis) > .5)
build.bake = bake; fx.bake_free = bake_free
M, O, TR, info = build.make(); mats = list(M); print('built %.1fs' % (time.time() - t), len(REC), 'parts')
objs = {o.name: o for o in bpy.data.collections['HERO'].objects}; names = [n for n in objs if n in REC]
bone_of = {p['name']: p['bone'] for p in robot.build()}; import car
kind = {}
for n in names: kind[n] = 'rod' if n.startswith('rod_') else 'shard' if n[0] == 's' and n[1:].isdigit() else 'robot' if n in bone_of else 'car'
for nm, b, *_ in build.shards(230): bone_of[nm] = b
for n in names:
    if kind[n] == 'car': bone_of[n] = robot.panel_target(n, (0, 0, 0))[0]
STEP = 2e-4; pos, nor, mat, idx, cont, meshes, mid = [], [], [], [], [], [], {}; nv = ni = 0
def octa(n):
    n = n / (np.abs(n).sum(1, keepdims=True) + 1e-12); x, y = n[:, 0], n[:, 1]; neg = n[:, 2] < 0
    sx, sy = np.where(x >= 0, 1, -1), np.where(y >= 0, 1, -1); return np.where(neg[:, None], np.stack([(1 - np.abs(y)) * sx, (1 - np.abs(x)) * sy], 1), np.stack([x, y], 1))
for n in names:
    me = objs[n].data
    if me.name in mid: continue
    me.calc_loop_triangles(); nl = len(me.loops); vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi); cn = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); pm = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', pm)
    nt = len(me.loop_triangles); tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', tl); tp = np.empty(nt, np.int32); me.loop_triangles.foreach_get('polygon_index', tp)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt); lp = np.repeat(np.arange(len(lt)), lt); slot = np.array([mats.index(m.name) for m in me.materials]); lm = slot[pm[lp]]
    q = np.round(co[vi] / STEP).astype(np.int32); o = np.round(octa(cn) * 2047).astype(np.int32); key = np.concatenate([vi[:, None], o, lm[:, None]], 1); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    # keep first-use order: neighbours stay close, which compresses well
    tri = inv[tl]; u, fu = np.unique(tri, return_index=True); order = np.argsort(fu); rank = np.empty(len(first), np.int64); rank[u[order]] = np.arange(len(u)); sel = first[u[order]]
    pos.append(q[sel]); nor.append(o[sel]); mat.append(lm[sel].astype(np.uint8)); idx.append(rank[tri]); cont.append(np.r_[False, tp[1:] == tp[:-1]])
    mid[me.name] = len(meshes); bb = co.min(0), co.max(0); meshes.append([nv, len(sel), ni, nt * 3, *[round(float(x), 4) for x in (*bb[0], *bb[1])]]); nv += len(sel); ni += nt * 3
pos, nor, mat, idx, cont = map(np.concatenate, (pos, nor, mat, idx, cont)); print('unique verts', nv, 'tris', ni // 3)
P0 = info['P'] * [1, 1, 0]
P = np.stack([REC[n][0] for n in names]) - P0[None]; Q = np.stack([REC[n][1] for n in names]); S = np.stack([REC[n][2] for n in names]); H = np.stack([REC[n][3] for n in names])
P = np.where(np.abs(P) > 30, 0, P)
def split(a, delta=True):
    """int16 (series, frames...) -> zigzag deltas, high and low bytes apart"""
    a = np.asarray(a, np.int32); d = np.diff(a, axis=-1, prepend=0) if delta else a; z = ((d << 1) ^ (d >> 31)).astype(np.uint32); assert z.max() < 65536, z.max(); return (z & 255).astype(np.uint8).tobytes() + (z >> 8).astype(np.uint8).tobytes()
blob = {}; buf = b''
def put(k, b, **m):
    global buf; blob[k] = dict(o=len(buf), n=len(b), **m); buf += b
put('pos', split(pos.T)); put('nor', split(nor.T)); put('mat', mat.tobytes())
d = np.diff(idx, prepend=0); z = ((d << 1) ^ (d >> 63)).astype(np.uint32); put('idx', b''.join(((z >> s) & 255).astype(np.uint8).tobytes() for s in (0, 8, 16))); put('cont', np.packbits(cont).tobytes())
W = 1000.; ap = np.moveaxis(P, 1, 2) * W; aq = np.moveaxis(Q, 1, 2) * 16000; asc = np.moveaxis(S, 1, 2) * 8000; print('ranges', np.abs(ap).max(), np.abs(aq).max(), asc.max())
put('ap', split(np.round(ap))); put('aq', split(np.round(aq))); put('as', split(np.round(asc))); put('hide', np.packbits(H, axis=1).tobytes())
B = [b for b in robot.BONES]; WB = info['W']; bp = np.stack([np.broadcast_to(WB[b][1], (N, 3)) for b in B]) - P0[None]; bq = np.stack([rig.m2q(np.broadcast_to(WB[b][0], (N, 3, 3)).copy()) for b in B])
put('bp', split(np.round(np.moveaxis(bp, 1, 2) * W))); put('bq', split(np.round(np.moveaxis(bq, 1, 2) * 16000)))
cp, ct, lens = rig.camera(info['P']); dv = ct - cp; D = np.linalg.norm(dv, axis=1); zc = -dv / D[:, None]; x = np.cross([0, 0, 1.], zc); x /= np.linalg.norm(x, axis=1, keepdims=True); roll = rig.pchip([1, 60, 100, 128, 200, 300, 480], [1.5, -1, -5, 2, -3, 0, 0], rig.F); cq = rig.m2q(np.stack([x, np.cross(zc, x), zc], 2) @ rig.RZ(roll))
r = lambda a, k=4: np.round(a, k).tolist(); times = {k: [round(float(a), 1), round(float(b), 1)] for k, (a, b) in rig.TIMES.items()}
MP = {}
for k, m in M.items():
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs; g = lambda n: p[n].default_value; e = g('Emission Strength'); MP[k] = dict(c=r(np.array(g('Base Color'))[:3], 5), m=round(g('Metallic'), 3), r=round(g('Roughness'), 3), k=round(g('Coat Weight'), 3), kr=round(g('Coat Roughness'), 3), e=r(np.array(g('Emission Color'))[:3] * (e if tuple(g('Base Color'))[:3] == (0, 0, 0) else 0), 4))
cols = {m.name: 1 for m in bpy.data.materials}
meta = dict(n=N, fps=rig.FPS, step=STEP, nv=nv, ni=ni, mats=MP, meshes=meshes, parts=[[n, mid[objs[n].data.name], kind[n], bone_of.get(n, ''), *times.get(n, (0, 0))] for n in names], bones=[[b, B.index(robot.BONES[b][0]) if robot.BONES[b][0] else -1, *map(float, robot.BONES[b][1])] for b in B],
            path=r(info['P'], 4), speed=r(info['v'], 3), yaw=r(info['yaw'], 3), cam=dict(p=r(cp), t=r(ct), q=r(cq, 5), lens=r(lens, 3)), ev=dict(fist=rig.FIST, slam=rig.SLAM, clench=rig.CLENCH, brake=rig.FB, stop=rig.FS), blob=blob)
open(os.path.join(out, 'hero.json'), 'w').write(json.dumps(meta, separators=(',', ':'))); z = gzip.compress(buf, 9, mtime=0); open(os.path.join(out, 'hero.bin.gz'), 'wb').write(z)
print({k: (v['n'], len(gzip.compress(buf[v['o']:v['o'] + v['n']], 6))) for k, v in blob.items()}); print('raw', len(buf), 'gz', len(z), 'json', os.path.getsize(os.path.join(out, 'hero.json')), 'parts', len(names), 'drawn tris', sum(meshes[mid[objs[n].data.name]][3] // 3 for n in names), 'drawn verts', sum(meshes[mid[objs[n].data.name]][1] for n in names), 'bones', len(B), '%.1fs' % (time.time() - t))
