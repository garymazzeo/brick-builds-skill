"""Turn out/model.json into a printable instruction booklet.

    python3 booklet.py out/model.json Lighthouse_Instructions.pdf [--az -62] [--el 18] [--steps 3,7] [--paper letter|a4]
                       [--tip "Hold the chin=Support her chin from below as you press."]

Pages: cover, pieces with checkboxes, how to read the steps, two steps a page (a crowded step gets its own page), finished view.
--az turns the cover camera: -90 looks at the front, -62 from front right, -118 from front left.
--steps redraws only those pictures. Pictures are kept in <model folder>/img.
Needs: playwright with Chrome or Chromium, reportlab, Pillow."""
import argparse, base64, collections, json, os, re, shutil, subprocess
from PIL import Image, ImageChops
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from bricks import COLOR_NAMES, cname

ap = argparse.ArgumentParser(); ap.add_argument('model'); ap.add_argument('pdf'); ap.add_argument('--az', type=float, default=-62); ap.add_argument('--el', type=float, default=18)
ap.add_argument('--steps', default=''); ap.add_argument('--paper', default='letter'); ap.add_argument('--tip', action='append', default=[]); ap.add_argument('--metric', action='store_true')
A = ap.parse_args(); M = json.load(open(A.model)); HERE = os.path.dirname(os.path.abspath(__file__)); IMG = os.path.join(os.path.dirname(os.path.abspath(A.model)), 'img'); os.makedirs(IMG, exist_ok=True)
C, R, Z0, F = M['cols'], M['rows'], M['z0'], M['facts']; HEX = M['colors']; BY = {i['name']: i for i in M['items']}
rgb = lambda h: [int(h[i:i+2], 16) for i in (1, 3, 5)]
dark = lambda col: sum(v*w for v, w in zip(rgb(HEX[col]), (.3, .59, .11))) < 60
lighten = lambda h, t: '#%02x%02x%02x' % tuple(round(a+(255-a)*t) for a in rgb(h))
draw_hex = lambda col: lighten(HEX[col], .07) if dark(col) else HEX[col]

def P(i):
    p = dict(name=i['name'], k=i['kind'], a=i['a'], b=i['b'], col=i['color'], w=i['w'], l=i['l'], h=i['h']*3.2)
    if 'at' in i: p.update(x=i['at'][0], y=i['at'][1], z=i['at'][2], front=True)
    else:
        p.update(x=(i['c']+i['w']/2)*8-C*4, y=(i['r']+i['l']/2)*8-R*4, z=Z0+i['z']*3.2, c=i['c'], r=i['r'], zz=i['z'], hh=i['h'])
        if 'dir' in i: p['dir'] = i['dir']
    return p
steps = [dict(title=s['title'], note=s['note'], pieces=[P(BY[n]) for n in s['pieces']]) for s in M['steps']]
base = dict(name='BASE', k='p', col=M['baseplate'], w=C, l=R, x=0, y=0, z=0, h=1.6, zz=-1, hh=1, c=0, r=0) if M['baseplate'] else None
if base: steps.insert(0, dict(title='Lay out the baseplate', note='Set the baseplate on a flat table. Keep the front edge facing you.\nSort your pieces by color before you start.', pieces=[], base=True))
allp = [p for s in steps for p in s['pieces']]; key = lambda p: (p['k'], p['a'], p['b'], p['col'])

# ---------- pictures
def box(ps, pad=0, up=2):
    X = [(p['x']-p['w']*4, p['x']+p['w']*4) for p in ps]
    Y = [(p['y']-p['h'], p['y']) if p.get('front') else (p['y']-p['l']*4, p['y']+p['l']*4) for p in ps]
    Z = [(p['z']-p['l']*4, p['z']+p['l']*4) if p.get('front') else (p['z'], p['z']+p['h']) for p in ps]
    return [[min(a for a, _ in X)-pad, min(a for a, _ in Y)-pad, min(a for a, _ in Z)], [max(b for _, b in X)+pad, max(b for _, b in Y)+pad, max(b for _, b in Z)+up]]
