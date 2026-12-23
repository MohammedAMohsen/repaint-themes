# preview.py — draws a small desktop in the theme's colors: files window, sidebar, folders, quick settings,
# a dialog with OK/Delete buttons, and the terminal. Drawn through a tiny "painter" so the same picture
# can be drawn by GTK's renderer in the app (and by Pillow in tests).
import engine as E

UW, UH = 1600, 1000  # drawing units; the painter scales to the real size

LIGHT = {'window': '#fafafa', 'view': '#ffffff', 'headerbar': '#ebebeb', 'sidebar': '#ebebed', 'popover': '#ffffff',
         'card': '#ffffff', 'button': '#e1e1e3', 'fg': '#3d3d3d', 'red': '#c01c28', 'redFg': '#ffffff'}


def mix(a, b, f):
    """a moved toward b by f (0..1), in OKLab."""
    A, B = E.lab(a), E.lab(b)
    return E.lab2hex([A[i] + (B[i] - A[i]) * f for i in range(3)])


def scene(p, t, mode='dark', rtl=False, wall=False, desk=None):
    """Colors the drawing needs, from engine.derive_full() output.
    wall: the caller already drew the real wallpaper behind; desk: a plain desktop color to use instead."""
    d, term = p['json']['dark'], t['term']
    s = {'mode': mode, 'rtl': rtl, 'wall': wall, 'term_bg': t['bg'], 'term_fg': p['fg'], 'term': term, 'dock': d['dock']}
    if mode == 'dark':
        s.update({k: d[k] for k in ('window', 'view', 'headerbar', 'sidebar', 'popover', 'fg', 'ac', 'afg', 'red', 'redFg', 'green', 'yellow')})
        s['card'], s['button'] = p['card'], p['button']
        s['desk'] = E.lab2hex([max(0.08, E.lab(t['bg'])[0] * 0.62)] + E.lab(t['bg'])[1:])
    elif p['light'].get('style') == 'theme':
        # the theme's own light version: its paper, ink, accent, signal colors and light terminal
        lt = p['light']
        s.update({k: lt[k] for k in ('window', 'view', 'headerbar', 'sidebar', 'popover', 'fg', 'ac', 'afg', 'red', 'redFg', 'green', 'yellow')})
        s['card'], s['button'] = lt['view'], mix(lt['window'], lt['fg'], 0.10)
        term = lt.get('term') or {}
        if term.get('c'):
            s.update({'term_bg': term['bg'], 'term_fg': term['fg'], 'term': term['c']})
        s['desk'] = E.lab2hex([0.80] + [v * 0.5 for v in E.lab(lt['window'])[1:]])
    else:
        s.update(LIGHT)
        s.update({'ac': p['light']['ac'], 'afg': p['light']['afg'], 'green': '#26a269', 'yellow': '#c88800'})
        s['desk'] = E.lab2hex([0.80] + [v * 0.5 for v in E.lab(t['bg'])[1:]])
    if desk:
        s['desk'] = desk
    return s


