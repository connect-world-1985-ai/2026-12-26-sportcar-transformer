"""Choreography: car path, skeleton poses, per-part flight from car to robot. Pure numpy; everything vectorised over frames."""
import numpy as np, math
import robot, skel
from robot import BONES
FPS, N = 24, 480
F = np.arange(1, N + 1, dtype=float)
SLAM, FIST, CLENCH = 338, 196, 398                    # stomp frame, fist-on-ground frame
sm = lambda t: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(np.clip(t, 0, 1))
step = lambda a, b, f=F: sm((f - a) / (b - a))
eye = np.eye(3)

def pchip(x, y, q):
    """Smooth monotone interpolation; y (K,) or (K,D)."""
    x = np.asarray(x, float); y = np.asarray(y, float); one = y.ndim == 1
    if one: y = y[:, None]
    h = np.diff(x)[:, None]; d = np.diff(y, axis=0) / h; m = np.zeros_like(y)
    if len(x) > 2:
        w1 = 2 * h[1:] + h[:-1]; w2 = h[1:] + 2 * h[:-1]; ok = d[1:] * d[:-1] > 0
        with np.errstate(divide='ignore', invalid='ignore'): v = (w1 + w2) / (w1 / d[:-1] + w2 / d[1:])
        m[1:-1] = np.where(ok, v, 0)
    q = np.clip(q, x[0], x[-1]); i = np.clip(np.searchsorted(x, q, side='right') - 1, 0, len(x) - 2)
    t = ((q - x[i]) / h[i, 0])[:, None]; H = h[i]
    r = y[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * H * t * (1 - t) ** 2 + y[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * H * t * t * (t - 1)
    return r[:, 0] if one else r
def spline(x, y, q):
    """C2 natural cubic spline (camera)."""
    x = np.asarray(x, float); y = np.asarray(y, float); n = len(x); h = np.diff(x); A = np.eye(n); b = np.zeros_like(y)
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; b[i] = 6 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, b); q = np.clip(q, x[0], x[-1]); i = np.clip(np.searchsorted(x, q, side='right') - 1, 0, n - 2)
    t = (q - x[i])[:, None]; u = (x[i + 1] - q)[:, None]; H = h[i][:, None]
    return M[i] * u ** 3 / (6 * H) + M[i + 1] * t ** 3 / (6 * H) + (y[i] / H - M[i] * H / 6) * u + (y[i + 1] / H - M[i + 1] * H / 6) * t

def RY(a): a = np.radians(np.atleast_1d(a)); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([c, o, s], -1), np.stack([o, l, o], -1), np.stack([-s, o, c], -1)], -2)
def RZ(a): a = np.radians(np.atleast_1d(a)); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, l], -1)], -2)
def RX(a): a = np.radians(np.atleast_1d(a)); c, s, o, l = np.cos(a), np.sin(a), 0 * a, 0 * a + 1; return np.stack([np.stack([l, o, o], -1), np.stack([o, c, -s], -1), np.stack([o, s, c], -1)], -2)
def m2q(R):
    R = np.asarray(R); K = np.zeros(R.shape[:-2] + (4, 4)); a = R
    K[..., 0, 0] = a[..., 0, 0] + a[..., 1, 1] + a[..., 2, 2]
    K[..., 0, 1] = K[..., 1, 0] = a[..., 2, 1] - a[..., 1, 2]; K[..., 0, 2] = K[..., 2, 0] = a[..., 0, 2] - a[..., 2, 0]; K[..., 0, 3] = K[..., 3, 0] = a[..., 1, 0] - a[..., 0, 1]
    K[..., 1, 1] = a[..., 0, 0] - a[..., 1, 1] - a[..., 2, 2]; K[..., 2, 2] = a[..., 1, 1] - a[..., 0, 0] - a[..., 2, 2]; K[..., 3, 3] = a[..., 2, 2] - a[..., 0, 0] - a[..., 1, 1]
    K[..., 1, 2] = K[..., 2, 1] = a[..., 0, 1] + a[..., 1, 0]; K[..., 1, 3] = K[..., 3, 1] = a[..., 0, 2] + a[..., 2, 0]; K[..., 2, 3] = K[..., 3, 2] = a[..., 1, 2] + a[..., 2, 1]
    q = np.linalg.eigh(K)[1][..., -1]
    if q.ndim > 1:
        for i in range(1, len(q)):
            if q[i] @ q[i - 1] < 0: q[i] = -q[i]
    return q
