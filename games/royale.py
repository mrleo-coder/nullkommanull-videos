"""NUR EINER ÜBERLEBT: 8 country balls with spinning blades in a shrinking zone. python3 royale.py SEED out.mp4 CODES [--stills t,t] | --search"""
import sys, math, random, cairocffi as cairo
from common import *
seed, out, codes = int(sys.argv[1]), sys.argv[2], sys.argv[3].split(',')
stills = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 and sys.argv[4] == '--stills' else None
SEARCH = '--search' in sys.argv
rng = random.Random(seed)
CX, CY = W / 2, 1060; R0, R1 = 480, 170; SHRINK = 38.0
BR = 36; BLADE = 62; SPEED = 430; SUB = 6; DT = 1 / FPS / SUB
balls = []
for i, c in enumerate(codes):
    a = i / len(codes) * 2 * math.pi + rng.uniform(-.2, .2); r = rng.uniform(180, 330)
    d = rng.uniform(0, 2 * math.pi)
    balls.append(dict(x=CX + r * math.cos(a), y=CY + r * math.sin(a), vx=SPEED * math.cos(d), vy=SPEED * math.sin(d),
                      k=i, hp=100.0, ang=rng.uniform(0, 6.28), spin=rng.choice([-1, 1]) * rng.uniform(3.5, 5.5), alive=True, dead_t=None, hit_t=-9, cd={}))
hearts = []; HEART_T = [10 + i * 7 + rng.uniform(-1.5, 1.5) for i in range(5)]
events = []; frames = []; feed = []; t = 0.0; winner = None; win_t = None
def zone_r(t): return R0 - (R0 - R1) * min(1, t / SHRINK)
while t < 70:
    for _ in range(SUB):
        t += DT; zr = zone_r(t)
        for ht in HEART_T:
            if ht <= t < ht + DT:
                a = rng.uniform(0, 6.28); r = rng.uniform(0, zr * .6); hearts.append(dict(x=CX + r * math.cos(a), y=CY + r * math.sin(a), t0=t, taken=None))
        live = [b for b in balls if b['alive']]
        for b in live:
            sp = math.hypot(b['vx'], b['vy']); b['vx'] *= SPEED / sp; b['vy'] *= SPEED / sp
            b['x'] += b['vx'] * DT; b['y'] += b['vy'] * DT; b['ang'] += b['spin'] * DT
            dx, dy = b['x'] - CX, b['y'] - CY; d = math.hypot(dx, dy)
            if d + BR > zr:
                nx, ny = dx / d, dy / d; b['x'] = CX + nx * (zr - BR); b['y'] = CY + ny * (zr - BR)
                vn = b['vx'] * nx + b['vy'] * ny
                if vn > 0: b['vx'] -= 2 * vn * nx; b['vy'] -= 2 * vn * ny; b['vx'] += rng.uniform(-40, 40)
                if t > SHRINK * .5: b['hp'] -= 2.5 * DT * 10 * (t / SHRINK)   # zone damage late
            for h in hearts:
                if not h['taken'] and math.hypot(b['x'] - h['x'], b['y'] - h['y']) < BR + 30:
                    h['taken'] = t; b['hp'] = min(100, b['hp'] + 35); events.append((t, 'chime', 88, .3)); feed.append((t, f'+35 HP {tname(codes[b["k"]])}', b['k']))
        # blade hits + body collisions
        for i, a in enumerate(live):
            tipx, tipy = a['x'] + math.cos(a['ang']) * (BR + BLADE), a['y'] + math.sin(a['ang']) * (BR + BLADE)
            midx, midy = a['x'] + math.cos(a['ang']) * (BR + BLADE * .5), a['y'] + math.sin(a['ang']) * (BR + BLADE * .5)
            for b in live:
                if b is a: continue
                for (px, py) in ((tipx, tipy), (midx, midy)):
                    if math.hypot(px - b['x'], py - b['y']) < BR and t - a['cd'].get(b['k'], -9) > .45:
                        a['cd'][b['k']] = t; dmg = rng.uniform(11, 19); b['hp'] -= dmg; b['hit_t'] = t
                        nx, ny = (b['x'] - a['x']), (b['y'] - a['y']); nd = math.hypot(nx, ny) or 1
                        b['vx'] += nx / nd * 500; b['vy'] += ny / nd * 500
                        events.append((t, 'click', 45, .5)); events.append((t, 'blip', 70 - int(dmg), .12))
                        if b['hp'] <= 0 and b['alive']:
                            b['alive'] = False; b['dead_t'] = t; b['killer'] = a['k']
                            feed.append((t, f'{tname(codes[a["k"]])} ✕ {tname(codes[b["k"]])}', a['k']))
                            events.append((t, 'chime', 52, .5)); events.append((t, 'click', 30, 1.0))
                        break
        live = [b for b in balls if b['alive']]
        for b in balls:
            if b['alive'] and b['hp'] <= 0:
                b['alive'] = False; b['dead_t'] = t; feed.append((t, f'ZONE ✕ {tname(codes[b["k"]])}', -1)); events.append((t, 'chime', 52, .5))
        live = [b for b in balls if b['alive']]
        for i in range(len(live)):
            for j in range(i + 1, len(live)):
                a, c = live[i], live[j]; dx, dy = c['x'] - a['x'], c['y'] - a['y']; d = math.hypot(dx, dy)
                if 0 < d < 2 * BR:
                    nx, ny = dx / d, dy / d; ov = (2 * BR - d) / 2
                    a['x'] -= nx * ov; a['y'] -= ny * ov; c['x'] += nx * ov; c['y'] += ny * ov
                    rel = (a['vx'] - c['vx']) * nx + (a['vy'] - c['vy']) * ny
                    if rel > 0: a['vx'] -= rel * nx; a['vy'] -= rel * ny; c['vx'] += rel * nx; c['vy'] += rel * ny; events.append((t, 'pluck', 55, .12))
        if len(live) == 1 and winner is None: winner = live[0]['k']; win_t = t
    frames.append(dict(t=t, zr=zone_r(t), b=[(b['x'], b['y'], b['k'], b['hp'], b['ang'], b['alive'], b['dead_t'], b['hit_t']) for b in balls],
                       hearts=[(h['x'], h['y'], h['t0'], h['taken']) for h in hearts]))
    if winner is not None and t > win_t + .6: break
