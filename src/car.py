"""Original mid-engine sports car, forward = +X, left = +Y, built as separate solid panels."""
import numpy as np, math
from geo import MB, Surf, rot

FX, RX, WZ_F, WZ_R = 1.36, -1.33, .345, .36      # axle x, wheel radii
RF, RR = .345, .36
TRACK_F, TRACK_R = .80, .81

def _k(x, *kv):
    kv = sorted(kv); return np.interp(x, [a for a, _ in kv], [b for _, b in kv])

def body_net():
    rows = [2.12, 1.9, 1.7, 1.52, 1.36, 1.2, 1.02, .82, .55, .25, -.1, -.45, -.75, -1.0, -1.17, -1.33, -1.5, -1.7, -1.9, -2.08]
    zc = lambda x: _k(x, (2.33, .50), (2.12, .575), (1.7, .665), (1.36, .73), (.95, .82), (.3, .86), (-.6, .88), (-1.2, .915), (-1.7, .92), (-2.08, .935), (-2.3, .985))
    zv = lambda x: zc(x) - _k(x, (2.33, .01), (1.9, .03), (1.36, .035), (.9, .03), (-.6, .02), (-1.33, .015), (-2.3, .01))
    zf = lambda x: _k(x, (2.33, .47), (2.12, .56), (1.9, .665), (1.6, .80), (1.36, .855), (1.1, .84), (.85, .80), (.3, .78), (-.3, .81), (-.8, .90), (-1.15, .99), (-1.4, 1.0), (-1.75, .96), (-2.08, .94), (-2.3, .97))
    yw = lambda x: _k(x, (2.33, .87), (1.9, .945), (1.5, .995), (1.3, 1.0), (.95, .96), (.4, .925), (-.2, .935), (-.7, .985), (-1.15, 1.045), (-1.45, 1.05), (-1.8, 1.01), (-2.3, .93))
    zsh = lambda x: zf(x) - _k(x, (2.33, .03), (1.36, .11), (.6, .10), (-.3, .10), (-1.33, .15), (-2.3, .06))
    zw = lambda x: _k(x, (2.33, .40), (1.9, .47), (1.36, .58), (.4, .60), (-.4, .62), (-1.33, .66), (-2.3, .72))
    dent = lambda x: _k(x, (2.33, 0), (1.0, .02), (.6, .085), (.0, .095), (-.45, .07), (-.95, .02), (-2.3, .02))
    sweep = lambda x: _k(x, (2.33, .36), (2.12, .30), (1.7, .14), (1.36, .03), (1.0, 0), (-1.5, 0), (-1.9, -.07), (-2.08, -.14), (-2.3, -.20))
    def section(x):
        w = yw(x); s = []
        for y, z in ((0, zc(x)), (.16, zc(x)), (.36, zv(x) + .008), (.54, zv(x)), (.66, zv(x) + .25 * (zf(x) - zv(x))),
                     (.76, zf(x)), (.84, zf(x) - .004), (w - .035, zsh(x) + .035), (w, zsh(x) - .05), (w + .006, zw(x)),
                     (w - dent(x), _k(x, (2.33, .30), (1, .43), (-1, .43), (-2.3, .50))), (w - .02 - dent(x) * .55, .28), (w - .012, .20), (w - .05, .165), (w - .28, .16)):
            s.append((x - sweep(x) * (y / .95) ** 2.2, y, z))
        return np.array(s)
    S = [section(x) for x in rows]
    # nose: roll over the leading edge, then tuck under to the upper lip of the intake
    n1 = section(2.29); n1[:9, 2] -= .012
    n2 = n1.copy(); n2[:, 0] += .045; n2[:9, 2] = n1[:9, 2] - np.linspace(.055, .03, 9)
    n3 = n1.copy(); n3[:, 0] += .028; n3[:9, 2] = np.linspace(.355, .345, 9)
    n4 = n1.copy(); n4[:, 0] -= .03; n4[:9, 2] = np.linspace(.335, .335, 9)
    for n in (n2, n3, n4):      # lower corner becomes a vertical blade beside the intake
        n[9:, 2] = np.linspace(.33, .17, 6); n[9:, 1] = np.linspace(n1[9, 1], .84, 6)
    # tail: ducktail lip, concave light panel, bumper
    t1 = section(-2.26); t1[:8, 2] += np.linspace(.045, .0, 8)
    t2 = t1.copy(); t2[:, 0] -= .035; t2[:8, 2] -= .03
    t3 = t1.copy(); t3[:, 0] += .06; t3[:8, 2] = np.linspace(.86, .84, 8); t3[8:, 1] -= .02
    t4 = t1.copy(); t4[:, 0] += .03; t4[:10, 2] = np.linspace(.74, .70, 10)
    t5 = t1.copy(); t5[:, 0] -= .06; t5[:10, 2] = np.linspace(.62, .60, 10)
    t6 = t1.copy(); t6[:, 0] -= .04; t6[:11, 2] = np.linspace(.47, .45, 11)
    return np.array([n4, n4, n3, n2, n1] + S + [t1, t2, t3, t4, t5, t6, t6])

