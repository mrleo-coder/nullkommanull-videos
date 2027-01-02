"""Render ring-escape Short. Usage: python3 render.py SEED out.mp4 [--stills t1,t2,...]"""
import sys, math, colorsys, random, subprocess, os
import numpy as np, cairocffi as cairo
import ringsim, json as _j
ringsim.BALL_R = 32
from ringsim import simulate, W, H, CX, CY, FPS
BALL_R = 32

FLAGS = {
 'DE': ('DEUTSCHLAND', 'h', ['#000000', '#DD0000', '#FFCE00'], '#FFCE00'),
 'FR': ('FRANKREICH', 'v', ['#0055A4', '#FFFFFF', '#EF4135'], '#3B7BFF'),
 'IT': ('ITALIEN', 'v', ['#009246', '#FFFFFF', '#CE2B37'], '#1DBF5E'),
 'NL': ('NIEDERLANDE', 'h', ['#AE1C28', '#FFFFFF', '#21468B'], '#FF7A1A'),
 'AT': ('ÖSTERREICH', 'h', ['#C8102E', '#FFFFFF', '#C8102E'], '#FF3B4E'),
 'PL': ('POLEN', 'h', ['#FFFFFF', '#DC143C'], '#FF4466'),
 'ES': ('SPANIEN', 'h', ['#AA151B', '#F1BF00', '#F1BF00', '#AA151B'], '#F1BF00'),
 'BE': ('BELGIEN', 'v', ['#000000', '#FDDA24', '#EF3340'], '#FDDA24'),
}
def hx(c): return tuple(int(c[i:i+2], 16) / 255 for i in (1, 3, 5))
from common import FLAGS as _F, flag as _cflag
FLAGS.update(_F)
CODES = sys.argv[5].split(',') if len(sys.argv) > 5 else ['DE', 'FR']
TEAM = [(hx(FLAGS[c][3]), FLAGS[c][0]) for c in CODES]
def flag(ctx, x, y, r, code):
    _, o, cols, _ = FLAGS[code]
    ctx.save(); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.clip()
    n = len(cols)
    for i, c in enumerate(cols):
        ctx.set_source_rgb(*hx(c))
        if o == 'h': ctx.rectangle(x - r, y - r + 2 * r * i / n, 2 * r, 2 * r / n + 1)
        else: ctx.rectangle(x - r + 2 * r * i / n, y - r, 2 * r / n + 1, 2 * r)
        ctx.fill()
    g = cairo.RadialGradient(x - r * .35, y - r * .4, r * .1, x, y, r * 1.1)
    g.add_color_stop_rgba(0, 1, 1, 1, .35); g.add_color_stop_rgba(.6, 1, 1, 1, 0); g.add_color_stop_rgba(1, 0, 0, 0, .35)
    ctx.set_source(g); ctx.paint(); ctx.restore()
END_HOLD = 3.0

def rgb_h(h, s=0.75, v=1.0):
    return colorsys.hsv_to_rgb(h, s, v)

def font(ctx, name, size, bold=False):
    ctx.select_font_face(name, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)

def ctext(ctx, txt, y, size, col, face='Anton', alpha=1.0, scale=1.0):
    font(ctx, face, size * scale)
    ext = ctx.text_extents(txt)
    ctx.set_source_rgba(*col, alpha)
    ctx.move_to(W / 2 - ext[4] / 2, y)
    ctx.show_text(txt)

def ease(x):
    x = max(0, min(1, x)); return 1 - (1 - x) ** 3