if SEARCH:
    order = sorted(balls, key=lambda b: -(b['dead_t'] or 999))
    print(seed, round(win_t or -1, 1), codes[winner] if winner is not None else None, [codes[b['k']] for b in order][:3]); sys.exit()
END = 4.0; n_total = len(frames) + int(END * FPS)
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ctx = cairo.Context(surf)
enc = None if stills else Encoder(out); want = set(int(s * FPS) for s in stills) if stills else None
prng = random.Random(3); parts = {}
for fi in range(n_total):
    fr = frames[min(fi, len(frames) - 1)]; t = fi / FPS
    if want is not None and fi not in want: continue
    background(ctx, (.14, .06, .16), (.02, .01, .03))
    zr = fr['zr']
    # danger outside zone
    ctx.set_source_rgba(.7, .1, .9, .25); ctx.rectangle(0, 360, W, H - 360); ctx.arc_negative(CX, CY, zr, 6.29, 0); ctx.fill()
    g = cairo.RadialGradient(CX, CY, zr * .2, CX, CY, zr)
    g.add_color_stop_rgba(0, .2, .22, .35, 1); g.add_color_stop_rgba(1, .1, .1, .2, 1)
    ctx.set_source(g); ctx.arc(CX, CY, zr, 0, 6.29); ctx.fill()
    for lw, al in ((26, .15), (8, 1)):
        ctx.set_source_rgba(.85, .4, 1, al); ctx.set_line_width(lw); ctx.arc(CX, CY, zr, 0, 6.29); ctx.stroke()
    for (hx_, hy, h0, ht) in fr['hearts']:
        if ht is not None and fr['t'] - ht > .3: continue
        s_ = 1 + .15 * math.sin(t * 8); ctx.save(); ctx.translate(hx_, hy); ctx.scale(s_, s_)
        ctx.set_source_rgba(1, .2, .35, .3); ctx.arc(0, 0, 40, 0, 6.29); ctx.fill()
        ctx.set_source_rgb(1, .25, .4); ctx.move_to(0, 22); ctx.curve_to(-40, -5, -18, -36, 0, -14); ctx.curve_to(18, -36, 40, -5, 0, 22); ctx.fill()
        text(ctx, '+', 0, 8, 30, outline=False); ctx.restore()
    for (x, y, k, hp, ang, alive, dead_t, hit_t) in fr['b']:
        if not alive:
            age = fr['t'] - dead_t
            if age < 1.2:
                if k not in parts: parts[k] = [(prng.uniform(0, 6.28), prng.uniform(150, 650)) for _ in range(40)]
                for (a, sp) in parts[k]:
                    ctx.set_source_rgba(*tcol(codes[k]), 1 - age / 1.2); ctx.arc(x + math.cos(a) * sp * age, y + math.sin(a) * sp * age, 7, 0, 6.29); ctx.fill()
                ctx.set_source_rgba(1, 1, 1, max(0, .8 - age * 2)); ctx.arc(x, y, BR * (1 + age * 4), 0, 6.29); ctx.set_line_width(6); ctx.stroke()
            continue
        # blade
        bx0, by0 = x + math.cos(ang) * (BR - 4), y + math.sin(ang) * (BR - 4)
        bx1, by1 = x + math.cos(ang) * (BR + BLADE), y + math.sin(ang) * (BR + BLADE)
        px_, py_ = -math.sin(ang) * 13, math.cos(ang) * 13
        ctx.set_source_rgb(.85, .88, .95); ctx.move_to(bx0 + px_, by0 + py_); ctx.line_to(bx1, by1); ctx.line_to(bx0 - px_, by0 - py_); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(*tcol(codes[k])); ctx.set_line_width(3); ctx.move_to(bx0 + px_, by0 + py_); ctx.line_to(bx1, by1); ctx.line_to(bx0 - px_, by0 - py_); ctx.close_path(); ctx.stroke()
        flag(ctx, x, y, BR, codes[k])
        if fr['t'] - hit_t < .15: ctx.set_source_rgba(1, 1, 1, .7); ctx.arc(x, y, BR, 0, 6.29); ctx.fill()
        # hp bar
        ctx.set_source_rgba(0, 0, 0, .7); ctx.rectangle(x - 40, y - BR - 22, 80, 12); ctx.fill()
        hcol = (.2, 1, .4) if hp > 50 else ((1, .8, .2) if hp > 25 else (1, .25, .25))
        ctx.set_source_rgb(*hcol); ctx.rectangle(x - 39, y - BR - 21, 78 * max(0, hp) / 100, 10); ctx.fill()
    # header
    fit_text(ctx, 'NUR EIN LAND ÜBERLEBT!', W / 2, 120, 84, 1000)
    alive_n = sum(1 for b in fr['b'] if b[5])
    text(ctx, f'NOCH {alive_n} ÜBRIG', W / 2, 205, 56, col=(1, .85, .3))
    # roster
    n = len(codes); sp_ = 1000 / n
    for i, b in enumerate(fr['b']):
        x = 40 + sp_ * (i + .5); flag(ctx, x, 290, 34, codes[b[2]])
        if not b[5]:
            ctx.set_source_rgba(0, 0, 0, .65); ctx.arc(x, 290, 36, 0, 6.29); ctx.fill()
            ctx.set_source_rgb(1, .2, .2); ctx.set_line_width(7); ctx.move_to(x - 22, 268); ctx.line_to(x + 22, 312); ctx.move_to(x + 22, 268); ctx.line_to(x - 22, 312); ctx.stroke()
    # killfeed
    recent = [f for f in feed if f[0] <= fr['t'] and fr['t'] - f[0] < 3.0][-3:]
    for i, (ft, txt, kk) in enumerate(recent):
        y = 1660 + i * 62; a = min(1, (fr['t'] - ft) / .2) * min(1, (3.0 - (fr['t'] - ft)) / .4)
        ctx.set_source_rgba(0, 0, 0, .55 * a); ctx.rectangle(140, y - 44, 800, 56); ctx.fill()
        fit_text(ctx, txt.replace(' ✕ ', ' ELIMINIERT '), W / 2, y, 40, 760, col=tcol(codes[kk]) if kk >= 0 else (.85, .4, 1), alpha=a)
    if t < 2.5:
        a = 1 if t < 2 else 1 - (t - 2) / .5
        ctx.set_source_rgba(0, 0, 0, .6 * a); ctx.rectangle(0, 1590, W, 130); ctx.fill()
        fit_text(ctx, 'DEIN TIPP? WER ÜBERLEBT?', W / 2, 1680, 64, 1000, col=(1, .85, .3), alpha=a)
    if fi >= len(frames):
        p = ease((fi - len(frames)) / FPS / .5)
        ctx.set_source_rgba(0, 0, 0, .7 * p); ctx.paint()
        text(ctx, 'LETZTER ÜBERLEBENDER', W / 2, 700, 80, col=(1, .85, .3), alpha=p)
        flag(ctx, W / 2, 950, 150 * p + 1, codes[winner])
        fit_text(ctx, tname(codes[winner]), W / 2, 1240, 150, 1000, col=tcol(codes[winner]), alpha=p)
        text(ctx, 'Welches Land fehlt? Schreib es in die Kommentare', W / 2, 1370, 38, face='DM Sans', alpha=p, outline=False)
    if enc: enc.write(surf)
    else: surf.write_to_png(f'/tmp/roy_{t:05.1f}.png')
if enc:
    enc.close()
    for i, m in enumerate((72, 76, 79, 84)): events.append((len(frames) / FPS + .3 + i * .12, 'chime', m, .3))
    synth(events, n_total / FPS, out + '.wav'); print('winner', codes[winner], round(win_t, 1))