def seen(ps):
    """drop studs and bricks that others hide, which keeps very large models drawable"""
    occ = {(x, y, z) for p in ps if 'c' in p for x in range(p['c'], p['c']+p['w']) for y in range(p['r'], p['r']+p['l']) for z in range(p['zz'], p['zz']+p['hh'])}
    out = []
    for p in ps:
        if 'c' not in p or p['name'] == 'BASE': pass
        else:
            c, r, w, l, z, t = p['c'], p['r'], p['w'], p['l'], p['zz'], p['zz']+p['hh']
            off = [f'{i},{j}' for i in range(w) for j in range(l) if (c+i, r+j, t) in occ]
            sides = all((x, y, q) in occ for q in range(z, t) for x, y in [(c+i, r+d) for i in range(w) for d in (-1, l)]+[(c+d, r+j) for j in range(l) for d in (-1, w)])
            if sides and len(off) == w*l: continue
            p = dict(p, off=off)
        if p['name'] == 'BASE': p = dict(p, off=[f'{x},{y}' for x in range(C) for y in range(R) if (x, y, 0) in occ])
        out.append(p)
    return out
def groups(ps, line, real=False, **k):
    f = (lambda c: HEX[c]) if real else draw_hex; ps = [dict(p, hex=f(p['col'])) for p in ps]
    d = [p for p in ps if dark(p['col'])]; o = [p for p in ps if not dark(p['col'])]
    return [dict(pieces=o, line=line, lc=k.get('lc', '#111111' if not real else '#333333'), fade=k.get('fade', 0)), dict(pieces=d, line=line, lc=k.get('lc', '#f4f7f8' if not real else '#838d94'), fade=k.get('fade', 0))]
def footprint(ps): return [{(x, y) for x in range(p['c'], p['c']+p['w']) for y in range(p['r'], p['r']+p['l'])} for p in ps if 'c' in p]
def plan(n):
    """how step n's left column shows it: a map per layer, or a pulled-apart picture for tall stacks and front pieces"""
    ps = steps[n]['pieces']; g = [p for p in ps if 'c' in p]; zs = sorted({p['zz'] for p in g})
    if not g: return 'front', zs
    if len(zs) > 1 and sum(map(len, footprint(g))) == len(set().union(*footprint(g))): return 'map', [None]
    return ('map', zs) if len(zs) <= 2 else ('stack', zs)