def q2m(q):
    w, x, y, z = np.moveaxis(q, -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1), np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1), np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)
def slerp(a, b, t):
    """shortest way chosen once (at mid flight) so the path never flips direction."""
    k = len(t) // 2; k = int(np.argmin(np.abs(t - .5))); b = np.where((a[k] * b[k]).sum() < 0, -b, b)
    d = np.clip((a * b).sum(-1), -1, 1); th = np.arccos(d); s = np.sin(th); t = np.asarray(t)
    with np.errstate(divide='ignore', invalid='ignore'):
        wa = np.where(s > 1e-5, np.sin((1 - t) * th) / s, 1 - t); wb = np.where(s > 1e-5, np.sin(t * th) / s, t)
    q = a * wa[:, None] + b * wb[:, None]; return q / np.linalg.norm(q, axis=1, keepdims=True)

# ------------------------------------------------------------------ car path
V0, FB, FS = 22.0, 82, 138                # m/s, brake start, standstill
def car_path():
    t = np.clip((F - FB) / (FS - FB), 0, 1); v = V0 * (1 - sm(t) * .35 - t * .65); v = np.where(F >= FS, 0, v)
    x = np.cumsum(v) / FPS; x -= x[-1]
    yaw = pchip([1, 40, 60, 84, 108, 126, 140, 480], [0, 1.2, -1.2, 0, -34, -20, -8, -8], F)
    y = pchip([1, 40, 84, 112, 138, 480], [-.5, .35, .0, .55, 0, 0], F)
    pitch = pchip([1, 82, 96, 130, 139, 147, 156, 480], [-.5, -.5, 1.6, 1.5, -.9, .4, 0, 0], F); roll = pchip([1, 40, 60, 84, 106, 128, 142, 480], [0, .5, -.5, 0, -2.0, -1.0, 0, 0], F)
    road = .006 * np.sin(F * 1.7) * np.clip(v / V0, 0, 1)
    P = np.stack([x, y, road], 1); R0 = RZ(yaw); return P, R0, R0 @ RY(pitch) @ RX(roll), v, yaw

