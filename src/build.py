"""Create all objects, run the choreography, keep parts above ground, bake keyframes."""
import bpy, numpy as np, json
import car, robot, rig, materials
from geo import MB

def shard_meshes(M):
    """a dozen small machine parts"""
    L = []
    def a(m): o, _ = m.obj(f'shard{len(L)}', M); L.append(o.data); bpy.data.objects.remove(o)
    a(MB().gear(.13, .045, 18)); a(MB().gear(.09, .06, 14, mat='brass')); a(MB().box((.26, .12, .07), b=.02, mat='gun').box((.12, .06, .05), (0, 0, .05), b=.01, mat='steel'))
    a(MB().cyl(.055, .28, mat='chrome').cyl(.08, .10, mat='dark')); a(MB().plate([(-.16, -.08), (.12, -.10), (.18, .02), (.06, .12), (-.14, .09)], .03, mat='red', dome=.015)); a(MB().plate([(-.12, -.10), (.14, -.06), (.10, .10), (-.10, .08)], .03, mat='silver', dome=.01))
    a(MB().piston((0, 0, -.18), (0, 0, .18), .035)); a(MB().box((.18, .18, .05), b=.015, mat='dark').cyl(.06, .08, (0, 0, .03), mat='brass')); a(MB().plate([(-.20, -.05), (.20, -.07), (.14, .08), (-.16, .08)], .025, mat='red2', dome=.01)); a(MB().box((.30, .07, .07), b=.015, mat='steel').box((.08, .12, .10), (.1, 0, 0), b=.015, mat='gun'))
    return L

def shards(n=230):
    g = np.random.default_rng(4); o = []
    spots = [('chest', (-.05, 0, .66), (.40, .85, .45), 5), ('chest', (-.7, 0, .72), (.2, .5, .4), 2), ('waist', (-.05, 0, .35), (.12, .26, .28), 2), ('pelvis', (0, 0, 0), (.3, .4, .18), 2)]
    for s, k in (('_L', 1), ('_R', -1)): spots += [('hip' + s, (0, 0, -.74), (.22, .20, .38), 2.2), ('knee' + s, (0, 0, -.78), (.24, .24, .50), 2.6), ('ankle' + s, (.1, 0, -.18), (.45, .26, .08), 1), ('shoulder' + s, (0, 0, -.62), (.15, .15, .35), 1.6), ('elbow' + s, (0, 0, -.62), (.19, .19, .45), 2.2)]
    w = np.array([q[3] for q in spots], float); w /= w.sum()
    for i in range(n):
        b, c, h, _ = spots[g.choice(len(spots), p=w)]; u = g.uniform(-1, 1, 3); ax = g.integers(2); u[ax] = np.sign(u[ax]) * .96
        o.append((f's{i:03d}', b, tuple(np.array(c) + u * np.array(h)), int(g.integers(1 << 30))))
    return o

def bake(o, p, q, s, vis):
    """write linear keyframes for every frame"""
    o.rotation_mode = 'QUATERNION'; n = rig.N; fr = np.arange(1, n + 1, dtype=np.float32)
    act = bpy.data.actions.new(o.name); o.animation_data_create()
    try:            # layered actions (4.4+)
        slot = act.slots.new(id_type='OBJECT', name=o.name); lay = act.layers.new('L'); st = lay.strips.new(type='KEYFRAME'); fcs = st.channelbag(slot, ensure=True).fcurves
        o.animation_data.action = act; o.animation_data.action_slot = slot
    except AttributeError: o.animation_data.action = act; fcs = act.fcurves
    def ch(path, i, v, const=False):
        v = np.asarray(v, np.float32); keep = np.ones(len(v), bool)
        if len(v) > 2: keep[1:-1] = (np.abs(v[1:-1] - v[:-2]) > 1e-6) | (np.abs(v[1:-1] - v[2:]) > 1e-6)
        f, v = fr[keep], v[keep]; c = fcs.new(path, index=i); k = c.keyframe_points; k.add(len(v)); k.foreach_set('co', np.stack([f, v], 1).ravel())
        k.foreach_set('interpolation', np.full(len(v), 0 if const else 1, np.int32)); c.update()
    for i in range(3): ch('location', i, p[:, i])
    for i in range(4): ch('rotation_quaternion', i, q[:, i])
    for i in range(3): ch('scale', i, s)
    if vis > 1:
        h = (np.arange(1, n + 1) < vis).astype(np.float32); ch('hide_render', 0, h, True); ch('hide_viewport', 0, h, True)

