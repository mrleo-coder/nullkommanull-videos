"""ELFMETERSCHIESSEN: 2 countries, 5 penalties each + sudden death. python3 penalty.py SEED out.mp4 A,B [--stills t,t] | --search"""
import sys, math, random, cairocffi as cairo
from common import *
seed, out, codes = int(sys.argv[1]), sys.argv[2], sys.argv[3].split(',')
stills = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 and sys.argv[4] == '--stills' else None
SEARCH = '--search' in sys.argv
rng = random.Random(seed)
GX0, GX1, GY0, GY1 = 170, 910, 700, 1000   # goal mouth on screen
SPOT = (540, 1560); KEEP = (540, 930)
skill = [rng.uniform(.9, 1.1), rng.uniform(.9, 1.1)]
kicks = []; tally = [[], []]; k_i = 0
def decided():
    a, b = sum(tally[0]), sum(tally[1]); na, nb = len(tally[0]), len(tally[1])
    if na <= 5 and nb <= 5:
        if a + (5 - na) < b or b + (5 - nb) < a: return True
        return na == 5 and nb == 5 and a != b
    return na == nb and a != b
while not decided() and len(kicks) < 24:
    team = len(kicks) % 2
    r = rng.random()
    col = rng.choice([0, 0, 1, 2, 2]); row = rng.choice([0, 0, 1])
    tx = [GX0 + 95, 540, GX1 - 95][col] + rng.uniform(-45, 45); ty = [GY1 - 50, GY0 + 60][row] + rng.uniform(-25, 25)
    kdir = rng.choice([0, 1, 2]) if rng.random() < .8 else col
    outcome = 'goal'
    if r < .09 * (2 - skill[team]): outcome = rng.choice(['over', 'wide']); 
    elif r < .14: outcome = 'post'
    elif kdir == col and rng.random() < (.55 if row == 0 else .35) * skill[1 - team]: outcome = 'save'
    if outcome == 'over': ty = GY0 - rng.uniform(60, 140)
    if outcome == 'wide': tx = rng.choice([GX0 - rng.uniform(40, 110), GX1 + rng.uniform(40, 110)])
    if outcome == 'post': tx = rng.choice([GX0 + 2, GX1 - 2]); ty = rng.uniform(GY0 + 40, GY1 - 40)
    kicks.append(dict(team=team, tx=tx, ty=ty, kdir=kdir, col=col, outcome=outcome))
    tally[team].append(1 if outcome == 'goal' else 0)
winner = 0 if sum(tally[0]) > sum(tally[1]) else 1
if SEARCH:
    print(seed, len(kicks), f'{sum(tally[0])}:{sum(tally[1])}', codes[winner], 'SD' if len(kicks) > 10 else ''); sys.exit()
KT = 3.3; INTRO = 1.6; END = 4.2
dur = INTRO + len(kicks) * KT; n_total = int((dur + END) * FPS)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
enc = None if stills else Encoder(out); want = set(int(s * FPS) for s in stills) if stills else None
rng2 = random.Random(4)
crowd = [(rng2.uniform(0, W), rng2.uniform(380, 640), rng2.choice([tcol(codes[0]), tcol(codes[1]), (1, 1, 1), (.3, .3, .35)]), rng2.uniform(0, 6)) for _ in range(900)]
events = [(0.3, 'whistle', 100, .5)]
for i, kk in enumerate(kicks):
    t0 = INTRO + i * KT
    events.append((t0 + .8, 'click', 35, 1.0))
    o = kk['outcome']
    if o == 'goal': events += [(t0 + 1.25, 'roar', 7, .9), (t0 + 1.25, 'chime', 84, .3)]
    elif o == 'save': events += [(t0 + 1.2, 'click', 45, .8), (t0 + 1.25, 'roar', 9, .5), (t0 + 1.3, 'pluck', 55, .3)]
    elif o == 'post': events += [(t0 + 1.2, 'chime', 91, .5), (t0 + 1.3, 'roar', 3, .35)]
    else: events += [(t0 + 1.3, 'roar', 5, .3), (t0 + 1.35, 'pluck', 48, .3)]