# ------------------------------------------------------------------ skeleton poses
fist = skel.fist
def poses():
    ft = lambda l, r: dict(foot_L=l, foot_R=r)
    K = {}
    crouch = dict(root=(-.55, 0, 1.12), pelvis=(0, 34, 0), waist=(0, 10, 0), chest=(0, 12, 0), neck=(0, -12, 0), head=(0, -8, 0), shoulder_L=(26, 0, 0), elbow_L=(0, -60, 0), shoulder_R=(-26, 0, 0), elbow_R=(0, -60, 0), wrist_L=(0, 0, 0), wrist_R=(0, 0, 0), twist_R=(0,), pauld_L=(6, 0, 0), pauld_R=(-6, 0, 0),
                  hand_L=(2.05, 1.75, .85, 0), hand_R=(2.05, -1.75, .85, 0), knee_out=(26,), **ft((-.15, 1.0, .37, 22, 0, 0), (-.55, -1.0, .37, -22, 0, 0)), **fist(.1, 'L'), **fist(.1, 'R'))
    K[1] = crouch; K[126] = crouch
    a = dict(crouch); a.update(root=(-.62, 0, 1.45), pelvis=(0, 30, 0), chest=(0, 14, 0), hand_L=(1.9, 1.95, 1.1, 1), hand_R=(1.85, -1.8, 1.25, 1)); K[160] = a
    b = dict(a); b.update(root=(-.55, .05, 1.62), pelvis=(4, 30, -6), waist=(0, 12, -6), chest=(3, 18, -10), neck=(0, -6, 4), head=(0, 4, 0), hand_L=(.9, 2.35, 1.75, 1), hand_R=(1.75, -1.35, .52, 1), pauld_R=(-4, -30, 0), **fist(.3, 'L'), **fist(1, 'R')); K[FIST] = b
    b2 = dict(b); b2.update(root=(-.55, .05, 1.60), hand_L=(1.0, 2.35, 1.6, 1)); K[222] = b2
    c = dict(b); c.update(root=(-.35, .03, 2.35), pelvis=(2, 20, -3), waist=(0, 9, -3), chest=(2, 14, -4), neck=(0, -8, 0), head=(0, 8, 0), hand_L=(.75, 2.3, 2.0, .6), hand_R=(1.2, -2.2, 1.7, .6), shoulder_R=(-22, -10, 0), shoulder_L=(22, -5, 0), elbow_L=(0, -45, 0), elbow_R=(0, -45, 0), pauld_R=(-6, -8, 0)); K[258] = c
    d = dict(c); d.update(root=(-.05, 0, 3.22), pelvis=(0, 0, 0), waist=(0, -3, 0), chest=(0, -10, 0), neck=(0, -6, 0), head=(0, -12, 0), hand_L=(.4, 2.6, 2.6, 0), hand_R=(.4, -2.6, 2.6, 0), shoulder_L=(38, 22, 0), shoulder_R=(-38, 22, 0), elbow_L=(0, -52, 0), elbow_R=(0, -52, 0), pauld_L=(14, 0, 0), pauld_R=(-14, 0, 0), knee_out=(14,), **fist(.0, 'L'), **fist(.0, 'R')); K[298] = d
    e = dict(d); e.update(chest=(0, -13, 0), head=(0, -8, 0), shoulder_L=(44, 26, 0), shoulder_R=(-44, 26, 0), root=(-.05, 0, 3.25)); K[312] = e
    g = dict(d); g.update(root=(.62, -.05, 2.86), pelvis=(0, 9, 5), waist=(0, 6, 3), chest=(0, 10, 6), neck=(0, 2, -4), head=(0, 6, -4), shoulder_L=(26, 22, 0), shoulder_R=(-30, -24, 0), elbow_L=(0, -48, 0), elbow_R=(0, -55, 0), pauld_L=(8, 6, 0), pauld_R=(-8, -8, 0), foot_L=(1.35, .98, .37, 10, 0, 0), **fist(1, 'L'), **fist(1, 'R')); K[SLAM] = g
    h = dict(g); h.update(root=(.60, -.02, 3.00), pelvis=(0, 5, 4), waist=(0, 4, 2), chest=(0, 5, 3), neck=(0, 6, -4), head=(0, 10, -6), shoulder_L=(24, 8, 0), shoulder_R=(-25, -14, 0), elbow_L=(0, -42, 0), elbow_R=(0, -62, 0), pauld_R=(-8, -6, 0), **fist(.35, 'L'), **fist(.35, 'R')); K[362] = h
    i = dict(h); i.update(root=(.62, 0, 3.05), chest=(0, 2, 6), waist=(0, 2, 4), neck=(0, 12, -14), head=(0, 18, -16), shoulder_L=(26, 10, 0), elbow_L=(0, -46, 0), shoulder_R=(-46, -14, 0), elbow_R=(0, -128, 0), twist_R=(-80,), pauld_R=(-10, -14, 0), **fist(.45, 'L'), **fist(.02, 'R')); K[388] = i
    i2 = dict(i); i2.update(shoulder_R=(-46, -17, 0), elbow_R=(0, -133, 0), twist_R=(-80,), chest=(0, 1, 6), **fist(1, 'R')); K[CLENCH] = i2
    i3 = dict(i2); i3.update(neck=(0, 10, -6), head=(0, 16, -6), **fist(.8, 'L')); K[414] = i3
    j = dict(i3); j.update(root=(.64, 0, 3.08), pelvis=(0, 6, 1), waist=(0, 3, 0), chest=(0, 4, -2), neck=(0, 12, 0), head=(0, 17, 2), shoulder_L=(29, 8, 0), elbow_L=(0, -54, 0), shoulder_R=(-31, -2, 0), elbow_R=(0, -60, 0), twist_R=(0,), pauld_L=(12, 0, 0), pauld_R=(-12, 0, 0), **fist(1, 'L'), **fist(1, 'R')); K[444] = j
    l = dict(j); l.update(root=(.66, 0, 3.08), chest=(0, 5, -2), head=(0, 19, 2)); K[480] = l
    ks = sorted(K); names = sorted({n for k in ks for n in K[k]}); out = {}
    for n in names:
        D = len(next(K[k][n] for k in ks if n in K[k])); out[n] = pchip(ks, [K[k].get(n, (0,) * D) for k in ks], F)
    # step arc of the left foot, impact dips, tremble while the machine is working, breathing
    s = np.clip((F - 316) / (SLAM - 316), 0, 1); up = np.sin(np.pi * s ** 1.15) ** 1.0 * .95 * (s > 0) * (s < 1); out['foot_L'][:, 2] += up; out['foot_L'][:, 4] += -16 * np.sin(np.pi * s) + 0
    fx = sm(np.clip((F - 314) / (SLAM - 315), 0, 1)); out['foot_L'][:, 0] = -.15 + fx * 1.50
    for f0, a, w, d in ((FIST, .10, .55, 7), (SLAM, .20, .42, 9)):
        t = F - f0; out['root'][:, 2] -= np.where(t > 0, a * np.exp(-np.maximum(t, 0) / d) * np.sin(np.maximum(t, 0) * w), 0)
        out['chest'][:, 1] += np.where(t > 0, a * 22 * np.exp(-np.maximum(t, 0) / d) * np.sin(np.maximum(t, 0) * w), 0)
    act = step(118, 150) * (1 - step(285, 312)); out['root'][:, 2] += act * .010 * np.sin(F * 2.3); out['chest'][:, 0] += act * .5 * np.sin(F * 1.9)
    br = step(350, 385); out['chest'][:, 1] += br * 1.0 * np.sin((F - 350) / 24 * 2 * np.pi / 2.6); out['root'][:, 2] += br * .015 * np.sin((F - 350) / 24 * 2 * np.pi / 2.6 + .6)
    return out

