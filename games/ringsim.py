"""Ring-escape physics: two balls (red/blue) inside rotating rings with gaps.
simulate(seed) -> list of frame states + audio events. Deterministic."""
import math, random

W, H = 1080, 1920
CX, CY = 540, 1010
FPS, SUB = 30, 8
DT = 1.0 / (FPS * SUB)
G = 900.0
BALL_R = 22
N_RINGS = 14
R_MIN, R_MAX = 150, 500
MAX_T = 58.0

def make_rings(rng):
    rings = []
    for i in range(N_RINGS):
        r = R_MIN + (R_MAX - R_MIN) * i / (N_RINGS - 1)
        rings.append({'r': r, 'ang': rng.uniform(0, 2*math.pi),
                      'spd': (0.6 + 0.9*rng.random()) * (1 if i % 2 == 0 else -1),
                      'gap': math.radians(44), 'alive': True, 'hue': i / N_RINGS})
    return rings

def angdiff(a, b):
    d = (a - b + math.pi) % (2*math.pi) - math.pi
    return d

def simulate(seed):
    rng = random.Random(seed)
    rings = make_rings(rng)
    balls = [{'x': CX - 50, 'y': CY - 40, 'vx': rng.uniform(-420, -260), 'vy': rng.uniform(-200, 100), 'team': 0},
             {'x': CX + 50, 'y': CY - 40, 'vx': rng.uniform(260, 420), 'vy': rng.uniform(-200, 100), 'team': 1}]
    score = [0, 0]
    frames, events = [], []   # events: (t, kind, team, extra)
    t = 0.0
    done_t = None
    while t < MAX_T:
        for _ in range(SUB):
            t += DT
            for rg in rings:
                if rg['alive']:
                    rg['ang'] = (rg['ang'] + rg['spd'] * DT) % (2*math.pi)
            alive = [rg for rg in rings if rg['alive']]
            inner = alive[0] if alive else None
            for b in balls:
                b['vy'] += G * DT
                b['x'] += b['vx'] * DT; b['y'] += b['vy'] * DT
                if inner is None:
                    continue
                dx, dy = b['x'] - CX, b['y'] - CY
                d = math.hypot(dx, dy)
                if d + BALL_R > inner['r']:
                    a = math.atan2(dy, dx)
                    if abs(angdiff(a, inner['ang'])) < inner['gap'] / 2 - math.asin(min(1, BALL_R / inner['r'])) * 0.6:
                        inner['alive'] = False
                        score[b['team']] += 1
                        events.append((t, 'break', b['team'], rings.index(inner)))
                        alive = [rg for rg in rings if rg['alive']]
                        inner = alive[0] if alive else None
                        continue
                    nx, ny = dx / d, dy / d
                    vn = b['vx'] * nx + b['vy'] * ny
                    if vn > 0:
                        b['vx'] -= 2 * vn * nx; b['vy'] -= 2 * vn * ny
                        # small energy gain so it never dies down, capped
                        sp = math.hypot(b['vx'], b['vy'])
                        tgt = min(max(sp * 1.02, 700), 1150)
                        b['vx'] *= tgt / sp; b['vy'] *= tgt / sp
                        events.append((t, 'bounce', b['team'], rings.index(inner)))
                    pen = d + BALL_R - inner['r']
                    b['x'] -= nx * pen; b['y'] -= ny * pen
            # ball-ball collision
            b1, b2 = balls
            dx, dy = b2['x'] - b1['x'], b2['y'] - b1['y']
            d = math.hypot(dx, dy)
            if 0 < d < 2 * BALL_R:
                nx, ny = dx / d, dy / d
                rel = (b1['vx'] - b2['vx']) * nx + (b1['vy'] - b2['vy']) * ny
                if rel > 0:
                    b1['vx'] -= rel * nx; b1['vy'] -= rel * ny
                    b2['vx'] += rel * nx; b2['vy'] += rel * ny
                    events.append((t, 'clack', -1, 0))
                ov = 2 * BALL_R - d
                b1['x'] -= nx * ov / 2; b1['y'] -= ny * ov / 2
                b2['x'] += nx * ov / 2; b2['y'] += ny * ov / 2
            # escaped balls beyond outer area: keep them bouncing off screen edges loosely
            for b in balls:
                if not any(rg['alive'] for rg in rings):
                    pass
        frames.append({'t': t, 'balls': [(b['x'], b['y'], b['team']) for b in balls],
                       'rings': [(rg['r'], rg['ang'], rg['gap'], rg['alive'], rg['hue']) for rg in rings],
                       'score': tuple(score)})
        if not any(rg['alive'] for rg in rings):
            if done_t is None:
                done_t = t
            if t - done_t > 0.6:
                break
    return frames, events, score, done_t

if __name__ == '__main__':
    import sys
    res = []
    for s in range(200):
        fr, ev, sc, dt = simulate(s)
        if dt and 28 < dt < 50 and abs(sc[0] - sc[1]) == 2:
            res.append((s, round(dt, 1), sc))
    print(res[:15])
