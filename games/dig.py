"""WER GRÄBT SICH ZUERST DURCH? 4 country balls dig down through block layers (split screen). python3 dig.py SEED out.mp4 CODES [--stills t,t] | --search"""
import sys, math, random, cairocffi as cairo
from common import *
seed, out, codes = int(sys.argv[1]), sys.argv[2], sys.argv[3].split(',')
stills = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 and sys.argv[4] == '--stills' else None
SEARCH = '--search' in sys.argv
rng = random.Random(seed)
NL_ = len(codes); LW = 250; GAP = (W - NL_ * LW) / (NL_ + 1)
COLS = 5; CS = LW / COLS; ROWS = int(sys.argv[6]) if len(sys.argv) > 6 else 60
BR = 19; G = 2000; SUB = 8; DT = 1 / FPS / SUB
VIEW_TOP, VIEW_H = 400, 1300
# block types: name, hp, color
TYPES = {1: ('ERDE', 1, (.45, .3, .18)), 2: ('STEIN', 2, (.45, .45, .5)), 3: ('ERZ', 2, (.55, .5, .45)), 4: ('GOLD', 2, (.85, .65, .15)),
         5: ('KRISTALL', 3, (.3, .85, .95)), 6: ('BOMBE', 1, (.12, .12, .14)), 7: ('LAVA', 1, (1, .4, 0))}
def layer_type(r, lr):
    d = r / ROWS
    if lr.random() < .05: return 6
    if d < .25: return 1 if lr.random() < .8 else 2
    if d < .5: return 2 if lr.random() < .6 else (1 if lr.random() < .5 else 3)
    if d < .75: return 3 if lr.random() < .45 else (2 if lr.random() < .6 else 4)
    return 5 if lr.random() < .35 else (3 if lr.random() < .6 else 4)
lanes = []
for i in range(NL_):
    lr = random.Random(seed * 100 + i * 7 + 1)
    grid = [[layer_type(r, lr) for c in range(COLS)] for r in range(ROWS)]
    hp = [[TYPES[grid[r][c]][1] for c in range(COLS)] for r in range(ROWS)]
    lanes.append(dict(x0=GAP + i * (LW + GAP), grid=grid, hp=hp, k=i, bx=LW / 2 + lr.uniform(-40, 40), by=-60.0, vx=lr.uniform(-250, 250), vy=0.0,
                      fin=None, cam=0.0, flash={}, last=-1, speedboost=0))
GROUND = 0.0  # world y of first row (lane-local)
events = []; frames = []; t = 0.0; finished = []; feed = []
def explode(L, r0, c0, t):
    for r in range(r0 - 1, r0 + 3):
        for c in range(c0 - 2, c0 + 3):
            if 0 <= r < ROWS and 0 <= c < COLS and L['grid'][r][c]:
                L['grid'][r][c] = 0; L['flash'][(r, c)] = t
    events.append((t, 'click', 30, 1.0)); events.append((t, 'chime', 48, .5)); feed.append((t, 'BOMBE!', L['k']))