def ik2(H, T, pole, L1, L2):
    """vectorised two-bone IK; returns world rotations of both limbs (z axis up along the limb, x towards the pole)."""
    d = H - T; D = np.linalg.norm(d, axis=1, keepdims=True); u = d / D; D2 = np.minimum(D, (L1 + L2) * .9995)
    a = (L1 ** 2 - L2 ** 2 + D2 ** 2) / (2 * D2); h = np.sqrt(np.maximum(L1 ** 2 - a ** 2, 0))
    f = pole - u * (pole * u).sum(1, keepdims=True); f /= np.linalg.norm(f, axis=1, keepdims=True); K = H - u * a + f * h; E = H - u * D2
    def fr(z, x):
        z = z / np.linalg.norm(z, axis=1, keepdims=True); x = x - z * (x * z).sum(1, keepdims=True); x /= np.linalg.norm(x, axis=1, keepdims=True); return np.stack([x, np.cross(z, x), z], 2)
    return fr(H - K, f), fr(K - E, f)
mv = lambda R, v: np.einsum('...ij,...j->...i', R, v)
def skeleton(P, R0):
    ps = poses(); W = {}; z3 = np.zeros((N, 3)); X = np.array([1., 0, 0])
    e = lambda b: (lambda r: RZ(r[:, 2]) @ RY(r[:, 1]) @ RX(r[:, 0]))(ps.get(b, z3))
    for b, (par, off) in BONES.items():
        if par is None: W[b] = (R0 @ e(b), P * [1, 1, 0] + mv(R0, ps['root'])); continue
        PR, pp = W[par]; p = pp + mv(PR, np.array(off, float)); s = b[-1]; nm = b[:-2]; k = 1 if s == 'L' else -1
        if nm == 'hip':
            f = ps['foot_' + s]; T = P * [1, 1, 0] + mv(R0, f[:, :3]); fr = R0 @ RZ(f[:, 3]); pole = mv(fr @ RZ(ps['knee_out'][:, 0] * .5 * k), X)
            HR, KR = ik2(p, T, pole, skel.L1, skel.L2); W[b] = (HR, p); W['_k' + s] = KR; W['_f' + s] = fr @ RY(f[:, 4]) @ RX(f[:, 5])
        elif nm == 'knee': W[b] = (W['_k' + s], p)
        elif nm == 'ankle': W[b] = (W['_f' + s], p)
        elif nm == 'shoulder':
            fk1 = PR @ e(b); fk2 = fk1 @ e('elbow_' + s); h = ps['hand_' + s]; T = P * [1, 1, 0] + mv(R0, h[:, :3])
            i1, i2 = ik2(p, T, mv(R0 @ RZ(35. * k), -X) + np.array([0, 0, .25]), 1.30, 1.34)
            i1 = i1 @ np.diag([-1., -1, 1]); i2 = i2 @ np.diag([-1., -1, 1])           # elbow bends backwards: x axis stays forward
            w = h[:, 3]; W[b] = (q2m(slerp(m2q(fk1), m2q(i1), w)), p); W['_e' + s] = q2m(slerp(m2q(fk2), m2q(i2), w)) @ RZ(ps.get('twist_' + s, z3[:, :1])[:, 0])
        elif nm == 'elbow': W[b] = (W['_e' + s], p)
        else: W[b] = (PR @ e(b), p)
    return W

