"""Make the web version of the making-of page: the same page, with the film as its own file.
usage: python3 web.py <output folder>
Reads redline-making-of.html and does not change it. Two differences from the offline page:
the film is loaded only when somebody watches it, and inside another page (a blog post) the
mouse wheel and a finger moving up or down scroll that page until the view is full screen."""
import sys, os, re, base64
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out = sys.argv[1]; os.makedirs(out, exist_ok=True)
html = open(os.path.join(R, 'redline-making-of.html'), encoding='utf-8').read()

def swap(old, new):
    global html
    assert html.count(old) == 1, f'expected once: {old[:60]}'
    html = html.replace(old, new)

film = re.search(r'<script type="text/plain" id="a-film">([^<]*)</script>\n?', html)
open(os.path.join(out, 'film.mp4'), 'wb').write(base64.b64decode(film[1])); html = html[:film.start()] + html[film.end():]
swap('const urls = {};', "const urls = { film: 'film.mp4' };")
# inside a blog post of the same site: FRAMED() is true while the reader may want to scroll past the page,
# and the page sets the height of its own frame on phones and when the blog shows it full screen
swap('</head>', """<style>html.framed, html.framed body, html.framed #panel{overscroll-behavior:auto}</style>
<script>
const FRAMED = (() => {
  if (self === top) return () => false;
  document.documentElement.classList.add('framed');
  let P = null; try { P = frameElement ? parent : null; } catch { }
  const full = () => !!(document.fullscreenElement || P?.document.fullscreenElement);
  const fit = () => {
    const box = frameElement.parentElement, w = P.innerWidth, h = P.innerHeight, on = P.document.fullscreenElement;
    const px = on?.contains(box) && on !== box ? h - box.getBoundingClientRect().top : Math.min(w, h) <= 600 ? Math.min(h * (h > w ? .8 : .95), 680) : 0;
    Object.assign(box.style, px ? { aspectRatio: 'auto', minHeight: '0', height: Math.round(px) + 'px' } : { aspectRatio: '', minHeight: '', height: '' });
  };
  if (P) { fit(); P.addEventListener('resize', fit); P.document.addEventListener('fullscreenchange', () => { fit(); dispatchEvent(new Event('resize')); }); }
  return () => !full();
})();
</script>
</head>""")
swap("cv.addEventListener('wheel', e => { e.preventDefault();", "const touch = () => cv.style.touchAction = FRAMED() ? 'pan-y' : ''; touch(); addEventListener('resize', touch); document.addEventListener('fullscreenchange', touch); cv.addEventListener('wheel', e => { if (FRAMED()) return; e.preventDefault();")
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(html)
print({f: f'{os.path.getsize(os.path.join(out, f)) / 1048576:.1f} MiB' for f in sorted(os.listdir(out))})
