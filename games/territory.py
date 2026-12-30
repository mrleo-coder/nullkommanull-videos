"""REVIERKAMPF: 4 country balls conquer tiles. python3 territory.py SEED out.mp4 DE,FR,IT,ES [--stills t,t]"""
import sys, math, random, numpy as np, cairocffi as cairo
from common import *
seed, out, codes = int(sys.argv[1]), sys.argv[2], sys.argv[3].split(',')
stills = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 else None
N = 30; BOX = 1000; X0 = (W - BOX) / 2; Y0 = 520; CELL = BOX / N
R = 19; SPEED = 820; SUB = 6; DUR = 40.0; END = 4.0
rng = random.Random(seed)
grid = np.zeros((N, N), dtype=np.int8)
grid[:N//2, :N//2] = 0; grid[:N//2, N//2:] = 1; grid[N//2:, :N//2] = 2; grid[N//2:, N//2:] = 3   # [row y, col x]
starts = [(.25, .25), (.75, .25), (.25, .75), (.75, .75)]
balls = []
for k, (fx, fy) in enumerate(starts):
    for j in range(2):
        a = rng.uniform(0, 2 * math.pi)
        balls.append([X0 + BOX * (fx + (j - .5) * .12), Y0 + BOX * fy, SPEED * math.cos(a), SPEED * math.sin(a), k])
POW_TIMES = [6 + i * 5.5 + rng.uniform(-1, 1) for i in range(6)]
powerups = []   # dict(t0, x, y, kind, taken)
banners = []    # (t, text, team)
# twist events: at random times one team gets a speed boost for 3s
twists = []
flash = np.zeros((N, N))
events = []; last_snd = [-1] * 4
def cell_of(x, y): return int((y - Y0) // CELL), int((x - X0) // CELL)
frames_total = int((DUR + END) * FPS)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
enc = None if stills else Encoder(out)
want = set(int(s * FPS) for s in stills) if stills else None
cols = [tcol(c) for c in codes]
history = []
for fi in range(frames_total):
    t = fi / FPS
    if t < DUR:
        dt = 1 / FPS / SUB
        for pt in POW_TIMES:
            if pt <= t < pt + 1 / FPS:
                kind = 'bomb' if len(powerups) % 2 == 0 else 'ball'
                powerups.append({'t0': t, 'x': X0 + CELL * rng.randrange(4, N - 4) + CELL / 2, 'y': Y0 + CELL * rng.randrange(4, N - 4) + CELL / 2, 'kind': kind, 'taken': None})
        for _ in range(SUB):
            for b in list(balls):
                k = b[4]
                sp = math.hypot(b[2], b[3]); b[2] *= SPEED / sp; b[3] *= SPEED / sp
                for pu in powerups:
                    if not pu['taken'] and math.hypot(b[0] - pu['x'], b[1] - pu['y']) < R + 34:
                        pu['taken'] = t
                        r0, c0 = cell_of(pu['x'], pu['y'])
                        if pu['kind'] == 'bomb':
                            for rr in range(r0 - 3, r0 + 4):
                                for cc in range(c0 - 3, c0 + 4):
                                    if 0 <= rr < N and 0 <= cc < N and (rr - r0) ** 2 + (cc - c0) ** 2 <= 10:
                                        grid[rr, cc] = k; flash[rr, cc] = 1.0
                            banners.append((t, f'BOMBE FÜR {tname(codes[k])}!', k)); events.append((t, 'click', 40, 1.0)); events.append((t, 'chime', 52, .4))
                        else:
                            a = rng.uniform(0, 6.28); balls.append([pu['x'], pu['y'], SPEED * math.cos(a), SPEED * math.sin(a), k])
                            banners.append((t, f'+1 BALL FÜR {tname(codes[k])}!', k)); events.append((t, 'chime', 88, .3))
                nx, ny = b[0] + b[2] * dt, b[1] + b[3] * dt
                # walls
                if nx - R < X0 or nx + R > X0 + BOX: b[2] = -b[2]; nx = b[0]
                if ny - R < Y0 or ny + R > Y0 + BOX: b[3] = -b[3]; ny = b[1]
                hit = False
                for sx, sy, axis in ((math.copysign(R, b[2]), 0, 0), (0, math.copysign(R, b[3]), 1)):
                    r_, c_ = cell_of(nx + sx, ny + sy)
                    if 0 <= r_ < N and 0 <= c_ < N and grid[r_, c_] != k:
                        grid[r_, c_] = k; flash[r_, c_] = 1.0
                        if axis == 0: b[2] = -b[2]; nx = b[0]
                        else: b[3] = -b[3]; ny = b[1]
                        hit = True
                        if t - last_snd[k] > .07:
                            last_snd[k] = t
                            cnt = int((grid == k).sum())
                            events.append((t, 'blip' if k % 2 else 'pluck', 60 + [0, 4, 7, 12][k] + PENTA[cnt % 5], .25))
                b[0], b[1] = nx, ny
                if not hit: b[2] += rng.uniform(-3, 3); b[3] += rng.uniform(-3, 3)
    counts = [int((grid == k).sum()) for k in range(4)]
    history.append(counts)
    flash *= 0.82
    if want is not None and fi not in want: continue
    background(ctx)
    # board
    img = np.zeros((N, N, 3))
    for k in range(4): img[grid == k] = cols[k]
    img = img * .78 + flash[..., None] * .5
    img = np.clip(img, 0, 1)
    for r_ in range(N):
        for c_ in range(N):
            ctx.set_source_rgb(*img[r_, c_]); ctx.rectangle(X0 + c_ * CELL, Y0 + r_ * CELL, CELL + .6, CELL + .6); ctx.fill()
    ctx.set_source_rgba(0, 0, 0, .18); ctx.set_line_width(1)
    for i in range(N + 1):
        ctx.move_to(X0 + i * CELL, Y0); ctx.line_to(X0 + i * CELL, Y0 + BOX); ctx.move_to(X0, Y0 + i * CELL); ctx.line_to(X0 + BOX, Y0 + i * CELL)
    ctx.stroke()
    ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(6); ctx.rectangle(X0 - 3, Y0 - 3, BOX + 6, BOX + 6); ctx.stroke()
    for pu in powerups:
        if pu['taken'] and t - pu['taken'] > .5: continue
        a = 1 if not pu['taken'] else 1 - (t - pu['taken']) / .5
        pulse = 1 + .12 * math.sin(t * 8)
        rr = 34 * pulse * (1 + (1 - a) * 2)
        ctx.set_source_rgba(1, 1, 1, .25 * a); ctx.arc(pu['x'], pu['y'], rr + 10, 0, 6.29); ctx.fill()
        ctx.set_source_rgba(.1, .1, .12, a); ctx.arc(pu['x'], pu['y'], rr, 0, 6.29); ctx.fill()
        ctx.set_source_rgba(1, .85, .3, a); ctx.set_line_width(5); ctx.arc(pu['x'], pu['y'], rr, 0, 6.29); ctx.stroke()
        text(ctx, 'B' if pu['kind'] == 'bomb' else '+1', pu['x'], pu['y'] + 14, 40, col=(1, .85, .3), alpha=a)
    for b in balls:
        k = b[4]
        ctx.set_source_rgba(0, 0, 0, .35); ctx.arc(b[0] + 3, b[1] + 5, R + 3, 0, 6.29); ctx.fill()
        flag(ctx, b[0], b[1], R + 3, codes[k])
    # header
    fit_text(ctx, 'WELCHES LAND EROBERT', W / 2, 135, 84, 980)
    fit_text(ctx, 'DIE MEISTE FLÄCHE?', W / 2, 235, 84, 980, col=(1, .84, .3))
    # live bars
    tot = N * N; order = sorted(range(4), key=lambda k: -counts[k])
    for i, k in enumerate(range(4)):
        y = 300 + i * 52; pct = counts[k] / tot
        flag(ctx, 90, y + 18, 18, codes[k])
        ctx.set_source_rgba(1, 1, 1, .1); ctx.rectangle(125, y, 760, 36); ctx.fill()
        ctx.set_source_rgb(*cols[k]); ctx.rectangle(125, y, 760 * min(1, pct / .6), 36); ctx.fill()
        text(ctx, f'{pct*100:.0f}%', 990, y + 31, 34, anchor='r')
        if k == order[0]: ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(4); ctx.rectangle(125, y, 760, 36); ctx.stroke()
    # twist banner
    for tt, txt, kk in banners:
        if tt <= t < tt + 2.2 and t < DUR:
            a = min(1, (t - tt) / .2) * min(1, (tt + 2.2 - t) / .3)
            ctx.set_source_rgba(0, 0, 0, .6 * a); ctx.rectangle(0, 1560, W, 130); ctx.fill()
            fit_text(ctx, txt, W / 2, 1648, 70, 980, col=cols[kk], alpha=a)
    if t < 2.5:
        a = 1 if t < 2 else 1 - (t - 2) / .5
        ctx.set_source_rgba(0, 0, 0, .55 * a); ctx.rectangle(0, 1600, W, 150); ctx.fill()
        fit_text(ctx, 'DEIN TIPP? SCHREIB ES IN DIE KOMMENTARE', W / 2, 1700, 52, 1000, col=(1, .85, .3), alpha=a)
    # countdown
    if t < DUR: text(ctx, f'{max(0, DUR - t):.0f}s', W / 2, 1640 if not any(tt <= t < tt + 2.2 for tt, _, _ in banners) and t >= 2.5 else 1820, 56, alpha=.85)
    if t >= DUR:
        p = ease((t - DUR) / .5); win = order[0]
        ctx.set_source_rgba(0, 0, 0, .65 * p); ctx.paint()
        flag(ctx, W / 2, 820, 140 * p + 1, codes[win])
        fit_text(ctx, f'{tname(codes[win])}', W / 2, 1110, 140, 1000, col=cols[win], alpha=p)
        text(ctx, f'GEWINNT MIT {counts[win]/tot*100:.0f}%', W / 2, 1230, 80, alpha=p)
        text(ctx, 'Welches Land soll als Nächstes antreten?', W / 2, 1360, 40, face='DM Sans', alpha=p, outline=False)
    if enc: enc.write(surf)
    else: surf.write_to_png(f'/tmp/terr_{t:05.1f}.png')
if enc:
    enc.close()
    win = max(range(4), key=lambda k: history[-1][k])
    for i, m in enumerate((72, 76, 79, 84)): events.append((DUR + .3 + i * .12, 'chime', m, .3))
    synth(events, DUR + END, out + '.wav')
    print('final', history[-1], 'winner', codes[win])
