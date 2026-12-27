"""Forward kinematics + leg IK for the robot skeleton."""
import numpy as np, math
from robot import BONES
def R3(rx, ry, rz):
    a, b, c = np.radians([rx, ry, rz]); ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]]) @ np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
L1, L2 = 1.52, 1.48
def leg_ik(H, F, fwd, k):
    """hip point, ankle point, knee forward direction -> hip and knee world rotations (bone z axis up along the limb)."""
    d = H - F; D = np.linalg.norm(d); D2 = min(D, (L1 + L2) * .9995); u = d / D
    a = (L1 ** 2 - L2 ** 2 + D2 ** 2) / (2 * D2); h = math.sqrt(max(L1 ** 2 - a ** 2, 0))
    f = fwd - u * (fwd @ u); f /= np.linalg.norm(f); K = H - u * a + f * h; F2 = H - u * D2
    def fr(z, x): z = z / np.linalg.norm(z); x = x - z * (x @ z); x /= np.linalg.norm(x); return np.stack([x, np.cross(z, x), z], 1)
    return fr(H - K, f + 0 * u), fr(K - F2, f)
def solve(pose, root_p=np.zeros(3), root_R=np.eye(3)):
    """pose: pelvis (x,y,z), rotations in degrees per bone, feet {L:(x,y,z,yaw,pitch,roll)}; -> {bone: (R, p)} in world space."""
    W = {}
    for b, (par, off) in BONES.items():
        off = np.array(off); r = pose.get(b, (0, 0, 0))
        if par is None: W[b] = (root_R @ R3(*r), root_p + root_R @ np.array(pose['root'])); continue
        PR, pp = W[par]; p = pp + PR @ off
        s = b[-1]; nm = b[:-2]
        if nm == 'hip':
            f = np.array(pose['foot_' + s], float); F = root_p + root_R @ f[:3]; ft = root_R @ R3(0, 0, f[3])
            splay = pose.get('knee_out', 12) * (1 if s == 'L' else -1)
            HR, KR = leg_ik(p, F, ft @ R3(0, 0, splay * .4) @ np.array([1., 0, 0]), s); W[b] = (HR, p); W['_k' + s] = KR; W['_f' + s] = ft @ R3(f[5], f[4], 0)
        elif nm == 'knee': W[b] = (W['_k' + s], p)
        elif nm == 'ankle': W[b] = (W['_f' + s], p)
        else: W[b] = (PR @ R3(*r), p)
    return W
def fist(c, s, t=None):
    """finger curl 0 open .. 1 closed"""
    k = 1 if s == 'L' else -1; o = {}; t = c if t is None else t
    for i in range(4):
        o[f'f{i}a_{s}'] = (-(8 + 78 * c) * k, 0, 0); o[f'f{i}b_{s}'] = (-(6 + 92 * c) * k, 0, 0); o[f'f{i}c_{s}'] = (-(5 + 62 * c) * k, 0, 0)
        o[f'f{i}a_{s}'] = (o[f'f{i}a_{s}'][0], (1 - c) * (i - 1.5) * 6, 0)
    o[f'ta_{s}'] = (-(25 + 35 * t) * k, -38 + 20 * t, 0); o[f'tb_{s}'] = (-(10 + 45 * t) * k, 0, 0)
    return o
HERO = dict(root=(0, 0, 3.30), pelvis=(0, 0, 4), waist=(0, 2, -3), chest=(0, 3, -5), neck=(0, 0, 3), head=(0, 6, 3),
            shoulder_L=(20, -4, 0), elbow_L=(0, -26, 0), wrist_L=(0, 0, 0), shoulder_R=(-20, 6, 0), elbow_R=(0, -30, 0), pauld_L=(7, 0, 0), pauld_R=(-7, 0, 0),
            foot_L=(.18, .95, .37, 14, 0, 0), foot_R=(-.18, -.95, .37, -16, 0, 0), **fist(.75, 'L'), **fist(.75, 'R'))
