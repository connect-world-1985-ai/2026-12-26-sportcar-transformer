"""Encode a frame sequence to H.264 with Blender itself.  args: framedir ext out.mp4 fps step first last crf(HIGH|PERC_LOSSLESS)"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d = os.path.join(ROOT, a[0]); ext = a[1]; fr = list(range(int(a[5]), int(a[6]) + 1, int(a[4])))
fs = [f'f{i:04d}.{ext}' for i in fr]; miss = [f for f in fs if not os.path.exists(os.path.join(d, f))]
if miss: print('MISSING', len(miss), miss[:10]); sys.exit(3)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; im = bpy.data.images.load(os.path.join(d, fs[0])); w, h = im.size
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.render.fps = int(a[3]); sc.frame_start, sc.frame_end = 1, len(fs); sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.sequencer_colorspace_settings.name = 'sRGB'
se = sc.sequence_editor_create(); st = se.strips if hasattr(se, 'strips') else se.sequences; s = st.new_image('film', os.path.join(d, fs[0]), 1, 1); [s.elements.append(f) for f in fs[1:]]; s.frame_final_duration = len(fs)
r = sc.render; r.use_sequencer = True; r.use_compositing = False
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = a[7]; r.ffmpeg.ffmpeg_preset = 'GOOD'; r.ffmpeg.gopsize = 24; r.ffmpeg.audio_codec = 'NONE'; r.filepath = os.path.join(ROOT, a[2]); bpy.ops.render.render(animation=True); print('ENCODED', w, h, len(fs), os.path.getsize(r.filepath))