def make(shard_n=230):
    M = materials.build(); col = bpy.data.collections.new('HERO'); bpy.context.scene.collection.children.link(col); O = {}; cp = []; bp = []
    for p in car.build(): o, c = p['mb'].obj(p['name'], M, col, center=p.get('center')); O[p['name']] = o; cp.append((p['name'], c))
    for p in robot.build(): o, c = p['mb'].obj(p['name'], M, col); O[p['name']] = o; bp.append((p['name'], p['bone'], c))
    sm = shard_meshes(M); sh = shards(shard_n)
    for i, (nm, *_r) in enumerate(sh): o = bpy.data.objects.new(nm, sm[i % len(sm)]); col.objects.link(o); O[nm] = o
    TR, info = rig.plan(cp, bp, sh); ground = 0
    for nm, (p, q, s, vis, size) in TR.items():
        o = O[nm]; bb = np.array(o.bound_box); R = rig.q2m(q); low = p[:, 2] + (np.einsum('fj,bj->fb', R[:, 2], bb) * s[:, None]).min(1)
        if not nm.startswith('wheel'):
            lift = np.maximum(0, .012 - low); k = lift > 0
            if vis <= 1: lift = np.where(np.arange(1, rig.N + 1) < 104, 0, lift)
            p = p.copy(); p[:, 2] += lift; ground = max(ground, lift[int(max(vis, 104)):].max())
        bake(o, p, q, s, vis)
    # telescopic linkage arms that carry the big body panels while they travel
    rm = MB(); rm.lathe([(.8, 0), (1, .01), (1, .46), (.8, .48)], 14, mat='gun'); rm.lathe([(.62, .46), (.62, .80), (.40, .81), (.40, 1.0)], 12, mat='chrome'); rm.lathe([(1.25, .42), (1.35, .43), (1.35, .47), (1.25, .48)], 14, mat='brass'); ro, _ = rm.obj('rod', M, col, center=(0, 0, 0)); rme = ro.data; bpy.data.objects.remove(ro); F = rig.F; import fx
    for nm, _c in cp:
        base = nm[:-2]
        if base in ('wellF', 'wellR', 'headlight', 'floorF', 'floorM', 'floorR', 'mirror', 'bumperF'): continue
        bone, _R, pt, _s = robot.panel_target(nm, _c); BR, bp_ = info['W'][bone]; t0, t1 = rig.TIMES[nm]; a0 = t0 - 6; p, q, s, *_ = TR[nm]
        for e in (-1, 1):
            A = bp_ + rig.mv(BR, np.array(pt) * [.15, .15, .55] + np.array([0, 0, .10 * e])); B_ = p + rig.mv(rig.q2m(q), np.array([.12 * e, 0, 0])); d = B_ - A; L = np.linalg.norm(d, axis=1); r = (.034 if e > 0 else .024) * rig.step(a0, a0 + 9) * (1 - rig.step(t1 - 7, t1)); vis = ((F <= a0) | (F >= t1)).astype(float)
            o = bpy.data.objects.new(f'rod_{nm}{e}', rme); col.objects.link(o); fx.bake_free(o, A, fx.quat_dir(d), np.stack([r, r, L * .97], 1), vis, linear=True)
    print('max ground lift %.2f' % ground, 'objects', len(O), flush=True)
    return M, O, TR, info
