"""Rain-soaked neon street along X. Road |y| < 7, pavements to 11.5, buildings beyond."""
import bpy, numpy as np, math
from mathutils import Vector
from geo import MB, rot
import materials
from materials import _new, principled, emit

class NG:
    """tiny helper for shader maths"""
    def __init__(s, nt): s.nt = nt; s.N = nt.nodes; s.L = nt.links
    def m(s, op, a, b=0., c=0., clamp=False):
        n = s.N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if hasattr(v, 'node') or hasattr(v, 'is_output'): s.L.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    def node(s, t, **kw):
        n = s.N.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def mr(s, v, a, b, c, d, smooth=True):
        n = s.N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'; s.L.new(v, n.inputs['Value'])
        for k, x in (('From Min', a), ('From Max', b), ('To Min', c), ('To Max', d)): n.inputs[k].default_value = x
        return n.outputs['Result']
    def xyz(s, v): n = s.N.new('ShaderNodeSeparateXYZ'); s.L.new(v, n.inputs[0]); return n.outputs
    def comb(s, *v):
        n = s.N.new('ShaderNodeCombineXYZ')
        for i, a in enumerate(v):
            if hasattr(a, 'node'): s.L.new(a, n.inputs[i])
            else: n.inputs[i].default_value = a
        return n.outputs[0]
    def noise(s, vec, scale, detail=4, rough=.55):
        n = s.N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; s.L.new(vec, n.inputs['Vector']); return n.outputs['Fac']
    def ramp(s, v, *stops):
        n = s.N.new('ShaderNodeValToRGB'); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for x, (p, c) in zip(e, stops): x.position = p; x.color = (*c, 1)
        s.L.new(v, n.inputs['Fac']); return n.outputs['Color']

