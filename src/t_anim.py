"""Motion test on a plain floor.  args: outdir step first last [res] [cam]"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, build, materials, rig, time
from common import gpu, area, cam_look, reset
a = sys.argv[sys.argv.index('--') + 1:]; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out = os.path.join(ROOT, a[0]); st, f0, f1 = map(int, a[1:4]); view = a[4] if len(a) > 4 else 'q'
sc = reset(); t = time.time(); M, O, TR, info = build.make(); print('build %.1fs' % (time.time() - t))
B = sc.world.node_tree.nodes['Background']; B.inputs[0].default_value = (.05, .06, .08, 1)
bpy.ops.mesh.primitive_plane_add(size=300); bpy.context.object.data.materials.append(materials.principled('floor', (.05, .05, .055), 0, .3))
area((7, 3, 11), (0, 0, 3), 6, 3, 2600, (1, .96, .92)); area((5, -8, 6), (0, 0, 3), 7, 2, 1500, (.55, .78, 1)); area((-7, 6, 8), (0, 0, 3), 6, 2, 1800, (1, .5, .6)); area((-7, -5, 7), (0, 0, 3), 5, 2, 1500, (.4, .7, 1)); area((9, 2, 2), (0, 0, 2), 4, 2, 500)
gpu(sc, 12, .1); sc.cycles.max_bounces = 3; sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = 480, 400; sc.render.image_settings.file_format = 'JPEG'
os.makedirs(out, exist_ok=True); C = {'q': (8.0, 5.5, 1.6), 'f': (10.5, 0, 1.8), 's': (0, 11, 2), 'b': (-8, 5, 3)}[view]
for f in range(f0, f1 + 1, st):
    sc.frame_set(f); p = info['P'][f - 1]; h = .6 + 2.6 * float(rig.step(150, 300)[f - 1]); cam_look(sc, (p[0] + C[0], C[1], C[2]), (p[0], 0, h), 28); sc.render.filepath = os.path.join(out, f'{view}{f:04d}.jpg'); bpy.ops.render.render(write_still=True)
print('total %.1fs' % (time.time() - t))