# ------------------------------------------------------------------ part timing
#  panel: (hinge point, axis rot(rx,ry,rz) deg, slide vector, h0, h1, t0, t1, arc vector)
_H = {
 'hoodF': ((2.15, 0, .5), (0, 24, 0), (.10, .10, .10), 106, 126, 140, 186, (.5, .25, .55)),
 'hoodR': ((.90, .3, .82), (0, -38, 0), (0, .10, .12), 108, 128, 146, 198, (.2, .5, .9)),
 'fenderF': ((1.36, 1.0, .35), (24, 0, 8), (0, .22, .10), 110, 130, 146, 200, (.3, 1.1, .7)),
 'doorU': ((.74, .95, .60), (-14, 52, 0), (0, .12, .05), 106, 128, 162, 218, (.2, 1.2, .5)),
 'doorL': ((.74, .95, .40), (-10, 34, 0), (0, .20, .02), 110, 132, 168, 224, (.1, 1.4, .2)),
 'skirt': ((0, .95, .2), (-30, 0, 0), (0, .25, .0), 112, 130, 172, 228, (-.3, 1.4, .3)),
 'quarter': ((-1.33, .8, .36), (0, 0, 7), (-.12, .20, .02), 110, 128, 126, 172, (-.5, .7, .30)),
 'deck': ((-1.05, .3, .92), (0, 46, 0), (0, .06, .05), 104, 122, 150, 206, (-.4, .8, .8)),
 'bumperR': ((-2.2, .4, .2), (0, 0, 14), (-.28, .10, .0), 108, 126, 132, 184, (-1.0, .3, .3)),
 'windscreen': ((.25, .3, 1.12), (0, 30, 0), (.0, .10, .22), 112, 130, 134, 188, (-.2, .5, 1.3)),
 'roof': ((-.4, .3, 1.15), (0, -18, 0), (0, .05, .28), 110, 128, 130, 182, (-.7, .1, 1.3)),
 'reardeck': ((-.6, .3, 1.1), (0, 40, 0), (0, .05, .10), 108, 126, 128, 176, (-.9, .4, .9)),
 'sidewin': ((.8, .8, .8), (-26, 12, 0), (0, .16, .16), 112, 132, 156, 214, (-.5, 1.1, 1.0)),
 'mirror': ((.70, .9, .85), (0, 0, -60), (0, .02, 0), 104, 116, 176, 226, (.2, .9, .9)),
 'intake': ((2.0, .4, .2), (0, 0, 0), (.22, .05, .0), 106, 122, 134, 178, (.5, .6, .1)),
 'diffuser': ((-2.1, .4, .3), (0, 0, 0), (-.30, 0, .0), 106, 122, 136, 184, (-.8, .2, .2)),
 'wing': ((-1.9, .4, .95), (0, 0, 0), (-.08, .12, .26), 100, 116, 158, 212, (-.8, .5, 1.0)),
 'floorM': ((0, 0, .2), (0, 0, 0), (0, .05, 0), 118, 130, 128, 176, (-.4, .3, .1)), 'floorF': ((1.4, 0, .2), (0, 0, 0), (0, .05, 0), 118, 130, 136, 180, (.2, .5, .1)), 'floorR': ((-1.3, 0, .2), (0, 0, 0), (0, .05, 0), 118, 130, 126, 168, (-.4, .4, .1))}
for a, b in (('headlight', 'hoodF'), ('bumperF', 'hoodF'), ('wheelF', 'fenderF'), ('wellF', 'fenderF'), ('wheelR', 'quarter'), ('wellR', 'quarter')): _H[a] = _H[b]
_MECH = dict(footCore=(116, 154), toes=(120, 160), tibia=(114, 152), ankleRam=(124, 164), femur=(112, 150), thighRam=(120, 162), pelvisCore=(114, 150), spine=(118, 158), waistRam=(126, 168), chestFrame=(122, 168), yoke=(150, 190), powerplant=(126, 172), chestRam=(140, 188), reactor=(146, 192),
             exhaust=(172, 220), ball=(140, 184), humerus=(144, 186), armRam=(156, 200), ulna=(148, 191), wristRam=(160, 204), palm=(152, 192), neckCore=(190, 224), skull=(198, 234), abs0=(178, 222), abs1=(184, 228), abs2=(190, 234))