def draw(pt, s):
    """pt: painter with rect(x, y, w, h, r, color, alpha=1) and circle(cx, cy, r, color, alpha=1), in UW×UH units."""
    fg, ac = s['fg'], s['ac']
    # desktop (the real wallpaper is drawn behind by the caller) and the top bar, in Ubuntu's own look
    if not s.get('wall'):
        pt.rect(0, 0, UW, UH, 0, s['desk'])
    pt.rect(0, 0, UW, 34, 0, '#000000', 0.55)
    pt.rect(UW / 2 - 70, 9, 140, 16, 8, '#ffffff', 0.22)
    for i in range(3):
        pt.circle(UW - 40 - i * 26, 17, 7, '#ffffff', 0.55)

    # dock
    pt.rect(14, 70, 72, 420, 20, s['dock'], 0.96)
    icons = [s['term'][4], s['term'][2], s['term'][3], s['term'][5], s['term'][6]]
    for i, c in enumerate(icons):
        y = 86 + i * 78
        pt.rect(28, y, 44, 44, 11, c)
        pt.rect(37, y + 12, 26, 20, 5, '#ffffff', 0.35)
    pt.circle(50, 86 + 44 + 12, 3.5, ac)          # running app dot
    pt.circle(73, 86 + 78 - 1, 10, s['red'])      # notification badge
    pt.circle(73, 86 + 78 - 1, 3.5, s['redFg'])

    # files window
    wx, wy, ww, wh = 118, 70, 1000, 640
    pt.rect(wx - 6, wy + 6, ww + 12, wh + 14, 22, '#000000', 0.28)  # soft shadow
    pt.rect(wx, wy, ww, wh, 16, s['window'])
    sw = 250
    pt.rect(wx, wy, sw, wh, 16, s['sidebar'])
    pt.rect(wx + sw - 16, wy, 16, wh, 0, s['sidebar'])
    pt.rect(wx + sw, wy, ww - sw, wh, 16, s['view'])
    pt.rect(wx + sw, wy, 16, wh, 0, s['view'])
    pt.rect(wx + sw, wy, ww - sw, 58, 16, s['headerbar'])
    pt.rect(wx + sw, wy + 40, ww - sw, 18, 0, s['headerbar'])
    pt.rect(wx + sw + 24, wy + 16, 30, 26, 8, fg, 0.10)        # back button
    pt.rect(wx + sw + 66, wy + 16, 300, 26, 13, fg, 0.10)      # path bar
    pt.rect(wx + sw + 84, wy + 25, 120, 8, 4, fg, 0.55)
    pt.circle(wx + ww - 30, wy + 29, 12, fg, 0.12)              # close button
    pt.rect(wx + 20, wy + 22, 120, 12, 6, fg, 0.75)             # sidebar title
    for i in range(8):
        y = wy + 76 + i * 46
        if i == 2:
            pt.rect(wx + 10, y - 6, sw - 20, 40, 10, fg, 0.10)  # selected row
        pt.circle(wx + 34, y + 14, 8, ac if i == 2 else fg, 1 if i == 2 else 0.55)
        pt.rect(wx + 54, y + 9, 70 + (i * 37) % 80, 10, 5, fg, 0.8 if i == 2 else 0.55)
    # folders, colored by the accent like Custom-Accent icons
    for i in range(10):
        col, row = i % 5, i // 5
        fx, fy = wx + sw + 44 + col * 140, wy + 100 + row * 170
        pt.rect(fx, fy + 6, 44, 18, 6, ac)
        pt.rect(fx, fy + 14, 92, 66, 9, ac, 0.82)
        pt.rect(fx, fy + 22, 92, 58, 9, ac)
        pt.rect(fx + 8, fy + 96, 76, 10, 5, fg, 0.75)

    # quick settings
    qx, qy, qw, qh = 1150, 46, 420, 330
    pt.rect(qx - 4, qy + 6, qw + 8, qh + 10, 26, '#000000', 0.25)
    pt.rect(qx, qy, qw, qh, 24, s['popover'])
    pt.rect(qx + 24, qy + 28, qw - 48, 10, 5, fg, 0.22)          # volume slider track
    pt.rect(qx + 24, qy + 28, (qw - 48) * 0.62, 10, 5, ac)
    pt.circle(qx + 24 + (qw - 48) * 0.62, qy + 33, 13, '#ffffff')
    for i in range(6):
        col, row = i % 2, i // 2
        bx, by = qx + 20 + col * 196, qy + 70 + row * 82
        on = i in (0, 3, 4)
        pt.rect(bx, by, 184, 64, 32, ac if on else s['button'])
        pt.circle(bx + 32, by + 32, 11, s['afg'] if on else fg, 0.9)
        pt.rect(bx + 56, by + 22, 90, 9, 4.5, s['afg'] if on else fg, 0.9)
        pt.rect(bx + 56, by + 38, 60, 7, 3.5, s['afg'] if on else fg, 0.55)

    # dialog: the OK button uses the accent, the Delete button the red — they must not look alike
    dx, dy, dw, dh = 1150, 404, 420, 214
    pt.rect(dx - 4, dy + 6, dw + 8, dh + 10, 24, '#000000', 0.25)
    pt.rect(dx, dy, dw, dh, 22, s['popover'])
    pt.rect(dx + 28, dy + 28, 200, 14, 7, fg, 0.85)
    pt.rect(dx + 28, dy + 56, 300, 9, 4.5, fg, 0.5)
    # a switch (on) and a check box
    pt.rect(dx + 28, dy + 88, 58, 32, 16, ac)
    pt.circle(dx + 70, dy + 104, 12, s['afg'] if s['mode'] == 'dark' else '#ffffff')
    pt.rect(dx + 110, dy + 90, 28, 28, 7, ac)
    pt.rect(dx + 117, dy + 102, 14, 5, 2.5, s['afg'])
    pt.rect(dx + 28, dy + 144, 172, 46, 12, s['red'])
    pt.rect(dx + 74, dy + 162, 80, 10, 5, s['redFg'])
    pt.rect(dx + 220, dy + 144, 172, 46, 12, ac)
    pt.rect(dx + 266, dy + 162, 80, 10, 5, s['afg'])

    # terminal (its text always runs left to right, even on a right-to-left desktop)
    tx, ty, tw, th = 470, 600, 640, 360
    pt.rect(tx - 6, ty + 6, tw + 12, th + 14, 20, '#000000', 0.30)
    pt.rect(tx, ty, tw, th, 14, s['term_bg'])
    pt.rect(tx, ty, tw, 46, 14, s['term_fg'], 0.06)
    pt.rect(tx + tw / 2 - 90, ty + 18, 180, 10, 5, s['term_fg'], 0.5)
    c, tf = s['term'], s['term_fg']
    lines = [
        [(c[2], 110), (tf, 14), (c[4], 70), (tf, 18), (tf, 60)],
        [(c[4], 90), (c[4], 70), (c[2], 120), (c[1], 60), (c[5], 80)],
        [(c[6], 100), (tf, 140), (c[3], 90)],
        [(c[2], 110), (tf, 14), (c[4], 70), (tf, 18), (tf, 150), (c[3], 60)],
        [(tf, 220), (c[1], 120)],
        [(c[2], 110), (tf, 14), (c[4], 70), (tf, 18)],
    ]
    rtl = s.get('rtl')
    def tline(off, y, w, color, alpha=1.0):
        x = tx + tw - 28 - off - w if rtl else tx + 28 + off
        pt.rect(x, y, w, 14 if w > 12 else 22, 3, color, alpha)
    for i, parts in enumerate(lines):
        off, y = 0, ty + 72 + i * 44
        for color, w in parts:
            tline(off, y, w, color)
            off += w + 14
    tline(110 + 14 + 70 + 18 + 42, ty + 72 + 5 * 44 - 4, 12, tf, 0.85)  # cursor


class Mirror:
    """Right-to-left desktops: the same picture, flipped (sidebar and dock on the right)."""
    def __init__(self, pt, width=UW):
        self.pt, self.w = pt, width

    def rect(self, x, y, w, h, r, color, alpha=1.0):
        self.pt.rect(self.w - x - w, y, w, h, r, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.pt.circle(self.w - cx, cy, r, color, alpha)


def swatch(pt, x, y, w, h, p):
    """List swatch, like the web page: three bands — the window background, the sidebar, and the accent."""
    d = p['json']['dark']
    bx = x
    for color, part in ((d['window'], 3), (d['sidebar'], 2), (d['ac'], 2)):
        bw = w * part / 7
        pt.rect(bx, y, bw + 0.5, h, 0, color)  # +0.5 so no hairline gap shows between bands
        bx += bw
