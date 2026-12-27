"""Assemble the film scene. Used by all render entry points."""
import bpy, os, sys, time, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, common, build, city, fx, car, rig
from mathutils import Matrix
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def compositor(sc):
    """distance haze (anti-aliased, from its own view layer without effects), bloom, faint streaks"""
    fog = sc.view_layers.new('Fog'); fog.use_pass_emit = True; fog.samples = 16; fog.cycles.use_denoising = False
    m = bpy.data.materials.new('fogflat'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); g = city.NG(nt); cam = g.node('ShaderNodeCameraData')
    d = g.m('MAXIMUM', g.m('SUBTRACT', cam.outputs['View Distance'], 12), 0); em = g.node('ShaderNodeEmission'); em.inputs[0].default_value = (1, 1, 1, 1)
    nt.links.new(g.m('MULTIPLY', g.m('SUBTRACT', 1, g.m('EXPONENT', g.m('MULTIPLY', d, -.0092))), .82), em.inputs[1]); nt.links.new(em.outputs[0], g.node('ShaderNodeOutputMaterial').inputs[0]); m.cycles.emission_sampling = 'NONE'; fog.material_override = m
    for c in fog.layer_collection.children:
        if c.name.startswith('FX'): c.exclude = True
    new = 'compositing_node_group' in sc.bl_rna.properties
    if new: t = bpy.data.node_groups.new('Comp', 'CompositorNodeTree'); sc.compositing_node_group = t; t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); out = t.nodes.new('NodeGroupOutput')
    else: sc.use_nodes = True; t = sc.node_tree; t.nodes.clear(); out = t.nodes.new('CompositorNodeComposite')
    L = t.links; rl = t.nodes.new('CompositorNodeRLayers'); rl.layer = sc.view_layers[0].name; rf = t.nodes.new('CompositorNodeRLayers'); rf.layer = 'Fog'
    fo = next(o for o in rf.outputs if o.name in ('Emission', 'Emit'))
    if new: mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; f, a, b, o = mx.inputs[0], mx.inputs[6], mx.inputs[7], mx.outputs[2]
    else: mx = t.nodes.new('CompositorNodeMixRGB'); f, a, b = mx.inputs[:3]; o = mx.outputs[0]
    b.default_value = (.046, .040, .070, 1); L.new(fo, f); L.new(rl.outputs['Image'], a); last = o
    for kind, thr, st in (('Bloom', 1.0, .30), ('Streaks', 6.0, .05)) if new else ():
        g = t.nodes.new('CompositorNodeGlare'); g.inputs['Type'].default_value = kind; g.inputs['Threshold'].default_value = thr; g.inputs['Strength'].default_value = st
        if kind == 'Bloom': g.inputs['Size'].default_value = .5
        else: g.inputs['Streaks'].default_value = 2; g.inputs['Streaks Angle'].default_value = 0; g.inputs['Fade'].default_value = .93
        L.new(last, g.inputs['Image']); last = g.outputs[0]
    L.new(last, out.inputs[0])
def sky(sc):
    '''low clouds lit from below by the city'''
    nt = sc.world.node_tree; g = city.NG(nt); tc = g.node('ShaderNodeTexCoord'); x, y, z = g.xyz(tc.outputs['Generated']); zz = g.m('MAXIMUM', z, .0); q = g.m('DIVIDE', 1, g.m('ADD', zz, .22)); n = g.noise(g.comb(g.m('MULTIPLY', x, q), g.m('MULTIPLY', y, q), .3), 1.3, 6, .58)
    base = g.ramp(zz, (.0, (.075, .055, .085)), (.22, (.034, .032, .058)), (.8, (.010, .013, .026))); cl = g.mr(n, .38, .70, .45, 1.9); mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'; nt.links.new(base, mx.inputs[0]); nt.links.new(cl, mx.inputs['Scale']); nt.links.new(mx.outputs[0], nt.nodes['Background'].inputs[0])
def scene(city_on=True, fx_on=True):
    t = time.time(); sc = common.reset(); sc.frame_start, sc.frame_end = 1, rig.N; sc.render.fps = rig.FPS; M, O, TR, info = build.make(); bg = sc.world.node_tree.nodes['Background']; sky(sc)
    if city_on: city.build(M, car.build())
    if fx_on: fx.build(M, O, TR, info)
    p, q, lens = rig.camera(info['P']); cd = bpy.data.cameras.new('cam'); c = bpy.data.objects.new('cam', cd); sc.collection.objects.link(c); sc.camera = c; cd.clip_start = .05; cd.clip_end = 600; d = q - p; D = np.linalg.norm(d, axis=1); z = -d / D[:, None]; x = np.cross([0, 0, 1.], z); x /= np.linalg.norm(x, axis=1, keepdims=True)
    roll = rig.pchip([1, 60, 100, 128, 200, 300, 480], [1.5, -1, -5, 2, -3, 0, 0], rig.F); R = np.stack([x, np.cross(z, x), z], 2) @ rig.RZ(roll); build.bake(c, p, rig.m2q(R), np.ones(rig.N), 1)
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
    for f in range(1, rig.N + 1, 3): cd.lens = lens[f - 1]; cd.keyframe_insert('lens', frame=f); cd.dof.focus_distance = max(1.5, D[f - 1] - .8); cd.dof.keyframe_insert('focus_distance', frame=f)
    sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [i.name for i in type(sc.view_settings).bl_rna.properties['look'].enum_items] else 'None'; sc.view_settings.exposure = .45
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError as e: print(e)
    for n in O:
        if n.startswith('wheel'): O[n].cycles.motion_steps = 4
    compositor(sc); sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .5; print('scene built %.1fs, %d objects' % (time.time() - t, len(bpy.data.objects)), flush=True); return sc, M, O, TR, info