def cabin_net():
    """Greenhouse; columns: centre -> roof rail -> belt line."""
    #      x     zc    yroof  yb    belt z
    K = [(1.16, .765, .60, .79, .755), (1.02, .815, .60, .80, .765), (.72, .955, .59, .815, .775), (.42, 1.085, .575, .82, .78), (.16, 1.15, .56, .825, .785),
         (-.12, 1.172, .55, .825, .795), (-.45, 1.160, .53, .82, .81), (-.8, 1.115, .49, .79, .83), (-1.15, 1.045, .43, .72, .85), (-1.5, .975, .36, .62, .87), (-1.80, .915, .30, .52, .875)]
    o = []
    for x, z, yr, yb, zb in K:
        d = z - zb; bow = .06 if x > .3 else .02
        o.append([(x, 0, z), (x, .2, z), (x - bow * .4, yr * .72, z - .012), (x - bow, yr - .015, z - .035 * min(1, d / .2)), (x - bow, yr + .03, z - .10 * min(1, d / .3)),
                  (x - bow * 1.3, yr * .42 + yb * .58, zb + d * .40), (x - bow * 1.6, yb - .012, zb), (x - bow * 1.6, yb + .02, zb - .10)])
    return np.array(o)

def wheel(rad, w, front=True):
    """Tyre, forged Y-spoke rim, disc. Axis = Y, outer face = +Y."""
    m = MB(); h = w / 2
    m.lathe([(rad * .74, -h * .92), (rad * .90, -h), (rad * .972, -h * .86), (rad, -h * .55), (rad, h * .55), (rad * .972, h * .86), (rad * .90, h), (rad * .74, h * .92)], 72, mat='rubber', axis='y', closed=True)
    for k in range(-2, 3): m.lathe([(rad * .985, k * h * .27 - .004), (rad * 1.004, k * h * .27 - .003), (rad * 1.004, k * h * .27 + .003), (rad * .985, k * h * .27 + .004)], 72, mat='black', axis='y', closed=True)
    for a in np.linspace(0, 360, 60, endpoint=False):       # tread sipes
        R = rot(ry=a)
        for s in (-1, 1): m.box((.006, h * .5, .012), R @ np.array([0, s * h * .68, rad * .994]), R @ rot(rz=22 * s), b=.001, mat='black')
    m.lathe([(rad * .76, h * .96), (rad * .775, h * .90), (rad * .74, h * .80), (rad * .69, h * .3), (rad * .67, -h * .8), (rad * .75, -h * .95), (rad * .73, -h * .95), (rad * .65, -h * .8), (rad * .66, h * .3), (rad * .72, h * .88)], 64, mat='rim', axis='y', closed=True)
    for a in np.linspace(0, 360, 10, endpoint=False):
        R = rot(ry=a); s = .055 * (1 if int(round(a / 36)) % 2 else -1)
        m.box((.030, .035, rad * .62), R @ np.array([s * .55, h * .62, rad * .43]), R @ rot(ry=math.degrees(s * 2.4)), b=.008, mat='rim', top=(.8, .7), shift=(0, .02))
    m.cyl(rad * .16, .05, (0, h * .62, 0), mat='rim', axis='y'); m.cyl(rad * .09, .06, (0, h * .66, 0), mat='caliper', axis='y')
    for a in range(0, 360, 72): m.cyl(.011, .06, rot(ry=a) @ np.array([0, h * .63, rad * .125]), mat='chrome', axis='y', n=8, b=.002)
    m.lathe([(rad * .22, h * .02), (rad * .58, h * .02), (rad * .58, h * .16), (rad * .22, h * .16)], 48, mat='steel', axis='y', closed=True)
    m.box((.10, .075, .20), (rad * -.45, h * .1, 0), b=.02, mat='caliper')
    return m