def main():
    seed = int(sys.argv[1]); out = sys.argv[2]
    stills = [float(v) for v in sys.argv[4].split(',')] if len(sys.argv) > 4 and sys.argv[3] == '--stills' else None
    frames, events, score, done_t = simulate(seed)
    breaks = [(t, team, idx) for (t, k, team, idx) in events if k == 'break']
    # particles per break (deterministic)
    prng = random.Random(seed * 7 + 1)
    parts = []
    for (t, team, idx) in breaks:
        r = frames[0]['rings'][idx][0]; hue = frames[0]['rings'][idx][4]
        for _ in range(70):
            a = prng.uniform(0, 2 * math.pi); sp = prng.uniform(120, 520)
            parts.append((t, CX + r * math.cos(a), CY + r * math.sin(a), sp * math.cos(a), sp * math.sin(a) - 100, hue, prng.uniform(4, 9)))
    n_end = int(END_HOLD * FPS)
    total = len(frames) + n_end
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    # static background
    bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); bctx = cairo.Context(bg)
    grad = cairo.RadialGradient(CX, CY, 50, CX, CY, 1300)
    grad.add_color_stop_rgb(0, 0.09, 0.10, 0.20); grad.add_color_stop_rgb(1, 0.02, 0.02, 0.05)
    bctx.set_source(grad); bctx.paint()
    trails = {0: [], 1: []}
    ff = None
    if not stills:
        ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    want = set(int(s * FPS) for s in stills) if stills else None
    prev_score = (0, 0); pop = [-9, -9]
    for fi in range(total):
        fr = frames[min(fi, len(frames) - 1)]
        t = fi / FPS
        sc = fr['score']
        for k in (0, 1):
            if sc[k] != prev_score[k]: pop[k] = t
        prev_score = sc
        for b in fr['balls']:
            trails[b[2]].append((b[0], b[1])); trails[b[2]] = trails[b[2]][-10:]
        if want is not None and fi not in want:
            continue
        ctx.set_source_surface(bg); ctx.paint()
        # rings
        for (r, ang, gap, alive, hue) in fr['rings']:
            if not alive: continue
            col = rgb_h(hue, 0.7, 1.0)
            a0, a1 = ang + gap / 2, ang - gap / 2 + 2 * math.pi
            for lw, al in ((26, 0.10), (16, 0.18), (9, 1.0)):
                ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                ctx.set_source_rgba(*col, al); ctx.new_path(); ctx.arc(CX, CY, r, a0, a1); ctx.stroke()
        # particles
        for (pt, x0, y0, vx, vy, hue, sz) in parts:
            age = t - pt
            if 0 <= age < 1.1:
                x = x0 + vx * age; y = y0 + vy * age + 450 * age * age
                ctx.set_source_rgba(*rgb_h(hue, 0.6, 1.0), 1 - age / 1.1)
                ctx.arc(x, y, sz * (1 - age / 1.3), 0, 2 * math.pi); ctx.fill()
        # ball trails + balls
        for k in (0, 1):
            col = TEAM[k][0]
            tr = trails[k]
            for i, (x, y) in enumerate(tr[:-1]):
                ctx.set_source_rgba(*col, 0.05 + 0.25 * i / len(tr))
                ctx.arc(x, y, BALL_R * (0.4 + 0.6 * i / len(tr)), 0, 2 * math.pi); ctx.fill()
        for (x, y, k) in fr['balls']:
            col = TEAM[k][0]
            ctx.set_source_rgba(*col, 0.25); ctx.arc(x, y, BALL_R * 1.8, 0, 2 * math.pi); ctx.fill()
            flag(ctx, x, y, BALL_R, CODES[k])
            ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(4); ctx.arc(x, y, BALL_R, 0, 2 * math.pi); ctx.stroke()
        # scoreboard
        for k, x in ((0, 300), (1, 780)):
            col, name = TEAM[k]
            s = 1 + 0.35 * max(0, 1 - (t - pop[k]) / 0.25)
            ctx.save(); ctx.translate(x, 330); ctx.scale(s, s)
            flag(ctx, 0, 0, 95, CODES[k]); ctx.set_source_rgba(0, 0, 0, .45); ctx.arc(0, 0, 95, 0, 2 * math.pi); ctx.fill()
            ctx.set_source_rgb(*col); ctx.set_line_width(6); ctx.arc(0, 0, 95, 0, 2 * math.pi); ctx.stroke()
            font(ctx, 'Anton', 110); txt = str(sc[k]); e = ctx.text_extents(txt)
            ctx.move_to(-e[4] / 2, 40); ctx.text_path(txt); ctx.set_source_rgb(0, 0, 0); ctx.set_line_width(8); ctx.stroke_preserve(); ctx.set_source_rgb(1, 1, 1); ctx.fill()
            ctx.restore()
            font(ctx, 'Archivo Black', 34 if len(name) < 11 else 28); e = ctx.text_extents(name)
            ctx.set_source_rgb(*col); ctx.move_to(x - e[4] / 2, 480); ctx.show_text(name)
        ctext(ctx, 'VS', 355, 70, (1, 1, 1), alpha=0.8)
        ctext(ctx, 'WELCHES LAND KNACKT MEHR RINGE?', 160, 58, (1, 1, 1))
        # hook overlay first 2.2 s
        if t < 2.2:
            a = 1 if t < 1.6 else 1 - (t - 1.6) / 0.6
            ctx.set_source_rgba(0, 0, 0, 0.45 * a); ctx.rectangle(0, 1600, W, 220); ctx.fill()
            ctext(ctx, f'DEIN TIPP? {TEAM[0][1]} ODER {TEAM[1][1]}', 1735, 50, (1, 0.85, 0.25), alpha=a)
        # end banner
        if done_t and t > done_t + 0.3:
            win = 0 if score[0] > score[1] else 1
            p = ease((t - done_t - 0.3) / 0.5)
            ctx.set_source_rgba(0, 0, 0, 0.6 * p); ctx.rectangle(0, 0, W, H); ctx.fill()
            ctext(ctx, f'{TEAM[win][1]} GEWINNT', 960, 150 if len(TEAM[win][1]) < 9 else 112, TEAM[win][0], alpha=p, scale=0.7 + 0.3 * p)
            ctext(ctx, f'{score[0]} : {score[1]}', 1130, 120, (1, 1, 1), alpha=p)
            ctext(ctx, 'Hattest du recht? Schreib es in die Kommentare', 1300, 40, (1, 1, 1), face='DM Sans', alpha=p)
        if ff:
            ff.stdin.write(bytes(surf.get_data()))
        else:
            surf.write_to_png(f'{out}_{fi/FPS:05.1f}.png')
    if ff:
        ff.stdin.close(); ff.wait()
    # audio events dump for synth
    import json
    json.dump({'events': events, 'dur': total / FPS, 'done_t': done_t}, open(out + '.events.json', 'w'))

flag = _cflag
main()
