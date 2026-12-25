"""Write a Build as Partdown 3 files for a 3D Builds artifact: one part file per kind of piece, and main.asm.
Bodies are named after their part file; the name of each joint is the piece's own name."""
import os, glob, json, collections
from bricks import COLORS, KINDS, MOLDS, cname

FILE = dict(b='brick', p='plate', rb='round_brick', rp='round_plate', sb='side_stud_brick', sl='slope', ch='low_slope', op='open_round_plate')
X_AXIS = {(0,-1): '[1, 0, 0]', (1,0): '[0, 1, 0]', (0,1): '[-1, 0, 0]', (-1,0): '[0, -1, 0]'}
f = lambda v: '0' if abs(v) < 1e-9 else f'{round(v, 3):g} mm'
key = lambda i: (i['kind'], i['a'], i['b'], i['color'])
fname = lambda k: f'{FILE[k[0]]}_{k[1]}x{k[2]}_{k[3]}'

def part(k):
    kd, a, b, col = k; h = KINDS[kd][1]*3.2; L, D = b*8, a*8; nm = cname(col); size = f'{a}x{b}'
    mold = MOLDS.get((kd, a, b)); mold = f' (design {mold})' if mold else ''
    t = ['partdown 3', f'part "{nm.capitalize()} {KINDS[kd][0]} {size}" {{', '  material "ABS"', f'  color "{COLORS[col]}"', '  bought',
         f'  designation "{size} {KINDS[kd][0]}, {nm}{mold}"', f'  param height = {h:g} mm "Height without studs"']
    G = lambda n, m: f'grid(center: [0, 0], count: [{n}, {m}], step: [8 mm, 8 mm])'
    if kd in ('sl', 'ch'):
        y = D/2-.1
        prof = f'[[{f(-y)}, 0], [{f(y)}, 0], [{f(y)}, height], '+(f'[0, height], [{f(-y)}, 1.7 mm]]' if kd == 'sl' else f'[{f(-y)}, 1.2 mm]]')
        t += ['  // The sloping side view', f'  sketch side_view on yz {{ profile = polygon({prof}) }}', f'  body = extrude(side_view, {f(L-.2)}, both: true)',
              '  // The hollow underneath takes the studs below', f'  sketch hollow_plan on body.bottom {{ hollow = rect({f(L-3.1)}, {f(D-3.1) if kd == "sl" else "5 mm"}) }}', '  hollow = cut(hollow_plan, depth: 1.9 mm)']
        if kd == 'sl':
            P = '['+', '.join(f'[{f(-L/2+4+8*i)}, 4 mm]' for i in range(b))+']'
            t += ['  // Studs along the high side', f'  sketch stud_plan on body.top {{ studs = repeat(circle(d: 4.8 mm), at: {P}) }}', '  studs = extrude(stud_plan, 1.7 mm)']
    elif kd == 'op':
        t += ['  // The round body', '  sketch plan on xy { outline = circle(d: 7.8 mm) }', '  body = extrude(plan, height)', '  // The open stud, a ring',
              '  sketch ring_plan on body.top { ring_face = circle(d: 4.8 mm) }', '  open_stud = extrude(ring_plan, 1.7 mm)', '  // What is behind shows through',
              '  center_hole = hole(body.bottom, at: [0, 0], d: 3.2 mm)', '  // The socket underneath', '  sketch socket_plan on body.bottom { socket = circle(d: 4.9 mm) }', '  socket = cut(socket_plan, depth: 2 mm)']
    else:
        rnd = kd in ('rb', 'rp')
        t += ['  // The body, 0.1 mm shy of the 8 mm grid on every side', f'  sketch plan on xy {{ outline = {f"circle(d: {f(D-.2)})" if rnd else f"rect({f(L-.2)}, {f(D-.2)})"} }}', '  body = extrude(plan, height)']
        if rnd: c = 'circle(d: 4.9 mm)' if a == 1 else 'circle(d: 11 mm) - circle(d: 6.4 mm)'
        else:
            c = f'rect({f(L-3.1)}, {f(D-3.1)})'
            if a > 1: c += f' - repeat(circle(d: 6.4 mm), at: {G(b-1, a-1)})'
            elif b > 1: c += f' - repeat(circle(d: 3 mm), at: {G(b-1, 1)})'
        t += ['  // The hollow underneath grips the studs of the piece below', f'  sketch hollow_plan on body.bottom {{ hollow = {c} }}', f'  hollow = cut(hollow_plan, depth: height - {1.2 if h > 4 else 1} mm)']
        if rnd and a == 2: t += ['  // Four sockets for the studs below', f'  sketch socket_plan on body.bottom {{ sockets = repeat(circle(d: 4.9 mm), at: {G(2, 2)}) }}', '  sockets = cut(socket_plan, depth: 1.9 mm)']
        t += ['  // Studs on top', f'  sketch stud_plan on body.top {{ studs = repeat(circle(d: 4.8 mm), at: {G(b, a)}) }}', '  studs = extrude(stud_plan, 1.7 mm)']
        if rnd and a == 2: t += ['  // Trims the studs to the round outline', '  sketch trim_plan on xy { rim = circle(d: 15.8 mm) }', '  trim = cut(trim_plan, outside: true)']
        if kd == 'sb': t += ['  // The stud on the front', '  sketch side_plan on body.front { side_stud = circle(d: 4.8 mm, center: [0, 5.6 mm]) }', '  side_stud = extrude(side_plan, 1.7 mm)']
    return '\n'.join(t+['  frame base = place(origin: [0, 0, 0], z: [0, 0, 1])', '}', ''])