while t < 80:
    for _ in range(SUB):
        t += DT
        for L in lanes:
            if L['fin'] is not None: continue
            L['vy'] += G * DT
            L['bx'] += L['vx'] * DT; L['by'] += L['vy'] * DT
            if L['bx'] < BR: L['bx'] = BR; L['vx'] = abs(L['vx'])
            if L['bx'] > LW - BR: L['bx'] = LW - BR; L['vx'] = -abs(L['vx'])
            # grid collision
            c_lo, c_hi = int((L['bx'] - BR) // CS), int((L['bx'] + BR) // CS)
            r_lo, r_hi = int((L['by'] - BR) // CS), int((L['by'] + BR) // CS)
            best = None
            for r in range(max(0, r_lo), min(ROWS, r_hi + 1)):
                for c in range(max(0, c_lo), min(COLS, c_hi + 1)):
                    if not L['grid'][r][c]: continue
                    x0, y0 = c * CS, r * CS
                    px, py = max(x0, min(L['bx'], x0 + CS)), max(y0, min(L['by'], y0 + CS))
                    dx, dy = L['bx'] - px, L['by'] - py; d = math.hypot(dx, dy)
                    if d < BR and (best is None or d < best[0]): best = (d, r, c, dx, dy)
            if best:
                d, r, c, dx, dy = best
                typ = L['grid'][r][c]
                if d == 0: dx, dy, d = 0, -1, 1e-6
                nx, ny = dx / d, dy / d
                L['bx'] += nx * (BR - d); L['by'] += ny * (BR - d)
                vn = L['vx'] * nx + L['vy'] * ny
                if vn < 0:
                    imp = -vn
                    L['hp'][r][c] -= 1; L['flash'][(r, c)] = t
                    if L['hp'][r][c] <= 0:
                        L['grid'][r][c] = 0
                        if typ == 6: explode(L, r, c, t)
                        events.append((t, 'click', 40 + 6 * typ, .35))
                        L['vx'] *= .8; L['vy'] *= .55
                        continue
                    else:
                        events.append((t, 'pluck', 60 + PENTA[typ % 5] + 3 * L['k'], .18))
                    e = .82
                    L['vx'] -= (1 + e) * vn * nx; L['vy'] -= (1 + e) * vn * ny
                    if ny < -.5: L['vy'] = min(L['vy'], -620 - rng.uniform(0, 120))   # always bounce back up with energy
                    L['vx'] += rng.uniform(-120, 120)
            sp = math.hypot(L['vx'], L['vy'])
            if sp > 1500: L['vx'] *= 1500 / sp; L['vy'] *= 1500 / sp
            if L['by'] > ROWS * CS + 40:
                L['fin'] = t; finished.append(L); events.append((t, 'chime', [84, 79, 76, 72][min(3, len(finished) - 1)], .35))
                feed.append((t, f'{len(finished)}. PLATZ!', L['k']))
    for L in lanes:
        target = min(max(L['by'] - VIEW_H * .38, -80), ROWS * CS + 200 - VIEW_H)
        L['cam'] += (target - L['cam']) * .15
    frames.append(dict(t=t, lanes=[(L['bx'], L['by'], L['cam'], L['fin']) for L in lanes], grids=None))
    if len(finished) >= 3 and t > finished[2]['fin'] + 1.2 or len(finished) == NL_: break
    # store grid snapshots cheaply: only changed cells tracked via flash; we keep a copy every frame
    frames[-1]['grids'] = [[row[:] for row in L['grid']] for L in lanes]
    frames[-1]['hps'] = [[row[:] for row in L['hp']] for L in lanes]
if frames[-1]['grids'] is None:
    frames[-1]['grids'] = [[row[:] for row in L['grid']] for L in lanes]; frames[-1]['hps'] = [[row[:] for row in L['hp']] for L in lanes]
if SEARCH:
    print(seed, ROWS, [round(L['fin'], 1) for L in finished], [codes[L['k']] for L in finished], [round(L['by'] / CS) for L in lanes]); sys.exit()
END = 4.0; n_total = len(frames) + int(END * FPS)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
enc = None if stills else Encoder(out); want = set(int(s * FPS) for s in stills) if stills else None
rank_final = [L['k'] for L in finished]
for fi in range(n_total):
    fr = frames[min(fi, len(frames) - 1)]; t = fi / FPS
    if want is not None and fi not in want: continue
    background(ctx, (.12, .14, .22), (.03, .03, .06))
    for i, L in enumerate(lanes):
        bx, by, cam, fin = fr['lanes'][i]; grid = fr['grids'][i]; hps = fr['hps'][i]; x0 = L['x0']
        ctx.save(); ctx.rectangle(x0, VIEW_TOP, LW, VIEW_H); ctx.clip()
        # sky / tunnel background
        ctx.set_source_rgb(.08, .06, .05); ctx.rectangle(x0, VIEW_TOP, LW, VIEW_H); ctx.fill()
        sky_y = VIEW_TOP - cam
        if sky_y > VIEW_TOP: ctx.set_source_rgb(.35, .6, .95); ctx.rectangle(x0, VIEW_TOP, LW, sky_y - VIEW_TOP); ctx.fill()
        r0 = max(0, int(cam // CS) - 1); r1 = min(ROWS, int((cam + VIEW_H) // CS) + 2)
        for r in range(r0, r1):
            for c in range(COLS):
                typ = grid[r][c]
                if not typ: continue
                X = x0 + c * CS; Y = VIEW_TOP + r * CS - cam
                name, mhp, col = TYPES[typ]
                ft = L['flash'].get((r, c), -9)
                ctx.set_source_rgb(*col); ctx.rectangle(X, Y, CS, CS); ctx.fill()
                # texture
                ctx.set_source_rgba(0, 0, 0, .18); ctx.rectangle(X + CS * .1, Y + CS * .55, CS * .3, CS * .25); ctx.rectangle(X + CS * .55, Y + CS * .15, CS * .3, CS * .25); ctx.fill()
                if typ in (3, 4, 5):
                    ctx.set_source_rgb(*({3: (.8, .55, .4), 4: (1, .9, .3), 5: (.7, 1, 1)}[typ]))
                    for (ox, oy) in ((.2, .2), (.6, .55), (.35, .7)): ctx.rectangle(X + CS * ox, Y + CS * oy, CS * .16, CS * .16)
                    ctx.fill()
                if typ == 6:
                    ctx.set_source_rgb(.05, .05, .05); ctx.arc(X + CS / 2, Y + CS * .58, CS * .3, 0, 6.29); ctx.fill()
                    ctx.set_source_rgb(1, .6, .1); ctx.set_line_width(3); ctx.move_to(X + CS * .6, Y + CS * .3); ctx.line_to(X + CS * .75, Y + CS * .15); ctx.stroke()
                    ctx.set_source_rgba(1, .9, .3, .6 + .4 * math.sin(fr['t'] * 12)); ctx.arc(X + CS * .77, Y + CS * .13, CS * .1, 0, 6.29); ctx.fill()
                dmg = 1 - hps[r][c] / mhp
                if dmg > 0:
                    ctx.set_source_rgba(0, 0, 0, .5); ctx.set_line_width(3)
                    ctx.move_to(X + CS * .2, Y + CS * .2); ctx.line_to(X + CS * .5, Y + CS * .5); ctx.line_to(X + CS * .35, Y + CS * .85)
                    if dmg > .5: ctx.move_to(X + CS * .8, Y + CS * .15); ctx.line_to(X + CS * .5, Y + CS * .5); ctx.line_to(X + CS * .85, Y + CS * .75)
                    ctx.stroke()
                ctx.set_source_rgba(0, 0, 0, .3); ctx.set_line_width(1.5); ctx.rectangle(X, Y, CS, CS); ctx.stroke()
                if fr['t'] - ft < .12: ctx.set_source_rgba(1, 1, 1, .5); ctx.rectangle(X, Y, CS, CS); ctx.fill()
        # broken-block debris flashes for removed blocks
        for (r, c), ft in L['flash'].items():
            age = fr['t'] - ft
            if 0 <= age < .5 and not grid[r][c]:
                X = x0 + c * CS + CS / 2; Y = VIEW_TOP + r * CS - cam + CS / 2
                for j in range(6):
                    a = j * 1.05 + r; ctx.set_source_rgba(.8, .7, .5, 1 - age * 2); ctx.rectangle(X + math.cos(a) * 160 * age, Y + math.sin(a) * 160 * age + 300 * age * age, 8, 8); ctx.fill()
        # bedrock / finish
        fy = VIEW_TOP + ROWS * CS - cam
        if fy < VIEW_TOP + VIEW_H:
            ctx.set_source_rgb(.2, .9, .4); ctx.rectangle(x0, fy + 40, LW, 30); ctx.fill()
            text(ctx, 'ZIEL', x0 + LW / 2, fy + 120, 50)
        if fin is None or fr['t'] - fin < 1.5:
            flag(ctx, x0 + bx, VIEW_TOP + by - cam, BR + 5, codes[i])
        ctx.restore()
        ctx.set_source_rgb(*tcol(codes[i])); ctx.set_line_width(5); ctx.rectangle(x0, VIEW_TOP, LW, VIEW_H); ctx.stroke()
        # lane header
        flag(ctx, x0 + LW / 2, 300, 40, codes[i])
        depth = min(ROWS, max(0, by / CS)) if fin is None else ROWS
        text(ctx, f'{depth * 2:.0f} m', x0 + LW / 2, 385, 34, col=(1, .85, .3))
        fit_text(ctx, tname(codes[i]), x0 + LW / 2, VIEW_TOP + VIEW_H + 50, 34, LW, col=tcol(codes[i]))
        if fin is not None:
            place = [L2['k'] for L2 in finished].index(i) + 1 if i in [L2['k'] for L2 in finished] else None
            if place: 
                ctx.set_source_rgba(0, 0, 0, .55); ctx.rectangle(x0, VIEW_TOP + VIEW_H / 2 - 80, LW, 120); ctx.fill()
                text(ctx, f'{place}.', x0 + LW / 2, VIEW_TOP + VIEW_H / 2 + 20, 100, col=(1, .85, .3))
    fit_text(ctx, 'WER GRÄBT SICH ZUERST', W / 2, 110, 80, 1000)
    fit_text(ctx, f'{ROWS * 2} METER TIEF?', W / 2, 205, 80, 1000, col=(1, .85, .3))
    recent = [f for f in feed if f[0] <= fr['t'] and fr['t'] - f[0] < 1.2]
    for (ft, txt, kk) in recent:
        x0 = lanes[kk]['x0']; a = 1 - (fr['t'] - ft) / 1.2
        fit_text(ctx, txt, x0 + LW / 2, VIEW_TOP + 120 + 40 * (1 - a), 46, LW - 10, col=tcol(codes[kk]), alpha=a)
    if t < 2.5:
        a = 1 if t < 2 else 1 - (t - 2) / .5
        ctx.set_source_rgba(0, 0, 0, .65 * a); ctx.rectangle(0, 1450, W, 140); ctx.fill()
        fit_text(ctx, 'DEIN TIPP? SCHREIB ES IN DIE KOMMENTARE', W / 2, 1540, 52, 1000, col=(1, .85, .3), alpha=a)
    if fi >= len(frames):
        p = ease((fi - len(frames)) / FPS / .5)
        ctx.set_source_rgba(0, 0, 0, .75 * p); ctx.paint()
        text(ctx, 'SIEGEREHRUNG', W / 2, 560, 90, col=(1, .85, .3), alpha=p)
        for place, (dx, hgt, sz) in enumerate(((0, 420, 120), (-330, 300, 95), (330, 230, 85))):
            if place >= len(rank_final): break
            k = rank_final[place]; x = W / 2 + dx; base = 1500
            ctx.set_source_rgba(*tcol(codes[k]), .9 * p); ctx.rectangle(x - 140, base - hgt * p, 280, hgt * p); ctx.fill()
            text(ctx, str(place + 1), x, base - hgt * p + 110, 100, alpha=p)
            flag(ctx, x, base - hgt * p - sz - 20, sz * p + 1, codes[k])
            fit_text(ctx, tname(codes[k]), x, base + 70, 46, 300, alpha=p)
        text(ctx, 'Wie tief soll es nächstes Mal gehen?', W / 2, 1700, 40, face='DM Sans', alpha=p, outline=False)
    if enc: enc.write(surf)
    else: surf.write_to_png(f'/tmp/dig_{t:05.1f}.png')
if enc:
    enc.close()
    for i, m in enumerate((72, 76, 79, 84)): events.append((len(frames) / FPS + .3 + i * .12, 'chime', m, .3))
    synth(events, n_total / FPS, out + '.wav'); print('ranking', [codes[k] for k in rank_final], [round(L['fin'], 1) for L in finished])
