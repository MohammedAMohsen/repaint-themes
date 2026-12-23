#!/usr/bin/env python3
# engine.py — the color engine of Repaint: OKLab math, theme derivation, wallpaper palettes.
# Part of Repaint · https://github.com/MohammedAMohsen/repaint-themes · GPL-3.0-or-later
# Same formulas as the web page (engine.js), so a theme gives the same colors everywhere.
import json, math, os, random, subprocess
from urllib.parse import unquote, urlparse

APP_DIR = os.path.dirname(os.path.abspath(__file__))
TOOL_VERSION = 7
_HOME = os.path.expanduser('~')
CONFIG = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.join(_HOME, '.config'), 'repaint', 'settings.json')
STATE = os.path.join(os.environ.get('XDG_STATE_HOME') or os.path.join(_HOME, '.local/state'), 'repaint')
CURRENT = os.path.join(STATE, 'current.json')

# ---------- color math ----------
_cbrt = getattr(math, 'cbrt', lambda x: math.copysign(abs(x) ** (1 / 3), x))
def _lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def _gam(c): return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
def hex2rgb(h): return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
def rgb2hex(rgb): return '#' + ''.join('%02x' % int(math.floor(min(1, max(0, v)) * 255 + 0.5)) for v in rgb)

def rgb2lab(rgb):
    r, g, b = map(_lin, rgb)
    l = _cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = _cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = _cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s]

def _lab2lin(L, a, b):
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3
    return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s]

def _in_gamut(lin): return all(-1e-4 <= v <= 1 + 1e-4 for v in lin)

def lab2hex(lab):
    # keep lightness and hue, reduce chroma until the color fits sRGB
    L, a, b = min(1, max(0, lab[0])), lab[1], lab[2]
    lin = _lab2lin(L, a, b)
    if not _in_gamut(lin):
        lo, hi = 0.0, 1.0
        for _ in range(24):
            k = (lo + hi) / 2
            if _in_gamut(_lab2lin(L, a * k, b * k)):
                lo = k
            else:
                hi = k
        lin = _lab2lin(L, a * lo, b * lo)
    return rgb2hex([_gam(min(1, max(0, v))) for v in lin])

def lab(h): return rgb2lab(hex2rgb(h))
def lum(h):
    r, g, b = map(_lin, hex2rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b
def cr(x, y):
    a, b = lum(x), lum(y)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)
def chroma(h):
    _, a, b = lab(h)
    return math.hypot(a, b)
def hue(h):
    _, a, b = lab(h)
    return math.degrees(math.atan2(b, a)) % 360
def delta(x, y):
    a, b = lab(x), lab(y)
    return math.dist(a, b)

# ---------- themes ----------
def load_themes():
    with open(os.path.join(APP_DIR, 'themes.json'), encoding='utf-8') as f:
        return json.load(f)

THEMES = load_themes()

