"""Stage pictures for the making-of page, one at a time, with a temperature guard.
args: outdir smoke|full      (needs the film's src/ folder next to tools/ or two levels up)"""
import sys, os, time, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = next(p for p in (os.path.join(HERE, '..', 'src'), os.path.join(HERE, '..', '..', 'src')) if os.path.exists(os.path.join(p, 'shot.py'))); sys.path.insert(0, os.path.abspath(SRC))
import bpy, numpy as np, shot, common, materials
a = sys.argv[sys.argv.index('--') + 1:]; out = os.path.abspath(a[0]); smoke = a[1] == 'smoke'; os.makedirs(out, exist_ok=True); hot = []
if os.name == 'nt':
    import ctypes; k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; print('LOWPRIO', k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x4000))
def gpu_state():
    try: return [float(x) for x in subprocess.run(['nvidia-smi', '--query-gpu=temperature.gpu,utilization.gpu,memory.used,clocks.sm,power.draw', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=20).stdout.split(',')]
    except Exception: return None
def guard():
    s = gpu_state()
    if not s: return
    hot.append(s[0])
    if s[0] >= 90: print('GUARD stop at', s[0], flush=True); sys.exit(9)
    t = time.time()
    while s and s[0] > 83 or (s and time.time() - t > 1 and s[0] > 75): time.sleep(4); s = gpu_state()
    if time.time() - t > 1: print('GUARD paused %.0fs, now %.0f C' % (time.time() - t, s[0]), flush=True)
import threading; samples = []; live = True
def watch():
    while live:
        s = gpu_state()
        if s: samples.append(s)
        time.sleep(3)
threading.Thread(target=watch, daemon=True).start()
sc, M, O, TR, info = shot.scene(); common.gpu(sc, 16 if smoke else 96, .05 if smoke else .02); r = sc.render; r.threads_mode = 'FIXED'; r.threads = max(2, (os.cpu_count() or 4) // 2)
r.use_persistent_data = False; r.use_compositing = False; sc.view_layers['Fog'].use = False; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 93; sc.view_settings.exposure = .45; r.resolution_x, r.resolution_y = (480, 270) if smoke else (1920, 1080)
FR = (130, 205, 470); C = bpy.data.collections
def shoot(name):
    p = os.path.join(out, name + '.jpg')
    if os.path.exists(p) and not smoke: return
    guard(); t = time.time(); r.filepath = p; bpy.ops.render.render(write_still=True); print('PIC %s %.1fs' % (name, time.time() - t), flush=True)
for f in FR: sc.frame_set(f); shoot(f'fx_{f}')
for o in [o for o in C['FX'].all_objects if o.type == 'MESH']: C['FX'].objects.unlink(o) if o.name in C['FX'].objects else None
for f in FR: sc.frame_set(f); shoot(f'light_{f}')
hero = C['HERO']; sc.collection.children.unlink(hero); fxc = C['FX']; sc.collection.children.unlink(fxc)
# street panorama, seen from where the robot stands
cam0 = sc.camera; cd = bpy.data.cameras.new('pano'); pc = bpy.data.objects.new('pano', cd); sc.collection.objects.link(pc); cd.type = 'PANO'
try: cd.panorama_type = 'EQUIRECTANGULAR'
except AttributeError: cd.cycles.panorama_type = 'EQUIRECTANGULAR'
pc.location = (0, 0, 2.6); pc.rotation_euler = (np.pi / 2, 0, -np.pi / 2); sc.camera = pc; W, H = (1024, 512) if smoke else (6144, 3072); r.resolution_x, r.resolution_y = W, H; r.image_settings.file_format = 'OPEN_EXR'; sc.frame_set(470); r.use_motion_blur = False; ex = os.path.join(out, 'pano.exr')
if smoke or not os.path.exists(ex): guard(); t = time.time(); r.filepath = ex; bpy.ops.render.render(write_still=True); print('PIC pano %.1fs' % (time.time() - t), flush=True)
im = bpy.data.images.load(ex); im.colorspace_settings.name = 'Non-Color'; px = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(H, W, 4); x = np.clip(px[..., :3], 0, 60); print('pano mean %.4f max %.1f' % (x.mean(), px[..., :3].max())); px[..., :3] = (x / (1 + x)) ** (1 / 2.2); px[..., 3] = 1
o8 = bpy.data.images.new('p8', W, H); o8.colorspace_settings.name = 'Non-Color'; o8.pixels.foreach_set(px.ravel()); o8.filepath_raw = os.path.join(out, 'pano.png'); o8.file_format = 'PNG'; o8.save()
# studio versions of the same three shots
sc.collection.children.unlink(C['CITY']); sc.collection.children.link(hero); sc.camera = cam0; r.use_motion_blur = True; r.resolution_x, r.resolution_y = (480, 270) if smoke else (1920, 1080); r.image_settings.file_format = 'JPEG'
nt = sc.world.node_tree; nt.nodes.clear(); bg = nt.nodes.new('ShaderNodeBackground'); nt.links.new(bg.outputs[0], nt.nodes.new('ShaderNodeOutputWorld').inputs[0]); bg.inputs[0].default_value = (.20, .21, .23, 1); bg.inputs[1].default_value = .8
bpy.ops.mesh.primitive_plane_add(size=900); fl = bpy.context.object; fl.data.materials.append(materials.principled('stage', (.10, .105, .115), 0, .5)); L = []
clay = materials.principled('clay', (.42, .33, .27), 0, .62)
for kind in ('surface', 'clay'):
    if kind == 'clay': sc.view_layers[0].material_override = clay
    for f in FR:
        sc.frame_set(f); p = info['P'][f - 1]; [bpy.data.objects.remove(o) for o in L]; h = 1 if f < 150 else 3; b = np.array([p[0], p[1], 0])
        L = [common.area(tuple(b + v), tuple(b + (0, 0, h)), *w) for v, w in (((8, 5, 9), (6, 3, 2300, (1, .96, .92))), ((4, -9, 6), (7, 2, 1200, (.72, .84, 1))), ((-8, 4, 9), (6, 3, 1700, (1, .9, .82))))]; shoot(f'{kind}_{f}')
live = False; time.sleep(.1); s = np.array(samples) if samples else np.zeros((1, 5)); import json, ctypes as ct
busy = s[s[:, 1] > 50] if (s[:, 1] > 50).any() else s
print('@@METRICS_JSON@@' + json.dumps(dict(device=sc.cycles.device, readings=len(s), temp_max=float(s[:, 0].max()), temp_busy_mean=round(float(busy[:, 0].mean()), 1), util_busy_mean=round(float(busy[:, 1].mean()), 1), mem_max_mb=float(s[:, 2].max()), clock_busy_mhz=round(float(busy[:, 3].mean())), power_busy_w=round(float(busy[:, 4].mean()), 1))), flush=True)