_ARM = dict(footSide=(182, 214), footTop=(188, 222), shinI=(194, 226), shinGuard=(198, 234), kneecap=(208, 242), thighI=(206, 238), thighF=(214, 250), hipBack=(212, 246), hipSide=(222, 256), hipFront=(228, 262), codpiece=(234, 268), ribs=(226, 262), sternum=(240, 272), collar=(238, 274),
            gauntletI=(216, 250), gauntletF=(224, 260), bicep=(232, 266), pauldBack=(244, 276), pauldFront=(250, 284), pauldTop=(256, 292), helmBack=(222, 252), mask=(226, 254), chin=(236, 262), helm=(240, 268), brow=(248, 276), visor=(232, 256), eyes=(232, 256), crest=(256, 286), antenna=(264, 294))
OUT = dict(footSide=(0, 1, 0), footTop=(.5, 0, 1), shinI=(0, -1, 0), shinGuard=(1, 0, 0), kneecap=(1, 0, .2), thighI=(0, -1, 0), thighF=(1, 0, .1), hipBack=(-1, .2, 0), hipSide=(0, 1, 0), hipFront=(1, .3, 0), codpiece=(1, 0, 0), ribs=(0, 1, 0), sternum=(1, 0, .3), collar=(0, .3, 1), gauntletI=(-.5, -.8, 0),
           gauntletF=(1, 0, 0), bicep=(.4, 1, 0), pauldBack=(-1, 0, .2), pauldFront=(1, .1, .1), pauldTop=(0, .3, 1), helmBack=(-1, 0, .3), mask=(1, 0, -.1), chin=(.3, 1, -.2), helm=(0, 1, .2), brow=(1, 0, .5), visor=(1, 0, 0), eyes=(1, 0, 0), crest=(-.2, 0, 1), antenna=(-.3, 1, 0))

def fold(rest):
    """Where a robot part hides inside the closed car: the robot lies on its front, squashed."""
    x, y, z = rest; return np.array([np.interp(z, [0, 1.9, 3.4, 5, 6.8], [-1.75, -1.35, -.55, .25, 1.0]), np.clip(y * .28, -.42, .42), np.interp(x, [-1, 1], [.62, .40])])

TIMES = {}
def two_beat(t):
    """Travel with a short mechanical hesitation in the middle."""
    a = sm(t / .50) * .52; b = sm((t - .44) / .56) * .48; return a + b