def _load_light():
    try:
        with open(os.path.join(APP_DIR, 'light.json'), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {'schemes': {}, 'map': {}}

LIGHT = _load_light()  # official light versions of theme families (iTerm2-Color-Schemes)
REF = {'yBg': '#222222', 'yFg': '#f2f2f2', 'aBg': '#222226', 'aFg': '#ffffff'}

def derive(t):
    # text contrast stays in the comfortable band 7:1 … 13:1 (same hue, lightness nudged)
    fg, FL = t['fg'], lab(t['fg'])
    i = 0
    while i < 60 and cr(fg, t['bg']) < 7:
        FL = [FL[0] + 0.005, FL[1], FL[2]]; fg = lab2hex(FL); i += 1
    i = 0
    while i < 60 and cr(fg, t['bg']) > 13:
        FL = [FL[0] - 0.005, FL[1], FL[2]]; fg = lab2hex(FL); i += 1
    B, F = lab(t['bg']), lab(fg)

    def at(k):
        if k >= 0:
            return lab2hex([B[j] + (F[j] - B[j]) * k for j in range(3)])
        return lab2hex([max(0.02, B[0] + (F[0] - B[0]) * k), B[1], B[2]])

    def pos(h, bg, f): return (lab(h)[0] - lab(bg)[0]) / (lab(f)[0] - lab(bg)[0])
    def from_yaru(h): return at(pos(h, REF['yBg'], REF['yFg']))
    def from_adw(h): return at(pos(h, REF['aBg'], REF['aFg']))

    p = {'window': t['bg'], 'fg': fg, 'fgAdjusted': fg != t['fg'],
         'view': from_adw('#1d1d20'), 'headerbar': from_adw('#2e2e32'), 'sidebar': from_adw('#2e2e32'),
         'sidebarBackdrop': from_adw('#28282c'), 'popover': from_adw('#36363a'), 'thumbnail': from_adw('#39393d'),
         'dock': from_yaru('#131313'), 'border': from_adw('#1b1b1e'),
         'card': from_adw('#353539'), 'button': from_adw('#414145'), 'ac': t['ac']}
    dark = lab2hex([0.2, B[1] * 0.6, B[2] * 0.6])
    p['afg'] = '#ffffff' if cr(t['ac'], '#ffffff') >= cr(t['ac'], dark) else dark
    A, txt = lab(t['ac']), t['ac']
    i = 0
    while i < 40 and cr(txt, t['bg']) < 4.5:
        A = [A[0] + 0.01, A[1], A[2]]; txt = lab2hex(A); i += 1
    p['acText'] = txt
    cr_text = cr(fg, t['bg'])
    p['checks'] = {'text': cr_text, 'sidebarText': cr(fg, p['sidebar']), 'accentUI': cr(t['ac'], t['bg']),
                   'onAccent': cr(p['afg'], t['ac']), 'accentText': cr(p['acText'], t['bg'])}
    p['eye'] = 7 <= cr_text <= 10 and chroma(t['ac']) <= 0.13 and lab(t['bg'])[0] >= 0.24
    p['temp'] = t['temp']
    return p

def semantic(normal, bright, bg):
    # a terminal color that reads on the background (≥3:1), brightened if needed
    c = next((x for x in (normal, bright) if cr(x, bg) >= 3), bright)
    L = lab(c)
    i = 0
    while i < 40 and cr(c, bg) < 3:
        L = [L[0] + 0.01, L[1], L[2]]; c = lab2hex(L); i += 1
    return c

def on_color(c, bg):
    B = lab(bg)
    dark = lab2hex([0.2, B[1] * 0.6, B[2] * 0.6])
    return '#ffffff' if cr(c, '#ffffff') >= cr(c, dark) else dark

def readable(c, bg, minimum=4.5):
    L, x = lab(c), c
    i = 0
    while i < 50 and cr(x, bg) < minimum:
        L = [L[0] + 0.01, L[1], L[2]]; x = lab2hex(L); i += 1
    return x

WIN = {'red': [(0, 45), (330, 360)], 'green': [(110, 180)], 'yellow': [(45, 110)]}
FALLBACK = {'red': '#e01b24', 'green': '#2ec27e', 'yellow': '#e5a50a'}
def in_win(c, k): return chroma(c) > 0.05 and any(a <= hue(c) <= b for a, b in WIN[k])

def apart_from_accent(c, ac, bg):
    # a Delete button must not look like an OK button: red stays clearly apart from the accent
    if delta(c, ac) >= 0.1:
        return c
    L, a, b = lab(c)
    ch, h0, hA = max(math.hypot(a, b), 0.15), math.atan2(b, a), hue(ac)
    for deg in range(5, 50, 5):
        first = 1 if hue(c) >= hA else -1
        for sgn in (first, -first):
            h = h0 + sgn * deg * math.pi / 180
            x0 = lab2hex([L, ch * math.cos(h), ch * math.sin(h)])
            x = semantic(x0, x0, bg)
            if in_win(x, 'red') and delta(x, ac) >= 0.1:
                return x
    return c

def derive_full(t, light_style='pure'):
    p = derive(t)
    sem = {}
    for k, i in (('red', 1), ('green', 2), ('yellow', 3)):
        cands = [x for x in (t['term'][i], t['term'][i + 8]) if in_win(x, k)]
        c = semantic(cands[0] if cands else FALLBACK[k], cands[1] if len(cands) > 1 else (cands[0] if cands else FALLBACK[k]), t['bg'])
        if k == 'red':
            c = apart_from_accent(c, t['ac'], t['bg'])
        fg, bgc, L = on_color(c, t['bg']), c, lab(c)
        j = 0
        while j < 60 and cr(fg, bgc) < 4.5:
            L = [L[0] - 0.01, L[1], L[2]]; bgc = lab2hex(L); fg = '#ffffff'; j += 1
        sem[k], sem[k + 'Fg'], sem[k + 'Text'] = bgc, fg, readable(c, t['bg'])
    # light mode, "pure white": Ubuntu's light surfaces; the accent darkened until white text reads on it (4.5:1)
    L, acL = lab(t['ac']), t['ac']
    i = 0
    while i < 80 and cr(acL, '#ffffff') < 4.5:
        L = [L[0] - 0.01, L[1], L[2]]; acL = lab2hex(L); i += 1
    p['sem'] = sem
    if light_style == 'theme':
        p['light'] = light_palette(t)
    else:
        p['light'] = {'style': 'pure', 'ac': acL, 'afg': '#ffffff', 'acText': acL}
    dark = {k: p[k] for k in ('window', 'view', 'headerbar', 'sidebar', 'sidebarBackdrop', 'popover', 'thumbnail', 'fg', 'ac', 'afg', 'acText', 'dock')}
    dark.update(sem)
    light = {k: v for k, v in p['light'].items() if k != 'term'}
    term = {'bg': t['bg'], 'fg': p['fg'], 'c': t['term']}
    if 'term' in p['light']:
        term['light'] = p['light']['term']
    src = {k: t[k] for k in ('id', 'n', 'bg', 'fg', 'ac', 'temp', 'term') if k in t}
    p['json'] = {'tool': TOOL_VERSION, 'id': t['id'], 'name': t['n'], 'dark': dark, 'light': light, 'term': term, 'src': src}
    return p

# ---------- light mode, "theme colors" ----------
ADW_LIGHT = {'bg': '#fafafb', 'fg': '#323235'}  # libadwaita's light window background and text

def _towards(c, bg, need, darker):
    """Move c's lightness (darker or lighter) until it reaches contrast `need` against bg."""
    L, x = lab(c), c
    i = 0
    while i < 100 and cr(x, bg) < need:
        L = [max(0.0, L[0] - 0.01) if darker else min(1.0, L[0] + 0.01), L[1], L[2]]; x = lab2hex(L); i += 1
    return x

def _band(fg, bg, lo=7.0, hi=13.0):
    # text stays in the comfortable band, like the dark themes
    L, x = lab(fg), fg
    away = -0.005 if L[0] < lab(bg)[0] else 0.005
    i = 0
    while i < 120 and cr(x, bg) < lo:
        L = [L[0] + away, L[1], L[2]]; x = lab2hex(L); i += 1
    i = 0
    while i < 120 and cr(x, bg) > hi:
        L = [L[0] - away, L[1], L[2]]; x = lab2hex(L); i += 1
    return x

def light_source(t):
    """The official light version of a theme's family, or None (then one is made from its colors)."""
    name = LIGHT['map'].get(t.get('id'))
    return (name, LIGHT['schemes'][name]) if name in LIGHT.get('schemes', {}) else (None, None)

def _hue_apart(x, y):
    d = abs(hue(x) - hue(y)) % 360
    return min(d, 360 - d)

def _chroma_at_least(c, floor):
    L, a, b = lab(c)
    ch = math.hypot(a, b)
    if ch >= floor or ch < 0.02:  # grays stay gray
        return c
    h = math.atan2(b, a)
    return lab2hex([L, floor * math.cos(h), floor * math.sin(h)])

def _danger(c):
    """Light style's Delete button: a clear red that white text reads on (4.5:1)."""
    return _towards(_chroma_at_least(c, 0.15), '#ffffff', 4.5, True)

DANGER_HUE = 27  # OKLab hue of GNOME's destructive red (#e01b24)

def _apart_light(c, ac, bg):
    # the Delete red moves away from a red-ish accent until the two read as different buttons — 25 degrees of
    # hue and dE 0.10 apart, a little stronger if needed — choosing, among the reds that do, the one nearest
    # GNOME's own red, so it still reads as "danger" (crimson or scarlet, never purple)
    L = lab(c)[0]
    found, best, score = [], c, -1.0
    for level, ch in enumerate((max(math.hypot(*lab(c)[1:]), 0.15), 0.18, 0.21)):
        for hdeg in list(range(0, 50, 5)) + list(range(330, 360, 5)):
            h = math.radians(hdeg)
            x = _danger(lab2hex([L, ch * math.cos(h), ch * math.sin(h)]))
            if not in_win(x, 'red'):
                continue
            sc = min(delta(x, ac) / 0.10, _hue_apart(x, ac) / 25.0)
            if sc >= 1:
                d = min(abs(hue(x) - DANGER_HUE), 360 - abs(hue(x) - DANGER_HUE))
                found.append((round(d / 5), level, x))
            elif sc > score:
                best, score = x, sc
    return min(found)[2] if found else best

def light_palette(t):
    name, sch = light_source(t)
    if sch:
        bg, fg0, term = sch['bg'], sch['fg'], list(sch['c'])
        # the accent keeps its role: the same terminal slot in the light version
        slots = [1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 13, 14]
        i = min(slots, key=lambda k: delta(t['term'][k], t['ac']))
        # only when the accent really is that slot's color; otherwise the theme's own accent, darkened below
        ac0 = term[i] if delta(t['term'][i], t['ac']) < 0.06 else t['ac']
        source = 'official:' + name
    else:
        # made from the theme: the paper keeps the theme's identity — a light tint of its background color
        # (Dracula's violet, Nord's blue); a gray theme takes its text's tint, and a pure gray one its accent's
        F, Bd, A = lab(t['fg']), lab(t['bg']), lab(t['ac'])
        cf, cb = math.hypot(F[1], F[2]), math.hypot(Bd[1], Bd[2])
        if cb >= 0.01:
            h, c = math.atan2(Bd[2], Bd[1]), min(max(cb * 0.8, 0.012), 0.024)
        elif cf >= 0.008:
            h, c = math.atan2(F[2], F[1]), min(cf * 1.1, 0.032)
        else:
            h, c = math.atan2(A[2], A[1]), 0.010
        bg = lab2hex([0.955, c * math.cos(h), c * math.sin(h)])
        hb, c2 = math.atan2(Bd[2], Bd[1]), min(cb * 1.2, 0.04)
        fg0 = lab2hex([0.32, c2 * math.cos(hb), c2 * math.sin(hb)])
        term = list(t['term'])
        ac0 = t['ac']
        source = 'generated'
    fg = _band(fg0, bg)
    B, Fl = lab(bg), lab(fg)
    # terminal text on paper: the six colors read like text (4.5:1), the bright ones and the grey at least 3:1;
    # only lightness changes, so each color keeps its hue
    term = [_towards(x, bg, 4.5, True) if i in (1, 2, 3, 4, 5, 6) else
            _towards(x, bg, 3.0, True) if i in (8, 9, 10, 11, 12, 13, 14) else x for i, x in enumerate(term)]

    def at(k):
        if k >= 0:
            return lab2hex([B[j] + (Fl[j] - B[j]) * k for j in range(3)])
        return lab2hex([min(1.0, B[0] + (Fl[0] - B[0]) * k), B[1], B[2]])
    rb, rf = lab(ADW_LIGHT['bg'])[0], lab(ADW_LIGHT['fg'])[0]
    def adw(h): return at((lab(h)[0] - rb) / (rf - rb))
    out = {'style': 'theme', 'source': source, 'window': bg, 'view': adw('#ffffff'), 'headerbar': adw('#ffffff'),
           'sidebar': adw('#ebebed'), 'sidebarBackdrop': adw('#f2f2f4'), 'popover': adw('#ffffff'),
           'thumbnail': adw('#ffffff'), 'fg': fg}
    ac = _towards(_chroma_at_least(ac0, 0.07), bg, 4.5, True)  # readable as link text; on paper a faint accent turns gray, so it keeps some color
    dark_ink = lab2hex([0.22, B[1] * 0.5, B[2] * 0.5])
    afg = '#ffffff' if cr('#ffffff', ac) >= cr(dark_ink, ac) else dark_ink
    if cr(afg, ac) < 4.5:
        ac, afg = _towards(ac, '#ffffff', 4.5, True), '#ffffff'
    out.update(ac=ac, afg=afg, acText=ac)
    for k, i in (('red', 1), ('green', 2), ('yellow', 3)):
        cands = [x for x in (term[i], term[i + 8]) if in_win(x, k)] or [FALLBACK[k]]
        c = max(cands, key=lambda x: cr(x, bg))
        if k == 'red':
            # Delete: a clear red with white text, never a washed pink
            c = _danger(c)
            if delta(c, ac) < 0.10 or _hue_apart(c, ac) < 25:
                c = _apart_light(c, ac, bg)
            bfg = '#ffffff'
        elif k == 'green':
            # success: a clear green with white text, as in GNOME
            c, bfg = _towards(_chroma_at_least(c, 0.11), '#ffffff', 4.5, True), '#ffffff'
        else:
            # warning: amber with dark ink, as in GNOME
            c = _towards(_chroma_at_least(c, 0.11), bg, 1.6, True)
            bfg = dark_ink if cr(dark_ink, c) >= cr('#ffffff', c) else '#ffffff'
            if cr(bfg, c) < 4.5:
                c, bfg = _towards(c, '#ffffff', 4.5, True), '#ffffff'
        out[k], out[k + 'Fg'], out[k + 'Text'] = c, bfg, _towards(c, bg, 4.5, True)
    out['term'] = {'bg': bg, 'fg': fg, 'c': term}
    return out

def temperature(bg):
    h = hue(bg)
    if chroma(bg) < 0.012 or 110 <= h < 180 or 300 < h <= 330:
        return 'neutral'
    return 'warm' if (h < 110 or h > 330) else 'cool'

def nearest(bg):
    return min(THEMES, key=lambda t: delta(t['bg'], bg))

def custom_theme(name, bg, fg, ac):
    # a theme from three colors; terminal colors come from the closest ready theme
    near = nearest(bg)
    return {'id': 'custom', 'n': name or 'ثيمي', 'bg': bg, 'fg': fg, 'ac': ac, 'temp': temperature(bg),
            'ar': 'ثيم خاص صنعته بنفسك.', 'en': 'A custom theme you made.', 'term': list(near['term']), 'vscode': near['vscode']}

# ---------- wallpaper ----------
def gsetting(schema, key):
    try:
        out = subprocess.run(['gsettings', 'get', schema, key], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ''
    return out.strip("'")

def _uri_to_path(uri):
    if not uri:
        return ''
    if uri.startswith('file://'):
        return unquote(urlparse(uri).path)
    return uri if uri.startswith('/') else ''

def _slideshow_image(xml_path):
    # GNOME slideshow wallpapers are XML: take the first picture in it
    import xml.etree.ElementTree as ET
    try:
        root = ET.parse(xml_path).getroot()
    except Exception:
        return ''
    for f in root.iter('file'):
        sizes = list(f.iter('size'))
        path = (sizes[-1].text if sizes else f.text) or ''
        path = path.strip()
        if path and os.path.isfile(path):
            return path
    return ''

def wallpaper_info():
    """What the desktop shows: the picture for dark and for light style, how it is placed, and the plain color."""
    bg = 'org.gnome.desktop.background'

    def path_of(key):
        p = _uri_to_path(gsetting(bg, key))
        if p.endswith('.xml'):
            p = _slideshow_image(p)
        return p if p and os.path.isfile(p) else ''
    light, dark = path_of('picture-uri'), path_of('picture-uri-dark')
    return {'dark': dark or light, 'light': light or dark,
            'options': gsetting(bg, 'picture-options'), 'color': gsetting(bg, 'primary-color')}

def current_wallpaper():
    # the wallpaper shown in dark style (Ubuntu sets both keys to the same picture for your own images)
    for key in ('picture-uri-dark', 'picture-uri'):
        path = _uri_to_path(gsetting('org.gnome.desktop.background', key))
        if path.endswith('.xml'):
            path = _slideshow_image(path)
        if path and os.path.isfile(path):
            return path
    return ''

def wallpaper_stamp(path):
    # a picture is "the same" while its path, modification time and size stay the same
    # (some tools write every new wallpaper into the same file)
    try:
        st = os.stat(path)
    except OSError:
        return ''
    return '%s|%d|%d' % (path, st.st_mtime_ns, st.st_size)

def load_pixels(path, size=96):
    """Small copy of the picture as a list of (r, g, b) 0..255. GdkPixbuf reads jpg/png/webp/svg; Pillow is the fallback."""
    try:
        import gi
        gi.require_version('GdkPixbuf', '2.0')
        from gi.repository import GdkPixbuf
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, size, size, True)
        data, n, rs = pb.get_pixels(), pb.get_n_channels(), pb.get_rowstride()
        alpha = pb.get_has_alpha()
        px = []
        for y in range(pb.get_height()):
            row = y * rs
            for x in range(pb.get_width()):
                o = row + x * n
                if alpha and data[o + 3] < 128:
                    continue
                px.append((data[o], data[o + 1], data[o + 2]))
        if px:
            return px
    except Exception:
        pass
    from PIL import Image
    im = Image.open(path).convert('RGBA')
    im.thumbnail((size, size))
    raw = im.tobytes()
    return [(raw[i], raw[i + 1], raw[i + 2]) for i in range(0, len(raw), 4) if raw[i + 3] >= 128]

def _kmeans(points, k=8, rounds=12):
    rng = random.Random(7)  # fixed seed: the same picture always gives the same theme
    centers = [points[rng.randrange(len(points))]]
    while len(centers) < k:
        d = [min(math.dist(p, c) ** 2 for c in centers) for p in points]
        total = sum(d)
        if total == 0:
            break
        r, acc = rng.random() * total, 0.0
        for p, w in zip(points, d):
            acc += w
            if acc >= r:
                centers.append(p)
                break
    for _ in range(rounds):
        groups = [[] for _ in centers]
        for p in points:
            groups[min(range(len(centers)), key=lambda i: math.dist(p, centers[i]))].append(p)
        new = [[sum(v[j] for v in g) / len(g) for j in range(3)] if g else c for g, c in zip(groups, centers)]
        if new == centers:
            break
        centers = new
    groups = [[] for _ in centers]
    for p in points:
        groups[min(range(len(centers)), key=lambda i: math.dist(p, centers[i]))].append(p)
    n = len(points)
    return [(c, len(g) / n) for c, g in zip(centers, groups) if g]

def _hue_gap(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)

def wallpaper_palette(px):
    """Colors of a picture → {'bg', 'fg', 'accents': [up to 5 hex], 'temp'}."""
    pts = [rgb2lab([r / 255, g / 255, b / 255]) for r, g, b in px]
    info = [(c, w, math.hypot(c[1], c[2]), math.degrees(math.atan2(c[2], c[1])) % 360) for c, w in _kmeans(pts, k=10)]
    colorful = [x for x in info if x[2] >= 0.02]
    # background: the picture's main mood — large areas count most, darker ones a little more (the theme is dark)
    if sum(x[1] for x in colorful) >= 0.15:
        base = max(colorful, key=lambda x: x[1] * (1.3 - x[0][0]))
        h_bg, c_bg = base[3], min(0.035, base[2] * 0.6)
    else:
        h_bg, c_bg = 250.0, 0.006
    hb = math.radians(h_bg)
    bg = lab2hex([0.25, c_bg * math.cos(hb), c_bg * math.sin(hb)])
    # text: a near-white of the same hue, dimmed to about 9:1 — sharp but not glaring
    c_fg, L_fg = min(0.02, c_bg * 0.5), 0.9
    fg = lab2hex([L_fg, c_fg * math.cos(hb), c_fg * math.sin(hb)])
    while cr(fg, bg) > 9.2 and L_fg > 0.7:
        L_fg -= 0.005
        fg = lab2hex([L_fg, c_fg * math.cos(hb), c_fg * math.sin(hb)])
    # accent candidates: the picture's colored areas, plus its vivid details (lights, flowers, a sunset line)
    # that are small in area but catch the eye
    cands = [(w, ch, h) for c, w, ch, h in info if ch >= 0.04]
    vivid = [p for p in pts if math.hypot(p[1], p[2]) >= 0.08 and 0.35 <= p[0] <= 0.95]
    if len(vivid) >= max(12, len(pts) // 200):
        share = len(vivid) / len(pts)
        for c, w in _kmeans(vivid, k=4, rounds=8):
            cands.append((w * share, math.hypot(c[1], c[2]), math.degrees(math.atan2(c[2], c[1])) % 360))
    scored = sorted(((ch ** 1.3) * ((w + 0.01) ** 0.35) * (0.6 + 0.4 * min(1.0, _hue_gap(h, h_bg) / 40)), h, ch)
                    for w, ch, h in cands)[::-1]
    accents, hues = [], []
    for _, h, ch in scored:
        if any(_hue_gap(h, x) < 25 for x in hues):
            continue
        hr = math.radians(h)
        c2 = min(0.125, max(0.08, ch))
        accents.append(readable(lab2hex([0.76, c2 * math.cos(hr), c2 * math.sin(hr)]), bg))
        hues.append(h)
        if len(accents) == 5:
            break
    if not accents:  # a gray picture: a quiet tone of the background's own hue
        accents = [readable(lab2hex([0.76, 0.09 * math.cos(hb), 0.09 * math.sin(hb)]), bg)]
    return {'bg': bg, 'fg': fg, 'accents': accents, 'temp': temperature(bg)}

ANSI_HUES = (25, 140, 88, 255, 330, 200)  # red, green, yellow, blue, magenta, cyan (OKLab hue)

def wallpaper_term(bg, fg, ac):
    """16 terminal colors in the same mood as the wallpaper theme: the usual hues, leaned a little toward the accent."""
    ha = hue(ac)
    B, F = lab(bg), lab(fg)
    def tone(h, L, c):
        d = (ha - h + 540) % 360 - 180
        if abs(d) < 40:
            h += d * 0.2
        r = math.radians(h)
        return readable(lab2hex([L, c * math.cos(r), c * math.sin(r)]), bg)
    normal = [tone(h, 0.72, 0.11 if h != 88 else 0.12) for h in ANSI_HUES]
    bright = [tone(h, 0.80, 0.12 if h != 88 else 0.13) for h in ANSI_HUES]
    black = lab2hex([B[0] + 0.10, B[1], B[2]])
    grey = lab2hex([B[0] + 0.30, B[1], B[2]])
    white = lab2hex([F[0] - 0.08, F[1], F[2]])
    return [black] + normal + [white, grey] + bright + [fg]

def wallpaper_theme(path, accent_index=0, palette=None, name=None):
    pal = palette or wallpaper_palette(load_pixels(path))
    ac = pal['accents'][max(0, min(accent_index, len(pal['accents']) - 1))]
    if name is None:  # the name follows the app's language setting
        name = 'From your wallpaper' if _ui_lang() == 'en' else 'من خلفيتك'
    return {'id': 'wallpaper', 'n': name, 'bg': pal['bg'], 'fg': pal['fg'], 'ac': ac, 'temp': pal['temp'],
            'ar': 'ألوان مأخوذة من صورة خلفية سطح المكتب.', 'en': 'Colors taken from your desktop wallpaper.',
            'term': wallpaper_term(pal['bg'], pal['fg'], ac), 'vscode': nearest(pal['bg'])['vscode']}

def _ui_lang():
    choice = load_settings().get('language', 'auto')
    if choice in ('ar', 'en'):
        return choice
    v = next((os.environ.get(k) for k in ('LANGUAGE', 'LC_ALL', 'LC_MESSAGES', 'LANG') if os.environ.get(k)), '')
    return 'ar' if v.lower().startswith('ar') else 'en'

# ---------- settings shared by the app and the tool ----------
def load_settings():
    try:
        with open(CONFIG, encoding='utf-8') as f:
            s = json.load(f)
        return s if isinstance(s, dict) else {}
    except Exception:
        return {}

def save_settings(s):
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    tmp = CONFIG + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(s, f, ensure_ascii=False, indent=1)
    os.replace(tmp, CONFIG)

def current_theme():
    try:
        with open(CURRENT, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None

if __name__ == '__main__':
    import sys
    a = sys.argv[1:]
    if a[:1] == ['json'] and len(a) > 1:
        t = next(x for x in THEMES if x['id'] == a[1])
        print(json.dumps(derive_full(t)['json'], ensure_ascii=False))
    elif a[:1] == ['wallpaper']:
        path = a[1] if len(a) > 1 else current_wallpaper()
        print(path)
        print(json.dumps(wallpaper_palette(load_pixels(path)), ensure_ascii=False))
    else:
        print('engine.py json <id> | wallpaper [image]')
