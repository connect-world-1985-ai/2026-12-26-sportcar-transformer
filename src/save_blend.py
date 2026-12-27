"""Save the finished scene as a .blend.  args: out.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, shot, common
sc, *_ = shot.scene(); common.gpu(sc, 72, .015); sc.render.resolution_x, sc.render.resolution_y = 2560, 1440; sc.frame_set(470); p = os.path.join(shot.ROOT, sys.argv[-1]); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); print('SAVED', os.path.getsize(p) // 1024, 'KB')