def export(b, out):
    os.makedirs(out, exist_ok=True)
    for x in glob.glob(f'{out}/*.part.txt'): os.remove(x)
    cnt = collections.Counter(key(i) for i in b.items); idx = collections.Counter()
    for k in cnt: open(f'{out}/{fname(k)}.part.txt', 'w').write(part(k))
    a = ['partdown 3', f'assembly "{b.title}" {{', '  // Every piece sits on the 8 mm stud grid. The joints are in building order.']
    if b.baseplate:
        open(f'{out}/baseplate.part.txt', 'w').write(f'''partdown 3
part "{cname(b.baseplate).capitalize()} baseplate {b.cols}x{b.rows}" {{
  material "ABS"
  color "{COLORS[b.baseplate]}"
  bought
  designation "{b.cols}x{b.rows} baseplate, {cname(b.baseplate)}, or any larger one"
  sketch plan on xy {{ outline = rect({b.cols*8} mm, {b.rows*8} mm, corner: 2 mm) }}
  sheet = extrude(plan, 1.6 mm)
  // Studs on the 8 mm grid
  sketch stud_plan on sheet.top {{ studs_all = repeat(circle(d: 4.8 mm), at: grid(center: [0, 0], count: [{b.cols}, {b.rows}], step: [8 mm, 8 mm])) }}
  stud_grid = extrude(stud_plan, 1.7 mm)
  frame corner = place(origin: [0, 0, 0], z: [0, 0, 1])
}}
''')
        a.append('  use baseplate = part("baseplate.part")')
    for k in cnt: a.append(f'  use {fname(k)} = part("{fname(k)}.part"'+('' if cnt[k] == 1 else f', copies: {cnt[k]}')+')')
    bodies = {}
    for s in b.steps:
        a.append('  // '+s['title'])
        for n in s['pieces']:
            i = b.by[n]; k = key(i); body = fname(k)+('' if cnt[k] == 1 else f'[{idx[k]}]'); idx[k] += 1; bodies[n] = body
            if 'at' in i: (x, y, z), o = i['at'], 'z: [0, -1, 0], x: [1, 0, 0]'
            else:
                x, y, z = (i['c']+i['w']/2)*8-b.cols*4, (i['r']+i['l']/2)*8-b.rows*4, b.z0+i['z']*3.2
                o = 'z: [0, 0, 1], x: '+(X_AXIS[tuple(i['dir'])] if 'dir' in i else '[0, 1, 0]' if i['w'] < i['l'] else '[1, 0, 0]')
            a += [f'  frame at_{n} = place(origin: [{f(x)}, {f(y)}, {f(z)}], {o})', f'  joint {n} = fixed(at_{n}, {body}.base, same_way: true)']
    open(f'{out}/main.asm.txt', 'w').write('\n'.join(a+['}', '']))
    json.dump(bodies, open(f'{out}/../bodies.json', 'w'))
