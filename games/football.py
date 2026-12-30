"""FUSSBALL-DUELL: two country balls play football. python3 football.py SEED out.mp4 DE,FR [--stills t,t] | --search"""
import sys, math, random, numpy as np, cairocffi as cairo
from common import *
seed, out, codes = int(sys.argv[1]), sys.argv[2], sys.argv[3].split(',')
stills = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 and sys.argv[4] == '--stills' else None
SEARCH = '--search' in sys.argv
rng = random.Random(seed)
PX0, PY0, PW, PH = 60, 420, 960, 1300; GW = 300; GD = 60
PR, BR = 46, 26; MATCH = 45.0; SUB = 8; DT = 1 / FPS / SUB
GX0, GX1 = W / 2 - GW / 2, W / 2 + GW / 2
def reset(kick_team):
    global ball, players
    ball = {'x': W / 2, 'y': PY0 + PH / 2, 'vx': rng.uniform(-80, 80), 'vy': rng.uniform(-80, 80)}
    players = [{'x': W / 2 + rng.uniform(-150, 150), 'y': PY0 + PH * .78, 'vx': 0, 'vy': 0, 'goal_y': PY0},             # team0 attacks up
               {'x': W / 2 + rng.uniform(-150, 150), 'y': PY0 + PH * .22, 'vx': 0, 'vy': 0, 'goal_y': PY0 + PH}]       # team1 attacks down
reset(0)
skill = [rng.uniform(.9, 1.1), rng.uniform(.9, 1.1)]
score = [0, 0]; events = []; frames = []; goals = []; pause_until = -1; t = 0.0
bumpers = [(W / 2 - 250, PY0 + PH / 2, 30), (W / 2 + 250, PY0 + PH / 2, 30)]
def wall(o, r, goal_open):
    hit = 0
    if o['x'] - r < PX0: o['x'] = PX0 + r; hit = abs(o['vx']); o['vx'] = abs(o['vx']) * .85
    if o['x'] + r > PX0 + PW: o['x'] = PX0 + PW - r; hit = abs(o['vx']); o['vx'] = -abs(o['vx']) * .85
    ing = goal_open and GX0 + r * .3 < o['x'] < GX1 - r * .3
    if o['y'] - r < PY0 and not ing: o['y'] = PY0 + r; hit = abs(o['vy']); o['vy'] = abs(o['vy']) * .85
    if o['y'] + r > PY0 + PH and not ing: o['y'] = PY0 + PH - r; hit = abs(o['vy']); o['vy'] = -abs(o['vy']) * .85
    return hit
def collide(a, ra, ma, b, rb, mb, e=.9):
    dx, dy = b['x'] - a['x'], b['y'] - a['y']; d = math.hypot(dx, dy)
    if 0 < d < ra + rb:
        nx, ny = dx / d, dy / d; ov = ra + rb - d
        a['x'] -= nx * ov * mb / (ma + mb); a['y'] -= ny * ov * mb / (ma + mb)
        b['x'] += nx * ov * ma / (ma + mb); b['y'] += ny * ov * ma / (ma + mb)
        rel = (a['vx'] - b['vx']) * nx + (a['vy'] - b['vy']) * ny
        if rel > 0:
            j = (1 + e) * rel / (1 / ma + 1 / mb)
            a['vx'] -= j / ma * nx; a['vy'] -= j / ma * ny; b['vx'] += j / mb * nx; b['vy'] += j / mb * ny
            return rel
    return 0
