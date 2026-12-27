"""All shader materials. Built by name so meshes can refer to slots like 'red' or 'steel'."""
import bpy

def _new(name):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, p

def principled(name, col, metal=0., rough=.4, coat=0., coat_rough=.03, noise=0., nscale=6., drops=0., spec=.5, brushed=0., grime=0.):
    m, nt, p = _new(name); N = nt.nodes; L = nt.links
    p.inputs['Base Color'].default_value = (*col, 1)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rough
    p.inputs['Specular IOR Level'].default_value = spec
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = coat_rough
    tc = N.new('ShaderNodeTexCoord')
    if noise or grime:
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = nscale; n.inputs['Detail'].default_value = 5
        n.inputs['Roughness'].default_value = .65
        L.new(tc.outputs['Object'], n.inputs['Vector'])
        if noise:
            r = N.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .3; r.inputs['From Max'].default_value = .7
            r.inputs['To Min'].default_value = max(.03, rough - noise); r.inputs['To Max'].default_value = min(1, rough + noise)
            L.new(n.outputs['Fac'], r.inputs['Value']); L.new(r.outputs['Result'], p.inputs['Roughness'])
        if grime:
            cr = N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .38; cr.color_ramp.elements[1].position = .62
            cr.color_ramp.elements[0].color = (*[c * (1 - grime) for c in col], 1); cr.color_ramp.elements[1].color = (*col, 1)
            L.new(n.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], p.inputs['Base Color'])
    if drops:       # beads of rain sitting on the surface
        v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 85; v.inputs['Randomness'].default_value = 1
        L.new(tc.outputs['Object'], v.inputs['Vector'])
        r = N.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'
        r.inputs['From Min'].default_value = .12; r.inputs['From Max'].default_value = .34
        r.inputs['To Min'].default_value = 1; r.inputs['To Max'].default_value = 0
        L.new(v.outputs['Distance'], r.inputs['Value'])
        sep = N.new('ShaderNodeSeparateColor'); L.new(v.outputs['Color'], sep.inputs['Color'])
        gt = N.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = .45
        L.new(sep.outputs['Red'], gt.inputs[0])
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(r.outputs['Result'], mu.inputs[0]); L.new(gt.outputs[0], mu.inputs[1])
        b = N.new('ShaderNodeBump'); b.inputs['Strength'].default_value = drops; b.inputs['Distance'].default_value = .004
        L.new(mu.outputs[0], b.inputs['Height'])
        L.new(b.outputs['Normal'], p.inputs['Coat Normal'] if coat else p.inputs['Normal'])
    return m

def emit(name, col, strength):
    m, nt, p = _new(name)
    p.inputs['Base Color'].default_value = (0, 0, 0, 1)
    p.inputs['Emission Color'].default_value = (*col, 1)
    p.inputs['Emission Strength'].default_value = strength
    p.inputs['Roughness'].default_value = .2
    return m

def build():
    M = {}
    M['red'] = principled('red', (.29, .0015, .012), .55, .27, coat=1, coat_rough=.02, drops=.10)
    M['red2'] = principled('red2', (.10, .003, .005), .6, .34, coat=1, coat_rough=.05, drops=.08)
    M['carbon'] = principled('carbon', (.012, .012, .014), .2, .30, coat=.8, coat_rough=.08, noise=.1, nscale=9)
    M['black'] = principled('black', (.010, .010, .011), 0, .45)
    M['glass'] = principled('glass', (.004, .005, .007), 0, .04, coat=1, coat_rough=.01, drops=.12, spec=.8)
    M['rubber'] = principled('rubber', (.014, .014, .015), 0, .62, noise=.12, nscale=12)
    M['dark'] = principled('dark', (.055, .058, .065), .9, .42, noise=.15, nscale=7, grime=.4)
    M['gun'] = principled('gun', (.16, .165, .18), 1, .34, noise=.14, nscale=6, grime=.45)
    M['steel'] = principled('steel', (.46, .47, .49), 1, .30, noise=.14, nscale=8, grime=.45)
    M['chrome'] = principled('chrome', (.80, .81, .83), 1, .08, noise=.05, nscale=10)
    M['silver'] = principled('silver', (.52, .54, .58), 1, .24, noise=.08, nscale=5, coat=.4, grime=.2)
    M['brass'] = principled('brass', (.62, .36, .12), 1, .32, noise=.12, nscale=8, grime=.5)
    M['rim'] = principled('rim', (.05, .05, .055), .9, .25, coat=.6)
    M['caliper'] = principled('caliper', (.75, .30, .01), .1, .35, coat=.5)
    M['led'] = emit('led', (.82, .91, 1), 28)
    M['tail'] = emit('tail', (1, .02, .012), 14)
    M['eye'] = emit('eye', (.01, .16, 1), 14)
    M['core'] = emit('core', (.015, .20, 1), 6)
    M['ember'] = emit('ember', (1, .30, .05), 10)
    return M
