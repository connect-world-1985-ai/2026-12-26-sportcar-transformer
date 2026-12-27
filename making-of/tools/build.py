"""Pack the making-of page into one HTML file that runs without internet.
usage: python3 build.py <three package folder> <stage pictures> <process pictures> [out.html]
--lite leaves out the film, pictures and sound (for speed tests only).
Pictures, fonts and the film are turned into small web files once and kept in assets/."""
import sys, os, re, base64, json, subprocess, io, glob
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H); A = os.path.join(R, 'assets'); S = os.path.join(R, 'src'); LITE = '--lite' in sys.argv; sys.argv = [a for a in sys.argv if a != '--lite']; three, full, proc = sys.argv[1:4]; out = sys.argv[4] if len(sys.argv) > 4 else os.path.join(R, 'redline-making-of.html'); rd = lambda p: open(p, encoding='utf-8').read()
def webp(src, dst, size=None, q=82, crop=None):
    p = os.path.join(A, dst)
    if os.path.exists(p) and os.path.getmtime(p) >= os.path.getmtime(src): return
    im = Image.open(src).convert('RGB'); im = im.crop(crop) if crop else im
    if size: im = im.resize(size, Image.LANCZOS)
    im.save(p, 'WEBP', quality=q, method=5)
jobs = [(f'{full}/pano.png', 'pano.webp', None, 88)]
for f in (130, 205, 470):
    jobs += [(f'{full}/{s}_{f}.jpg', f'f-{s}-{f}.webp', (1600, 900), 80) for s in ('clay', 'surface', 'light', 'fx')] + [(f'{proc}/final_{f}.jpg', f'f-final-{f}.webp', (1600, 900), 82)]
jobs += [(f'{proc}/car_sheet.jpg', 'p-car.webp', (1000, 562), 78), (f'{proc}/anim.jpg', 'p-anim.webp', (1200, 832), 74), (f'{proc}/rb_front.png', 'p-robot.webp', (720, 880), 78)]
with ThreadPoolExecutor(6) as ex: list(ex.map(lambda j: webp(*j), jobs))
strip = os.path.join(A, 'strip.webp')
if not os.path.exists(strip): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(A, 'film.mp4'), '-vf', "select='eq(mod(n-10,20),0)',scale=164:92,tile=24x1", '-frames:v', '1', os.path.join(A, 'strip.png')], check=True); Image.open(os.path.join(A, 'strip.png')).convert('RGB').save(strip, 'WEBP', quality=78); os.remove(os.path.join(A, 'strip.png'))
# ---- fonts: only the letters the page can show
from fontTools import subset; from fontTools.ttLib import TTFont; from fontTools.varLib import instancer
GF = '/usr/share/fonts/truetype/sand-box/'; css = ''
for fam, path, lim, wght in (('Big Shoulders Display', 'custom/Big Shoulders Display/BigShouldersDisplay[wght].ttf', dict(wght=800), '800'), ('Instrument Sans', 'google/Instrument Sans/InstrumentSans-VariableFont_wdth,wght.ttf', dict(wdth=100, wght=(400, 600)), '400 600'), ('Covered By Your Grace', 'google/Covered By Your Grace/CoveredByYourGrace-Regular.ttf', None, '400')):
    p = os.path.join(A, fam.replace(' ', '') + '.woff')
    if not os.path.exists(p):
        f = TTFont(GF + path); f = instancer.instantiateVariableFont(f, lim) if lim else f; o = subset.Options(); o.flavor = 'woff'; o.layout_features = ['*']; s = subset.Subsetter(o); s.populate(unicodes=[*range(32, 127), 0xa0, 0xb7, 0xd7, 0x2013, 0x2014, 0x2018, 0x2019, 0x201c, 0x201d, 0x2026, 0x2192, 0x2039, 0x203a]); s.subset(f); f.flavor = 'woff'; f.save(p)
    css += "@font-face{font-family:'%s';font-weight:%s;src:url(data:font/woff;base64,%s) format('woff')}\n" % (fam, wght, base64.b64encode(open(p, 'rb').read()).decode())
# ---- three.js: both module files become plain functions, comments removed
def names(block): return [(x.split(' as ')[0].strip(), x.split(' as ')[-1].strip()) for x in block.split(',') if x.strip()]
def strip_c(t): return re.sub(r'^[ \t]*/\*\*(?!\s*@license)[\s\S]*?\*/[ \t]*\n', '', t, flags=re.M)
core, mod = strip_c(rd(f'{three}/build/three.core.js')), strip_c(rd(f'{three}/build/three.module.js')); lic = '/* three.js r%s, MIT License, Copyright 2010-2026 Three.js Authors, threejs.org/license */\n' % json.load(open(f'{three}/package.json'))['version']
ex = re.search(r'^export \{([^}]*)\};?\s*$', core, re.M); core = core[:ex.start()] + core[ex.end():]; js = lic + 'const CORE=(()=>{\n' + core + '\nreturn {' + ','.join(f'{b}:{a}' for a, b in names(ex[1])) + '};})();\n'
im = re.search(r"^import \{([^}]*)\} from './three\.core\.js';", mod, re.M); mod = mod.replace(im[0], '', 1); mod = re.sub(r"^export \{[^}]*\} from './three\.core\.js';", '', mod, flags=re.M); ex = re.findall(r'^export \{([^}]*)\};?', mod, re.M); mod = re.sub(r'^export \{[^}]*\};?', '', mod, flags=re.M); assert not re.search(r'^(import|export) ', mod + core, re.M)
js += 'const THREE=(()=>{\nconst {' + ','.join(a if a == b else f'{a}:{b}' for a, b in names(im[1])) + '}=CORE;\n' + mod + '\nreturn {...CORE,' + ','.join(f'{b}:{a}' for e in ex for a, b in names(e) if re.search(r'\b(class|function|const|let|var)\s+%s\b' % re.escape(a), mod)) + '};})();\n'
app = 'const GAINS=[2.45445,0.90504];\n' + '\n'.join(rd(os.path.join(S, f)) for f in ('shaders.js', 'engine.js', 'chapters.js')); js += app; assert '</script' not in js
b64 = lambda p: base64.b64encode(open(os.path.join(A, p), 'rb').read()).decode(); files = [('meta', 'hero.json'), ('hero', 'hero.bin.gz'), ('ao', 'ao.bin.gz'), ('pano', 'pano.webp'), ('strip', 'strip.webp'), ('film', 'film.mp4')] + [(f's-{k}', f'stem_{k}.m4a') for k in ('rain', 'car', 'machine', 'impact', 'horns')] + [(os.path.basename(p)[:-5], os.path.basename(p)) for p in sorted(glob.glob(A + '/[fp]-*.webp'))]
files = [f for f in files if f[0] in ('meta', 'hero', 'ao', 'pano')] if LITE else files; html = rd(os.path.join(S, 'index.html')).replace('/*CSS*/', rd(os.path.join(S, 'style.css')).replace('/*FONTS*/', css)).replace('<!--ASSETS-->', '\n'.join(f'<script type="text/plain" id="a-{k}">{b64(p)}</script>' for k, p in files)).replace('/*JS*/', js); open(out, 'w', encoding='utf-8').write(html); print('three+app %.2f MB' % (len(js) / 1e6), 'total %.1f MB' % (os.path.getsize(out) / 1e6)); print({p: os.path.getsize(os.path.join(A, p)) // 1024 for _, p in files})
