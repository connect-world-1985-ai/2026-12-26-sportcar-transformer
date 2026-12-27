"""Small procedural modelling kit: chamfered boxes, plates, lathes, tubes, lofts, implicit clipping."""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion

def rot(rx=0, ry=0, rz=0):
    """Euler XYZ in degrees -> 3x3 numpy."""
    from mathutils import Euler
    return np.array(Euler((math.radians(rx), math.radians(ry), math.radians(rz))).to_matrix())

class MB:
    """Mesh builder; faces carry a material slot name."""
    def __init__(s):
        s.v = []; s.f = []; s.m = []; s.n = 0
    def add(s, v, f, mat, loc=(0, 0, 0), r=None, mirror=False):
        v = np.asarray(v, float)
        if r is not None: v = v @ np.asarray(r).T
        v = v + np.asarray(loc, float)
        if mirror: v = v * np.array([1, -1, 1])
        o = s.n
        s.v.append(v); s.n += len(v)
        if mirror: s.f += [tuple(i + o for i in reversed(q)) for q in f]
        else: s.f += [tuple(i + o for i in q) for q in f]
        s.m += [mat] * len(f) if isinstance(mat, str) else list(mat)
        return s
    def join(s, o, loc=(0, 0, 0), r=None, mirror=False):
        if o.n: s.add(np.concatenate(o.v), o.f, o.m, loc, r, mirror)
        return s
    def mirrored(s):
        o = MB(); o.join(s, mirror=True); return o
    # ---- primitives -------------------------------------------------
    def box(s, size, loc=(0, 0, 0), r=None, b=.02, mat='steel', top=(1, 1), shift=(0, 0)):
        """Chamfered box; top=(sx,sy) tapers the +z end, shift slides it."""
        h = np.array(size, float) / 2
        b = min(b, h.min() * .6)
        V = []; idx = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    sg = np.array([sx, sy, sz])
                    for a in range(3):
                        p = h - b; p[a] = h[a]
                        idx[(sx, sy, sz, a)] = len(V); V.append(p * sg)
        F = []
        for a in range(3):
            o1, o2 = [(1, 2), (2, 0), (0, 1)][a]
            for sg in (-1, 1):
                q = []
                for c1, c2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    k = [0, 0, 0]; k[a] = sg; k[o1] = c1; k[o2] = c2
                    q.append(idx[(*k, a)])
                F.append(tuple(q if sg > 0 else q[::-1]))
        for a in range(3):      # edges running along axis a
            o1, o2 = [(1, 2), (2, 0), (0, 1)][a]
            for c1 in (-1, 1):
                for c2 in (-1, 1):
                    def g(e, ax):
                        k = [0, 0, 0]; k[a] = e; k[o1] = c1; k[o2] = c2
                        return idx[(*k, ax)]
                    q = (g(-1, o1), g(1, o1), g(1, o2), g(-1, o2))
                    F.append(q if c1 * c2 < 0 else q[::-1])
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    q = tuple(idx[(sx, sy, sz, a)] for a in range(3))
                    F.append(q if sx * sy * sz > 0 else q[::-1])
        V = np.array(V)
        t = (V[:, 2:3] / (2 * h[2]) + .5)
        V[:, :2] = V[:, :2] * (1 + (np.array(top) - 1) * t) + np.array(shift) * t
        return s.add(V, F, mat, loc, r)
    def plate(s, poly, th, loc=(0, 0, 0), r=None, b=.015, mat='red', dome=0, back=None):
        """Extruded polygon (xy, ccw) along z, chamfered; dome lifts a central inset for faceted armour."""
        P = np.array(poly, float)
        A = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        if A < 0: P = P[::-1]
        n = len(P)
        def inset(d):
            e = np.roll(P, -1, 0) - P; e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-9
            nr = np.stack([-e[:, 1], e[:, 0]], 1); pr = np.roll(nr, 1, 0)
            m = nr + pr; m /= (np.sum(m * nr, 1, keepdims=True) + 1e-6)
            L = np.linalg.norm(m, axis=1, keepdims=True); m = m * np.minimum(1, 2.2 / L)
            return P + m * d
        rings = [(inset(b), 0), (P, b), (P, th - b), (inset(b), th)]
        if dome: rings.append((P.mean(0) + (inset(b) - P.mean(0)) * .55, th + dome))
        V = np.concatenate([np.c_[q, np.full(n, z)] for q, z in rings])
        F = [tuple(range(n))[::-1]]
        for k in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
        F.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
        M = [back or mat] + [mat] * (len(F) - 1)
        return s.add(V, F, M, loc, r)
    def lathe(s, prof, n=24, loc=(0, 0, 0), r=None, mat='steel', axis='z', closed=False):
        """Revolve [(radius, height)] about axis."""
        pr = np.array(prof, float); k = len(pr)
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        V = np.zeros((k, n, 3))
        V[..., 0] = pr[:, :1] * np.cos(a); V[..., 1] = pr[:, :1] * np.sin(a); V[..., 2] = pr[:, 1:2]
        F = []
        for i in range(k - 1 + (1 if closed else 0)):
            i2 = (i + 1) % k
            for j in range(n):
                j2 = (j + 1) % n
                F.append((i * n + j, i * n + j2, i2 * n + j2, i2 * n + j))
        if not closed:
            F.append(tuple(range(n))[::-1]); F.append(tuple(range((k - 1) * n, k * n)))
        V = V.reshape(-1, 3)
        if axis == 'y': V = V[:, [1, 2, 0]]
        if axis == 'x': V = V[:, [2, 0, 1]]
        return s.add(V, F, mat, loc, r)
    def cyl(s, rad, h, loc=(0, 0, 0), r=None, mat='steel', axis='z', n=20, b=.012):
        b = min(b, rad * .4, h * .4)
        return s.lathe([(rad - b, -h / 2), (rad, -h / 2 + b), (rad, h / 2 - b), (rad - b, h / 2)], n, loc, r, mat, axis)
    def tube(s, pts, rad, n=8, mat='rubber', res=6):
        """Catmull-Rom tube through pts."""
        P = np.array(pts, float)
        if len(P) > 2:
            Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); o = []
            for i in range(1, len(Q) - 2):
                for t in np.linspace(0, 1, res, endpoint=False):
                    a, b_, c, d = Q[i - 1:i + 3]
                    o.append(.5 * (2 * b_ + (c - a) * t + (2 * a - 5 * b_ + 4 * c - d) * t * t + (3 * b_ - a - 3 * c + d) * t ** 3))
            P = np.array(o + [Q[-2]])
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        u = np.cross(T[0], [0, 0, 1.]); 
        if np.linalg.norm(u) < .1: u = np.cross(T[0], [0, 1., 0])
        V = []; a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        for p, t in zip(P, T):
            u = u - t * (u @ t); u /= np.linalg.norm(u) + 1e-9; w = np.cross(t, u)
            V.append(p + rad * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
        k = len(P); F = []
        for i in range(k - 1):
            for j in range(n):
                j2 = (j + 1) % n
                F.append((i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j))
        F.append(tuple(range(n))[::-1]); F.append(tuple(range((k - 1) * n, k * n)))
        return s.add(np.concatenate(V), F, mat)
    def rod(s, a, b, rad, mat='chrome', n=12):
        return s.tube([a, b], rad, n, mat)
    def piston(s, a, b, rad, mat='dark'):
        """Hydraulic ram from a to b: sleeve, chrome rod, end eyes."""
        a = np.array(a, float); b = np.array(b, float); m = a + (b - a) * .55
        s.rod(a, m, rad, mat); s.rod(m - (b - a) * .04, m + (b - a) * .02, rad * 1.25, 'steel')
        s.rod(m, b, rad * .55, 'chrome')
        for p in (a, b): s.cyl(rad * 1.5, rad * 2.2, p, mat='steel', axis='y', n=12)
        return s
    def gear(s, rad, w, teeth=18, loc=(0, 0, 0), r=None, mat='steel', axis='y'):
        a = np.linspace(0, 2 * np.pi, teeth * 4, endpoint=False)
        rr = np.where((np.arange(teeth * 4) % 4) < 2, rad, rad * .88)
        poly = np.c_[rr * np.cos(a), rr * np.sin(a)]
        R = {'z': np.eye(3), 'y': rot(rx=90), 'x': rot(ry=90)}[axis]
        if r is not None: R = np.asarray(r) @ R
        c = R @ np.array([0, 0, -w / 2])
        s.plate(poly, w, np.array(loc) + c, R, b=min(.008, w * .2), mat=mat)
        s.cyl(rad * .45, w * 1.35, loc, R, mat='dark', n=16)
        return s
    def greeble(s, size, loc=(0, 0, 0), r=None, n=14, seed=0, mats=('dark', 'steel', 'gun', 'brass'), h=.05):
        """Scatter small machine parts on the +z face of a rectangle."""
        g = np.random.default_rng(seed); q = MB()
        for _ in range(n):
            x = g.uniform(-.5, .5) * size[0]; y = g.uniform(-.5, .5) * size[1]
            k = g.random(); m = mats[g.choice(len(mats), p=_w(len(mats)))]
            a = min(size) * g.uniform(.12, .36)
            if k < .55: q.box((a * g.uniform(.6, 2), a * g.uniform(.4, 1.2), h * g.uniform(.5, 1.6)), (x * .8, y * .8, h * .3), b=.006, mat=m)
            elif k < .8: q.cyl(a * .4, h * g.uniform(.8, 2), (x, y, h * .4), mat=m, n=14, b=.005)
            else:
                x2 = g.uniform(-.5, .5) * size[0]
                q.tube([(x, y, 0), (x, y, h), (x2, y * .5, h * 1.3), (x2, -y * .6, 0)], .011 + a * .04, 6, 'rubber', 4)
        return s.join(q, loc, r)
    # -----------------------------------------------------------------
    def obj(s, name, mats, coll=None, center=None, sharp=35):
        """Create the object; origin at `center` (default bbox centre). Returns (obj, center)."""
        V = np.concatenate(s.v)
        c = (V.min(0) + V.max(0)) / 2 if center is None else np.array(center, float)
        me = bpy.data.meshes.new(name)
        me.from_pydata((V - c).tolist(), [], s.f)
        used = sorted(set(s.m)); 
        for u in used: me.materials.append(mats[u])
        lut = {u: i for i, u in enumerate(used)}
        me.polygons.foreach_set('material_index', np.array([lut[m] for m in s.m], np.int32))
        me.polygons.foreach_set('use_smooth', np.ones(len(s.f), bool))
        me.update()
        me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new(name, me)
        (coll or bpy.context.scene.collection).objects.link(o)
        o.location = c
        return o, c

def _w(n):
    w = np.array([4, 3, 3, 1, 1, 1][:n], float); return w / w.sum()

# ------------------------------------------------------------------ lofts
def bspline_basis(n, m):
    """m samples of a clamped (triple end point) uniform cubic B-spline with n control points -> (m, n)."""
    idx = np.r_[0, 0, np.arange(n), n - 1, n - 1]
    segs = len(idx) - 3
    t = np.linspace(0, segs - 1e-9, m); i = t.astype(int); f = t - i
    W = np.stack([(1 - f) ** 3, 3 * f ** 3 - 6 * f ** 2 + 4, -3 * f ** 3 + 3 * f ** 2 + 3 * f + 1, f ** 3], 1) / 6
    B = np.zeros((m, n))
    for k in range(4): np.add.at(B, (np.arange(m), idx[i + k]), W[:, k])
    return B

class Surf:
    """Polygon soup with interpolated attributes (x,y,z,nx,ny,nz) for implicit clipping."""
    def __init__(s, A, F): s.A = A; s.F = F
    @staticmethod
    def loft(ctrl, nu, nv, flip=False):
        ctrl = np.asarray(ctrl, float); R, C, _ = ctrl.shape
        P = np.einsum('ur,rck,vc->uvk', bspline_basis(R, nu), ctrl, bspline_basis(C, nv))
        du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1)
        N = np.cross(du, dv); 
        N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-12
        if flip: N = -N
        A = np.concatenate([P, N], 2).reshape(-1, 6)
        i = np.arange(nu - 1)[:, None] * nv + np.arange(nv - 1)[None]
        Q = np.stack([i, i + nv, i + nv + 1, i + 1], -1).reshape(-1, 4)
        if flip: Q = Q[:, ::-1]
        return Surf(A, [tuple(q) for q in Q.tolist()])
    def clip(s, fn):
        """Keep the region fn(x,y,z) > 0 with a clean interpolated edge."""
        d = np.asarray(fn(s.A[:, 0], s.A[:, 1], s.A[:, 2]), float)
        d = np.where(np.abs(d) < 1e-6, 1e-6, d)
        ins = (d > 0); dl = d.tolist(); il = ins.tolist()
        new = []; cache = {}; F = []; n0 = len(s.A)
        def cut(a, b):
            k = (a, b) if a < b else (b, a)
            if k not in cache:
                t = dl[k[0]] / (dl[k[0]] - dl[k[1]])
                cache[k] = n0 + len(new); new.append((k[0], k[1], t))
            return cache[k]
        for q in s.F:
            c = sum(il[i] for i in q)
            if c == len(q): F.append(q)
            elif c:
                o = []
                for a, b in zip(q, q[1:] + q[:1]):
                    if il[a]: o.append(a)
                    if il[a] != il[b]: o.append(cut(a, b))
                if len(o) > 2: F.append(tuple(o))
        A = s.A
        if new:
            k = np.array([(a, b) for a, b, _ in new]); t = np.array([x[2] for x in new])[:, None]
            A = np.concatenate([A, A[k[:, 0]] * (1 - t) + A[k[:, 1]] * t])
        used = np.unique(np.concatenate([np.array(q) for q in F])) if F else np.array([], int)
        lut = np.full(len(A), -1); lut[used] = np.arange(len(used))
        return Surf(A[used], [tuple(int(lut[i]) for i in q) for q in F])
    def solid(s, th=.022, mat='red', rim='dark', back='dark', lift=0, lip=.0035):
        """Thicken inwards along the stored normals; a tiny rolled lip catches highlights at the seams."""
        mb = MB(); n = len(s.A)
        if not s.F: return mb
        P = s.A[:, :3] + s.A[:, 3:] * lift; N = s.A[:, 3:]
        cnt = {}
        for q in s.F:
            for a, b in zip(q, q[1:] + q[:1]): cnt[(a, b)] = 1
        bd = [e for e in cnt if (e[1], e[0]) not in cnt]
        ring = sorted({i for e in bd for i in e}); lut = {v: 2 * n + k for k, v in enumerate(ring)}
        # outward direction of boundary vertices lies in the tangent plane
        out = np.zeros((n, 3))
        for a, b in bd:
            t = P[b] - P[a]; o = np.cross(t, N[a]); out[a] += o; out[b] += o
        L = np.linalg.norm(out, axis=1, keepdims=True); out = np.where(L > 0, out / np.maximum(L, 1e-12), 0)
        top = P - out * lip - 0 * N
        rg = P[ring] - N[ring] * lip * 1.2
        V = np.concatenate([top, P - N * th, rg])
        F = list(s.F) + [tuple(i + n for i in reversed(q)) for q in s.F]
        M = [mat] * len(s.F) + [back] * len(s.F)
        for a, b in bd:
            F.append((b, a, lut[a], lut[b])); M.append(mat)
            F.append((lut[b], lut[a], a + n, b + n)); M.append(rim)
        return mb.add(V, F, M)
