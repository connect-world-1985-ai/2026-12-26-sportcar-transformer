import bpy, math
from mathutils import Vector
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    if not sc.world: sc.world = bpy.data.worlds.new('World')
    if not sc.world.node_tree: sc.world.use_nodes = True
    sc.view_settings.view_transform = 'AgX'
    return sc
def gpu(sc, spp, thr=.02):
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'; prefs.get_devices()
        for d in prefs.devices: d.use = d.type == 'OPTIX'
        on = [d.name for d in prefs.devices if d.use]
    except TypeError: on = []
    sc.cycles.device = 'GPU' if on else 'CPU'
    print('DEVICE:', sc.cycles.device, on, flush=True)
    c = sc.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    if hasattr(c, 'denoising_use_gpu'): c.denoising_use_gpu = bool(on)
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.transmission_bounces = 2; c.transparent_max_bounces = 64
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0
    c.use_light_tree = True
def area(loc, tgt, sx, sy, power, col=(1, 1, 1), name='area'):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = power; l.color = col
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
def cam_look(sc, loc, tgt, lens):
    if not sc.camera:
        c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(c); sc.camera = c
    c = sc.camera; c.location = loc; c.data.lens = lens; c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