from playwright.sync_api import sync_playwright
only = {int(x) for x in A.steps.split(',') if x}
with sync_playwright() as pw:
    chrome = next((shutil.which(n) for n in ('google-chrome', 'chromium', 'chromium-browser') if shutil.which(n)), None)
    br = pw.chromium.launch(**({'executable_path': chrome} if chrome else {}), args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox', '--ignore-gpu-blocklist'])
    pg = br.new_page(); pg.on('pageerror', lambda e: print('PICTURE ERROR', e)); pg.set_content('<body></body>'); pg.add_script_tag(path=f'{HERE}/renderer.js'); pg.wait_for_function('window.ready')
    def shot(name, **q):
        u = pg.evaluate('q=>shot(q)', q); open(f'{IMG}/{name}', 'wb').write(base64.b64decode(u.split(',')[1]))
    whole = ([base] if base else [])+allp
    if not only:
        bx = box(whole); d = sum((b-a)**2 for a, b in zip(*bx))**.5; ext = max(210, d*.75)
        for nm, az, el, w, h, bg in (('cover.jpg', A.az, A.el, 2100, 1850, '#d9e4ea'), ('back.jpg', A.az+140, A.el+4, 1650, 1050, '#ffffff')):
            t = (az+25)*3.14159/180; import math
            shot(nm, w=w, h=h, groups=groups(seen(whole), 1.4, True), az=az, el=el, box=bx, persp=20, dist=d*(2.75 if nm[0] == 'c' else 3.0), bg=bg, shadow=True, sun=[math.cos(t), math.sin(t), 1.1], extent=ext)
        for p in {key(p): p for p in allp}.values():
            q = dict(k=p['k'], w=p['b'], l=p['a'], x=0, y=0, z=0, h=p['h'], hex=draw_hex(p['col']))
            if 'dir' in p: q['dir'] = [0, -1]
            shot('i_%s_%s_%s_%s.png' % key(p), w=600, h=400, png=True, groups=[dict(pieces=[q], line=3.2, lc='#d5dbde' if dark(p['col']) else '#111')], az=-58, el=32,
                 box=[[-p['b']*4, -p['a']*4, 0], [p['b']*4, p['a']*4, p['h']+1.7]], scale=min(9.5, 540/((p['b']*.85+p['a']*.53)*8)))
    done = [base] if base else []
    for n, s in enumerate(steps):
        ps = s['pieces']
        if only and n+1 not in only: done = done+ps; continue
        if s.get('base'): shot(f's{n+1:03}.jpg', w=1650, h=1050, groups=groups([base], 1.5), az=-62, el=40, box=box([base])); continue
        kind, zs = plan(n); lo = min(p['z'] for p in ps); el = 18 if kind == 'front' else 34 if kind == 'stack' else 46; new = box(ps)
        # frame the new pieces with the neighbors just under them; keep small additions from filling the whole picture
        near = [p for p in done if p['name'] != 'BASE' and lo-14 <= p['z'] <= new[1][2] and all(abs((new[0][q]+new[1][q])/2-p['xy'[q]]) < (new[1][q]-new[0][q])/2+36 for q in (0, 1))]
        bx = box(ps+near, 6); bx[0][2] = max(0, lo-16) if kind != 'front' else new[0][2]-14
        if kind == 'front': bx = [[a-22 for a in new[0]], [a+22 for a in new[1]]]
        G = seen(done+ps); nn = {p['name'] for p in ps}; old = [p for p in G if p['name'] not in nn and p['z'] >= lo-130]
        shot(f's{n+1:03}.jpg', w=1650, h=1050, groups=groups(old, 1.4, lc='#9aa2a6', fade=.68)+groups([p for p in G if p['name'] in nn], 3.4), az=-80 if kind == 'front' else -62, el=el, box=bx)
        if kind != 'map':
            if kind == 'stack': ex = [dict(p, z=p['z']+8*(zs.index(p['zz']) if 'zz' in p else 0)) for p in ps]
            else:
                par = [P(BY[x]) for p in ps for x in BY[p['name']]['parents'] if x not in nn]; depth = lambda p: 1+max([depth(P(BY[x])) for x in BY[p['name']]['parents'] if x in nn] or [0])
                ex = par+[dict(p, y=p['y']-10*depth(p)) for p in ps]
            shot(f'x{n+1:03}.jpg', w=1100, h=900, groups=groups(ex, 3.2), az=-58, el=26, box=box(ex, 2))
        done = done+ps
    br.close()

# ---------- words for each step
KN = dict(b='brick', p='plate', rb='round brick', rp='round plate', sb='brick, side stud', sl='slope', ch='low slope', op='open round plate')
SIDE = {(0,-1): 'front', (0,1): 'back', (1,0): 'right', (-1,0): 'left'}
def nm(p): return f"{cname(p['col'])} {p['a']}x{p['b']} {KN[p['k']]}"+(f" (low side {SIDE[tuple(p['dir'])]})" if 'dir' in p else '')
span = lambda a, n: f'{a+1}' if n == 1 else f'{a+1}–{a+n}'
def lines(ps):
    g = collections.OrderedDict(); V = lambda p: p['l'] > p['w'] if p['l'] != p['w'] else p.get('dir', [0, 1])[0] != 0
    for p in sorted(ps, key=lambda p: (V(p), p['c'] if V(p) else p['r'], p['r'] if V(p) else p['c'])): g.setdefault((V(p), p['c'] if V(p) else p['r'], p['w'] if V(p) else p['l']), []).append(p)
    o = []
    for (v, a, n), G in g.items():
        ax, d = ('r', 'l') if v else ('c', 'w'); out = []; at = G[0][ax]
        for p in G:
            if p[ax] > at: out.append([0, f'skip {p[ax]-at}'])
            if out and out[-1][1] == nm(p): out[-1][0] += 1
            else: out.append([1, nm(p)])
            at = p[ax]+p[d]
        o.append(f"{'Column' if v else 'Row'}{'s' if n > 1 else ''} {span(a, n)}, from {'row' if v else 'column'} {G[0][ax]+1}: "+', '.join(m if c < 2 else f'{c}× {m}' for c, m in out)+'.')
    return o
def words(n):
    s = steps[n]; g = [p for p in s['pieces'] if 'c' in p]; fr = [p for p in s['pieces'] if 'c' not in p]; zs = sorted({p['zz'] for p in g}); o = []
    for k, z in enumerate(zs):
        L = lines([p for p in g if p['zz'] == z])
        if len(zs) > 1: L[0] = f'Layer {k+1}, from the bottom. '+L[0]
        o += L
    for (t, pn), k in collections.Counter((nm(p), len(BY[p['name']]['parents'])) for p in fr).items():
        o.append(f"Press the {t} onto the front, on its side stud{'s' if pn > 1 else ''}." if k == 1 else f"Press on {k}× {t}, facing the front, each on its side stud{'s' if pn > 1 else ''}.")
    if any(p['k'] == 'sb' for p in g): o.append('Turn each side stud to face you.')
    return list(dict.fromkeys(o))+[t for t in s['note'].split('\n') if t]

# ---------- pages
W, H = (612, 792) if A.paper == 'letter' else (595, 842); MX = 40; INK, MUT, ACC, LINE = '#22303a', '#5b6872', '#b5201c', '#c9d1d6'
for n, st in (('F', 'Regular'), ('FB', 'Bold'), ('FM', 'Medium')):
    for fam, sty in (('Fira Sans', st), ('DejaVu Sans', 'Book' if n == 'F' else 'Bold')):
        try: pdfmetrics.registerFont(TTFont(n, subprocess.check_output(['fc-match', '-f', '%{file}', f'{fam}:style={sty}'], text=True))); break
        except Exception: pass
c = canvas.Canvas(A.pdf, pagesize=(W, H)); c.setTitle(f"{M['title']} building instructions"); page = 0
wid = pdfmetrics.stringWidth
def text(s, x, y, f='F', z=10.5, col=INK, al='l'): c.setFont(f, z); c.setFillColor(col); (c.drawString if al == 'l' else c.drawCentredString if al == 'c' else c.drawRightString)(x, y, s)
def fit(s, f, z, w): return min(z, z*w/max(1, wid(s, f, z)))
def pic(name, x, y, w, h):
    p = f'{IMG}/{name}'; a, b = Image.open(p).size; k = min(w/a, h/b); c.drawImage(p, x+(w-a*k)/2, y+(h-b*k)/2, a*k, b*k)
def foot():
    global page
    page += 1
    if page > 1: text(str(page), W/2, 22, 'F', 9, MUT, 'c')
    c.showPage()
ICON = {}
def icon(k):
    if k not in ICON:
        im = Image.open(f'{IMG}/i_%s_%s_%s_%s.png' % k).convert('RGB'); b = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).getbbox(); im = im.crop((b[0]-4, b[1]-4, b[2]+4, b[3]+4))
        p = f'{IMG}/c_%s_%s_%s_%s.png' % k; im.save(p); ICON[k] = (p, im.size)
    return ICON[k]