last_kick = -1
while t < MATCH + 0.01:
    for _ in range(SUB):
        t += DT
        if t < pause_until: continue
        for k, p in enumerate(players):
            gy = p['goal_y']
            # target: point behind the ball relative to the opponent goal
            gx = W / 2 + 60 * math.sin(t * .7 + k * 2)
            dx, dy = gx - ball['x'], gy - ball['y']; dd = math.hypot(dx, dy) or 1
            tx, ty = ball['x'] - dx / dd * (PR + BR - 4), ball['y'] - dy / dd * (PR + BR - 4)
            ax, ay = tx - p['x'], ty - p['y']; ad = math.hypot(ax, ay) or 1
            acc = 1700 * skill[k] * (1 + .25 * math.sin(t * 1.3 + k * 4 + seed))
            p['vx'] += ax / ad * acc * DT + rng.uniform(-40, 40) * DT * 30; p['vy'] += ay / ad * acc * DT + rng.uniform(-40, 40) * DT * 30
            sp = math.hypot(p['vx'], p['vy']); mx = 620 * skill[k]
            if sp > mx: p['vx'] *= mx / sp; p['vy'] *= mx / sp
            p['vx'] *= .995; p['vy'] *= .995
            p['x'] += p['vx'] * DT; p['y'] += p['vy'] * DT; wall(p, PR, False)
        ball['vx'] *= .9985; ball['vy'] *= .9985
        sp = math.hypot(ball['vx'], ball['vy'])
        if sp > 1500: ball['vx'] *= 1500 / sp; ball['vy'] *= 1500 / sp
        ball['x'] += ball['vx'] * DT; ball['y'] += ball['vy'] * DT
        h = wall(ball, BR, True)
        if h > 200 and t - last_kick > .06: last_kick = t; events.append((t, 'click', 50, min(.4, h / 3000)))
        for (bx, by, br) in bumpers:
            bb = {'x': bx, 'y': by, 'vx': 0, 'vy': 0}
            r_ = collide(bb, br, 1e9, ball, BR, 1, 1.1)
            if r_ > 100: events.append((t, 'blip', 79, .15))
            for p in players: collide(bb, br, 1e9, p, PR, 4, 1)
        for k, p in enumerate(players):
            r_ = collide(p, PR, 4, ball, BR, 1, 1.0)
            if r_ > 80 and t - last_kick > .06:
                last_kick = t; events.append((t, 'pluck', 60 + 7 * k + PENTA[int(t * 3) % 5], min(.4, r_ / 2000)))
        collide(players[0], PR, 4, players[1], PR, 4, .8)
        scored = None
        if ball['y'] < PY0 - BR * .5: scored = 0
        elif ball['y'] > PY0 + PH + BR * .5: scored = 1
        if scored is not None and t < MATCH:
            score[scored] += 1; goals.append((t, scored)); events.append((t, 'chime', 84, .4)); events.append((t + .12, 'chime', 88, .35))
            ball['vx'] *= .2; ball['vy'] *= .2
            pause_until = t + 1.6
            frames.append(None)  # marker not used
            frames.pop()
            reset_t = t
    if pause_until > 0 and abs(t - pause_until) < 1 / FPS and goals:
        reset(goals[-1][1])
    frames.append(dict(t=t, ball=(ball['x'], ball['y']), p=[(p['x'], p['y']) for p in players], score=tuple(score)))
if SEARCH:
    print(seed, score, [round(g[0], 1) for g in goals]); sys.exit()
