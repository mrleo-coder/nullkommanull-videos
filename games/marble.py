"""MURMELRENNEN: country marbles race down an obstacle course. python3 marble.py SEED out.mp4 CODES [--stills t,t] | --search"""
import sys, math, random, cairocffi as cairo
from common import *
seed = int(sys.argv[1]); out = sys.argv[2]; codes = sys.argv[3].split(',')
stills = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 and sys.argv[4] == '--stills' else None
SEARCH = '--search' in sys.argv
rng = random.Random(seed)
L, Rw = 40, 1040; R = 25; G = 1500; SUB = 8; DT = 1 / FPS / SUB
pegs = []; segs = []; spinners = []; zones = []
y = 350
def seg(x1, y1, x2, y2): segs.append((x1, y1, x2, y2))
# start funnel
seg(L, y + 150, 470, y + 420); seg(Rw, y + 150, 610, y + 420); y += 520
layout = ['pegs', 'zig', 'spin', 'bounce', 'pegs', 'funnel']
lrng = random.Random(seed * 31 + 7)
lrng.shuffle(layout[1:-1])
for zi, z in enumerate(layout):
    hue = zi / len(layout); y0 = y
    if z == 'pegs':
        rows = 8
        for r_ in range(rows):
            off = 55 if r_ % 2 else 0
            for c_ in range(9):
                x = L + 70 + off + c_ * 112
                if x < Rw - 40: pegs.append((x, y + 60 + r_ * 92, 13, hue))
        y += 60 + rows * 92 + 40
    elif z == 'zig':
        for i in range(5):
            if i % 2 == 0: seg(L, y, Rw - 190, y + 170)
            else: seg(Rw, y, L + 190, y + 170)
            y += 260
        y += 60
    elif z == 'spin':
        for i in range(3):
            spinners.append((W / 2 + (-230 if i == 1 else 230) * (i != 0) * (1 if i == 2 else 1) * (-1 if i == 1 else 1) if i else W / 2, y + 140, 200, (1.6 + lrng.random()) * (1 if i % 2 else -1), hue))
            pegs.append((spinners[-1][0], spinners[-1][1], 16, hue))
            y += 330
        y += 40
    elif z == 'bounce':
        for i in range(7):
            pegs.append((lrng.uniform(L + 120, Rw - 120), y + 80 + i * 150, 42, hue))
        y += 80 + 7 * 150
    elif z == 'funnel':
        seg(L, y, 480, y + 300); seg(Rw, y, 600, y + 300); y += 380
    zones.append((y0, y, z, hue))