inch = lambda mm: f'{mm/10:.0f} cm' if A.metric else f'{mm/25.4:.1f}'.replace('.0', '')+' in'
size = f"{inch(F['width_mm'])[:-3]} × {inch(F['depth_mm'])}" if F['width_mm'] != F['depth_mm'] else inch(F['width_mm'])
total = len(allp)+bool(base)
text(M['title'], W/2, H-104, 'FB', fit(M['title'], 'FB', 52, W-2*MX), INK, 'c'); text('Building instructions', W/2, H-134, 'F', 19, MUT, 'c'); pic('cover.jpg', MX, 150, W-2*MX, H-310)
for i, (a, b) in enumerate(((str(total), 'pieces'), (str(len(steps)), 'steps'), (size, 'base'), (inch(F['height_mm']), 'tall'))):
    x = MX+(W-2*MX)*(i+.5)/4; text(a, x, 100, 'FB', fit(a, 'FB', 24, 124), ACC, 'c'); text(b, x, 82, 'F', 12, MUT, 'c')
text('Contains small parts. Keep away from children under 3.', W/2, 48, 'F', 10.5, MUT, 'c'); foot()
cnt = collections.Counter(map(key, allp)); byc = collections.Counter(p['col'] for p in allp); ordk = list(KN); srt = lambda k: (-byc[k[3]], k[3], ordk.index(k[0]), -k[1]*k[2])
cells = ([(None, 1)] if base else [])+sorted(cnt.items(), key=lambda t: srt(t[0])); cw = (W-2*MX)/4; top = H-112; ch = (top-48)/6
for i, (k, n) in enumerate(cells):
    j = i % 24
    if j == 0:
        if i: foot()
        text('Pieces' if i == 0 else 'Pieces, continued', MX, H-66, 'FB', 26); text(f'{total} pieces in {len(cells)} kinds. Check off each kind as you find it.', MX, H-86, 'F', 11, MUT)
    x = MX+(j % 4)*cw; y = top-(j//4+1)*ch; c.setStrokeColor(LINE); c.setLineWidth(.8); c.roundRect(x+3, y+3, cw-6, ch-6, 5); c.setStrokeColor(INK); c.rect(x+cw-20, y+ch-20, 10, 10)
    if k is None: pic('s001.jpg', x+8, y+40, cw-32, ch-50); a, b = cname(base['col']), f'{C}x{R} baseplate'
    else:
        p, s = icon(k); sc = min(.16, (cw-34)/s[0], (ch-52)/s[1]); c.drawImage(p, x+(cw-s[0]*sc)/2-4, y+38+(ch-50-s[1]*sc)/2, s[0]*sc, s[1]*sc); a, b = cname(k[3]), f'{k[1]}x{k[2]} {KN[k[0]]}'
    q = f'{n}×'; o = x+16+wid(q, 'FB', 14); text(q, x+10, y+25, 'FB', 14, ACC); text(a.capitalize(), o, y+26, 'FM', 10); text(b, o, y+13, 'F', fit(b, 'F', 10, x+cw-8-o))
foot()

def smap(n, x, y, w, h, z=None):
    ps = [p for p in steps[n]['pieces'] if 'c' in p and (z is None or p['zz'] == z)]; lo = min(p['zz'] for p in ps)
    c0, c1, r0, r1 = min(p['c'] for p in ps), max(p['c']+p['w'] for p in ps), min(p['r'] for p in ps), max(p['r']+p['l'] for p in ps); u = min((w-14)/C, (h-24)/R)
    if u < 9: # too small to read whole: zoom to the new pieces and a little around them
        c0, c1, r0, r1 = max(0, c0-2), min(C, c1+2), max(0, r0-2), min(R, r1+2); u = min((w-14)/(c1-c0), (h-24)/(r1-r0), 16)
    else: c0, c1, r0, r1 = 0, C, 0, R
    nc, nr = c1-c0, r1-r0; gx, gy = x+12+(w-14-u*nc)/2, y+22+max(0, (h-24-u*nr)/2); X = lambda q: gx+(q-c0)*u; Y = lambda q: gy+(q-r0)*u
    c.setFillColor(lighten(HEX[base['col']], .85) if base else '#f3f6f7'); c.rect(gx, gy, u*nc, u*nr, fill=1, stroke=0); c.setStrokeColor('#d5dcdf'); c.setLineWidth(.35)
    for i in range(nc+1): c.line(gx+i*u, gy, gx+i*u, gy+u*nr)
    for i in range(nr+1): c.line(gx, gy+i*u, gx+u*nc, gy+i*u)
    c.saveState(); t = c.beginPath(); t.rect(gx-.5, gy-.5, u*nc+1, u*nr+1); c.clipPath(t, stroke=0, fill=0)
    old = [p for s in steps[:n] for p in s['pieces'] if 'c' in p and p['zz'] >= lo-9]+[p for p in steps[n]['pieces'] if z is not None and 'c' in p and p['zz'] < z]
    def one(p, new):
        a, b, ww, ll = X(p['c']), Y(p['r']), p['w']*u, p['l']*u; dk = dark(p['col']); f = draw_hex(p['col']); rnd = p['k'] in ('rb', 'rp', 'op'); q = .75 if new and dk else .5
        c.setFillColor(f if new else lighten(f, .8)); c.setStrokeColor('#101315' if new else '#c4cbce'); c.setLineWidth((.5 if dk else 1) if new else .4)
        if rnd: c.circle(a+ww/2, b+ll/2, min(ww, ll)/2-q, fill=1, stroke=1)
        else: c.rect(a+q, b+q, ww-2*q, ll-2*q, fill=1, stroke=1)
        tx, ty, tw, tl = a, b, ww, ll; pale = sum(rgb(f)) > 400
        if 'dir' in p:
            dx, dy = p['dir']; low = p['k'] == 'ch'; hw = ww if low or not dx else ww/2; hl = ll if low or not dy else ll/2; sx, sy = a+(ww-hw if dx > 0 else 0), b+(ll-hl if dy > 0 else 0)
            c.setFillColor(lighten(f, .4 if new else .9)); c.rect(sx+q, sy+q, hw-2*q, hl-2*q, fill=1, stroke=0)
            if new:
                mx, my, t = sx+hw/2, sy+hl/2, min(u*.3, 4.2); T = c.beginPath(); T.moveTo(mx+dx*t, my+dy*t); T.lineTo(mx-dx*t*.7-dy*t*.8, my-dy*t*.7+dx*t*.8); T.lineTo(mx-dx*t*.7+dy*t*.8, my-dy*t*.7-dx*t*.8); T.close()
                c.setFillColor('#111111' if pale else '#ffffff'); c.drawPath(T, fill=1, stroke=0)
            if low: return
            tx, ty, tw, tl = (a if dx >= 0 else a+ww/2), (b if dy >= 0 else b+ll/2), hw, hl
        if new and (p['w']*p['l'] > 1 or p['k'] == 'sb'):
            t = 'stud' if p['k'] == 'sb' else f"{p['a']}x{p['b']}"; z = min(8.5, min(tw, tl)*.78, (max(tw, tl)-3)/wid(t, 'FB', 1)); c.setFillColor('#111111' if pale else '#ffffff'); c.saveState(); c.translate(tx+tw/2, ty+tl/2)
            if tl > tw: c.rotate(90)
            c.setFont('FB', z); c.drawCentredString(0, -z*.35, t); c.restoreState()
    for p in sorted(old, key=lambda p: p['zz']): one(p, False)
    for p in sorted(ps, key=lambda p: p['zz']): one(p, True)
    c.restoreState(); z = min(6.5, u*.72); k = 1 if u > 7 else 2
    for i in range(0, nc, k): text(str(c0+i+1), gx+(i+.5)*u, gy-8, 'F', z, MUT, 'c')
    for i in range(0, nr, k): text(str(r0+i+1), gx-3, gy+(i+.5)*u-z*.35, 'F', z, MUT, 'r')
    text('Front', gx+u*nc/2, gy-17, 'FM', 8, MUT, 'c')

LW = 196; RX = MX+LW+16; RW = W-MX-RX; half = (H-76)/2
def wrap(n, w, fs): return [(j == 0, t) for para in words(n) for j, t in enumerate(simpleSplit(para, 'F', fs, w-10))]
def crowded(n):
    ks = len({key(p) for p in steps[n]['pieces']}); L = wrap(n, RW, 9.3); return ks > 8 or len(L)*11.4+2*sum(a for a, _ in L) > half-46-130
def step(n, top, hh, full=False):
    s = steps[n]; y = top; c.setFillColor(ACC); c.circle(MX+14, y-15, 14, fill=1, stroke=0); text(str(n+1), MX+14, y-20, 'FB', 14 if n < 99 else 11, '#ffffff', 'c'); text(s['title'], MX+37, y-20.5, 'FB', fit(s['title'], 'FB', 16, W-2*MX-40)); y -= 38; bot = top-hh+8
    cc = collections.Counter(map(key, s['pieces'])); ks = sorted(cc, key=srt); lw = W-2*MX if full else LW; per = 10 if full else 4; rows = max(1, -(-len(ks)//per)); bh = rows*56+4; w1 = lw/per
    c.setFillColor('#eef3f5'); c.roundRect(MX, y-bh, lw, bh, 6, fill=1, stroke=0)
    if s.get('base'): pic('s001.jpg', MX+6, y-bh+4, 80, bh-8); text('1×', MX+96, y-26, 'FB', 11); text(f"{cname(base['col'])} {C}x{R} baseplate", MX+96, y-40, 'F', 9)
    for i, k in enumerate(ks):
        x = MX+(i % per)*w1; yy = y-(i//per+1)*56-1; p, sz = icon(k); sc = min(.085, (w1-8)/sz[0], 22/sz[1]); c.drawImage(p, x+(w1-sz[0]*sc)/2, yy+31+(22-sz[1]*sc)/2, sz[0]*sc, sz[1]*sc, mask=[250, 255]*3)
        t = KN[k[0]].replace('brick, side stud', 'side stud'); text(f'{cc[k]}×', x+w1/2, yy+21, 'FB', 10, INK, 'c'); text(f'{k[1]}x{k[2]}', x+w1/2, yy+12, 'F', 8.5, INK, 'c'); text(t, x+w1/2, yy+3, 'F', fit(t, 'F', 8, w1-2), MUT, 'c')
    kind, zs = ('base', []) if s.get('base') else plan(n)
    def left(x, y0, w, h):
        if kind == 'map' and len(zs) > 1:
            g = h/len(zs)
            for i, z in enumerate(zs): smap(n, x, y0+(len(zs)-1-i)*g, w, g-13, z); text(f'Layer {i+1}', x+w/2+6, y0+(len(zs)-i)*g-9, 'FM', 8.5, INK, 'c')
        elif kind == 'map': smap(n, x, y0, w, h)
        elif kind != 'base': pic(f'x{n+1:03}.jpg', x, y0, w, h)
    if full:
        y -= bh+8; col = (W-2*MX-16)/2; ph = min(300, col*1.05); left(MX, y-ph, col, ph); pic(f's{n+1:03}.jpg', MX+col+16, y-ph, col, ph); y -= ph+16; L = wrap(n, col, 9.3); m = max(1, int((y-bot)//11.8))
        if len(L) > 2*m: print(f'step {n+1} has too many words for its page: split it')
        for i, (a, t) in enumerate(L[:2*m]):
            x = MX+(i//m)*(col+16); yy = y-(i % m)*11.8
            if a: c.setFillColor(ACC); c.circle(x+3, yy+3.3, 1.6, fill=1, stroke=0)
            text(t, x+10, yy, z=9.3)
        return
    for fs, lh in ((10.5, 13), (9.3, 11.4)):
        L = wrap(n, RW, fs); nh = len(L)*lh+2*sum(a for a, _ in L)
        if y-bot-nh-8 > 165: break
    ph = min(RW*1050/1650, y-bot-nh-8); pic(f's{n+1:03}.jpg', RX, y-ph, RW, ph); yy = y-ph-14
    for a, t in L:
        if a: yy -= 2; c.setFillColor(ACC); c.circle(RX+3, yy+3.6, 1.6, fill=1, stroke=0)
        text(t, RX+10, yy, z=fs); yy -= lh
    left(MX, bot, LW, y-bh-6-bot)
text('How to read the steps', MX, H-66, 'FB', 26); y = H-96; ks = {p['k'] for p in allp}
tips = [('Gray box', 'The pieces you need for that step, with how many of each.'), ('Big picture', 'Pieces to add are in full color with a thick outline. Pieces already in place are faded.'+(' Dark pieces have white edges, so you can see each one.' if any(dark(p['col']) for p in allp) else '')),
        ('Stud map', 'The build from straight above, front at the bottom. It shows which studs each new piece covers. Columns count from the left and rows from the front, both starting at 1.')]
if ks & {'sl', 'ch'}: tips.append(('Slopes', 'On the map, the pale end with the arrow is the thin, low side. Turn the slope so that end faces the way the arrow points.'))
tips += [('Skip 2', 'Leave 2 studs empty before the next piece in that row or column.')]+[tuple(t.split('=', 1)) for t in A.tip]+[('Short of a piece?', 'Any color works if the size matches. Two short bricks can replace a long one if the seam between them sits over a solid brick.')]
for b, t in tips:
    text(b, MX, y, 'FB', fit(b, 'FB', 11.5, 128), ACC)
    for q in simpleSplit(t, 'F', 11, W-2*MX-135): text(q, MX+135, y, 'F', 11); y -= 14
    y -= 6
slot = 0 if y < 40+half else 1
if slot == 0: foot()
rule = lambda: (c.setStrokeColor(LINE), c.setLineWidth(.8), c.line(MX, 38+half, W-MX, 38+half))
if slot: rule()
for n in range(len(steps)):
    if crowded(n):
        if slot: foot(); slot = 0
        step(n, H-36, H-80, True); foot(); continue
    step(n, 40+half-10 if slot else H-36, half-10)
    if slot: foot()
    else: rule()
    slot ^= 1
t = 40+half-6 if slot else H-36; text('Finished!', MX, t-24, 'FB', 26); text('Here it is from the back, so you can check your build against it.', MX, t-43, 'F', 11, MUT); pic('back.jpg', MX, 48 if slot else 40+half, W-2*MX, half-60 if slot else half-60); foot()
c.save(); print(A.pdf, page, 'pages,', total, 'pieces,', len(steps), 'steps')
