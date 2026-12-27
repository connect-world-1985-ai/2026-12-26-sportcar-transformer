"""Still test of the standing robot. args: outprefix views"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, materials, car, robot, skel
from mathutils import Matrix
from common import gpu, area, cam_look, reset
a = sys.argv[sys.argv.index('--') + 1:]; a[0] = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), a[0])
reset(); M = materials.build(); W = skel.solve(skel.HERO)
def put(o, R, p, s=1):
    m = np.eye(4); m[:3, :3] = R * s; m[:3, 3] = p; o.matrix_world = Matrix(m.tolist())
nocar = 'nocar' in a
for p in robot.build():
    o, c = p['mb'].obj(p['name'], M); R, q = W[p['bone']]; put(o, R, q + R @ c)
if not nocar:
    for p in car.build():
        o, c = p['mb'].obj(p['name'], M, center=p.get('center')); b, r, t, s = robot.panel_target(p['name'], c); R, q = W[b]; put(o, R @ r, q + R @ t, s)
print('OBJS', len(bpy.data.objects), 'POLYS', sum(len(m.polygons) for m in bpy.data.meshes))
sc = bpy.context.scene; B = sc.world.node_tree.nodes['Background']; B.inputs[0].default_value = (.02, .025, .035, 1)
bpy.ops.mesh.primitive_plane_add(size=80); bpy.context.object.data.materials.append(materials.principled('floor', (.03, .03, .034), 0, .16, noise=.08, nscale=.5))
area((7, 3, 11), (0, 0, 4), 5, 2.5, 2200, (1, .96, .92)); area((5, -8, 6), (0, 0, 4), 7, 1.5, 1100, (.55, .78, 1)); area((-7, 6, 8), (0, 0, 4), 6, 2, 1800, (1, .40, .55)); area((-7, -5, 7), (0, 0, 4.5), 5, 2, 1500, (.4, .7, 1)); area((9, 2, 2), (0, 0, 3), 4, 2, 500, (.9, .95, 1))
gpu(sc, 48); sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 90; sc.render.resolution_x, sc.render.resolution_y = 900, 1100
V = {'front': ((13, 0, 3.2), (0, 0, 3.55), 50), 'q': ((9.5, 6.5, 1.3), (0, 0, 3.7), 42), 'back': ((-10.5, 7, 4.5), (0, 0, 3.6), 42), 'side': ((0, 13, 3.5), (0, 0, 3.6), 50), 'face': ((3.4, 1.3, 6.1), (.1, 0, 6.35), 60), 'chest': ((5.2, 2.2, 5.0), (.2, 0, 5.1), 45), 'hand': ((3.0, 3.6, 2.6), (.3, 1.9, 2.6), 60)}
for v in a[1:]:
    if v in V: cam_look(sc, *V[v]); sc.render.filepath = f'{a[0]}{v}.jpg'; bpy.ops.render.render(write_still=True)