END = 4.0
n_total = len(frames) + int(END * FPS)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
enc = None if stills else Encoder(out)
want = set(int(s * FPS) for s in stills) if stills else None
rng3 = random.Random(9)
confetti = []
trail = []
for fi in range(n_total):
    fr = frames[min(fi, len(frames) - 1)]; t = fi / FPS
    trail.append(fr['ball']); trail = trail[-10:]
    if want is not None and fi not in want: continue
    background(ctx, (.05, .12, .08), (.01, .03, .02))
    # pitch stripes
    for i in range(10):
        ctx.set_source_rgb(*((.13, .45, .2) if i % 2 else (.11, .40, .18))); ctx.rectangle(PX0, PY0 + i * PH / 10, PW, PH / 10 + 1); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, .85); ctx.set_line_width(6)
    ctx.rectangle(PX0, PY0, PW, PH); ctx.stroke()
    ctx.move_to(PX0, PY0 + PH / 2); ctx.line_to(PX0 + PW, PY0 + PH / 2); ctx.stroke()
    ctx.arc(W / 2, PY0 + PH / 2, 150, 0, 6.29); ctx.stroke()
    for gy, sgn in ((PY0, 1), (PY0 + PH, -1)):
        ctx.rectangle(W / 2 - 260, gy if sgn > 0 else gy - 230, 520, 230); ctx.stroke()
    # goals
    for gy, sgn, k in ((PY0, -1, 1), (PY0 + PH, 1, 0)):
        c = tcol(codes[k])
        ctx.set_source_rgba(1, 1, 1, .15); ctx.rectangle(GX0, gy if sgn > 0 else gy - GD, GW, GD); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, .35); ctx.set_line_width(2)
        for i in range(1, 12):
            ctx.move_to(GX0 + i * GW / 12, gy); ctx.line_to(GX0 + i * GW / 12, gy + sgn * GD)
        ctx.stroke()
        ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(10); ctx.move_to(GX0, gy); ctx.line_to(GX0, gy + sgn * GD); ctx.line_to(GX1, gy + sgn * GD); ctx.line_to(GX1, gy); ctx.stroke()
    for (bx, by, br) in bumpers:
        ctx.set_source_rgba(1, .85, .3, .3); ctx.arc(bx, by, br + 10, 0, 6.29); ctx.fill()
        ctx.set_source_rgb(1, .85, .3); ctx.arc(bx, by, br, 0, 6.29); ctx.fill()
    # ball trail + ball
    for i, (x, y) in enumerate(trail[:-1]):
        ctx.set_source_rgba(1, 1, 1, .04 + .22 * i / len(trail)); ctx.arc(x, y, BR * (.4 + .6 * i / len(trail)), 0, 6.29); ctx.fill()
    for k, (x, y) in enumerate(fr['p']):
        ctx.set_source_rgba(0, 0, 0, .35); ctx.arc(x + 5, y + 8, PR, 0, 6.29); ctx.fill()
        flag(ctx, x, y, PR, codes[k])
    bx, by = fr['ball']
    ctx.set_source_rgba(0, 0, 0, .35); ctx.arc(bx + 4, by + 6, BR, 0, 6.29); ctx.fill()
    ctx.set_source_rgb(1, 1, 1); ctx.arc(bx, by, BR, 0, 6.29); ctx.fill()
    ctx.set_source_rgb(.1, .1, .1)
    rot = t * 3
    for i in range(5):
        a = rot + i * 2 * math.pi / 5; ctx.arc(bx + math.cos(a) * BR * .62, by + math.sin(a) * BR * .62, BR * .2, 0, 6.29); ctx.fill()
    ctx.arc(bx, by, BR * .26, 0, 6.29); ctx.fill()
    ctx.set_source_rgb(.1, .1, .1); ctx.set_line_width(2.5); ctx.arc(bx, by, BR, 0, 6.29); ctx.stroke()
    # scoreboard
    ctx.set_source_rgba(0, 0, 0, .6); ctx.rectangle(140, 165, 800, 175); ctx.fill()
    flag(ctx, 240, 240, 50, codes[0]); flag(ctx, 840, 240, 50, codes[1])
    sc = fr['score']
    text(ctx, f'{sc[0]} : {sc[1]}', W / 2, 300, 105)
    fit_text(ctx, tname(codes[0]), 240, 325, 30, 240, col=tcol(codes[0]))
    fit_text(ctx, tname(codes[1]), 840, 325, 30, 240, col=tcol(codes[1]))
    minute = min(90, int(min(fr['t'], MATCH) / MATCH * 90))
    text(ctx, f"{minute}'", W / 2, 200, 36, col=(1, .85, .3))
    fit_text(ctx, 'FUSSBALL-DUELL: WER GEWINNT?', W / 2, 120, 72, 1000)
    # goal banner + confetti
    for (gt, k) in goals:
        if gt <= t < gt + 1.6:
            p = ease((t - gt) / .25); s_ = .6 + .4 * p
            if abs(t - gt) < 1 / FPS:
                for _ in range(120): confetti.append([W / 2, PY0 + PH / 2, rng3.uniform(-700, 700), rng3.uniform(-1100, -200), rng3.random(), t, k])
            fit_text(ctx, 'TOOOR!', W / 2, PY0 + PH / 2 - 20, 210 * s_, 1000, col=tcol(codes[k]))
            fit_text(ctx, tname(codes[k]), W / 2, PY0 + PH / 2 + 90, 80, 900)
    alive = []
    for c in confetti:
        age = t - c[5]
        if age < 2.2:
            x = c[0] + c[2] * age; y = c[1] + c[3] * age + 900 * age * age
            col = tcol(codes[c[6]]) if c[4] < .6 else (1, 1, 1)
            ctx.set_source_rgba(*col, 1 - age / 2.2); ctx.rectangle(x, y, 12, 7); ctx.fill(); alive.append(c)
    confetti = alive
    if t < 2.5:
        a = 1 if t < 2 else 1 - (t - 2) / .5
        ctx.set_source_rgba(0, 0, 0, .6 * a); ctx.rectangle(0, 1740, W, 140); ctx.fill()
        fit_text(ctx, 'DEIN TIPP? SCHREIB DAS ERGEBNIS IN DIE KOMMENTARE', W / 2, 1830, 46, 1000, col=(1, .85, .3), alpha=a)
    if fi >= len(frames):
        p = ease((fi - len(frames)) / FPS / .5)
        ctx.set_source_rgba(0, 0, 0, .7 * p); ctx.paint()
        text(ctx, 'ABPFIFF', W / 2, 700, 120, col=(1, .85, .3), alpha=p)
        if sc[0] == sc[1]:
            text(ctx, 'UNENTSCHIEDEN', W / 2, 1000, 110, alpha=p)
        else:
            w_ = 0 if sc[0] > sc[1] else 1
            flag(ctx, W / 2, 940, 120 * p + 1, codes[w_])
            fit_text(ctx, f'{tname(codes[w_])} GEWINNT', W / 2, 1180, 110, 1000, col=tcol(codes[w_]), alpha=p)
        text(ctx, f'{sc[0]} : {sc[1]}', W / 2, 1320, 110, alpha=p)
        text(ctx, 'Wer soll als Nächstes spielen?', W / 2, 1440, 42, face='DM Sans', alpha=p, outline=False)
    if enc: enc.write(surf)
    else: surf.write_to_png(f'/tmp/fb_{t:05.1f}.png')
if enc:
    enc.close()
    # whistle at start and end
    events.append((0.3, 'chime', 96, .25)); events.append((MATCH + .1, 'chime', 96, .3)); events.append((MATCH + .45, 'chime', 96, .3))
    synth(events, n_total / FPS, out + '.wav')
    print('final', score)
