"""Render frames.  args: outdir WxH spp jpg|png step first last | outdir WxH spp fmt list 10,20,30"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, shot, common
a = sys.argv[sys.argv.index('--') + 1:]; out = os.path.join(shot.ROOT, a[0]); w, h = map(int, a[1].split('x')); os.makedirs(out, exist_ok=True)
fr = [int(x) for x in a[5].split(',')] if a[4] == 'list' else list(range(int(a[5]), int(a[6]) + 1, int(a[4])))
sc, *_ = shot.scene(); common.gpu(sc, int(a[2]), .015 if int(a[2]) >= 64 else .05); sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.use_persistent_data = '--keep' in a; sc.cycles.use_animated_seed = True
# --keep holds scene data between frames: faster, but it sometimes lost the rain object for one frame
sc.render.image_settings.file_format = 'JPEG' if a[3] == 'jpg' else 'PNG'; sc.render.image_settings.quality = 88
if hasattr(sc.render, 'compositor_device'): sc.render.compositor_device = 'GPU'
ext = a[3]; n = 0; t0 = time.time()
for f in fr:
    p = os.path.join(out, f'f{f:04d}.{ext}')
    if os.path.exists(p) and os.path.getsize(p) > 1000 and '--resume' in a: continue
    t = time.time(); sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); n += 1; print(f'frame {f} {time.time() - t:.1f}s  total {time.time() - t0:.0f}s', flush=True)
