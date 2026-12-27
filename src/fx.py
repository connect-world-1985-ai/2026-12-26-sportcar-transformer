"""Rain, sparks, splashes, steam, light rig, eye ignition."""
import bpy, numpy as np, math
from mathutils import Matrix, Vector
from geo import MB, rot
from materials import _new, emit, principled
from city import NG
import rig
from rig import N, F, FPS, step, FIST, SLAM, CLENCH
from build import bake

def keyval(idblock, path, vals, index=-1):
    """bake one float per frame on any property path"""
    for f, v in vals: 
        idblock.path_resolve(path); exec(f"idblock.{path} = v", dict(idblock=idblock, v=float(v))); idblock.keyframe_insert(data_path=path, frame=f)

def soft_mat(name, col, dens, scale=1.6, emis=0.):
    """camera-facing puff: noisy, feathered, lit by the scene"""
    m, nt, p = _new(name); g = NG(nt); L = nt.links; tc = g.node('ShaderNodeTexCoord'); oi = g.node('ShaderNodeObjectInfo'); x, y, z = g.xyz(tc.outputs['Object'])
    r = g.m('SQRT', g.m('ADD', g.m('MULTIPLY', x, x), g.m('MULTIPLY', y, y))); add = g.node('ShaderNodeVectorMath', operation='ADD'); L.new(tc.outputs['Object'], add.inputs[0]); L.new(g.comb(g.m('MULTIPLY', oi.outputs['Random'], 90), g.m('MULTIPLY', oi.outputs['Random'], 37), 0), add.inputs[1])
    n = g.noise(add.outputs[0], scale, 5, .6); fall = g.mr(r, .15, .98, 1, 0); a = g.m('MULTIPLY', g.m('MULTIPLY', fall, g.mr(n, .38, .72, 0, 1)), dens); oc = g.node('ShaderNodeSeparateColor'); L.new(oi.outputs['Color'], oc.inputs[0]); a = g.m('MULTIPLY', a, oi.outputs['Alpha'], clamp=True)
    tr = g.node('ShaderNodeBsdfTransparent'); df = g.node('ShaderNodeBsdfDiffuse'); tl = g.node('ShaderNodeBsdfTranslucent'); ad = g.node('ShaderNodeMixShader'); mx = g.node('ShaderNodeMixShader')
    df.inputs[0].default_value = (*col, 1); tl.inputs[0].default_value = (*col, 1); L.new(df.outputs[0], ad.inputs[1]); L.new(tl.outputs[0], ad.inputs[2]); L.new(a, mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(ad.outputs[0], mx.inputs[2])
    out = next(k for k in nt.nodes if k.type == 'OUTPUT_MATERIAL'); L.new(mx.outputs[0], out.inputs['Surface']); return m

def rain(col, M, cam_p, n=5200):
    """One periodic block of streaks; it scrolls down and snaps by whole periods to follow the camera."""
    g = np.random.default_rng(3); LX, LY, LZ = 26., 22., 11.; v = 10.5; V = []; Fc = []; m, nt, p = _new('rain'); L = nt.links; tr = nt.nodes.new('ShaderNodeBsdfTransparent'); d = nt.nodes.new('ShaderNodeBsdfDiffuse'); t = nt.nodes.new('ShaderNodeBsdfTranslucent'); a = nt.nodes.new('ShaderNodeMixShader'); b = nt.nodes.new('ShaderNodeMixShader'); b.inputs[0].default_value = .30
    for q in (d, t): q.inputs[0].default_value = (.75, .85, 1, 1)
    L.new(d.outputs[0], a.inputs[1]); L.new(t.outputs[0], a.inputs[2]); L.new(tr.outputs[0], b.inputs[1]); L.new(a.outputs[0], b.inputs[2]); L.new(b.outputs[0], next(k for k in nt.nodes if k.type == 'OUTPUT_MATERIAL').inputs['Surface']); M['rain'] = m
    base = np.c_[g.uniform(0, LX, n), g.uniform(0, LY, n), g.uniform(0, LZ, n)]; ln = g.uniform(.25, .46, n); w = g.uniform(.0016, .0030, n); sh = np.array([.05, .09, 1.]); P = []; k = 0
    for ix in range(2):
        for iz in range(2):
            o = base + [ix * LX, 0, iz * LZ]
            for ang in (0, 1): 
                e = np.array([1, 0, 0]) if ang == 0 else np.array([0, 1, 0]); A = o - e * w[:, None]; B = o + e * w[:, None]; C = o + sh * ln[:, None]; V.append(np.stack([A, B, C], 1).reshape(-1, 3))
    V = np.concatenate(V); T = np.arange(len(V)).reshape(-1, 3); me = bpy.data.meshes.new('rain'); me.from_pydata(V.tolist(), [], T.tolist()); me.materials.append(m); o = bpy.data.objects.new('rain', me); col.objects.link(o)
    z = -((F / FPS * v) % LZ) - .0; drift = F / FPS * v; x = np.floor(cam_p[:, 0] / LX) * LX - LX + ((-.05 * drift) % LX) * 0; p = np.c_[x + np.where(cam_p[:, 0] % LX > LX / 2, LX * .0, -LX * .0), np.full(N, -LY / 2), z]
    x = np.round((cam_p[:, 0] - LX) / LX) * LX; p[:, 0] = x
    bake(o, p, np.tile([1., 0, 0, 0], (N, 1)), np.ones(N), 1); o.visible_shadow = False; o.visible_diffuse = False; o.cycles.use_motion_blur = False
    for fc in _fcs(o):          # jumps between periods must not be interpolated
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    return o
def _fcs(o):
    a = o.animation_data.action
    try: return a.layers[0].strips[0].channelbag(o.animation_data.action_slot).fcurves
    except AttributeError: return a.fcurves

def quat_dir(d):
    """object z axis along d"""
    d = d / (np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9); q = np.stack([1 + d[..., 2], -d[..., 1], d[..., 0], 0 * d[..., 0]], -1); n = np.linalg.norm(q, axis=-1, keepdims=True); return np.where(n > 1e-4, q / np.maximum(n, 1e-6), [0, 1., 0, 0])

class Ballistic:
    """Pooled flying bits: each pool object is reused as soon as its previous flight is over."""
    def __init__(s, name, mesh, col): s.name, s.mesh, s.col = name, mesh, col; s.J = []
    def add(s, f0, p, v, life, size, stretch, grav=9.8, drag=.0, bounce=0.): s.J.append((f0, np.array(p, float), np.array(v, float), life, size, stretch, grav, drag, bounce))
    def bake(s):
        s.J.sort(key=lambda j: j[0]); pool = []
        for j in s.J:
            a, b = int(math.ceil(j[0])), int(j[0] + j[3]) + 1
            for q in pool:
                if q[0] < a - 1: break
            else: pool.append(q := [0, []])
            q[0] = b; q[1].append(j)
        for i, (_, js) in enumerate(pool):
            o = bpy.data.objects.new(f'{s.name}{i:03d}', s.mesh); s.col.objects.link(o); P = np.zeros((N, 3)); P[:, 2] = -5; Q = np.tile([1., 0, 0, 0], (N, 1)); S = np.zeros((N, 3)); vis = np.ones(N)
            for f0, p, v, life, size, st, gr, dr, bn in js:
                k = np.where((F >= f0) & (F <= f0 + life))[0]
                if not len(k): continue
                t = (F[k] - f0) / FPS; e = (1 - np.exp(-dr * t)) / dr if dr else t; pos = p + v * e[:, None]; pos[:, 2] -= .5 * gr * t * t; vel = v * (np.exp(-dr * t) if dr else np.ones_like(t))[:, None]; vel[:, 2] -= gr * t
                hit = pos[:, 2] < .01
                if bn: pos[:, 2] = np.where(hit, np.abs(pos[:, 2]) * bn + .01, pos[:, 2])
                a = np.clip((1 - (F[k] - f0) / life) * 2.5, 0, 1) * (1 if bn else ~hit); P[k] = pos; Q[k] = quat_dir(vel); L = np.maximum(np.linalg.norm(vel, axis=1) / FPS * st, size); S[k] = np.stack([size * a, size * a, L * a], 1); vis[k] = 0
            bake_free(o, P, Q, S, vis)
        return len(pool)
def bake_free(o, P, Q, S, vis, linear=False):
    """like build.bake but with constant steps while hidden and non-uniform scale"""
    o.rotation_mode = 'QUATERNION'; act = bpy.data.actions.new(o.name); o.animation_data_create()
    try: slot = act.slots.new(id_type='OBJECT', name=o.name); st = act.layers.new('L').strips.new(type='KEYFRAME'); fcs = st.channelbag(slot, ensure=True).fcurves; o.animation_data.action = act; o.animation_data.action_slot = slot
    except AttributeError: o.animation_data.action = act; fcs = act.fcurves
    on = vis < .5; near = on | np.r_[on[1:], False] | np.r_[False, on[:-1]]; near[0] = near[-1] = True; fr = F[near]
    for i in range(1, len(Q)):
        if linear and Q[i] @ Q[i - 1] < 0: Q[i] = -Q[i]
    def ch(path, i, v):
        c = fcs.new(path, index=i); k = c.keyframe_points; k.add(len(fr)); k.foreach_set('co', np.stack([fr, v[near]], 1).astype(np.float32).ravel()); k.foreach_set('interpolation', np.full(len(fr), int(linear and path[:4] != 'hide'), np.int32)); c.update()
    for i in range(3): ch('location', i, P[:, i]); ch('scale', i, S[:, i])
    for i in range(4): ch('rotation_quaternion', i, Q[:, i])
    ch('hide_render', 0, vis); ch('hide_viewport', 0, vis); o.cycles.use_motion_blur = linear

def build(M, O, TR, info):
    g = np.random.default_rng(21); sc = bpy.context.scene; col = bpy.data.collections.new('FX'); sc.collection.children.link(col); P, W = info['P'], info['W']; cam_p, cam_t, lens = rig.camera(P); info['cam'] = (cam_p, cam_t, lens)
    rain(col, M, cam_p)
    # ---- sparks and drops
    M['spark'] = emit('spark', (1, .42, .10), 60); M['sparkb'] = emit('sparkb', (.35, .65, 1), 50); M['water'] = principled('water', (.80, .88, .96), 0, .08, spec=1); 
    p = next(n for n in M['water'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Transmission Weight'].default_value = .8; p.inputs['IOR'].default_value = 1.33
    def drop(mat, n): m = MB(); m.lathe([(.05, -.5), (.5, -.15), (.5, .15), (.05, .5)], n, mat=mat); o, _ = m.obj('dropm_' + mat, M, col); me = o.data; bpy.data.objects.remove(o); return me
    SP, SB, WA = Ballistic('spk', drop('spark', 5), col), Ballistic('spb', drop('sparkb', 5), col), Ballistic('wat', drop('water', 8), col); flashes = []
    locks = [(t, s, nm) for t, k, s, nm in info['ev'] if k == 'lock' and s >= .3]
    for t, s, nm in locks:
        f = int(round(t)) 
        if f >= N or nm.startswith('finger'): continue
        c = TR[nm][0][f - 1]; n = int(5 + 16 * s * g.uniform(.4, 1.3)); d = g.normal(size=3); d /= np.linalg.norm(d); pool = SB if g.random() < .18 else SP
        for _ in range(n): v = d * g.uniform(1, 4) + g.normal(size=3) * 1.7 + [0, 0, 1.2]; pool.add(f - 4 * .9 + g.uniform(0, 3), c + g.normal(size=3) * .10, v, g.uniform(7, 20), g.uniform(.005, .011), .75, 9.8, 1.2, .3)
        if s >= .45: flashes.append((f - 3, c, 220 * s, (1, .5, .2) if pool is SP else (.4, .65, 1)))
    for f in range(112, 262, 2):        # grinding metal deep inside the machine
        b = g.choice(['chest', 'pelvis', 'knee_L', 'knee_R', 'shoulder_L', 'shoulder_R']); c = W[b][1][f - 1] * [1, 1, 1] + g.normal(size=3) * .25; c[2] = max(c[2], .4); d = g.normal(size=3)
        if g.random() < .5:
            for _ in range(int(g.integers(5, 13))): SP.add(f + g.uniform(0, 2), c, d * 1.6 + g.normal(size=3) * 1.1, g.uniform(6, 16), g.uniform(.004, .009), .75, 9.8, 1.0, .3)
            if g.random() < .5: flashes.append((f, c, 90, (.45, .7, 1)))
    fist_p = W['wrist_R'][1][FIST - 1] * [1, 1, 0]; foot_p = W['ankle_L'][1][SLAM - 1] * [1, 1, 0] + [.25, 0, 0]
    for f0, c, n, sp, r in ((FIST, fist_p, 480, 3.8, .35), (SLAM, foot_p, 1400, 5.6, .65)):
        for i in range(n): a = g.uniform(0, 2 * np.pi); u = g.random() ** .6; h = g.uniform(.35, 1.25); v = np.array([math.cos(a) * sp * u, math.sin(a) * sp * u, sp * h * (1.15 - .55 * u)]); WA.add(f0 + g.uniform(-.5, 1.5), c + np.array([math.cos(a) * r * 1.2, math.sin(a) * r * .8, .03]), v, 40, (.006 + .020 * g.random() ** 2.5) * (1.25 if n > 500 else 1), 1.05, 9.8, .5)
        for i in range(n // 14): a = g.uniform(0, 2 * np.pi); SP.add(f0 + g.uniform(-.5, 1), c + np.array([math.cos(a) * r, math.sin(a) * r, .05]), np.array([math.cos(a), math.sin(a), g.uniform(.3, 1.3)]) * g.uniform(2, 6), g.uniform(10, 24), g.uniform(.006, .012), .75, 9.8, .9, .3)
        flashes.append((f0, c + [0, 0, .5], 700 if n > 500 else 400, (1, .7, .45)))
    # broken asphalt
    RK = Ballistic('rck', (lambda o: o.data)(MB().box((1, .8, .6), b=.12, mat='conc', top=(.7, .8), shift=(.1, 0)).obj('rockm', M, col)[0]), col); bpy.data.objects.remove(bpy.data.objects['rockm'])
    for i in range(70): a = g.uniform(0, 2 * np.pi); RK.add(SLAM + g.uniform(0, 1), foot_p + np.array([math.cos(a) * .8, math.sin(a) * .6, .03]), np.array([math.cos(a) * g.uniform(.8, 4), math.sin(a) * g.uniform(.8, 4), g.uniform(1.5, 5.0)]), g.uniform(18, 34), g.uniform(.025, .10), 0, 9.8, .3, .25)
    print('rocks', RK.bake()); info['impacts'] = (fist_p, foot_p)
    v = info['v']; yaw = np.radians(info['yaw'])
    for f in range(1, 140):             # spray thrown up by the tyres
        sl = 1 + 2.2 * float(step(84, 100)[f - 1]); k = int(5 * sl * min(1, v[f - 1] / 14)); R = info['R0'][f - 1]
        for nm in ('wheelR_L', 'wheelR_R', 'wheelF_L'):
            c = TR[nm][0][f - 1] * [1, 1, 0] + [0, 0, .04]
            for _ in range(k if nm[5] == 'R' else k // 2): side = g.normal() * .8 + (1.0 if nm[-1] == 'L' else -1.0) * .7; d = R @ np.array([-g.uniform(.5, 2.5), side * sl, g.uniform(.7, 2.6)]); WA.add(f + g.uniform(0, 1), c + g.normal(size=3) * [.12, .10, 0], d + np.array([v[f - 1] * .55, 0, 0]), 26, g.uniform(.006, .018), .5, 9.8, .6)
    print('pools: sparks', SP.bake(), SB.bake(), 'water', WA.bake(), flush=True)
    # ---- mist, tyre smoke, steam
    M['mist'] = soft_mat('mist', (.80, .86, .95), .50); card = MB().add([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], 'mist').obj('card', M, col)[0]; me = card.data; bpy.data.objects.remove(card); jobs = []
    for f in range(2, 142, 2):
        for nm in ('wheelR_L', 'wheelR_R'):
            s = float(step(84, 98)[f - 1]); 
            if g.random() < .55 + s: jobs.append((f, TR[nm][0][f - 1] * [1, 1, 0] + [-.4, 0, .25], np.array([v[f - 1] * .45, g.normal() * .7 + (1 if nm[-1] == 'L' else -1) * .9 * s, .5 + .4 * s]), 26 + 24 * s, .45, 1.5 + 1.1 * s, .24 + .22 * s))
    for f in range(108, 250, 4): b = g.choice(['chest', 'pelvis', 'knee_L', 'knee_R']); c = W[b][1][f - 1].copy(); c[2] = max(.5, c[2] - .1); jobs.append((f, c + g.normal(size=3) * .4, np.append(g.normal(size=2) * .8, g.uniform(.3, 1.1)), 46, .4, 1.5, .34))
    for f0, c, n, k in ((FIST, fist_p, 10, 1.0), (SLAM, foot_p, 22, 1.7)):
        for i in range(n): a = 2 * np.pi * (i + g.random() * .6) / n; jobs.append((f0 + g.uniform(0, 2), c + np.array([math.cos(a) * .5, math.sin(a) * .5, .25]), np.array([math.cos(a) * 3.2 * k, math.sin(a) * 3.2 * k, .5]), 44, .4, 1.5 * k, .30))
    for i in range(16): f = 300 + i * 10; s = 1 if i % 2 else -1; b = 'chest'; jobs.append((f, W[b][1][f - 1] + W[b][0][f - 1] @ np.array([-1.0, .7 * s, 1.75]), np.array([-.5, .25 * s, 1.5]), 48, .16, .85, .34))      # exhaust stacks
    for i in range(26): x = g.uniform(-60, 12); s = g.choice([-1, 1]); jobs.append((-40 + g.uniform(0, 30), np.array([x, s * g.uniform(3, 8.5), .5]), np.array([.12, 0, .06]), 560, 1.8, 2.8, .16))                                # drifting ground haze
    for i, (f0, p0, vel, life, s0, s1, al) in enumerate(jobs):
        o = bpy.data.objects.new(f'mist{i:03d}', me); col.objects.link(o); t = np.clip((F - f0) / life, 0, 1); sec = np.maximum(F - f0, 0) / FPS; d = 1.6; pos = p0 + vel * ((1 - np.exp(-d * sec)) / d if life < 400 else sec)[:, None]; size = s0 + (s1 - s0) * (1 - (1 - t) ** 2.2); pos[:, 2] = np.maximum(pos[:, 2], size * .42)
        z = cam_p - pos; z /= np.linalg.norm(z, axis=1, keepdims=True); up = np.array([0, 0, 1.]); x = np.cross(up, z); x /= np.linalg.norm(x, axis=1, keepdims=True); R = np.stack([x, np.cross(z, x), z], 2) @ rig.RZ(np.full(N, g.uniform(0, 360)) + sec * g.uniform(-14, 14)); vis = ((F < f0) | (F > f0 + life)).astype(float)
        dist = np.linalg.norm(cam_p - pos, axis=1); alpha = al * np.sin(np.pi * np.clip(t, 0, 1) ** .45) ** 1.0 * np.clip((dist - size * .7) / 1.5, 0, 1); bake_free(o, pos, rig.m2q(R), np.repeat(size[:, None], 3, 1), vis); o.visible_shadow = False; o.visible_diffuse = False
        c = _fcs(o).new('color', index=3); on = np.where(vis < .5)[0]; k = c.keyframe_points; k.add(len(on)); k.foreach_set('co', np.stack([F[on], alpha[on]], 1).astype(np.float32).ravel()); c.update()
    # ---- flash lights
    for i, (f, c, e, cl) in enumerate(flashes):
        if i % 2 and e < 200: continue
        l = bpy.data.lights.new('flash', 'POINT'); l.color = cl; l.shadow_soft_size = .08; o = bpy.data.objects.new('flash', l); col.objects.link(o); o.location = Vector(c.tolist()); l.energy = 0
        for df, k in ((-1, 0), (0, 1), (1, .55), (2, .8), (3, .25), (5, 0)): l.energy = e * k; l.keyframe_insert('energy', frame=f + df)
        for df, h in ((-3, True), (-1, False), (6, True)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f + df)
    # ---- headlights (car, then robot chest) and engine core glow
    def track(o, pos, R): m = R @ rot(ry=-90); bake(o, pos, rig.m2q(m), np.ones(N), 1)
    for nm in ('headlight_L', 'headlight_R'):
        pp, qq, ss, _, _ = TR[nm]; R = rig.q2m(qq); l = bpy.data.lights.new('beam', 'SPOT'); l.color = (.80, .90, 1); l.spot_size = math.radians(38); l.spot_blend = .7; l.shadow_soft_size = .05; o = bpy.data.objects.new('beam', l); col.objects.link(o); track(o, pp + np.einsum('fij,j->fi', R, [.45, 0, .02]), R @ rot(ry=3))
        for f, e in ((1, 1500), (110, 1500), (150, 500), (300, 300), (352, 300), (358, 900), (480, 700)): l.energy = e; l.keyframe_insert('energy', frame=f)
    l = bpy.data.lights.new('coreglow', 'POINT'); l.color = (.10, .40, 1); l.shadow_soft_size = .25; o = bpy.data.objects.new('coreglow', l); col.objects.link(o); cp = W['chest'][1] + rig.mv(W['chest'][0], np.array([.75, 0, .1])); a = step(118, 150)[:, None]; bake(o, (P + [0, 0, .5]) * (1 - a) + cp * a, np.tile([1., 0, 0, 0], (N, 1)), np.ones(N), 1)
    for f, e in ((1, 0), (106, 0), (120, 160), (200, 200), (270, 60), (300, 14), (480, 10)): l.energy = e; l.keyframe_insert('energy', frame=f)
    # ---- eyes ignite
    nt = M['eye'].node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); s = p.inputs['Emission Strength']
    for f, e in ((1, 0), (350, 0), (352, 6), (354, .4), (357, 9), (359, 1.5), (364, 12), (420, 12), (430, 34), (446, 18), (480, 20)): s.default_value = e; s.keyframe_insert('default_value', frame=f)
    for i, (f0, c) in enumerate(((FIST, fist_p), (SLAM, foot_p))):
        n = M['road'].node_tree.nodes; n[f'IMP{i}'].inputs[1].default_value = c.tolist(); w = n[f'AGE{i}'].outputs[0]; q = n[f'CRACK{i}'].outputs[0]
        for f, x in ((1, -9), (f0 - 1, -9), (f0, 0), (N, (N - f0) / FPS)): w.default_value = x; w.keyframe_insert('default_value', frame=f)
        for f, x in ((1, 0), (f0 - 1, 0), (f0 + 1, 1)): q.default_value = x; q.keyframe_insert('default_value', frame=f)
    T = M['road'].node_tree.nodes['TIME'].outputs[0]
    for f in (1, N): T.default_value = f / FPS; T.keyframe_insert('default_value', frame=f)
    a = M['road'].node_tree.animation_data.action
    try: fc = a.layers[0].strips[0].channelbags[0].fcurves
    except AttributeError: fc = a.fcurves
    for c in fc:
        for k in c.keyframe_points: k.interpolation = 'LINEAR'
    # ---- film lights around the stage (invisible to camera)
    recv = bpy.data.collections.new('RIM_RECEIVERS'); recv.children.link(bpy.data.collections['HERO'])
    def A(loc, tgt, sx, sy, e, c, follow=False):
        l = bpy.data.lights.new('film', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = sx, sy, e, c; l.spread = math.radians(180 if follow else 75); o = bpy.data.objects.new('film', l); col.objects.link(o); o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.location = loc; o.visible_camera = False
        if not follow: o.light_linking.receiver_collection = recv
        if follow: 
            q = np.array(o.rotation_euler.to_quaternion()); bake(o, P * [1, 0, 0] + np.array(loc), np.tile(q, (N, 1)), np.ones(N), 1)
        return o
    A((1.0, 2.5, 8.5), (0, 0, 0), 9, 1.4, 620, (.80, .88, 1), True); A((7, 7, 3.2), (0, 0, .6), 4, .7, 260, (1, .80, .62), True)      # strips that travel with the car
    A((7, 8, 9.5), (0, 0, 4), 3, 3, 620, (1, .82, .64)); A((-9, -7.5, 7), (0, 0, 4), 2.5, 7, 3000, (.08, .55, 1)); A((-9, 8, 7.5), (0, 0, 4), 2.5, 7, 3000, (1, .07, .36)); A((10, -7, 3), (0, 0, 3), 3, 4, 260, (.50, .70, 1)); A((-6, 0, 12.5), (0, 0, 5), 6, 2, 1500, (.75, .85, 1)); A((6.5, -4.5, 8.2), (.6, 0, 6.3), 1.2, 1.2, 110, (.92, .95, 1))
    rf = bpy.data.collections.new('FX_RECEIVERS'); rf.children.link(col)      # softer coloured light for smoke, spray and rain only
    for q in ((-9, -7.5, 7), 1000, (.12, .55, 1)), ((-9, 8, 7.5), 1000, (1, .12, .42)), ((-5, 0, 11), 700, (.75, .85, 1)): A(q[0], (0, 0, 2.5), 3, 6, q[1], q[2]).light_linking.receiver_collection = rf
    return info