def plan(car_parts, bot_parts, shards):
    """car_parts: [(name, centre)], bot_parts: [(name, bone, centre)], shards: [(name, bone, local, seed)] -> {name: (P, Q, S, visible_from)}, info"""
    P, R0, Rc, v, yaw = car_path(); W = skeleton(P, R0); TR = {}; ev = []
    restW = {b: None for b in BONES}
    for b, (par, off) in BONES.items(): restW[b] = np.array(off, float) + (restW[par] if par else 0)
    dist = np.r_[0, np.cumsum(v)[:-1]] / FPS
    def fly(name, pA, RA, sA, pB, RB, sB, t0, t1, arc, off, vis, spin=None, size=.3, snap=.10, nrm=None, two=True, late=False):
        """Blend a moving car frame into a moving bone frame."""
        t = (F - t0) / (t1 - t0); e = two_beat(np.clip(t, 0, 1)) if two else sm(t); er = sm(np.clip(t * 1.08, 0, 1))
        if nrm is not None:         # hover just off the seat, then slam home
            hov = (1 - sm((t - .86) / .14)) * snap; pB = pB + nrm * hov[:, None]
        q = slerp(m2q(RA), m2q(RB), er); s = sA + (sB - sA) * (sm(np.clip(t * 1.35, 0, 1)) if not late else sm(np.clip((t - .12) / .88, 0, 1)))
        p = pA + (pB - pA) * e[:, None] + arc * np.sin(np.pi * np.clip(e, 0, 1))[:, None]
        R = q2m(q); p = p + mv(R, off) * s[:, None] if off is not None else p
        if spin is not None: R = R @ spin
        TR[name] = [p, m2q(R), s, vis, size]
        TIMES[name] = (t0, t1); ev.append((t1, 'lock', size, name)); ev.append((t0, 'go', size, name))
        return t
    M = lambda k: np.diag([1., k, 1.])
    for name, c in car_parts:
        base, sf = name.rsplit('_', 1); k = 1 if sf == 'L' else -1; hp, ha, hd, h0, h1, t0, t1, arc = _H[base]; dt = 0 if k > 0 else 5
        h0, h1, t0, t1 = h0 + dt * .6, h1 + dt * .6, t0 + dt, t1 + dt; Mk = M(k)
        gc = robot.GROUPS[base][4]; pv = Mk @ np.array(gc, float) if gc is not None else np.array(c, float)
        b, Rt, pt, sc = robot.panel_target(name, pv if gc is None else c); BR, bp = W[b]
        if gc is not None: pt = Mk @ np.array(robot.GROUPS[base][3], float)
        h = step(h0, h1); a = [x * h for x in ha]; H = Mk @ (RZ(a[2]) @ RY(a[1]) @ RX(a[0])) @ Mk; hp = Mk @ np.array(hp, float)
        wheel = base.startswith('wheel'); Rcar = Rc if not wheel else R0 * (1 - step(100, 112))[:, None, None] + Rc * step(100, 112)[:, None, None]
        pA = P + mv(Rcar, hp + mv(H, pv - hp) + (Mk @ np.array(hd, float)) * h[:, None]); RA = Rcar @ H
        spin = None
        if wheel:
            r = .345 if base == 'wheelF' else .36; w = dist / r; lock = step(FB + 2, FB + 12) if base == 'wheelR' else step(FB + 8, FB + 26)
            w = np.cumsum(np.gradient(w) * (1 - lock)) + (step(t0, t1) * 9 if True else 0); spin = RY(np.degrees(w))
            if base == 'wheelF': RA = RA @ RZ(pchip([1, 84, 104, 126, 140, 480], [0, 0, 26, 12, 0, 0], F))
        A = np.array([arc[0], arc[1] * k, arc[2]]); A = mv(R0, A); off = np.array(c) - pv
        fly(name, pA, RA, np.ones(N), bp + mv(BR, pt), BR @ Rt, np.full(N, sc), t0, t1, A, off, 1, spin, size=.8, nrm=None)
    for name, b, c in bot_parts:
        base = name[:-2] if name[-2:] in ('_L', '_R') else name; k = -1 if name.endswith('_R') else 1; dt = 0 if k > 0 else 5
        arm = base in _ARM
        if base.startswith('finger'): i = int(base[6]); t0, t1 = 158 + 3 * i + 4 * 'abc'.index(base[7]), 184 + 3 * i + 3 * 'abc'.index(base[7])
        elif base.startswith('thumb'): t0, t1 = 160, 190
        else: t0, t1 = _ARM[base] if arm else _MECH[base]
        t0 += dt; t1 += dt; rest = restW[b] + c; fp = fold(rest); BR, bp = W[b]; RF = RY(-90 if rest[2] > 3.4 else 90)[0]
        size = .5 if arm else .35; pA = P + mv(Rc, fp); RA = Rc @ RF; o = np.array(OUT.get(base, (0, 0, 0)), float) * [1, k, 1]
        if arm:         # armour rides out on the limb from its inner side: start folded against the bone, swing round and lock
            g = np.random.default_rng(abs(hash_(name))); inner = bp + mv(BR, np.array(c) * [.25, .35, 1.] - o * .10); RI = BR @ (RX(-95 * k * o[1])[0] @ RY(95 * o[0] - 70 * o[2])[0])
            pA = inner; RA = RI; arc = mv(R0, o * [.75, .75, .35] + np.array([0, 0, .15])); s0 = .22
            fly(name, pA, RA, np.full(N, s0), bp + mv(BR, np.array(c)), BR, np.ones(N), t0, t1, arc, None, t0, None, size, .16, mv(BR, o / (np.linalg.norm(o) + 1e-9)), False)
        else:
            arc = mv(R0, np.array([0, .15 * k, .25])); fly(name, pA, RA, np.full(N, .30), bp + mv(BR, np.array(c)), BR, np.ones(N), t0, t1, arc, None, t0 - 6, None, size, late=True)
    for name, b, loc, seed in shards:
        g = np.random.default_rng(seed); BR, bp = W[b]; rest = restW[b] + loc; dur = g.uniform(26, 46); late = np.interp(rest[2], [0, 3, 7], [140, 165, 205]); t0 = late + g.uniform(-18, 62); t1 = min(t0 + dur, 304)
        fp = fold(rest) * [1, 1.4, 1]; th = g.uniform(0, 2 * np.pi); arc = mv(R0, np.array([math.cos(th) * g.uniform(.3, 1.1), math.sin(th) * g.uniform(.4, 1.3), g.uniform(.1, .9)]))
        ax = g.normal(size=3); Q = q2m(ax_q(ax / np.linalg.norm(ax), g.uniform(120, 300) * (1 - step(t0, t1)))) ; RB = BR @ RZ(90 * g.integers(4))[0] @ RX(90 * g.integers(2))[0]
        fly(name, P + mv(Rc, fp), Rc, np.full(N, .5), bp + mv(BR, np.array(loc, float)), RB, np.full(N, g.uniform(.7, 1.1)), t0, t1, arc, None, t0, Q, .15)
    return TR, dict(P=P, R0=R0, Rc=Rc, v=v, yaw=yaw, W=W, ev=ev)
