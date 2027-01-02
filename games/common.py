import math, cairocffi as cairo, subprocess, wave, numpy as np
W, H, FPS = 1080, 1920, 30
FLAGS = {
 'DE': ('DEUTSCHLAND', 'h', ['#000000', '#DD0000', '#FFCE00'], '#FFCE00'),
 'FR': ('FRANKREICH', 'v', ['#0055A4', '#FFFFFF', '#EF4135'], '#3B7BFF'),
 'IT': ('ITALIEN', 'v', ['#009246', '#FFFFFF', '#CE2B37'], '#1DBF5E'),
 'NL': ('NIEDERLANDE', 'h', ['#AE1C28', '#FFFFFF', '#21468B'], '#FF7A1A'),
 'AT': ('ÖSTERREICH', 'h', ['#C8102E', '#FFFFFF', '#C8102E'], '#FF3B4E'),
 'PL': ('POLEN', 'h', ['#FFFFFF', '#DC143C'], '#F4F4F4'),
 'ES': ('SPANIEN', 'h', ['#AA151B', '#F1BF00', '#F1BF00', '#AA151B'], '#E8303A'),
 'BE': ('BELGIEN', 'v', ['#000000', '#FDDA24', '#EF3340'], '#FDDA24'),
 'CH': ('SCHWEIZ', 'h', ['#DA291C'], '#DA291C'),
 'SE': ('SCHWEDEN', 'h', ['#006AA7', '#FECC00', '#006AA7'], '#1E8FE0'),
 'TR': ('TÜRKEI', 'h', ['#E30A17'], '#E30A17'),
 'UA': ('UKRAINE', 'h', ['#0057B7', '#FFD700'], '#2F80ED'),
 'IE': ('IRLAND', 'v', ['#169B62', '#FFFFFF', '#FF883E'], '#1DBF5E'),
 'RO': ('RUMÄNIEN', 'v', ['#002B7F', '#FCD116', '#CE1126'], '#FCD116'),
 'HU': ('UNGARN', 'h', ['#CE2939', '#FFFFFF', '#477050'], '#E04050'),
 'BG': ('BULGARIEN', 'h', ['#FFFFFF', '#00966E', '#D62612'], '#19B27F'),
 'LT': ('LITAUEN', 'h', ['#FDB913', '#006A44', '#C1272D'], '#FDB913'),
 'EE': ('ESTLAND', 'h', ['#0072CE', '#000000', '#FFFFFF'], '#2F8FE8'),
 'LU': ('LUXEMBURG', 'h', ['#EA141D', '#FFFFFF', '#51ADDA'], '#51ADDA'),
 'DK': ('DÄNEMARK', 'h', ['#C8102E'], '#E8203E'),
 'NO': ('NORWEGEN', 'h', ['#BA0C2F'], '#E03050'),
 'FI': ('FINNLAND', 'h', ['#FFFFFF'], '#5A8FE0'),
 'JP': ('JAPAN', 'h', ['#FFFFFF'], '#FF3355'),
 'CZ': ('TSCHECHIEN', 'h', ['#FFFFFF', '#D7141A'], '#2F6FD0'),
 'PT': ('PORTUGAL', 'v', ['#006600', '#006600', '#FF0000', '#FF0000', '#FF0000'], '#22AA44'),
 'GR': ('GRIECHENLAND', 'h', ['#0D5EAF', '#FFFFFF'] * 4 + ['#0D5EAF'], '#3A86E0'),
}
NORDIC = {'DK': ('#FFFFFF', None), 'NO': ('#FFFFFF', '#00205B'), 'FI': ('#002F6C', None), 'SE': ('#FECC00', None)}
def hx(c): return tuple(int(c[i:i+2], 16) / 255 for i in (1, 3, 5))
def tcol(code): return hx(FLAGS[code][3])
def tname(code): return FLAGS[code][0]
def flag(ctx, x, y, r, code, shine=True):
    _, o, cols, _ = FLAGS[code]
    ctx.save(); ctx.new_path(); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.clip()
    n = len(cols)
    for i, c in enumerate(cols):
        ctx.set_source_rgb(*hx(c))
        if o == 'h': ctx.rectangle(x - r, y - r + 2 * r * i / n, 2 * r, 2 * r / n + 1)
        else: ctx.rectangle(x - r + 2 * r * i / n, y - r, 2 * r / n + 1, 2 * r)
        ctx.fill()
    if code == 'CH':
        ctx.set_source_rgb(1, 1, 1); a, b = r * .2, r * .62
        ctx.rectangle(x - a, y - b, 2 * a, 2 * b); ctx.rectangle(x - b, y - a, 2 * b, 2 * a); ctx.fill()
    if code == 'TR':
        ctx.set_source_rgb(1, 1, 1); ctx.arc(x - r * .15, y, r * .5, 0, 6.29); ctx.fill()
        ctx.set_source_rgb(*hx('#E30A17')); ctx.arc(x - r * .02, y, r * .4, 0, 6.29); ctx.fill()
    if code in NORDIC:
        outer, inner = NORDIC[code]
        for col_, wdt in ((outer, .36), (inner, .18)):
            if not col_: continue
            ctx.set_source_rgb(*hx(col_)); ctx.rectangle(x - r * .35 - r * wdt / 2, y - r, r * wdt, 2 * r); ctx.rectangle(x - r, y - r * wdt / 2, 2 * r, r * wdt); ctx.fill()
    if code == 'JP':
        ctx.set_source_rgb(*hx('#BC002D')); ctx.arc(x, y, r * .45, 0, 6.29); ctx.fill()
    if code == 'CZ':
        ctx.set_source_rgb(*hx('#11457E')); ctx.move_to(x - r, y - r); ctx.line_to(x + r * .1, y); ctx.line_to(x - r, y + r); ctx.close_path(); ctx.fill()
    if code == 'PT':
        ctx.set_source_rgb(*hx('#FFE000')); ctx.arc(x - r * .2, y, r * .3, 0, 6.29); ctx.fill()
    if code == 'GR':
        ctx.set_source_rgb(*hx('#0D5EAF')); ctx.rectangle(x - r, y - r, r * 1.1, r * 1.1); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.rectangle(x - r, y - r + r * .44, r * 1.1, r * .22); ctx.rectangle(x - r + r * .44, y - r, r * .22, r * 1.1); ctx.fill()
    if shine:
        g = cairo.RadialGradient(x - r * .35, y - r * .4, r * .1, x, y, r * 1.1)
        g.add_color_stop_rgba(0, 1, 1, 1, .35); g.add_color_stop_rgba(.6, 1, 1, 1, 0); g.add_color_stop_rgba(1, 0, 0, 0, .35)
        ctx.set_source(g); ctx.paint()
    ctx.restore()
    ctx.set_source_rgb(1, 1, 1); ctx.set_line_width(max(2, r * .12)); ctx.new_path(); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.stroke()
