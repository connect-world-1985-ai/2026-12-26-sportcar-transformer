"""Still test of the car in a simple night studio.  args: outprefix view..."""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, materials, car
from mathutils import Vector
from common import gpu, area, cam_look, reset
a = sys.argv[sys.argv.index("--") + 1:]; a[0] = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), a[0])
reset(); M = materials.build()
for p in car.build(): p['mb'].obj(p['name'], M, center=p.get('center'))
print('OBJS', len(bpy.data.objects), 'POLYS', sum(len(m.polygons) for m in bpy.data.meshes))
sc = bpy.context.scene; W = sc.world.node_tree.nodes['Background']; W.inputs[0].default_value = (.02, .025, .035, 1); W.inputs[1].default_value = 1
bpy.ops.mesh.primitive_plane_add(size=60); f = materials.principled('floor', (.03, .03, .034), 0, .16, noise=.08, nscale=.5); bpy.context.object.data.materials.append(f)
area((0, 0, 5), (0, 0, 0), 6, 1.6, 500, (1, .97, .94)); area((4, -6, 3), (0, 0, .6), 6, .8, 260, (.6, .8, 1)); area((-5, 6, 2.5), (0, 0, .6), 6, .7, 300, (1, .45, .6)); area((7, 3, 2.2), (1, 0, .5), 3, .6, 120, (.8, .9, 1))
gpu(sc, 48); sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90; sc.render.resolution_x, sc.render.resolution_y = 1280, 720
V = {'front': ((5.2, 3.6, 1.35), (.35, 0, .55), 45), 'side': ((0, 8.5, 1.0), (0, 0, .55), 55), 'rear': ((-5.0, 3.8, 1.7), (-.3, 0, .6), 45), 'top': ((2.6, .01, 7.5), (0, 0, .4), 40), 'nose': ((5.6, .3, .8), (1, 0, .5), 50)}
for v in a[1:]:
    cam_look(sc, *V[v]); sc.render.filepath = f'{a[0]}{v}.jpg'; bpy.ops.render.render(write_still=True)