def road_mat():
    m, nt, p = _new('road'); g = NG(nt); geo = g.node('ShaderNodeNewGeometry'); pos = geo.outputs['Position']; x, y, z = g.xyz(pos)
    big = g.noise(pos, .23, 3, .5); wet = g.mr(big, .47, .56, 0, 1); fine = g.noise(pos, 38, 3, .7); mid = g.noise(pos, 2.2, 4, .6)
    # paint: centre dashes, edge lines, crosswalk
    ay = g.m('ABSOLUTE', y); dash = g.m('LESS_THAN', g.m('FLOORED_MODULO', x, 7), 3.0); cl = g.m('MULTIPLY', g.m('LESS_THAN', ay, .075), dash); ed = g.m('LESS_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', ay, 6.55)), .07)
    cw = g.m('MULTIPLY', g.m('LESS_THAN', g.m('ABSOLUTE', g.m('ADD', x, 20)), 1.9), g.m('MULTIPLY', g.m('LESS_THAN', g.m('FLOORED_MODULO', y, 1.1), .55), g.m('LESS_THAN', ay, 6.2)))
    mark = g.m('MULTIPLY', g.m('MAXIMUM', g.m('MAXIMUM', cl, ed), cw), g.mr(mid, .36, .52, .05, .85))
    col = g.ramp(mid, (.3, (.010, .010, .012)), (.75, (.030, .030, .034)))
    mx = g.node('ShaderNodeMix', data_type='RGBA'); nt.links.new(mark, mx.inputs[0]); nt.links.new(col, mx.inputs[6]); mx.inputs[7].default_value = (.42, .42, .40, 1)
    dk = g.node('ShaderNodeMix', data_type='RGBA'); nt.links.new(g.m('MULTIPLY', wet, .55), dk.inputs[0]); nt.links.new(mx.outputs[2], dk.inputs[6]); dk.inputs[7].default_value = (.004, .004, .005, 1); nt.links.new(dk.outputs[2], p.inputs['Base Color'])
    rough = g.m('ADD', g.m('MULTIPLY', g.m('SUBTRACT', 1, wet), g.mr(mid, .3, .7, .13, .30)), .022); nt.links.new(rough, p.inputs['Roughness']); p.inputs['Specular IOR Level'].default_value = .6
    # rain rings: every voronoi cell is a drop with its own phase
    T = g.node('ShaderNodeValue'); T.name = 'TIME'; T.label = 'TIME'; rings = None
    for sc, sp in ((3.4, 1.35), (5.3, 1.7)):
        v = g.node('ShaderNodeTexVoronoi', voronoi_dimensions='2D'); v.inputs['Scale'].default_value = sc; nt.links.new(pos, v.inputs['Vector']); s = g.node('ShaderNodeSeparateColor'); nt.links.new(v.outputs['Color'], s.inputs[0])
        t = g.m('FRACT', g.m('ADD', g.m('MULTIPLY', T.outputs[0], sp), s.outputs[0])); q = g.m('SUBTRACT', v.outputs['Distance'], g.m('MULTIPLY', t, .46)); w = g.m('EXPONENT', g.m('MULTIPLY', g.m('MULTIPLY', q, q), -420))
        r = g.m('MULTIPLY', g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', q, 95)), w), g.m('SUBTRACT', 1, t)); rings = r if rings is None else g.m('ADD', rings, r)
    h = g.m('ADD', g.m('MULTIPLY', g.m('MULTIPLY', fine, g.m('SUBTRACT', 1, wet)), .0035), g.m('MULTIPLY', rings, g.m('ADD', g.m('MULTIPLY', wet, .0022), .0005)))
    # shock ripples and cracked asphalt at the two impacts
    crack = None
    for i, (amp, rad) in enumerate(((.006, .75), (.011, 1.55))):
        d = g.node('ShaderNodeVectorMath', operation='DISTANCE'); d.name = f'IMP{i}'; nt.links.new(pos, d.inputs[0]); age = g.node('ShaderNodeValue'); age.name = f'AGE{i}'; r = d.outputs['Value']; A = g.m('MAXIMUM', age.outputs[0], 0); q = g.m('SUBTRACT', r, g.m('MULTIPLY', A, 6.5)); e = g.m('EXPONENT', g.m('MULTIPLY', g.m('MULTIPLY', q, q), -2.2))
        on = g.m('MULTIPLY', g.m('GREATER_THAN', age.outputs[0], 0), g.m('EXPONENT', g.m('MULTIPLY', A, -1.6))); h = g.m('ADD', h, g.m('MULTIPLY', g.m('MULTIPLY', g.m('MULTIPLY', g.m('SINE', g.m('MULTIPLY', q, 13)), e), on), amp))
        vo = g.node('ShaderNodeTexVoronoi', voronoi_dimensions='2D', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = 2.6 - i * .6; nt.links.new(pos, vo.inputs['Vector']); cv = g.node('ShaderNodeValue'); cv.name = f'CRACK{i}'; cv.outputs[0].default_value = 0
        near = g.m('MULTIPLY', g.mr(g.m('ADD', r, g.m('MULTIPLY', mid, .9)), rad, rad + .75, 1, 0), cv.outputs[0]); ck = g.m('MULTIPLY', g.mr(vo.outputs['Distance'], .004, .035, 1, 0), near); crack = ck if crack is None else g.m('MAXIMUM', crack, ck); h = g.m('SUBTRACT', h, g.m('MULTIPLY', ck, .05)); s_ = g.node('ShaderNodeSeparateColor')
    bk = g.node('ShaderNodeMix', data_type='RGBA'); nt.links.new(crack, bk.inputs[0]); nt.links.new(dk.outputs[2], bk.inputs[6]); bk.inputs[7].default_value = (.001, .001, .001, 1); nt.links.new(bk.outputs[2], p.inputs['Base Color']); nt.links.new(g.m('ADD', rough, g.m('MULTIPLY', crack, .6)), p.inputs['Roughness'])
    b = g.node('ShaderNodeBump'); b.inputs['Strength'].default_value = 1; b.inputs['Distance'].default_value = 1; nt.links.new(h, b.inputs['Height']); nt.links.new(b.outputs['Normal'], p.inputs['Normal'])
    return m

def facade_mat(name, wall, fu, fz, lit, seed, tint):
    """Procedural window grid from world position; some rooms are lit."""
    m, nt, p = _new(name); g = NG(nt); geo = g.node('ShaderNodeNewGeometry'); x, y, z = g.xyz(geo.outputs['Position']); nx, ny, nz = g.xyz(geo.outputs['True Normal'])
    side = g.m('GREATER_THAN', g.m('ABSOLUTE', ny), .5); u = g.m('ADD', g.m('MULTIPLY', x, side), g.m('MULTIPLY', y, g.m('SUBTRACT', 1, side)))
    U = g.m('DIVIDE', g.m('ADD', u, seed * 1.7), fu); V = g.m('DIVIDE', g.m('SUBTRACT', z, 4.6), fz); cu, cv = g.m('FLOOR', U), g.m('FLOOR', V); ru, rv = g.m('FRACT', U), g.m('FRACT', V)
    inside = g.m('MULTIPLY', g.m('MULTIPLY', g.m('GREATER_THAN', ru, .16), g.m('LESS_THAN', ru, .84)), g.m('MULTIPLY', g.m('GREATER_THAN', rv, .24), g.m('LESS_THAN', rv, .84)))
    mull = g.m('GREATER_THAN', g.m('ABSOLUTE', g.m('SUBTRACT', ru, .5)), .018); inside = g.m('MULTIPLY', g.m('MULTIPLY', inside, mull), g.m('MULTIPLY', g.m('GREATER_THAN', z, 4.6), g.m('LESS_THAN', g.m('ABSOLUTE', nz), .5)))
    w = g.node('ShaderNodeTexWhiteNoise', noise_dimensions='3D'); nt.links.new(g.comb(cu, cv, seed + .5), w.inputs['Vector']); s = g.node('ShaderNodeSeparateColor'); nt.links.new(w.outputs['Color'], s.inputs[0])
    on = g.m('GREATER_THAN', w.outputs['Value'], 1 - lit); curtain = g.mr(g.noise(g.comb(U, g.m('MULTIPLY', V, .3), seed), 7, 2), .35, .65, .35, 1.1)
    col = g.ramp(s.outputs[0], (.0, (1, .46, .16)), (.55, (1, .66, .34)), (.74, (.95, .85, .70)), (.88, (.50, .74, 1)), (.955, (.50, .74, 1)), (.965, tint)); nt.links.new(col, p.inputs['Emission Color'])
    nt.links.new(g.m('MULTIPLY', g.m('MULTIPLY', g.m('MULTIPLY', inside, on), curtain), g.m('ADD', g.m('MULTIPLY', g.m('POWER', s.outputs[1], 2.2), 1.7), .12)), p.inputs['Emission Strength'])
    n = g.noise(geo.outputs['Position'], .8, 5, .65); wc = g.ramp(n, (.3, [c * .45 for c in wall]), (.7, wall)); mx = g.node('ShaderNodeMix', data_type='RGBA'); nt.links.new(inside, mx.inputs[0]); nt.links.new(wc, mx.inputs[6]); mx.inputs[7].default_value = (.008, .010, .014, 1); nt.links.new(mx.outputs[2], p.inputs['Base Color'])
    nt.links.new(g.m('ADD', g.m('MULTIPLY', inside, -.36), g.mr(n, .3, .7, .42, .60)), p.inputs['Roughness']); return m

def qbox(m, size, loc, mat):
    """plain box for small far-away things"""
    h = np.array(size, float) / 2; V = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * h
    m.add(V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, loc)
PROD = [(.55, .08, .06), (.60, .38, .06), (.07, .28, .42), (.55, .52, .46), (.08, .34, .16), (.36, .10, .34), (.03, .03, .04)]
SHOPC = [(1, .70, .42), (.62, .84, 1), (1, .42, .58), (.95, .93, .86), (.50, 1, .74), (1, .52, .22)]
def shop(m, g, xs, w, s, yb):
    """A lit interior 3.4 m deep behind the shop window."""
    c = int(g.integers(6)); D = 3.4; H = 3.35; y = lambda d: s * (yb + d); B = lambda sz, x, d, z, mat: qbox(m, sz, (xs + x, y(d), z), mat); W2 = w / 2
    B((w, D, .10), 0, D / 2, .14, 'pave'); B((w, D, .12), 0, D / 2, H + .06, 'conc'); B((w, .10, H), 0, D, H / 2, f'shw{c}'); 
    for e in (-1, 1): B((.10, D, H), e * W2, D / 2, H / 2, f'shw{c}')
    for d in (.9, 2.3): B((w * .72, .30, .05), 0, d, H - .04, f'shl{c}')
    k = int(g.integers(4))
    if k in (0, 3):             # shelves full of goods
        for d, zs in ((D - .32, (.55, 1.0, 1.45, 1.9, 2.35)), (1.5, (.5, .9, 1.25))):
            if d < 2 and w < 3.4: continue
            for z in zs:
                B((w * .86, .42, .04), 0, d, z, 'metalp'); x = -w * .42
                while x < w * .42: a = g.uniform(.08, .26); hh = g.uniform(.14, .34); (g.random() < .9) and B((a * .9, .28, hh), x + a / 2, d, z + .02 + hh / 2, f'pr{int(g.integers(7))}'); x += a
    elif k == 1:                # noodle bar: counter, stools, hanging lamps, menu boards
        B((w * .8, .5, 1.05), 0, 1.5, .70, 'pr3'); B((w * .84, .66, .06), 0, 1.45, 1.25, 'pr6')
        for x in np.arange(-w * .36, w * .37, .75): m.cyl(.17, .06, (xs + x, y(.75), .82), mat='pr0', n=12); m.cyl(.03, .7, (xs + x, y(.75), .48), mat='metalp', n=6); m.cyl(.15, .20, (xs + x, y(1.45), 2.35), mat='bulb', n=12); B((.012, .012, .9), x, 1.45, 2.9, 'cable')
        for x in np.arange(-w * .36, w * .3, .9): B((.75, .04, .5), x + .3, D - .1, 2.2, f'scr{int(g.integers(4))}')
        for x in np.arange(-w * .38, w * .38, .3): B((.12, .12, g.uniform(.2, .4)), x, D - .35, 1.4, f'pr{int(g.integers(7))}')
    else:                       # arcade cabinets
        for d, n in ((D - .5, int(w / .85)), (1.2, int(w / 1.9))):
            for i in range(n): x = -w / 2 + w * (i + .5) / n; B((.66, .7, 1.75), x, d, 1.05, f'pr{int(g.integers(7))}'); B((.52, .03, .42), x, d - .37, 1.45, f'scr{int(g.integers(4))}'); B((.6, .05, .18), x, d - .38, 1.86, 'n_' + ['cyan', 'magenta', 'amber', 'violet'][int(g.integers(4))])
    if g.random() < .7:         # somebody inside
        x = g.uniform(-w * .3, w * .3); d = g.uniform(.6, 1.1); m.cyl(.17, .75, (xs + x, y(d), 1.25), mat='pr6', n=10); m.cyl(.13, .85, (xs + x, y(d), .58), mat='pr2', n=10); m.lathe([(.02, -.14), (.10, -.08), (.11, .03), (.02, .14)], 10, (xs + x, y(d), 1.80), mat='pr3')

NEON = dict(cyan=(.02, .75, 1), magenta=(1, .03, .42), amber=(1, .36, .03), green=(.05, 1, .30), violet=(.38, .08, 1), redn=(1, .04, .03), white=(.8, .9, 1))
WORDS_V = ['HOTEL', 'RAMEN', '電玩城', 'ARCADE', '拉麺', 'KARAOKE', '夜市', 'NOODLE', 'BAR', '酒店', 'SAUNA', 'カラオケ', 'CLUB', '薬局', 'DINER', 'NOVA']
WORDS_H = ['OPEN 24H', 'NOVA ARCADE', 'MIDNIGHT NOODLES', '深夜食堂', 'ELECTRIC', 'CAFE LUNA', 'PIXEL PALACE', 'TOKO 88', '中華料理', 'RECORDS', 'GOLDEN DUCK', 'LASER TAG', 'STARLINE', 'KINO', 'PAWN', 'MOTO REPAIR']

def text(body, size, loc, R, mat, coll, extrude=.02, spacing=1.0, align='CENTER'):
    c = bpy.data.curves.new('txt', 'FONT'); c.body = body; c.size = size; c.extrude = extrude; c.bevel_depth = 0; c.align_x = align; c.align_y = 'CENTER'; c.space_line = spacing; c.materials.append(mat); c.resolution_u = 4
    o = bpy.data.objects.new('txt_' + body[:4], c); coll.objects.link(o); m = np.eye(4); m[:3, :3] = R; m[:3, 3] = loc
    from mathutils import Matrix; o.matrix_world = Matrix(m.tolist()); return o

def build(M, car_parts=None, x0=-170, x1=120, seed=7):
    g = np.random.default_rng(seed); sc = bpy.context.scene; col = bpy.data.collections.new('CITY'); sc.collection.children.link(col)
    M['road'] = road_mat(); M['pave'] = principled('pave', (.045, .045, .048), 0, .22, noise=.12, nscale=1.2, grime=.5); M['conc'] = principled('conc', (.05, .05, .055), 0, .55, noise=.12, nscale=1.0, grime=.5); M['metalp'] = principled('metalp', (.03, .032, .036), .8, .38, noise=.1, nscale=5)
    for k, c in NEON.items(): M['n_' + k] = emit('n_' + k, c, 9)
    walls = [(.050, .040, .036), (.040, .045, .055), (.060, .052, .045), (.028, .030, .036), (.055, .030, .026)]; tints = [(1, .1, .5), (.1, .8, 1), (1, .5, .1), (.5, .2, 1), (.2, 1, .6)]
    for i in range(5): M[f'fac{i}'] = facade_mat(f'fac{i}', walls[i], [2.6, 3.2, 2.2, 1.8, 2.9][i], [3.3, 3.5, 3.2, 3.4, 3.3][i], [.26, .20, .30, .34, .22][i], 3 + i * 5, tints[i])
    for i, c in enumerate(SHOPC): M[f'shw{i}'] = principled(f'shw{i}', [k * .42 for k in c], 0, .6, noise=.1, nscale=1); M[f'shl{i}'] = emit(f'shl{i}', c, 15)
    for i, c in enumerate(PROD): M[f'pr{i}'] = principled(f'pr{i}', c, 0, .4)
    for i, c in enumerate([(.1, .6, 1), (1, .2, .5), (1, .7, .2), (.3, 1, .5)]): M[f'scr{i}'] = emit(f'scr{i}', c, 4)
    M['lamp'] = emit('lamp', (1, .80, .55), 60); M['cable'] = principled('cable', (.01, .01, .01), 0, .6); M['sigR'] = emit('sigR', (1, .03, .02), 30); M['bulb'] = emit('bulb', (1, .55, .22), 25)
    # road and pavements
    m = MB(); m.add([(x0 - 60, -7, 0), (x1 + 60, -7, 0), (x1 + 60, 7, 0), (x0 - 60, 7, 0)], [(0, 1, 2, 3)], 'road'); m.obj('road', M, col, center=(0, 0, 0))
    m = MB()
    for s in (-1, 1):
        m.box((x1 - x0 + 120, 4.6, .16), ((x0 + x1) / 2, s * 9.4, .06), b=.02, mat='pave'); m.box((x1 - x0 + 120, .22, .17), ((x0 + x1) / 2, s * 7.05, .065), b=.03, mat='conc')
        for x in np.arange(x0, x1, 1.5): m.box((.012, 4.4, .004), (x, s * 9.4, .1405), b=.001, mat='cable')
    for x, y in ((-31, 1.8), (-12, -2.7), (4.5, 2.9), (17, -1.5), (-58, .9), (-77, -2)): m.cyl(.36, .02, (x, y, .003), mat='metalp', n=32, b=.004); m.lathe([(.36, 0), (.42, 0), (.42, .012), (.36, .012)], 32, (x, y, 0), mat='conc', closed=True)
    m.obj('pavement', M, col, center=(0, 0, 0))
    # buildings
    nv = nh = 0; keys = list(NEON)
    for s in (-1, 1):
        x = x0; prev = -1
        while x < x1:
            w = g.uniform(9, 17); h = g.choice([13, 17, 21, 26, 33, 42]) + g.uniform(-1, 2); k = int(g.integers(5)); k = (k + 1) % 5 if k == prev else k; prev = k; cx = x + w / 2; yb = 11.5 + g.uniform(0, .5); d = 12; m = MB(); fz = [3.3, 3.5, 3.2, 3.4, 3.3][k]
            m.box((w - .1, d, h - 3.6), (cx, s * (yb + d / 2), 3.6 + (h - 3.6) / 2), b=.04, mat=f'fac{k}'); m.box((w, .5, .5), (cx, s * (yb - .05), h), b=.05, mat='conc'); m.box((w, .55, .45), (cx, s * (yb - .1), 4.35), b=.04, mat='conc')
            for zf in np.arange(4.6 + fz, h - 1, fz): m.box((w - .1, .22, .16), (cx, s * (yb - .05), zf + .05), b=.02, mat='conc')
            for xp in np.linspace(x + .25, x + w - .25, int(w // 4.5) + 1): m.box((.42, .34, h), (xp, s * (yb - .06), h / 2), b=.03, mat='conc')
            for _ in range(int(w * h / 38)):        # air conditioners, pipes
                zz = 4.9 + fz * g.integers(0, max(1, int((h - 6) / fz))); m.box((.85, .42, .55), (x + g.uniform(.8, w - .8), s * (yb - .25), zz + .35), b=.03, mat='metalp')
            xp = x + g.uniform(.6, w - .6); m.tube([(xp, s * (yb - .12), .1), (xp, s * (yb - .12), h - .5)], .06, 8, 'metalp')
            if g.random() < .45:                    # balconies / fire escape
                xb = x + g.uniform(2, w - 2)
                for zf in np.arange(4.6 + fz, h - 2, fz):
                    m.box((2.6, 1.0, .07), (xb, s * (yb - .5), zf), b=.01, mat='metalp'); m.box((2.6, .04, .04), (xb, s * (yb - 1.0), zf + .95), b=.01, mat='metalp')
                    for q in np.linspace(-1.28, 1.28, 9): m.box((.025, .025, .95), (xb + q, s * (yb - 1.0), zf + .48), b=.004, mat='metalp')
            # shops
            n = max(1, int(w // 5)); ww = (w - .6) / n
            for i in range(n):
                xs = x + .3 + ww * (i + .5); shut = g.random() < .12; shop(m, g, xs, ww, s, yb) if not shut else m.box((ww - .1, .08, 3.2), (xs, s * yb, 1.75), b=.01, mat='metalp'); [m.box((ww - .2, .05, .03), (xs, s * (yb - .05), z), b=.008, mat='metalp') for z in (np.arange(.3, 3.2, .16) if shut else ())]; m.box((ww - .1, .16, .45), (xs, s * (yb - .02), .36), b=.02, mat='metalp')
                for q in np.linspace(-.5, .5, 3 if ww < 5 else 4): m.box((.06, .12, 3.2), (xs + q * (ww - .1), s * (yb - .1), 1.75), b=.01, mat='metalp')
                m.box((ww - .5, .14, .10), (xs, s * (yb - .1), 2.5), b=.01, mat='metalp'); c = keys[int(g.integers(len(keys)))]
                if g.random() < .6: m.box((ww - .4, .9, .06), (xs, s * (yb - .55), 3.25), rot(rx=16 * s), b=.01, mat='conc')
                m.box((ww - .6, .22, .75), (xs, s * (yb - .32), 3.85), b=.03, mat='metalp'); m.box((ww - .7, .03, .03), (xs, s * (yb - .45), 3.52), b=.005, mat='n_' + c); m.box((ww - .7, .03, .03), (xs, s * (yb - .45), 4.18), b=.005, mat='n_' + c)
                R = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float) if s > 0 else np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float); wd = WORDS_H[nh % len(WORDS_H)]; nh += 1
                text(wd, min(.55, (ww - 1) / max(3, len(wd) * (.62 if wd.isascii() else 1.0))), (xs, s * (yb - .45), 3.85), R, M['n_' + keys[int(g.integers(len(keys)))]], col)
            # projecting blade signs
            for _ in range(1 + (g.random() < .55)):
                wd = WORDS_V[nv % len(WORDS_V)]; nv += 1; sz = g.uniform(.85, 1.25); L = len(wd) * sz * .98 + .5; zc = 5.4 + L / 2 + g.uniform(0, 3); xb = x + g.uniform(1.2, w - 1.2); yo = s * (yb - 1.25); c = keys[int(g.integers(len(keys)))]; c2 = keys[int(g.integers(len(keys)))]
                m.box((.26, sz * 1.25, L), (xb, yo, zc), b=.04, mat='black'); m.box((.10, 1.0, .08), (xb, s * (yb - .5), zc + L * .35), b=.01, mat='metalp'); m.box((.10, 1.0, .08), (xb, s * (yb - .5), zc - L * .35), b=.01, mat='metalp')
                for e in (-1, 1):
                    for a in (-1, 1): m.box((.03, .035, L - .15), (xb + e * .14, yo + a * sz * .56, zc), b=.006, mat='n_' + c)
                    m.box((.03, sz * 1.12, .035), (xb + e * .14, yo, zc + L / 2 - .08), b=.006, mat='n_' + c); m.box((.03, sz * 1.12, .035), (xb + e * .14, yo, zc - L / 2 + .08), b=.006, mat='n_' + c)
                    R = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float) if e > 0 else np.array([[0, 0, -1], [-1, 0, 0], [0, 1, 0]], float); text('\n'.join(wd), sz * .92, (xb + e * .145, yo, zc), R, M['n_' + c2], col, .015, .98)
            m.obj('bld', M, col, center=(cx, 0, 0)); x += w + g.choice([0, 0, .0, 1.6])
    # far end: glowing towers closing the view
    m = MB()
    for s, xe in ((-1, x0 - 55), (1, x1 + 55)):
        for i in range(9): h = g.uniform(35, 95); m.box((14, g.uniform(9, 15), h), (xe + s * g.uniform(0, 30), -52 + i * 13, h / 2), b=.05, mat=f'fac{int(g.integers(5))}')
    m.obj('skyline', M, col, center=(0, 0, 0))
    # lamps, cables, traffic lights
    m = MB(); lamps = []
    for i, x in enumerate(np.arange(x0 + 6, x1, 21.0)):
        for s in ((-1, 1) if i % 1 == 0 else (1,)):
            xx = x + (10.5 if s > 0 else 0); m.cyl(.09, 7.6, (xx, s * 7.7, 3.8), mat='metalp', n=14); m.cyl(.17, .9, (xx, s * 7.7, .5), mat='metalp', n=14); m.tube([(xx, s * 7.7, 7.4), (xx, s * 7.3, 7.95), (xx, s * 5.6, 8.05)], .055, 8, 'metalp'); m.box((.34, .95, .12), (xx, s * 5.4, 8.02), b=.03, mat='metalp'); m.box((.24, .75, .02), (xx, s * 5.4, 7.955), b=.004, mat='lamp'); lamps.append((xx, s * 5.4, 7.9))
    for x in np.arange(x0 + 14, x1, 17.0):
        z = g.uniform(8.5, 12.5); dx = g.uniform(-4, 4); sag = g.uniform(.6, 1.4); m.tube([(x, -11.6, z), (x + dx * .3, -4, z - sag * .8), (x + dx * .6, 4, z - sag * .9), (x + dx, 11.6, z + .6)], .018, 5, 'cable')
        if g.random() < .5:
            for t in np.linspace(.08, .92, 12): yy = -11.6 + 23.2 * t; m.cyl(.045, .09, (x + dx * t, yy, z - sag * 4 * t * (1 - t) - .06 + .6 * t), mat='bulb', n=8, b=.02)
    for x, s in ((-17.4, 1), (-23.0, -1)):
        m.cyl(.10, 6.4, (x, s * 7.6, 3.2), mat='metalp', n=14); m.tube([(x, s * 7.6, 6.2), (x, s * 2.2, 6.45)], .06, 8, 'metalp')
        for yy in (2.6, 5.2):
            m.box((.30, .40, 1.05), (x, s * yy, 6.0), b=.04, mat='black')
            for e in (-1, 1): m.cyl(.12, .03, (x + e * .16, s * yy, 6.32), mat='sigR', axis='x', n=20)
    for _ in range(46):     # street clutter
        x = g.uniform(x0, x1); s = g.choice([-1, 1]); k = g.random(); y = s * g.uniform(7.6, 8.2)
        if k < .4: m.cyl(.24, .95, (x, y, .62), mat='metalp', n=18); m.cyl(.27, .06, (x, y, 1.1), mat='black', n=18)
        elif k < .7: m.box((.75, .55, 1.3), (x, s * 11, .8), b=.04, mat='metalp')
        else: m.box((.6, .45, .4), (x, s * 10.8, .34), b=.02, mat='conc'); m.box((.5, .4, .35), (x + .1, s * 10.8, .71), b=.02, mat='conc')
    m.obj('street', M, col, center=(0, 0, 0))
    for i, (x, y, z) in enumerate(lamps):
        l = bpy.data.lights.new('lamp', 'SPOT'); l.energy = 900; l.color = (1, .74, .46) if i % 3 else (.75, .88, 1); l.spot_size = math.radians(125); l.spot_blend = .8; l.shadow_soft_size = .25; o = bpy.data.objects.new('lamp', l); col.objects.link(o); o.location = (x, y, z - .12)
    # parked cars: the hero body restyled as ordinary coupes
    if car_parts:
        skip = ('wing', 'intake', 'diffuser', 'floor'); m = MB()
        for p in car_parts:
            if not p['name'].startswith(skip): m.join(p['mb'])
        for i, c in enumerate([(.02, .022, .026), (.20, .21, .22), (.012, .03, .07)]): M[f'pc{i}'] = principled(f'pc{i}', c, .5, .3, coat=1, coat_rough=.03, drops=.08)
        me = []
        for i in range(3):
            q = MB(); q.v = m.v; q.f = m.f; q.n = m.n; q.m = [f'pc{i}' if a in ('red', 'red2') else ('glass' if a in ('led', 'tail') else a) for a in m.m]; o, _ = q.obj(f'parked{i}', M, col, center=(0, 0, 0)); me.append(o.data); bpy.data.objects.remove(o)
        for i, x in enumerate([-118, -104, -97, -84, -70, -63, -49, -40, -33, 24, 31, 44, 58]):
            s = 1 if i % 2 else -1; o = bpy.data.objects.new('parked', me[i % 3]); col.objects.link(o); o.location = (x + g.uniform(-1, 1), s * 5.75, 0); o.scale = (.93, .95, 1.2); o.rotation_euler = (0, 0, math.pi if s > 0 else 0)
    return M
