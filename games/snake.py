"""LÄNDER-SNAKE (retro pixel): 4 country snakes eat apples, last survivor wins. python3 snake.py SEED out.mp4 CODES [--stills t,t] | --search"""
import sys, math, random, collections, cairocffi as cairo
from common import *
seed, out, codes = int(sys.argv[1]), sys.argv[2], sys.argv[3].split(',')
stills = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 and sys.argv[4] == '--stills' else None
SEARCH = '--search' in sys.argv
rng = random.Random(seed)
GW, GH = 24, 32; CS = 42; X0 = (W - GW * CS) / 2; Y0 = 430
STEP = 0.11; MAXT = 48.0; APPLES = 7
DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]
starts = [((4, 4), 0), ((GW - 5, 4), 1), ((GW - 5, GH - 5), 2), ((4, GH - 5), 3)]
snakes = []
for i, c in enumerate(codes):
    (sx, sy), d = starts[i]
    dx, dy = DIRS[d]
    body = collections.deque([(sx - dx * j, sy - dy * j) for j in range(4)])
    snakes.append(dict(body=body, d=d, alive=True, grow=0, k=i, dead_t=None, greed=rng.uniform(.6, 1.0), risk=rng.uniform(.0, .12), score=0))
apples = set(); golden = None
def free_cells():
    occ = {p for s in snakes if s['alive'] for p in s['body']}
    return [(x, y) for x in range(GW) for y in range(GH) if (x, y) not in occ and (x, y) not in apples]
def spawn():
    fc = free_cells()
    if fc: apples.add(rng.choice(fc))
for _ in range(APPLES): spawn()
def blocked():
    return {p for s in snakes if s['alive'] for p in list(s['body'])[:-1]}
def bfs(start, goals, blk):
    q = collections.deque([start]); seen = {start: None}
    while q:
        p = q.popleft()
        if p in goals:
            while seen[p] != start and seen[p] is not None: p = seen[p]
            return p
        for dx, dy in DIRS:
            n = (p[0] + dx, p[1] + dy)
            if 0 <= n[0] < GW and 0 <= n[1] < GH and n not in blk and n not in seen: seen[n] = p; q.append(n)
    return None
def space(start, blk, limit=60):
    q = [start]; seen = {start}
    while q and len(seen) < limit:
        p = q.pop()
        for dx, dy in DIRS:
            n = (p[0] + dx, p[1] + dy)
            if 0 <= n[0] < GW and 0 <= n[1] < GH and n not in blk and n not in seen: seen.add(n); q.append(n)
    return len(seen)
states = []; events = []; t = 0.0; step = 0; feed = []
while t < MAXT:
    t += STEP; step += 1
    blk = blocked()
    heads = {}
    for s in snakes:
        if not s['alive']: continue
        h = s['body'][0]
        goals = set(apples) | ({golden[0]} if golden else set())
        nxt = bfs(h, goals, blk) if rng.random() < s['greed'] else None
        options = []
        for di, (dx, dy) in enumerate(DIRS):
            if di == (s['d'] + 2) % 4: continue
            n = (h[0] + dx, h[1] + dy)
            ok = 0 <= n[0] < GW and 0 <= n[1] < GH and n not in blk
            options.append((di, n, ok))
        choice = None
        if nxt and rng.random() > s['risk']:
            for di, n, ok in options:
                if n == nxt and ok and space(n, blk | {h}) > len(s['body']): choice = (di, n)
        if not choice:
            good = [(space(n, blk | {h}), di, n) for di, n, ok in options if ok]
            if good:
                good.sort(reverse=True); _, di, n = good[0] if rng.random() < .85 or len(good) == 1 else good[1]; choice = (di, n)
            else:
                di, n, _ = options[0]; choice = (di, n)
        s['d'] = choice[0]; heads[s['k']] = choice[1]
    # move & collisions
    hc = collections.Counter(heads.values())
    for s in snakes:
        if not s['alive']: continue
        n = heads[s['k']]
        die = not (0 <= n[0] < GW and 0 <= n[1] < GH) or n in blk or hc[n] > 1
        if die:
            s['alive'] = False; s['dead_t'] = t
            for p in list(s['body'])[::2]: apples.add(p)
            events.append((t, 'click', 30, 1.0)); events.append((t, 'blip', 40, .4)); feed.append((t, f'{tname(codes[s["k"]])} RAUS!', s['k']))
            continue
        s['body'].appendleft(n)
        if n in apples:
            apples.discard(n); s['grow'] += 2; s['score'] += 1; events.append((t, 'blip', 72 + PENTA[s['score'] % 5] + 12 * (s['k'] % 2), .2))
            if len(apples) < APPLES: spawn()
        if golden and n == golden[0]:
            s['grow'] += 8; s['score'] += 5; events.append((t, 'chime', 88, .4)); feed.append((t, f'GOLDAPFEL FÜR {tname(codes[s["k"]])}!', s['k'])); golden = None
        if s['grow'] > 0: s['grow'] -= 1
        else: s['body'].pop()
    if golden is None and step % 90 == 45:
        fc = free_cells(); golden = (rng.choice(fc), t) if fc else None
    states.append(dict(t=t, snakes=[(list(s['body']), s['alive'], s['d']) for s in snakes], apples=list(apples), golden=golden[0] if golden else None))
    alive = [s for s in snakes if s['alive']]
    if len(alive) <= 1: break