FINISH = y + 60
WORLD_H = FINISH + 500
# spatial buckets
B = 250
def bkey(yy): return int(yy // B)
peg_b = {}
for p in pegs:
    for k in range(bkey(p[1] - p[2] - R), bkey(p[1] + p[2] + R) + 1): peg_b.setdefault(k, []).append(p)
seg_b = {}
for s_ in segs:
    for k in range(bkey(min(s_[1], s_[3]) - R), bkey(max(s_[1], s_[3]) + R) + 1): seg_b.setdefault(k, []).append(s_)
balls = []
order = list(range(len(codes))); rng.shuffle(order)
for i, k in enumerate(order):
    balls.append({'x': 140 + i * (800 / max(1, len(codes) - 1)), 'y': 250 + rng.uniform(-20, 20), 'vx': rng.uniform(-60, 60), 'vy': 0, 'k': k, 'fin': None, 'last': -1})
def collide_seg(b, x1, y1, x2, y2, vx_s=0, vy_s=0, e=.45):
    dx, dy = x2 - x1, y2 - y1; l2 = dx * dx + dy * dy
    u = max(0, min(1, ((b['x'] - x1) * dx + (b['y'] - y1) * dy) / l2))
    px, py = x1 + u * dx, y1 + u * dy
    ex, ey = b['x'] - px, b['y'] - py; d = math.hypot(ex, ey)
    if 0 < d < R:
        nx, ny = ex / d, ey / d
        b['x'] += nx * (R - d); b['y'] += ny * (R - d)
        rvx, rvy = b['vx'] - vx_s, b['vy'] - vy_s
        vn = rvx * nx + rvy * ny
        if vn < 0:
            tx, ty = -ny, nx; vt = rvx * tx + rvy * ty
            vn2 = -vn * e; vt *= .995
            b['vx'] = vx_s + vn2 * nx + vt * tx; b['vy'] = vy_s + vn2 * ny + vt * ty
            return -vn
    return 0
events = []; frames = []
t = 0.0; finished = []
while t < 75:
    for _ in range(SUB):
        t += DT
        for b in balls:
            if b['fin'] is not None:
                b['vy'] += G * DT; b['vx'] *= .99
                b['x'] += b['vx'] * DT; b['y'] = min(b['y'] + b['vy'] * DT, FINISH + 300 - (finished.index(b) % 4) * 0)
                continue
            b['vy'] += G * DT
            sp = math.hypot(b['vx'], b['vy'])
            if sp > 1300: b['vx'] *= 1300 / sp; b['vy'] *= 1300 / sp
            b['x'] += b['vx'] * DT; b['y'] += b['vy'] * DT
            if b['x'] < L + R: b['x'] = L + R; b['vx'] = abs(b['vx']) * .6
            if b['x'] > Rw - R: b['x'] = Rw - R; b['vx'] = -abs(b['vx']) * .6
            kb = bkey(b['y'])
            for (px, py, pr, hue) in peg_b.get(kb, ()):
                ex, ey = b['x'] - px, b['y'] - py; d = math.hypot(ex, ey)
                if 0 < d < R + pr:
                    nx, ny = ex / d, ey / d; b['x'] = px + nx * (R + pr); b['y'] = py + ny * (R + pr)
                    vn = b['vx'] * nx + b['vy'] * ny
                    if vn < 0:
                        e = .95 if pr > 30 else .55
                        b['vx'] -= (1 + e) * vn * nx; b['vy'] -= (1 + e) * vn * ny
                        b['vx'] += rng.uniform(-15, 15)
                        if -vn > 120 and t - b['last'] > .09:
                            b['last'] = t; events.append((t, 'pluck', 64 + PENTA[int(hue * 20) % 5] + 12 * (pr > 30), min(.35, -vn / 2500)))
            for s_ in seg_b.get(kb, ()):
                hit = collide_seg(b, *s_)
                if hit > 250 and t - b['last'] > .1: b['last'] = t; events.append((t, 'click', 50, min(.4, hit / 2500)))
            for (sx, sy, sl, sw, hue) in spinners:
                if abs(b['y'] - sy) < sl + R and abs(b['x'] - sx) < sl + R:
                    a = sw * t
                    for a2 in (a, a + math.pi / 2):
                        cx, cy = math.cos(a2) * sl, math.sin(a2) * sl
                        # surface velocity at contact approx: omega x r at ball position
                        rx, ry = b['x'] - sx, b['y'] - sy
                        hit = collide_seg(b, sx - cx, sy - cy, sx + cx, sy + cy, -sw * ry, sw * rx, .5)
                        if hit > 200 and t - b['last'] > .1: b['last'] = t; events.append((t, 'blip', 72 + PENTA[int(hue * 20) % 5], .12))
            if b['y'] > FINISH:
                b['fin'] = t; finished.append(b); events.append((t, 'chime', [84, 79, 76, 72, 72, 72, 72, 72][min(7, len(finished) - 1)], .3 if len(finished) <= 3 else .12))
        # ball-ball
        for i in range(len(balls)):
            for j in range(i + 1, len(balls)):
                a, c = balls[i], balls[j]
                dx, dy = c['x'] - a['x'], c['y'] - a['y']; d = math.hypot(dx, dy)
                if 0 < d < 2 * R:
                    nx, ny = dx / d, dy / d; ov = (2 * R - d) / 2
                    a['x'] -= nx * ov; a['y'] -= ny * ov; c['x'] += nx * ov; c['y'] += ny * ov
                    rel = (a['vx'] - c['vx']) * nx + (a['vy'] - c['vy']) * ny
                    if rel > 0:
                        imp = rel * .9; a['vx'] -= imp * nx; a['vy'] -= imp * ny; c['vx'] += imp * nx; c['vy'] += imp * ny
    frames.append([(b['x'], b['y'], b['k'], b['fin']) for b in balls])
    if len(finished) == len(balls) or (len(finished) >= 3 and t > finished[2]['fin'] + 2.0):
        break
done_t = t
if SEARCH:
    print(seed, round(finished[0]['fin'], 1), round(done_t, 1), [codes[b['k']] for b in finished][:3]); sys.exit()
rank_final = [b['k'] for b in finished]
# ---------- render ----------
END = 4.5
n_total = len(frames) + int(END * FPS)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
enc = None if stills else Encoder(out)
want = set(int(s * FPS) for s in stills) if stills else None
cam = 0.0
VIEW_TOP = 330   # screen y where world view starts
rng2 = random.Random(5)
stars = [(rng2.random() * W, rng2.random() * WORLD_H, rng2.uniform(.5, 2)) for _ in range(500)]
trails = {k: [] for k in range(len(codes))}
for fi in range(n_total):
    st = frames[min(fi, len(frames) - 1)]; t = fi / FPS
    running = [s for s in st if s[3] is None]
    ys = sorted((s[1] for s in running), reverse=True)[:3]
    lead_y = sum(ys) / len(ys) if ys else FINISH
    target = min(max(lead_y - 800, 0), FINISH + 300 - (H - VIEW_TOP))
    cam += (target - cam) * (.12 if fi else 1)
    for s in st:
        trails[s[2]].append((s[0], s[1])); trails[s[2]] = trails[s[2]][-8:]
    if want is not None and fi not in want: continue
    background(ctx)
    ctx.save(); ctx.translate(0, VIEW_TOP - cam)
    ctx.rectangle(0, cam, W, H); ctx.clip()
    for (sx, sy, sr) in stars:
        if cam - 20 < sy < cam + H: ctx.set_source_rgba(1, 1, 1, .25); ctx.arc(sx, sy, sr, 0, 6.29); ctx.fill()
    for (y0, y1, z, hue) in zones:
        if y1 < cam or y0 > cam + H: continue
        ctx.set_source_rgba(*rgb(hue), .05); ctx.rectangle(L, y0, Rw - L, y1 - y0); ctx.fill()
    # walls
    for xw in (L, Rw):
        for lw, al in ((18, .12), (6, 1)):
            ctx.set_source_rgba(.6, .7, 1, al); ctx.set_line_width(lw); ctx.move_to(xw, cam - 50); ctx.line_to(xw, cam + H + 50); ctx.stroke()
    for (x1, y1, x2, y2) in segs:
        if max(y1, y2) < cam - 50 or min(y1, y2) > cam + H: continue
        for lw, al in ((22, .15), (9, 1)):
            ctx.set_source_rgba(1, .45, .8, al); ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.move_to(x1, y1); ctx.line_to(x2, y2); ctx.stroke()
    for (px, py, pr, hue) in pegs:
        if py < cam - 60 or py > cam + H + 60: continue
        c = rgb(hue)
        ctx.set_source_rgba(*c, .25); ctx.arc(px, py, pr + 8, 0, 6.29); ctx.fill()
        ctx.set_source_rgb(*c); ctx.arc(px, py, pr, 0, 6.29); ctx.fill()
    tt = min(fi, len(frames) - 1) / FPS
    for (sx, sy, sl, sw, hue) in spinners:
        if sy < cam - 300 or sy > cam + H + 300: continue
        a = sw * tt
        for a2 in (a, a + math.pi / 2):
            cx, cy = math.cos(a2) * sl, math.sin(a2) * sl
            for lw, al in ((24, .18), (10, 1)):
                ctx.set_source_rgba(.3, 1, .9, al); ctx.set_line_width(lw); ctx.move_to(sx - cx, sy - cy); ctx.line_to(sx + cx, sy + cy); ctx.stroke()
    # finish line
    for i in range(20):
        ctx.set_source_rgb(*((1, 1, 1) if i % 2 == 0 else (0, 0, 0))); ctx.rectangle(L + i * (Rw - L) / 20, FINISH, (Rw - L) / 20, 24); ctx.fill()
        ctx.set_source_rgb(*((0, 0, 0) if i % 2 == 0 else (1, 1, 1))); ctx.rectangle(L + i * (Rw - L) / 20, FINISH + 24, (Rw - L) / 20, 24); ctx.fill()
    text(ctx, 'ZIEL', W / 2, FINISH - 30, 70)
    for s in st:
        tr = trails[s[2]]; c = tcol(codes[s[2]])
        for i, (x, y) in enumerate(tr[:-1]):
            ctx.set_source_rgba(*c, .05 + .3 * i / len(tr)); ctx.arc(x, y, R * (.4 + .6 * i / len(tr)), 0, 6.29); ctx.fill()
    for s in st:
        flag(ctx, s[0], s[1], R, codes[s[2]])
    ctx.restore()
    # header + live ranking
    ctx.set_source_rgba(0, 0, 0, .55); ctx.rectangle(0, 0, W, VIEW_TOP); ctx.fill()
    fit_text(ctx, 'MURMELRENNEN: WER GEWINNT?', W / 2, 110, 76, 1000)
    fin_now = sorted([s for s in st if s[3] is not None], key=lambda s: s[3])
    run_now = sorted([s for s in st if s[3] is None], key=lambda s: -s[1])
    ranking = fin_now + run_now
    n = len(codes); sp = 1000 / n
    for i, s in enumerate(ranking):
        x = 40 + sp * (i + .5)
        text(ctx, f'{i+1}.', x, 185, 30, col=(1, .85, .3) if i < 3 else (1, 1, 1))
        flag(ctx, x, 245, 34, codes[s[2]])
        if s[3] is not None:
            ctx.set_source_rgba(.2, 1, .4, 1); ctx.set_line_width(5); ctx.arc(x, 245, 40, 0, 6.29); ctx.stroke()
    # progress bar
    prog = min(1, lead_y / FINISH)
    ctx.set_source_rgba(1, 1, 1, .15); ctx.rectangle(40, 305, 1000, 10); ctx.fill()
    ctx.set_source_rgb(1, .85, .3); ctx.rectangle(40, 305, 1000 * prog, 10); ctx.fill()
    if t < 2.6:
        a = 1 if t < 2 else 1 - (t - 2) / .6
        ctx.set_source_rgba(0, 0, 0, .6 * a); ctx.rectangle(0, 1640, W, 140); ctx.fill()
        fit_text(ctx, 'DEIN TIPP? SCHREIB ES IN DIE KOMMENTARE', W / 2, 1735, 52, 1000, col=(1, .85, .3), alpha=a)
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
        text(ctx, 'Welches Land soll nächstes Mal mitfahren?', W / 2, 1700, 40, face='DM Sans', alpha=p, outline=False)
    if enc: enc.write(surf)
    else: surf.write_to_png(f'/tmp/mar_{t:05.1f}.png')
if enc:
    enc.close()
    for i, m in enumerate((72, 76, 79, 84)): events.append((len(frames) / FPS + .3 + i * .12, 'chime', m, .3))
    synth(events, n_total / FPS, out + '.wav')
    print('done', round(done_t, 1), [codes[k] for k in rank_final])