def ease_io(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
for fi in range(n_total):
    t = fi / FPS
    if want is not None and fi not in want: continue
    # sky + stadium
    g = cairo.LinearGradient(0, 0, 0, 700); g.add_color_stop_rgb(0, .02, .03, .08); g.add_color_stop_rgb(1, .08, .1, .2)
    ctx.set_source(g); ctx.rectangle(0, 0, W, 700); ctx.fill()
    ctx.set_source_rgb(.1, .1, .13); ctx.rectangle(0, 370, W, 300); ctx.fill()
    i_cur = int((t - INTRO) // KT) if t >= INTRO else -1
    cheer = 0
    if 0 <= i_cur < len(kicks):
        lt = t - INTRO - i_cur * KT
        if kicks[i_cur]['outcome'] == 'goal' and lt > 1.25: cheer = 1
    for (x, y, c, ph) in crowd:
        jump = (8 * abs(math.sin(t * 9 + ph))) if cheer else 1.5 * math.sin(t * 2 + ph)
        ctx.set_source_rgba(*c, .8); ctx.arc(x, y - jump, 6, 0, 6.29); ctx.fill()
    for fx in (120, 960):
        ctx.set_source_rgba(1, 1, .9, .9); ctx.arc(fx, 330, 26, 0, 6.29); ctx.fill()
        gg = cairo.RadialGradient(fx, 330, 10, fx, 330, 380); gg.add_color_stop_rgba(0, 1, 1, .9, .35); gg.add_color_stop_rgba(1, 1, 1, .9, 0)
        ctx.set_source(gg); ctx.arc(fx, 330, 380, 0, 6.29); ctx.fill()
    # grass with perspective stripes
    for i in range(12):
        y0 = 660 + (i ** 1.6) * 14; y1 = 660 + ((i + 1) ** 1.6) * 14
        ctx.set_source_rgb(*((.12, .45, .18) if i % 2 else (.10, .40, .16))); ctx.rectangle(0, y0, W, y1 - y0 + 1); ctx.fill()
    ctx.set_source_rgb(.10, .40, .16); ctx.rectangle(0, 660 + 12 ** 1.6 * 14, W, H); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, .8); ctx.set_line_width(5)
    ctx.move_to(0, GY1 + 4); ctx.line_to(W, GY1 + 4); ctx.stroke()
    ctx.move_to(GX0 - 90, GY1 + 4); ctx.line_to(GX0 - 160, 1380); ctx.line_to(GX1 + 160, 1380); ctx.line_to(GX1 + 90, GY1 + 4); ctx.stroke()
    ctx.arc(SPOT[0], SPOT[1] - 40, 10, 0, 6.29); ctx.fill()
    # net
    ctx.set_source_rgba(1, 1, 1, .18); ctx.rectangle(GX0, GY0, GX1 - GX0, GY1 - GY0); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, .35); ctx.set_line_width(1.5)
    for x in range(GX0, GX1, 26): ctx.move_to(x, GY0); ctx.line_to(x, GY1)
    for y in range(GY0, GY1, 26): ctx.move_to(GX0, y); ctx.line_to(GX1, y)
    ctx.stroke()
    ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(16); ctx.move_to(GX0, GY1); ctx.line_to(GX0, GY0); ctx.line_to(GX1, GY0); ctx.line_to(GX1, GY1); ctx.stroke()
    # current kick animation
    shooter, keeper = (0, 1)
    if 0 <= i_cur < len(kicks):
        kk = kicks[i_cur]; lt = t - INTRO - i_cur * KT; shooter = kk['team']; keeper = 1 - shooter
        kx_t = [GX0 + 130, 540, GX1 - 130][kk['kdir']]; dive = ease_io((lt - .78) / .4)
        kx = KEEP[0] + (kx_t - KEEP[0]) * dive; ky = KEEP[1] - (60 if kk['kdir'] != 1 else 20) * math.sin(math.pi * min(1, dive)) + (25 * dive if kk['kdir'] != 1 else 0)
        if kk['outcome'] == 'save': kx = KEEP[0] + (kk['tx'] - KEEP[0]) * dive; ky = KEEP[1] + (kk['ty'] - KEEP[1]) * dive * .8
        ctx.save(); ctx.translate(kx, ky); ctx.rotate((-1 if kx < 540 else 1) * 1.1 * dive * (kk['kdir'] != 1))
        ctx.set_source_rgb(1, 1, 1)
        for gx in (-78, 78): ctx.arc(gx, -20, 22, 0, 6.29); ctx.fill()
        flag(ctx, 0, 0, 64, codes[keeper]); ctx.restore()
        # ball
        fl = (lt - .8) / .45
        if lt < .8: bx, by, br = SPOT[0], SPOT[1] - 50, 30
        elif fl <= 1:
            e = ease(fl); bx = SPOT[0] + (kk['tx'] - SPOT[0]) * e; by = (SPOT[1] - 50) + (kk['ty'] - SPOT[1] + 50) * e - 120 * math.sin(math.pi * e) * (.3 if kk['ty'] > GY0 else 1); br = 30 - 14 * e
        else:
            a = min(1, (lt - 1.25) / .5); bx, by = kk['tx'], kk['ty']; br = 16
            if kk['outcome'] == 'save': bx += (40 if kk['tx'] > 540 else -40) * a; by += 180 * a
            if kk['outcome'] == 'post': bx += (-140 if kk['tx'] > 540 else 140) * a; by += 260 * a; br = 16 + 10 * a
            if kk['outcome'] == 'goal': by += 30 * a
            if kk['outcome'] in ('over', 'wide'): by -= 80 * a; br = 16 - 6 * a
        ctx.set_source_rgba(0, 0, 0, .3); ctx.arc(bx + 6, by + br * .8 + 10, br * .9, 0, 6.29); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.arc(bx, by, br, 0, 6.29); ctx.fill()
        ctx.set_source_rgb(.1, .1, .1); ctx.arc(bx, by, br * .3, 0, 6.29); ctx.fill()
        for j in range(5):
            a_ = j * 1.2566 + lt * 8; ctx.arc(bx + math.cos(a_) * br * .65, by + math.sin(a_) * br * .65, br * .18, 0, 6.29); ctx.fill()
        # shooter run-up
        run = ease_io(min(1, lt / .8)); sx = SPOT[0] - 170 + 130 * run; sy = SPOT[1] + 170 - 110 * run
        if lt > .8: sx, sy = SPOT[0] - 40, SPOT[1] + 60
        ctx.set_source_rgba(0, 0, 0, .35); ctx.arc(sx + 8, sy + 14, 90, 0, 6.29); ctx.fill()
        flag(ctx, sx, sy, 90, codes[shooter])
        # result
        if lt > 1.3:
            p = ease((lt - 1.3) / .25); fade = min(1, (KT - lt) / .3)
            txt, col = {'goal': ('TOR!', tcol(codes[shooter])), 'save': ('GEHALTEN!', tcol(codes[keeper])), 'post': ('PFOSTEN!', (1, .85, .3)),
                        'over': ('DRÜBER!', (1, .5, .4)), 'wide': ('DANEBEN!', (1, .5, .4))}[kk['outcome']]
            fit_text(ctx, txt, W / 2, 1270, 190 * (.7 + .3 * p), 1000, col=col, alpha=fade)
        else:
            fit_text(ctx, f'{tname(codes[shooter])} SCHIESST', W / 2, 1270, 64, 1000, alpha=min(1, lt / .2))
    else:
        flag(ctx, KEEP[0], KEEP[1], 64, codes[1]); flag(ctx, SPOT[0] - 170, SPOT[1] + 170, 90, codes[0])
    # scoreboard
    ctx.set_source_rgba(0, 0, 0, .7); ctx.rectangle(40, 40, W - 80, 290); ctx.fill()
    fit_text(ctx, 'ELFMETERSCHIESSEN', W / 2, 115, 76, 980, col=(1, .85, .3))
    shown = [k for j, k in enumerate(kicks) if INTRO + j * KT + 1.3 <= t]
    for team in (0, 1):
        y = 190 + team * 95
        flag(ctx, 100, y, 36, codes[team]); fit_text(ctx, tname(codes[team]), 270, y + 14, 38, 200, anchor='c')
        res = [k['outcome'] == 'goal' for k in shown if k['team'] == team]
        slots = max(5, len(res))
        for j in range(slots):
            x = 420 + j * (520 / max(5, slots))
            if j < len(res):
                ctx.set_source_rgb(*((.2, .9, .4) if res[j] else (.95, .25, .25))); ctx.arc(x, y, 24, 0, 6.29); ctx.fill()
            else:
                ctx.set_source_rgba(1, 1, 1, .35); ctx.set_line_width(4); ctx.arc(x, y, 22, 0, 6.29); ctx.stroke()
        text(ctx, str(sum(res)), 1000, y + 18, 60)
    if len(shown) >= 10 and t < dur:
        fit_text(ctx, 'SUDDEN DEATH!', W / 2, 1390, 70, 900, col=(1, .4, .3))
    if t < INTRO + 1.2:
        a = min(1, t / .3) * min(1, (INTRO + 1.2 - t) / .4)
        ctx.set_source_rgba(0, 0, 0, .6 * a); ctx.rectangle(0, 1740, W, 130); ctx.fill()
        fit_text(ctx, 'WER GEWINNT? SCHREIB DEINEN TIPP!', W / 2, 1830, 54, 1000, col=(1, .85, .3), alpha=a)
    if t >= dur:
        p = ease((t - dur) / .5)
        ctx.set_source_rgba(0, 0, 0, .72 * p); ctx.paint()
        flag(ctx, W / 2, 860, 150 * p + 1, codes[winner])
        fit_text(ctx, f'{tname(codes[winner])}', W / 2, 1130, 150, 1000, col=tcol(codes[winner]), alpha=p)
        text(ctx, f'GEWINNT {sum(tally[winner])}:{sum(tally[1 - winner])} IM ELFMETERSCHIESSEN', W / 2, 1230, 48, alpha=p)
        text(ctx, 'Wer soll als Nächstes antreten?', W / 2, 1330, 40, face='DM Sans', alpha=p, outline=False)
    if enc: enc.write(surf)
    else: surf.write_to_png(f'/tmp/pen_{t:05.1f}.png')
if enc:
    enc.close(); events.append((dur + .1, 'whistle', 100, .5)); events.append((dur + .2, 'roar', 11, 1.0))
    synth(events, n_total / FPS, out + '.wav'); print('winner', codes[winner], f'{sum(tally[0])}:{sum(tally[1])}', len(kicks))
