"""Create N new country-game Shorts. python3 daily.py [N=2] -> prints output paths. Keeps history in history_games.json."""
import sys, os, json, random, subprocess, datetime, re
from common import FLAGS
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
HIST = os.path.join(HERE, 'history_games.json')
hist = json.load(open(HIST)) if os.path.exists(HIST) else {'ptr': 0, 'videos': []}
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2
GAMES = ['football', 'marble', 'royale', 'ring', 'dig', 'territory']
ALL = list(FLAGS)
BIG = ['DE', 'FR', 'IT', 'ES', 'NL', 'AT', 'PL', 'TR', 'CH', 'PT', 'BE', 'SE', 'UA', 'GR', 'DK', 'CZ']
RIVALS = [('DE', 'FR'), ('DE', 'NL'), ('DE', 'AT'), ('DE', 'IT'), ('DE', 'ES'), ('DE', 'PL'), ('DE', 'CH'), ('DE', 'TR'), ('FR', 'IT'), ('ES', 'PT'),
          ('NL', 'BE'), ('AT', 'CH'), ('SE', 'NO'), ('DK', 'SE'), ('DE', 'DK'), ('DE', 'CZ'), ('IT', 'ES'), ('FR', 'ES'), ('DE', 'PT'), ('GR', 'TR'),
          ('PL', 'CZ'), ('DE', 'JP'), ('FI', 'SE'), ('DE', 'UA'), ('HU', 'AT'), ('DE', 'BE'), ('IE', 'NL'), ('RO', 'HU')]
used_pairs = {tuple(v['codes']) for v in hist['videos'] if len(v['codes']) == 2}
rng = random.Random()
def pick_pair():
    fresh = [p for p in RIVALS if p not in used_pairs and p[::-1] not in used_pairs]
    if not fresh:
        fresh = [(a, b) for a in BIG for b in ALL if a != b and (a, b) not in used_pairs and (b, a) not in used_pairs]
    p = list(rng.choice(fresh)); rng.shuffle(p) if rng.random() < .3 else None; return p
def pick_set(n):
    s = ['DE'] if rng.random() < .7 else []
    pool = [c for c in BIG if c not in s]; rng.shuffle(pool)
    while len(s) < n - 1: s.append(pool.pop())
    s.append(rng.choice([c for c in ALL if c not in s]))   # one surprise country
    rng.shuffle(s); return s
def run(cmd): return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
def search(game, codes):
    for _ in range(40):
        seed = rng.randrange(1, 10 ** 6)
        if game == 'territory': return seed
        if game == 'ring':
            o = run(['python3', '-c', f'import ringsim;ringsim.BALL_R=32;f,e,s,d=ringsim.simulate({seed});print(d,s[0],s[1])']).split()
            d, a, b = float(o[0]) if o[0] != 'None' else 0, int(o[1]), int(o[2])
            if 25 < d < 45 and a != b and abs(a - b) <= 2: return seed
            continue
        if game == 'dig': o = run(['python3', 'dig.py', str(seed), 'x', ','.join(codes), '--search', 'x', '32'])
        else: o = run(['python3', f'{game}.py', str(seed), 'x', ','.join(codes), '--search'])
        nums = [float(x) for x in re.findall(r'-?\d+\.?\d*', o)]
        if game == 'football':
            sc = re.findall(r'\[(\d+), (\d+)\]', o)[0]; a, b = int(sc[0]), int(sc[1])
            if a + b >= 3 and a != b: return seed
        elif game == 'marble':
            if 20 < nums[1] < 30: return seed
        elif game == 'royale':
            if 22 < nums[1] < 38: return seed
        elif game == 'dig':
            fins = re.findall(r'\[([\d., ]*)\]', o)[0]
            f = [float(x) for x in fins.split(',') if x.strip()]
            if len(f) >= 3 and f[0] < 42: return seed
    return seed
TITLES = {'football': 'Fußball-Duell', 'marble': 'Murmelrennen', 'royale': 'Nur ein Land überlebt', 'ring': 'Ringe-Duell', 'dig': 'Wer gräbt sich zuerst durch', 'territory': 'Revierkampf'}
outdir = '/home/claude/daily'; os.makedirs(outdir, exist_ok=True)
today = datetime.date.today().isoformat()
made = []
for i in range(N):
    game = GAMES[hist['ptr'] % len(GAMES)]; hist['ptr'] += 1
    codes = pick_pair() if game in ('football', 'ring') else pick_set({'marble': 8, 'royale': 8, 'dig': 4, 'territory': 4}[game])
    seed = search(game, codes)
    tmp = f'/tmp/daily_{i}.mp4'
    name = f"{today}_{i+1}_{TITLES[game].lower().replace(' ', '-').replace('ß', 'ss').replace('ä', 'ae').replace('ü', 'ue').replace('ö', 'oe')}_{'-'.join(codes[:2]).lower()}.mp4"
    final = os.path.join(outdir, name)
    if game == 'ring':
        run(['python3', 'render_flags.py', str(seed), tmp, 'x', 'x', ','.join(codes)])
        run(['python3', 'audio.py', tmp + '.events.json', tmp + '.wav'])
    elif game == 'dig': run(['python3', 'dig.py', str(seed), tmp, ','.join(codes), 'x', 'x', '32'])
    else: run(['python3', f'{game}.py', str(seed), tmp, ','.join(codes)])
    from common import mux; mux(tmp, tmp + '.wav', final)
    hist['videos'].append({'date': today, 'game': game, 'codes': codes, 'seed': seed, 'file': name})
    made.append((final, game, codes))
    json.dump(hist, open(HIST, 'w'), indent=1)
for f, g, c in made: print('VIDEO', f, g, ','.join(c))
