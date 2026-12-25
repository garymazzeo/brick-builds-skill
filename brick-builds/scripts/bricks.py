"""Describe a brick-built model, check it, and write it out for pictures, a booklet and 3D Builds.

    from bricks import Build
    b = Build('Lighthouse', cols=24, rows=24, baseplate='blue')
    b.add('b', 4, 2, 'gray', c=7, r=9, z=0, name='rock_1')   # 4 wide (left-right), 2 deep, at column 7, row 9
    b.step('Rock island', 'rock_')                           # every unused piece whose name starts with rock_
    b.finish('out')                                          # checks, out/model.json, out/project/*.txt

Columns run left to right, rows front to back, both from 0 here (the booklet counts from 1).
z counts plates (3.2 mm) up from the base. A brick is 3 plates high.
"""
import json, os, random, collections

STUD, PLATE = 8, 3.2
COLORS = dict(white='#f4f5f2', black='#33373b', dkgray='#6b7276', gray='#a9afb1', red='#b5201c', green='#23694a',
              navy='#26407a', blue='#2f74b8', yellow='#f7cf3c', brown='#6a3b22', lime='#c3df3f', orange='#e8832a',
              tan='#dcc48e', dktan='#9a8a62', dkbrown='#3d2519', pink='#eda5bd', ltblue='#8fbfe0', dkred='#74161a')
COLOR_NAMES = dict(dkgray='dark gray', gray='light gray', green='dark green', navy='dark blue', dktan='dark tan',
                   dkbrown='dark brown', ltblue='light blue', dkred='dark red')
# kind: (name, height in plates)
KINDS = dict(b=('brick', 3), p=('plate', 1), rb=('round brick', 3), rp=('round plate', 1), sb=('brick with side stud', 3),
             sl=('slope', 3), ch=('low slope', 2), op=('open-stud round plate', 1))
# Mold numbers from memory, to help with shopping. Confirm before anyone orders by them.
MOLDS = {('b',1,1):3005,('b',1,2):3004,('b',1,3):3622,('b',1,4):3010,('b',1,6):3009,('b',1,8):3008,('b',2,2):3003,('b',2,3):3002,
 ('b',2,4):3001,('b',2,6):2456,('p',1,1):3024,('p',1,2):3023,('p',1,3):3623,('p',1,4):3710,('p',1,6):3666,('p',1,8):3460,
 ('p',2,2):3022,('p',2,3):3021,('p',2,4):3020,('p',2,6):3795,('p',2,8):3034,('p',4,4):3031,('p',4,6):3032,('p',4,8):3035,
 ('p',6,6):3958,('p',6,8):3036,('p',8,16):92438,('rb',1,1):3062,('rb',2,2):3941,('rp',1,1):6141,('rp',2,2):4032,('sb',1,1):87087,
 ('sl',2,1):3040,('sl',2,2):3039,('sl',2,3):3038,('sl',2,4):3037,('ch',1,2):85984,('op',1,1):85861}
SIDES = {'front': (0, -1), 'back': (0, 1), 'left': (-1, 0), 'right': (1, 0)}
SIDE_NAME = {v: k for k, v in SIDES.items()}
cname = lambda c: COLOR_NAMES.get(c, c)



def hollow(layers, wall=2, cap=2, pillar=6):
    """layers: a list of sets of (column, row) cells, bottom first, one per brick layer. Returns (layers to build, hidden cells).
    Keeps a wall `wall` studs thick, `cap` solid layers wherever the shape closes, and 2x2 pillars every `pillar` studs inside
    to carry the closing layers. The hidden cells touch no outside face, so fill() may use any color there."""
    out, hid = [], []; near = lambda n: [(a, e) for a in range(-n, n+1) for e in range(-n, n+1)]
    for k, S in enumerate(layers):
        keep, inside = set(), set()
        for (x, y) in S:
            rim = any((x+a, y+e) not in S for a, e in near(wall))
            lid = any(not 0 <= k+d < len(layers) or (x+a, y+e) not in layers[k+d] for d in range(-cap, cap+1) if d and k+d >= 0 for a, e in near(1))
            if rim or lid or (x % pillar < 2 and y % pillar < 2): keep.add((x, y))
            if all((x+a, y+e) in S for a, e in near(1)) and all(0 <= k+d < len(layers) and (x, y) in layers[k+d] for d in (-1, 1) if k+d >= 0): inside.add((x, y))
        out.append(keep); hid.append(inside)
    return out, hid