def build():
    """-> list of dicts: name, mb, side (1 left, -1 right, 0 centre)"""
    P = []
    def pair(name, mb):
        if not mb.n: print('EMPTY', name); return
        P.append(dict(name=name + '_L', mb=mb, side=1)); P.append(dict(name=name + '_R', mb=mb.mirrored(), side=-1))
    g = .0032
    S = Surf.loft(body_net(), 330, 170, flip=True)
    xs = lambda x, y: x + .33 * (np.abs(y) / .95) ** 2.2
    far = lambda ax, r: (lambda x, y, z: np.where(y > .60, np.hypot(x - ax, z - .35) - r, 1))
    S = S.clip(far(FX, .388)).clip(far(RX, .405)).clip(lambda x, y, z: y + 1e-4)
    seamH = lambda x, y, z: xs(x, y) - 2.10                                       # nose / hood
    hoodY = lambda x: .60 + .10 * np.clip((2.1 - x) / 1.1, 0, 1)
    doorF = lambda x, z: x - (.70 + .16 * (z - .5)); doorR = lambda x, z: x - (-.44 - .42 * (z - .45))
    deckY = lambda x: .60 - .05 * np.clip((-1.2 - x), 0, 1)
    tailX = lambda x, y, z: -(xsr(x, y) + 2.13)
    xsr = lambda x, y: x - .16 * (np.abs(y) / .95) ** 2.2
    rb = lambda x, y, z: np.maximum(-(x + 1.76) - .55 * (z - .62), -(xsr(x, y) + 2.235))   # rear bumper region
    # --- nose, split into headlight and bumper
    nose = S.clip(lambda x, y, z: seamH(x, y, z) - g)
    hl = lambda x, y, z: np.minimum.reduce([y - .40 - 1.2 * np.maximum(0, 2.285 - xs(x, y)), xs(x, y) - (2.135 + .10 * np.clip((.70 - y) / .3, 0, 1)), 2.300 - xs(x, y), z - .44])
    pair('bumperF', nose.clip(lambda x, y, z: -hl(x, y, z) - g).clip(lambda x, y, z: y - g * .6).solid(mat='red'))
    head = nose.clip(lambda x, y, z: hl(x, y, z) - g)
    h = head.solid(mat='glass', lift=-.004)
    led = lambda x, y, z: np.minimum.reduce([hl(x, y, z) - .012, .012 - np.abs(xs(x, y) - 2.283), y - .44])
    h.join(head.clip(led).solid(th=.006, mat='led', lift=.003, lip=0))
    for i, c in enumerate((.60, .69, .78)):
        h.join(head.clip(lambda x, y, z: .024 - np.maximum(np.abs(y - c), np.abs(xs(x, y) - 2.215 + (y - c) * .3))).solid(th=.006, mat='led', lift=.002, lip=0))
    pair('headlight', h)
    # --- hood: front and rear leaf, each side, with a vent
    hood = S.clip(lambda x, y, z: -seamH(x, y, z) - g).clip(lambda x, y, z: hoodY(x) - y - g).clip(lambda x, y, z: x - .86).clip(lambda x, y, z: y - g * .6)
    hs = lambda x, y: x - (1.50 - .25 * y)
    vent = lambda x, y, z: np.minimum.reduce([.055 - np.abs(x - 1.64 + .42 * (y - .36)), y - .20, .50 - y])
    hf = hood.clip(lambda x, y, z: hs(x, y) - g)
    m = hf.clip(lambda x, y, z: -vent(x, y, z)).solid(mat='red'); m.join(hf.clip(lambda x, y, z: vent(x, y, z) - .003).solid(mat='black', lift=-.018))
    for d in (-.028, .0, .028): m.join(hf.clip(lambda x, y, z: np.minimum(vent(x, y, z) - .004, .006 - np.abs(x - 1.64 + .42 * (y - .36) - d))).solid(th=.012, mat='carbon', lift=-.004))
    pair('hoodF', m); pair('hoodR', hood.clip(lambda x, y, z: -hs(x, y) - g).solid(mat='red'))
    # --- front fender
    fen = S.clip(lambda x, y, z: -seamH(x, y, z) - g).clip(lambda x, y, z: y - hoodY(x) - g).clip(lambda x, y, z: doorF(x, z) - g).clip(lambda x, y, z: z - .235 - g)
    fv = lambda x, y, z: np.minimum.reduce([x - .80 - .16 * (z - .5), .855 + .16 * (z - .5) - x, z - .40, .66 - z, y - .8])
    m = fen.clip(lambda x, y, z: -fv(x, y, z)).solid(mat='red'); m.join(fen.clip(lambda x, y, z: fv(x, y, z) - .002).solid(mat='black', lift=-.02))
    pair('fenderF', m)
    # --- door (upper and lower skin) and skirt
    door = S.clip(lambda x, y, z: -doorF(x, z) - g).clip(lambda x, y, z: doorR(x, z) - g).clip(lambda x, y, z: y - .70).clip(lambda x, y, z: z - .235 - g)
    ds = lambda x, z: z - (.50 + .10 * (.7 - x))
    pair('doorU', door.clip(lambda x, y, z: ds(x, z) - .0004).solid(mat='red')); 
    m = door.clip(lambda x, y, z: -ds(x, z) - .0004).solid(mat='red'); pair('doorL', m)
    sk = S.clip(lambda x, y, z: .235 - z - g).clip(lambda x, y, z: .97 - x).clip(lambda x, y, z: x + .93)
    m = sk.solid(mat='carbon'); m.plate([(.98, .93), (.80, 1.0), (-.70, 1.03), (-.95, .99), (-.95, .80), (.98, .80)], .018, (0, 0, .150), b=.004, mat='carbon'); pair('skirt', m)
    # --- rear quarter with side intake
    qu = S.clip(lambda x, y, z: -doorR(x, z) - g).clip(lambda x, y, z: z - .235 - g).clip(lambda x, y, z: -rb(x, y, z) - g).clip(lambda x, y, z: y - np.where(x < -1.0, deckY(x), .60) - g)
    it = lambda x, y, z: np.minimum.reduce([-doorR(x, z) - .02, (x + .86) + .55 * (.72 - z) * (z < .72), .74 - z - .1 * (-.5 - x), z - .38, y - .8])
    m = qu.clip(lambda x, y, z: -it(x, y, z)).solid(mat='red', th=.03); inn = qu.clip(lambda x, y, z: it(x, y, z) - .002)
    m.join(inn.solid(mat='black', lift=-.06))
    for zc in (.46, .54, .62): m.join(inn.clip(lambda x, y, z: .008 - np.abs(z - zc)).solid(th=.03, mat='carbon', lift=-.012))
    pair('quarter', m)
    # --- engine deck with louvres
    dk = S.clip(lambda x, y, z: deckY(x) - y - g).clip(lambda x, y, z: -1.02 - x).clip(lambda x, y, z: -rb(x, y, z) - g).clip(lambda x, y, z: y - g * .6)
    pair('deck', dk.solid(mat='red'))
    # --- tail: ducktail/bumper + light bar
    tl = S.clip(lambda x, y, z: rb(x, y, z) - g).clip(lambda x, y, z: y - g * .6)
    band = lambda x, y, z: np.minimum.reduce([.052 - np.abs(z - .775), -1.98 - x])
    m = tl.clip(lambda x, y, z: -band(x, y, z)).solid(mat='red')
    m.join(tl.clip(lambda x, y, z: band(x, y, z) - .003).solid(mat='glass', lift=-.012))
    m.join(tl.clip(lambda x, y, z: np.minimum(.011 - np.abs(z - .79), -1.98 - x)).solid(th=.008, mat='tail', lift=-.006, lip=0))
    for i in range(3): m.join(tl.clip(lambda x, y, z: np.minimum.reduce([.018 - np.abs(z - .752), .036 - np.abs(y - (.60 + .10 * i) - .4 * (z - .75)), -1.98 - x])).solid(th=.008, mat='tail', lift=-.007, lip=0))
    pair('bumperR', m)
    # --- greenhouse
    C = Surf.loft(cabin_net(), 200, 90, flip=True).clip(lambda x, y, z: y + 1e-4)
    rail = lambda x, y, z: y - np.interp(x, [-1.8, -1.15, -.45, .16, .72, 1.16], [.285, .415, .515, .545, .575, .585])   # >0 : side
    hdr = lambda x, y: x - (.26 - .10 * (y / .6) ** 2)                      # windscreen header
    rg = lambda x, y: x - (-.52 + .05 * (y / .5) ** 2)                      # roof / rear glass
    top = C.clip(lambda x, y, z: -rail(x, y, z)).clip(lambda x, y, z: y - g * .5); side = C.clip(rail)
    m = top.clip(lambda x, y, z: hdr(x, y) - g).clip(lambda x, y, z: -rail(x, y, z) - .03).solid(mat='glass', lift=-.004)
    m.join(top.clip(lambda x, y, z: hdr(x, y) - g).clip(lambda x, y, z: rail(x, y, z) + .032).solid(mat='carbon')); pair('windscreen', m)
    pair('roof', top.clip(lambda x, y, z: -hdr(x, y) - g).clip(lambda x, y, z: rg(x, y) - g).solid(mat='carbon', th=.03))
    rgp = top.clip(lambda x, y, z: -rg(x, y) - g)
    m = rgp.clip(lambda x, y, z: -rail(x, y, z) - .04).solid(mat='glass', lift=-.01); m.join(rgp.clip(lambda x, y, z: rail(x, y, z) + .042).solid(mat='red'))
    for x0 in np.arange(-.72, -1.7, -.15): m.join(rgp.clip(lambda x, y, z: np.minimum(.028 - np.abs(x - x0 + .1 * y), -rail(x, y, z) - .05)).solid(th=.014, mat='carbon', lift=.012))
    pair('reardeck', m)
    win = lambda x, y, z: np.minimum.reduce([rail(x, y, z) - .035, z - .80, (x + .62) - .9 * (z - .82), .86 - x])
    sg = side.clip(lambda x, y, z: win(x, y, z) - .002).solid(mat='glass', lift=-.004)
    m = side.clip(lambda x, y, z: -win(x, y, z)).clip(lambda x, y, z: z - .72).solid(mat='red'); m.join(sg); pair('sidewin', m)
    # --- mirrors
    m = MB(); m.box((.10, .17, .085), (.70, .985, .885), rot(rz=-8), b=.028, mat='red', top=(.8, .92)); m.box((.05, .16, .018), (.70, .89, .835), rot(rx=20), b=.006, mat='carbon')
    m.box((.006, .13, .055), (.648, .985, .887), rot(rz=-8), b=.002, mat='chrome'); pair('mirror', m)
    # --- intake, splitter, canards
    m = MB(); m.box((.05, .84, .20), (2.0, .42, .25), rot(rz=-9), b=.01, mat='black')
    for k in range(5): m.box((.03, .80 - k * .02, .010), (2.06, .40, .185 + k * .032), rot(rz=-9, rx=0), b=.003, mat='carbon')
    for k in range(7): m.box((.035, .008, .16), (2.10 - .024 * k, .05 + k * .115, .25), rot(rz=-9), b=.002, mat='carbon')
    m.plate([(2.44, 0), (2.42, .30), (2.32, .62), (2.12, .90), (1.80, .985), (1.74, .97), (1.74, 0)], .018, (0, 0, .125), b=.004, mat='carbon')
    m.plate([(0, 0), (.24, 0), (.10, .13), (0, .13)], .012, (1.90, .90, .15), rot(rx=90, rz=8), b=.003, mat='carbon')
    m.box((.10, .02, .15), (2.10, .74, .235), rot(rz=-24, ry=-12), b=.006, mat='red'); pair('intake', m)
    # --- diffuser + exhaust
    m = MB(); m.box((.12, .82, .22), (-2.12, .42, .38), b=.02, mat='black')
    m.plate([(-1.72, .0), (-1.72, .86), (-2.18, .90), (-2.34, .80), (-2.36, 0)], .02, (0, 0, .16), rot(ry=3), b=.005, mat='carbon')
    for y in (.10, .26, .42, .58): m.plate([(0, 0), (.46, 0), (.46, .02), (.05, .17), (0, .17)], .012, (-2.34, y, .165), rot(rx=90), b=.003, mat='carbon')
    m.lathe([(.062, 0), (.07, .02), (.07, .16), (.055, .16), (.052, .03)], 28, (-2.20, .15, .40), rot(ry=-90), 'chrome'); m.cyl(.05, .02, (-2.27, .15, .40), mat='ember', axis='x')
    pair('diffuser', m)
    # --- rear wing
    m = MB(); n = 14; pts = []
    a = np.linspace(0, 1, n); up = .030 * np.sin(np.pi * a ** .7); lo = -.008 * np.sin(np.pi * a)
    prof = np.r_[np.c_[-a * .30, up + a * .055], np.c_[-a[::-1] * .30, lo[::-1] + a[::-1] * .055 - .003]]
    m.plate(prof, .86, (-1.96, .003, 1.185), rot(rx=-90) @ rot(rx=0), b=.004, mat='carbon'); 
    m.plate([(0, 0), (-.36, 0), (-.40, .10), (-.36, .17), (-.05, .12)], .014, (-1.93, .868, 1.115), rot(rx=90), b=.004, mat='red')
    m.plate([(0, 0), (-.12, 0), (-.26, .24), (-.16, .24)], .018, (-1.86, .44, .945), rot(rx=90), b=.004, mat='carbon'); pair('wing', m)
    # --- wheels (built at origin, outer face outward)
    for nm, r, w, x, y in (('wheelF', RF, .27, FX, TRACK_F), ('wheelR', RR, .33, RX, TRACK_R)):
        mb = wheel(r, w); a = MB(); a.join(mb, (x, y, r)); b = MB(); b.join(mb, (x, y, r)); 
        P.append(dict(name=nm + '_L', mb=a, side=1, center=(x, y, r))); P.append(dict(name=nm + '_R', mb=b.mirrored(), side=-1, center=(x, -y, r)))
    # --- wheel wells and floor (dark)
    for nm, x, r in (('wellF', FX, .383), ('wellR', RX, .40)):
        m = MB(); aa = np.radians(np.linspace(-12, 192, 26)); pr = [(r * math.cos(t), r * math.sin(t)) for t in aa] + [((r - .015) * math.cos(t), (r - .015) * math.sin(t)) for t in aa[::-1]]
        k = len(aa)
        for i in range(k - 1): m.plate([pr[i], pr[i + 1], pr[2 * k - 2 - i], pr[2 * k - 1 - i]], .28, (x, .93, .35), rot(rx=90), b=.002, mat='black')
        m.box((.62, .02, .34), (x, .64, .36), b=.004, mat='black'); pair(nm, m)
    m = MB(); m.box((2.0, .80, .03), (.0, .42, .165), b=.006, mat='black'); m.greeble((1.8, .7), (0, .42, .15), rot(rx=180), 18, 3); pair('floorM', m)
    m = MB(); m.box((.95, .50, .03), (1.4, .26, .165), b=.006, mat='black'); pair('floorF', m)
    m = MB(); m.box((.95, .50, .03), (-1.35, .26, .165), b=.006, mat='black'); pair('floorR', m)
    return P