def ax_q(a, deg): h = np.radians(deg) / 2; return np.concatenate([np.cos(h)[:, None], np.sin(h)[:, None] * a], 1)
def hash_(s): 
    h = 7
    for ch in s: h = (h * 31 + ord(ch)) % 1000003
    return h

# ------------------------------------------------------------------ camera: one spline from first to last frame
CAM = [  # frame, offset from the hero (x,y,z), look-at offset, lens
 (1, 6.3, 1.5, .42, .7, 0, .55, 32), (30, 4.7, 2.9, .48, .4, 0, .55, 30), (56, .7, 3.5, .52, -.1, 0, .55, 27), (80, -3.9, 2.8, .72, .2, 0, .6, 28), (104, -1.0, 5.1, .85, .2, 0, .6, 28),
 (128, 4.7, 4.3, .80, .1, 0, .85, 28), (152, 6.7, 2.0, .85, 0, 0, 1.35, 26), (176, 7.0, -1.2, .75, .1, 0, 1.65, 25), (200, 6.2, -3.7, .50, .4, 0, 1.55, 24), (228, 6.3, -3.8, 1.5, .4, 0, 2.3, 25), (256, 6.5, -1.6, 3.1, .5, 0, 3.6, 26),
 (284, 7.4, .8, 2.5, .2, 0, 4.4, 24), (306, 8.8, 1.4, .95, 0, 0, 4.0, 22), (338, 9.5, .9, .55, .5, 0, 3.5, 21), (380, 8.4, -.7, .95, .6, 0, 4.4, 23), (430, 6.8, -1.1, 1.7, .6, 0, 5.3, 27), (480, 5.7, -.5, 2.2, .6, 0, 5.8, 31)]
def camera(P):
    K = np.array(CAM, float); v = spline(K[:, 0], K[:, 1:], F); o, t, lens = v[:, :3].copy(), v[:, 3:6].copy(), v[:, 6]; base = P * [1, .6, 0]
    g = np.random.default_rng(12)
    def noise(scale, amp):          # smooth handheld wander
        k = np.arange(-1, N / scale + 3); r = g.normal(size=(len(k), 3)); return spline(k * scale + 1, r, F) * amp
    drive = 1 - step(84, 140); o += noise(26, .025) + noise(5, .006) * (.4 + drive)[:, None]; t += noise(20, .03) + noise(4, .010) * (.4 + 1.6 * drive)[:, None]
    for f0, a, d in ((FIST, .055, 6), (SLAM, .13, 8), (CLENCH, .015, 5)):
        k = np.maximum(F - f0, 0); e = np.where(F > f0, a * np.exp(-k / d), 0); o[:, 2] += e * np.cos(k * 1.9); o[:, 1] += e * .6 * np.sin(k * 2.3); t[:, 2] += e * 1.6 * np.sin(k * 1.7 + .5); t[:, 1] += e * np.sin(k * 2.1 + 1)
    o[:, 2] = np.maximum(o[:, 2], .30); return base + o, base + t, lens