class Build:
    def __init__(self, title, cols, rows, baseplate=None):
        self.title, self.cols, self.rows, self.baseplate = title, cols, rows, baseplate
        self.items, self.steps, self.occ, self.by = [], [], {}, {}
        self.used = set()
        self.z0 = 1.6 if baseplate else 0

    # ---- placing pieces
    def _new(self, i):
        assert i['name'] not in self.by, f"two pieces are named {i['name']}"
        assert i['color'] in COLORS, f"unknown color {i['color']}: add it to COLORS"
        self.items.append(i); self.by[i['name']] = i

    def add(self, kind, w, l, color, c, r, z, name, low=None):
        """low: for slopes only, the side the thin edge faces: front, back, left or right.
        A 'sl' slope is always 2 studs from low side to high side; a 'ch' low slope is 1."""
        a, bb = min(w, l), max(w, l)
        i = dict(kind=kind, a=a, b=bb, color=color, c=c, r=r, w=w, l=l, z=z, h=KINDS[kind][1], name=name)
        if kind in ('sl', 'ch'):
            d = SIDES[low]; run, across = (w, l) if d[0] else (l, w)
            assert run == (2 if kind == 'sl' else 1), f'{name}: a slope must run {2 if kind == "sl" else 1} studs toward its low side'
            i['dir'] = list(d); i['a'], i['b'] = (2, across) if kind == 'sl' else (1, across)
        cells = [(x, y, q) for x in range(c, c+w) for y in range(r, r+l) for q in range(z, z+i['h'])]
        for k in cells:
            assert 0 <= k[0] < self.cols and 0 <= k[1] < self.rows, f'{name} is off the base at {k}'
            assert k not in self.occ, f'{name} overlaps {self.occ[k]} at column, row, plate {k}'
        for k in cells: self.occ[k] = name
        self._new(i); return i

    def front(self, kind, size, color, parents, name, dx=0, dz=0):
        """A piece pressed onto side studs, facing the front (eyes, a wreath). Parents are 'sb' bricks,
        or a piece already placed this way. dx, dz shift it in mm."""
        parents = [parents] if isinstance(parents, str) else parents
        P = [self.by[p] for p in parents]
        def spot(p):
            if 'at' in p: x, y, z = p['at']; return x, y-KINDS[p['kind']][1]*PLATE, z
            return (p['c']+p['w']/2)*STUD-self.cols*4, p['r']*STUD-self.rows*4, self.z0+p['z']*PLATE+5.6
        s = [spot(p) for p in P]; n = len(s)
        self._new(dict(kind=kind, a=size, b=size, color=color, w=size, l=size, h=KINDS[kind][1], name=name, parents=parents,
                       at=[sum(q[0] for q in s)/n+dx, min(q[1] for q in s), sum(q[2] for q in s)/n+dz]))

    # ---- filling a sculpted layer with interlocking bricks
    def fill(self, cells, z, color, name, hidden=None, sizes=None, tries=200, kind='b'):
        """Cover a set of (column, row) cells at height z with bricks that tie to as many bricks below as possible.
        hidden: a set of cells no one will see, and the color for bricks wholly inside it, as (cells, 'gray')."""
        sizes = sizes or [(2,6),(6,2),(2,4),(4,2),(2,3),(3,2),(2,2),(1,6),(6,1),(1,4),(4,1),(1,3),(3,1),(1,2),(2,1),(1,1)]
        free = {q for q in cells if (q[0], q[1], z) not in self.occ}; best = None
        tries = max(12, min(tries, 40000//max(1, len(free))))
        for t in range(tries):
            rnd, left, out, cost = random.Random(1000*z+t), set(free), [], 0
            while left:
                p = min(sorted(left), key=lambda q: ((q[0], q[1], z-1) in self.occ,
                        sum((q[0]+a, q[1]+e) in left for a, e in ((1,0),(-1,0),(0,1),(0,-1)))+rnd.random()*1.5))
                opt = []
                for w, l in sizes:
                    for dx in range(w):
                        for dy in range(l):
                            x, y = p[0]-dx, p[1]-dy
                            cs = {(x+i, y+j) for i in range(w) for j in range(l)}
                            if not cs <= left: continue
                            under = [self.occ.get((*q, z-1)) for q in cs]; n = sum(v is not None for v in under); m = len(set(under)-{None})
                            if z == 0: n = len(cs)
                            s = w*l*.8+min(m, 4)*.9+(.6 if (w > l) == bool(z//3 % 2) else 0)-(60 if not n else 0)-(3 if n < len(cs)*.34 else 0)-(1.5 if w*l == 1 else 0)+rnd.random()*1.6
                            opt.append((s, x, y, w, l, n, m))
                assert opt, f'{name}: no size fits at {p}; give fill() a size that does'
                s, x, y, w, l, n, m = max(opt); left -= {(x+i, y+j) for i in range(w) for j in range(l)}
                out.append((x, y, w, l)); cost += 1+(200 if not n else 0)+(.6 if w*l == 1 else 0)-.12*min(m, 4)+(1.2 if n < w*l*.34 else 0)
            if best is None or cost < best[0]: best = (cost, out)
        for j, (x, y, w, l) in enumerate(sorted(best[1], key=lambda t: (t[1], t[0])) if best else []):
            inside = hidden and {(x+i, y+k) for i in range(w) for k in range(l)} <= hidden[0]
            self.add(kind, w, l, hidden[1] if inside else color, x, y, z, f'{name}_{j+1}')

    # ---- building order
    def step(self, title, *prefixes, note=''):
        """Takes the unused pieces whose names start with a prefix. A piece's exact name takes just that piece."""
        got = [i for i in self.items if i['name'] not in self.used and any(i['name'] == p if p in self.by else i['name'].startswith(p) for p in prefixes)]
        assert got, f'step "{title}" matches no unused piece'
        got.sort(key=lambda i: (i.get('z', 10**6), i.get('r', 0), i.get('c', 0)))
        self.used |= {i['name'] for i in got}
        self.steps.append(dict(title=title, note=note, pieces=[i['name'] for i in got]))

    def layer_steps(self, title, *prefixes, most=14, note=''):
        """One step a layer, split front and back when a layer has more than `most` pieces."""
        got = [i for i in self.items if i['name'] not in self.used and 'c' in i and any(i['name'].startswith(p) for p in prefixes)]
        for n, z in enumerate(sorted({i['z'] for i in got}), 1):
            g = sorted((i for i in got if i['z'] == z), key=lambda i: (i['r'], i['c'])); k = -(-len(g)//most)
            for j in range(k):
                part = g[len(g)*j//k:len(g)*(j+1)//k]; self.used |= {i['name'] for i in part}
                w = '' if k == 1 else (', front' if j == 0 else ', back' if j == k-1 else ', middle')
                self.steps.append(dict(title=f'{title}: layer {n}{w}', note=note, pieces=[i['name'] for i in part]))

    # ---- checks
    def _faces(self):
        """cells just above a slope's sloping row: no stud there"""
        s = set()
        for i in self.items:
            if 'dir' in i:
                for x in range(i['c'], i['c']+i['w']):
                    for y in range(i['r'], i['r']+i['l']):
                        dx, dy = i['dir']
                        if i['kind'] == 'ch' or (dx == 1 and x == i['c']+i['w']-1) or (dx == -1 and x == i['c']) or (dy == 1 and y == i['r']+i['l']-1) or (dy == -1 and y == i['r']):
                            s.add((x, y, i['z']+i['h']))
        return s

    def check(self):
        """Returns {problem: [names]}. 'errors' stop the build; 'warnings' are for judgment."""
        E, Wn = [], []; bare = self._faces(); under = {}; adj = collections.defaultdict(set)
        grid = [i for i in self.items if 'c' in i]
        for i in grid:
            n = collections.Counter()
            for x in range(i['c'], i['c']+i['w']):
                for y in range(i['r'], i['r']+i['l']):
                    if i['z'] == 0: n['BASE'] += 1
                    elif (x, y, i['z']) not in bare and (x, y, i['z']-1) in self.occ: n[self.occ[(x, y, i['z']-1)]] += 1
            under[i['name']] = n
            for k in n:
                if k == 'BASE' and not self.baseplate: continue
                adj[i['name']].add(k); adj[k].add(i['name'])
        for i in self.items:
            if 'at' in i:
                for p in i['parents']: adj[i['name']].add(p); adj[p].add(i['name'])
        start = 'BASE' if self.baseplate else grid[0]['name']; seen, q = {start}, [start]
        while q:
            for m in adj[q.pop()]:
                if m not in seen: seen.add(m); q.append(m)
        loose = [i['name'] for i in self.items if i['name'] not in seen]
        if loose: E.append(('not joined to the rest', loose))
        weak = [f"{i['name']} ({sum(under[i['name']].values())} of {i['w']*i['l']} studs)" for i in grid if i['z'] and sum(under[i['name']].values())*3 < i['w']*i['l']]
        if weak: Wn.append(('held by under a third of their studs, so support them while pressing', weak))
        left = [n for n in self.by if n not in self.used]
        if self.steps and left: E.append(('in no step', left))
        have, late, blocked = set(), [], []
        for s in self.steps:
            for n in s['pieces']:
                i = self.by[n]
                if 'at' in i:
                    if not set(i['parents']) <= have: late.append(f"{n} in \"{s['title']}\"")
                else:
                    if i['z'] and not set(under[n]) & have: late.append(f"{n} in \"{s['title']}\"")
                    if any(self.occ.get((x, y, z)) in have for x in range(i['c'], i['c']+i['w']) for y in range(i['r'], i['r']+i['l']) for z in range(i['z']+i['h'], self.top()+1)):
                        blocked.append(f"{n} in \"{s['title']}\"")
                have.add(n)
        if late: E.append(('placed before anything holds them', late))
        if blocked: E.append(('cannot be pressed straight down, because a piece above is already there', blocked))
        vol = lambda i: i['w']*i['l']*i['h']
        m = sum(map(vol, grid)); cx = sum(vol(i)*(i['c']+i['w']/2) for i in grid)/m; cy = sum(vol(i)*(i['r']+i['l']/2) for i in grid)/m
        foot = [i for i in grid if i['z'] == 0]
        x0, x1 = min(i['c'] for i in foot), max(i['c']+i['w'] for i in foot); y0, y1 = min(i['r'] for i in foot), max(i['r']+i['l'] for i in foot)
        if self.baseplate: x0, x1, y0, y1 = 0, self.cols, 0, self.rows
        edge = min(cx-x0, x1-cx, cy-y0, y1-cy)*STUD; high = sum(vol(i)*(i['z']+i['h']/2) for i in grid)/m*PLATE
        self.facts = dict(pieces=len(self.items)+bool(self.baseplate), steps=len(self.steps)+bool(self.baseplate), width_mm=self.cols*8, depth_mm=self.rows*8,
                          height_mm=round(self.z0+self.top()*PLATE+1.7), balance_col=round(cx, 1), balance_row=round(cy, 1), balance_to_edge_mm=round(edge), balance_height_mm=round(high),
                          bricks_weight_kg=round(m*STUD*STUD*PLATE*.47/1e6, 2), colors=dict(collections.Counter(i['color'] for i in self.items).most_common()))
        if edge < high*.35: Wn.append(('tip risk', [f'weight is {high:.0f} mm up and only {edge:.0f} mm inside the edge of the base']))
        return dict(errors=E, warnings=Wn)

    def top(self): return max(i['z']+i['h'] for i in self.items if 'c' in i)

    def finish(self, out, cad=True):
        if not self.steps: self.layer_steps(self.title, '')
        rest = [n for n in self.by if n not in self.used]
        res = self.check(); os.makedirs(out, exist_ok=True)
        json.dump(dict(title=self.title, cols=self.cols, rows=self.rows, baseplate=self.baseplate, z0=self.z0, facts=self.facts, colors=COLORS, items=self.items, steps=self.steps),
                  open(f'{out}/model.json', 'w'))
        for k, L in (('ERROR', res['errors']), ('warning', res['warnings'])):
            for t, names in L: print(f'{k}: {len(names)} {t}: '+', '.join(names[:12])+(' ...' if len(names) > 12 else ''))
        print('No errors.' if not res['errors'] else 'Fix the errors before making pictures.', json.dumps(self.facts))
        if cad:
            from cad import export
            export(self, f'{out}/project')
        return res