def text(ctx, txt, x, y, size, col=(1, 1, 1), alpha=1, face='Anton', anchor='c', outline=True):
    ctx.select_font_face(face); ctx.set_font_size(size)
    e = ctx.text_extents(txt); w = e[4]
    xx = x - w / 2 if anchor == 'c' else (x if anchor == 'l' else x - w)
    ctx.new_path(); ctx.move_to(xx, y); ctx.text_path(txt)
    if outline:
        ctx.set_source_rgba(0, 0, 0, .8 * alpha); ctx.set_line_width(size * .12); ctx.stroke_preserve()
    ctx.set_source_rgba(*col, alpha); ctx.fill(); ctx.new_path()
    return w
def fit_text(ctx, txt, x, y, size, maxw, **kw):
    ctx.select_font_face(kw.get('face', 'Anton')); ctx.set_font_size(size)
    w = ctx.text_extents(txt)[4]
    if w > maxw: size *= maxw / w
    return text(ctx, txt, x, y, size, **kw)
import colorsys
def rgb(h): return colorsys.hsv_to_rgb(h, .65, 1)
def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def background(ctx, c1=(.09, .10, .20), c2=(.02, .02, .05)):
    g = cairo.RadialGradient(W / 2, H * .5, 50, W / 2, H * .5, 1300)
    g.add_color_stop_rgb(0, *c1); g.add_color_stop_rgb(1, *c2); ctx.set_source(g); ctx.paint()
class Encoder:
    def __init__(self, out):
        self.p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    def write(self, surf): self.p.stdin.write(bytes(surf.get_data()))
    def close(self): self.p.stdin.close(); self.p.wait()
# --- audio ---
SR = 44100
PENTA = [0, 2, 4, 7, 9]
def _note(f, dur, kind):
    n = int(dur * SR); t = np.arange(n) / SR
    if kind == 'pluck': s = (np.sin(2*np.pi*f*t) + .3*np.sin(4*np.pi*f*t)) * np.exp(-t*12)
    elif kind == 'blip': s = np.sign(np.sin(2*np.pi*f*t)) * .35 * np.exp(-t*30)
    elif kind == 'chime': s = (np.sin(2*np.pi*f*t) + .5*np.sin(3*np.pi*f*t) + .3*np.sin(4*np.pi*f*t)) * np.exp(-t*3)
    elif kind == 'roar':
        z = np.random.default_rng(int(f)).standard_normal(n); z = np.convolve(z, np.ones(12) / 12, 'same')
        s = z * np.minimum(1, t / .25) * np.exp(-np.maximum(0, t - .5) * 2.2) * 2.5
    elif kind == 'whistle':
        s = np.sin(2*np.pi*f*t + 3*np.sin(2*np.pi*28*t)) * np.minimum(1, t/.02) * np.minimum(1, (dur - t)/.05) * .6
    else: s = np.random.default_rng(int(f)).standard_normal(n) * np.exp(-t*60)
    s[:min(150, n)] *= np.linspace(0, 1, min(150, n)); return s
def synth(events, dur, out):
    """events: list of (t, kind, midi, gain)"""
    n = int(dur * SR) + SR; mix = np.zeros(n)
    for t, kind, midi, g in events:
        f = 440 * 2 ** ((midi - 69) / 12)
        d = {'pluck': .3, 'blip': .12, 'chime': 1.0, 'click': .03, 'roar': 2.2, 'whistle': .45}[kind]
        s = _note(f, d, kind) * g; i = int(t * SR); s = s[:max(0, n - i)]; mix[i:i+len(s)] += s
    mix = mix[:int(dur * SR)]; mix = np.tanh(mix * 1.2)
    mix = mix / max(1e-6, np.abs(mix).max()) * .9
    w = wave.open(out, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()
def mux(video, audio, out):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', video, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-af', 'loudnorm=I=-14:TP=-1.5', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', out], check=True)