alive = [s for s in snakes if s['alive']]
if alive: winner = max(alive, key=lambda s: len(s['body']))['k']
else: winner = max(snakes, key=lambda s: s['dead_t'])['k']
end_reason = 'last' if len(alive) == 1 else 'time'
if SEARCH:
    print(seed, round(t, 1), codes[winner], end_reason, [len(s['body']) for s in snakes]); sys.exit()
# render at FPS, interpolating by step
END = 4.0; dur = states[-1]['t']; n_total = int((dur + END) * FPS)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
enc = None if stills else Encoder(out); want = set(int(s * FPS) for s in stills) if stills else None
LCD_BG, LCD_DK = (.55, .68, .35), (.16, .22, .10)
PIX = 'Unifont'
def ptext(txt, x, y, size, col=LCD_DK, alpha=1, anchor='c'):
    return text(ctx, txt, x, y, size, col=col, alpha=alpha, face=PIX, anchor=anchor, outline=False)
for fi in range(n_total):
    t = fi / FPS
    si = min(len(states) - 1, int(t / STEP)); st = states[si]
    if want is not None and fi not in want: continue
    # device body
    ctx.set_source_rgb(.18, .19, .22); ctx.paint()
    ctx.set_source_rgb(.26, .27, .31); ctx.rectangle(20, 20, W - 40, H - 40); ctx.fill()
    ctx.set_source_rgb(*LCD_BG); ctx.rectangle(X0 - 14, Y0 - 14, GW * CS + 28, GH * CS + 28); ctx.fill()
    ctx.set_source_rgba(*LCD_DK, .07)
    for x in range(GW):
        for y in range(GH): ctx.rectangle(X0 + x * CS + 3, Y0 + y * CS + 3, CS - 6, CS - 6)
    ctx.fill()
    for (ax, ay) in st['apples']:
        ctx.set_source_rgb(.75, .12, .1); ctx.rectangle(X0 + ax * CS + 8, Y0 + ay * CS + 10, CS - 16, CS - 16); ctx.fill()
        ctx.set_source_rgb(*LCD_DK); ctx.rectangle(X0 + ax * CS + CS / 2 - 2, Y0 + ay * CS + 4, 5, 8); ctx.fill()
    if st['golden']:
        gx, gy = st['golden']; p = .5 + .5 * math.sin(t * 10)
        ctx.set_source_rgba(1, .85, .1, .5 + .5 * p); ctx.rectangle(X0 + gx * CS + 2, Y0 + gy * CS + 2, CS - 4, CS - 4); ctx.fill()
        ptext('G', X0 + gx * CS + CS / 2, Y0 + gy * CS + CS * .75, 32)
    for k, (body, alive, d) in enumerate(st['snakes']):
        if not alive: continue
        col = tcol(codes[k])
        for j, (x, y) in enumerate(body[1:]):
            shade = 1 - .35 * (j % 2)
            ctx.set_source_rgb(*[c * shade for c in col]); ctx.rectangle(X0 + x * CS + 2, Y0 + y * CS + 2, CS - 4, CS - 4); ctx.fill()
            ctx.set_source_rgba(*LCD_DK, .6); ctx.set_line_width(2); ctx.rectangle(X0 + x * CS + 2, Y0 + y * CS + 2, CS - 4, CS - 4); ctx.stroke()
        hx_, hy_ = body[0]
        flag(ctx, X0 + hx_ * CS + CS / 2, Y0 + hy_ * CS + CS / 2, CS * .62, codes[k], shine=False)
    # dead snakes flicker briefly
    for k, s in enumerate(snakes):
        if s['dead_t'] and 0 <= t - s['dead_t'] < .8 and int(t * 10) % 2 == 0:
            prev = states[max(0, int(s['dead_t'] / STEP) - 2)]['snakes'][k][0]
            ctx.set_source_rgba(*LCD_DK, .8)
            for (x, y) in prev: ctx.rectangle(X0 + x * CS + 6, Y0 + y * CS + 6, CS - 12, CS - 12)
            ctx.fill()
    # header (pixel style)
    ctx.set_source_rgb(*LCD_BG); ctx.rectangle(40, 40, W - 80, 340); ctx.fill()
    ptext('LÄNDER-SNAKE', W / 2, 120, 86)
    ptext('Wer überlebt am längsten?', W / 2, 180, 40)
    for k in range(len(codes)):
        x = 60 + k * 245; body, alive, _ = st['snakes'][k]
        flag(ctx, x + 40, 270, 34, codes[k], shine=False)
        ptext(f'{len(body):>2}', x + 150, 285, 56, anchor='c')
        if not alive:
            ctx.set_source_rgba(*LCD_DK, .8); ctx.set_line_width(8); ctx.move_to(x + 10, 240); ctx.line_to(x + 200, 300); ctx.stroke()
    ptext(f'ZEIT {max(0, MAXT - min(t, dur)):04.1f}', W / 2, 355, 36)
    recent = [f for f in feed if f[0] <= t < f[0] + 1.6]
    for i, (ft, txt, kk) in enumerate(recent[-2:]):
        ctx.set_source_rgba(*LCD_DK, .85); ctx.rectangle(80, 1520 + i * 90, W - 160, 76); ctx.fill()
        fit_text(ctx, txt, W / 2, 1577 + i * 90, 46, W - 200, col=LCD_BG, face=PIX, outline=False)
    if t < 2.4:
        ctx.set_source_rgba(*LCD_DK, .88); ctx.rectangle(60, 1700, W - 120, 110); ctx.fill()
        fit_text(ctx, 'DEIN TIPP? AB IN DIE KOMMENTARE!', W / 2, 1772, 50, W - 160, col=(1, .9, .4), face=PIX, outline=False)
    if t > dur:
        p = ease((t - dur) / .5)
        ctx.set_source_rgba(*LCD_BG, .93 * p); ctx.rectangle(X0 - 14, Y0 - 14, GW * CS + 28, GH * CS + 28); ctx.fill()
        ptext('GAME OVER', W / 2, 760, 110, alpha=p)
        flag(ctx, W / 2, 990, 130 * p + 1, codes[winner], shine=False)
        fit_text(ctx, f'{tname(codes[winner])} GEWINNT', W / 2, 1230, 90, 940, col=LCD_DK, face=PIX, alpha=p, outline=False)
        ptext('Revanche? Schreib dein Land in die Kommentare', W / 2, 1320, 34, alpha=p)
    if enc: enc.write(surf)
    else: surf.write_to_png(f'/tmp/snk_{t:05.1f}.png')
if enc:
    enc.close()
    for i, m in enumerate((72, 76, 79, 84)): events.append((dur + .3 + i * .12, 'blip', m, .35))
    synth(events, n_total / FPS, out + '.wav'); print('winner', codes[winner], end_reason, round(dur, 1))
