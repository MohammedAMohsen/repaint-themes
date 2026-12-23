#!/usr/bin/env python3
# app.py — Repaint: pick, preview and apply a color theme for Ubuntu. GTK4 + libadwaita.
# The app only previews; applying is done by the repaint command (bin/repaint).
# Copyright (C) 2026 Mohammed Mohsen · GPL-3.0-or-later with attribution terms (see LICENSE and NOTICE)
# https://github.com/MohammedAMohsen/repaint-themes
import json, os, shutil, sys, threading, traceback

APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP_DIR)

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gsk', '4.0')
gi.require_version('Graphene', '1.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GLib, GObject, Graphene, Gsk, Gtk, Pango  # noqa: E402

import engine as E  # noqa: E402
import i18n  # noqa: E402
import preview as P  # noqa: E402
from i18n import _  # noqa: E402

APP_ID = 'io.github.mohammedamohsen.Repaint'
REPO = 'https://github.com/MohammedAMohsen/repaint-themes'
# a favorite's star is gold, without the pressed-button background
CSS = '''
.fav-star:checked { background: none; color: #f5c211; }
.fav-star:checked:hover { background-color: alpha(#f5c211, 0.14); }
.gold { color: #f5c211; }
.compare-card { padding: 8px; border-radius: 16px; }
.color-chip { background-color: alpha(currentColor, 0.08); border-radius: 999px; padding: 3px 10px 3px 6px; min-height: 0; }
.color-chip:hover { background-color: alpha(currentColor, 0.15); }
.color-chip:active { background-color: alpha(currentColor, 0.22); }
.look-option { padding: 6px; border-radius: 12px; }
.look-option:checked { background-color: alpha(@accent_bg_color, 0.16); }
'''
VERSION = '1.0.1'


def _find_tool():
    """The repaint command next to the app: <prefix>/bin/repaint when installed, bin/repaint in the source folder."""
    here = os.path.dirname(os.path.realpath(__file__))
    for path in (os.path.join(os.path.dirname(os.path.dirname(here)), 'bin', 'repaint'),
                 os.path.join(os.path.dirname(here), 'bin', 'repaint')):
        if os.path.isfile(path):
            return path
    return shutil.which('repaint') or os.path.join(os.path.dirname(os.path.dirname(here)), 'bin', 'repaint')


TOOL = _find_tool()
FLAGS = os.path.join(E.STATE, 'daemon.json')  # which automatic features are on (written by the tool)
COMPARE_MAX = 4
DEFAULT_CUSTOM = {'bg': '#232136', 'fg': '#e0def4', 'ac': '#ea9a97'}


# ---------- small helpers ----------
class SnapPainter:
    """Draws rounded shapes with GTK's own renderer (GSK). Needs no cairo bindings (python3-gi-cairo)."""
    def __init__(self, snap, k):
        self.snap, self.k = snap, k

    def rect(self, x, y, w, h, r, color, alpha=1.0):
        k = self.k
        x, y, w, h = x * k, y * k, w * k, h * k
        if w <= 0 or h <= 0 or alpha <= 0:
            return
        r = max(0.0, min(r * k, w / 2, h / 2))
        rgba = Gdk.RGBA()
        rgba.parse(color)
        rgba.alpha = alpha
        box = Graphene.Rect().init(x, y, w, h)
        if r > 0:
            rr = Gsk.RoundedRect()
            rr.init_from_rect(box, r)
            self.snap.push_rounded_clip(rr)
            self.snap.append_color(rgba, box)
            self.snap.pop()
        else:
            self.snap.append_color(rgba, box)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.rect(cx - r, cy - r, 2 * r, 2 * r, r, color, alpha)


class Canvas(Gtk.Widget):
    """A widget drawn by paint(painter, width, height); an error is printed, never crashes the window."""
    def __init__(self, paint, width=0, height=0, **kw):
        super().__init__(**kw)
        self.paint = paint
        if width or height:
            self.set_size_request(width, height)

    def do_snapshot(self, snap):
        w, h = self.get_width(), self.get_height()
        if w <= 0 or h <= 0:
            return
        try:
            self.paint(SnapPainter(snap, 1), w, h)
        except Exception:
            traceback.print_exc()


def column_layout(width, height, card_h_for, card_min_w, ratio=1.6, gap=12):
    """Where the preview and the card under it go: the preview as large as the room allows (16:10), the card
    exactly as wide as the preview and right under it, any extra height below the card."""
    pw = width
    for _i in range(3):  # the card's height depends on its width: settle in a few steps
        ch = card_h_for(max(pw, card_min_w))
        pw = max(1, min(width, int((height - ch - gap) * ratio)))
    cw = min(width, max(pw, card_min_w))
    ch = card_h_for(cw)
    ph = max(1, int(pw / ratio))
    return ((width - pw) // 2, 0, pw, ph), ((width - cw) // 2, ph + gap, cw, ch)


class PreviewColumn(Gtk.Widget):
    """The preview with its card underneath, laid out by column_layout."""
    GAP = 12

    def __init__(self, preview, card):
        super().__init__(hexpand=True, vexpand=True)
        self.preview, self.card = preview, card
        preview.set_parent(self)
        card.set_parent(self)

    def do_dispose(self):
        for c in (self.preview, self.card):
            if c.get_parent() is self:
                c.unparent()
        try:
            Gtk.Widget.do_dispose(self)
        except Exception:
            pass

    def do_get_request_mode(self):
        return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def do_measure(self, orientation, for_size):
        if orientation == Gtk.Orientation.HORIZONTAL:
            cmin, cnat = self.card.measure(orientation, -1)[:2]
            return max(cmin, 240), max(cnat, 640), -1, -1
        w = for_size if for_size > 0 else 640
        ch = self.card.measure(orientation, w)[1]
        return ch + self.GAP + 150, ch + self.GAP + int(w / (P.UW / P.UH)), -1, -1

    def do_size_allocate(self, width, height, baseline):
        cmin = self.card.measure(Gtk.Orientation.HORIZONTAL, -1)[0]
        (px, py, pw, ph), (cx, cy, cw, ch) = column_layout(
            width, height, lambda w: self.card.measure(Gtk.Orientation.VERTICAL, w)[1], cmin, P.UW / P.UH, self.GAP)
        self.preview.allocate(pw, ph, -1, Gsk.Transform.new().translate(Graphene.Point().init(px, py)))
        self.card.allocate(cw, ch, -1, Gsk.Transform.new().translate(Graphene.Point().init(cx, cy)))


def rgba_of(hexcolor):
    c = Gdk.RGBA()
    c.parse(hexcolor)
    return c


def hex_of(rgba):
    return '#%02x%02x%02x' % tuple(int(round(max(0, min(1, v)) * 255)) for v in (rgba.red, rgba.green, rgba.blue))


def auto_flags():
    """{'sync': bool, 'wallpaper': bool}: read from the tool's file, no process started."""
    try:
        with open(FLAGS, encoding='utf-8') as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def update_settings(**kw):
    # the tool writes this file too, so always read it fresh before writing
    s = E.load_settings()
    s.update(kw)
    E.save_settings(s)
    return s


def dot(color, size=18):
    return Canvas(lambda pt, w, h: pt.circle(w / 2, h / 2, min(w, h) / 2, color), size, size,
                  valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)


# ---------- one entry of the theme list ----------
class ThemeRow(Gtk.ListBoxRow):
    def __init__(self, win, kind, t=None, p=None):
        super().__init__()
        self.win, self.kind, self.t, self.p = win, kind, t, p
        box = Gtk.Box(spacing=12, margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
        self.swatch = Canvas(self._draw, 60, 42, valign=Gtk.Align.CENTER)
        box.append(self.swatch)
        texts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER, hexpand=True)
        self.title = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        self.sub = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END, css_classes=['dim-label', 'caption'])
        texts.append(self.title)
        texts.append(self.sub)
        box.append(texts)
        self.check = Gtk.Image(icon_name='object-select-symbolic', tooltip_text=_('applied'), visible=False)
        box.append(self.check)
        if kind == 'theme':
            self.star = Gtk.ToggleButton(icon_name='non-starred-symbolic', valign=Gtk.Align.CENTER,
                                         css_classes=['flat', 'circular', 'fav-star'], tooltip_text=_('fav_add'))
            self.star.set_active(t['id'] in win.favorites)
            self._star_icon()
            self.star.connect('toggled', self._on_star)
            box.append(self.star)
        self.set_child(box)
        self.refresh()

    def refresh(self):
        if self.kind == 'theme':
            self.title.set_label(self.t['n'])
            bits = [_(self.t['temp'])]
            if self.p['eye']:
                bits.append(_('eye'))
            self.sub.set_label(' · '.join(bits))
        elif self.kind == 'wallpaper':
            self.title.set_label(_('from_wallpaper'))
            self.sub.set_label(_('from_wallpaper_sub') + (' · ' + _('auto_badge') if self.win.wp_auto else ''))
        else:
            self.title.set_label(_('custom'))
            self.sub.set_label(_('custom_sub'))
        self.swatch.queue_draw()

    def _draw(self, pt, w, h):
        # the swatch shows dark colors only, so a ready theme needs no light-style work here
        t, p = (self.t, self.p) if self.kind == 'theme' else self.win.theme_for_row(self)
        pt.rect(0, 0, w, h, 10, '#ffffff', 0.08)  # hairline edge, as on the web page
        if p is None:  # the wallpaper is still being read
            pt.rect(1, 1, w - 2, h - 2, 9, '#808080', 0.25)
            return
        rr = Gsk.RoundedRect()
        rr.init_from_rect(Graphene.Rect().init(1, 1, w - 2, h - 2), 9)
        pt.snap.push_rounded_clip(rr)
        try:
            P.swatch(pt, 1, 1, w - 2, h - 2, p)
        finally:
            pt.snap.pop()

    def _star_icon(self):
        self.star.set_icon_name('starred-symbolic' if self.star.get_active() else 'non-starred-symbolic')

    def _on_star(self, btn):
        self._star_icon()
        self.win.set_favorite(self.t['id'], btn.get_active())


# ---------- main window ----------
class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_('app_name'), default_width=1220, default_height=800)
        self.set_size_request(700, 560)
        self.app = app
        self.chip_boxes = {}  # «Preview colors» of each page: theme, wallpaper, custom
        st = E.load_settings()
        self.favorites = [f for f in st.get('favorites', []) if isinstance(f, str)]  # in the order they were starred
        self.custom = dict(DEFAULT_CUSTOM, name=_('custom_default_name'))
        self.custom.update(st.get('custom', {}))
        cur = E.current_theme()
        self.applied = cur or None       # what the system has now, as the tool wrote it
        self.current_id = cur.get('id') if cur else None
        # the light style shown first is the one on the system; choosing another only changes the preview
        style = (cur.get('light', {}).get('style') if cur else None) or st.get('light_style')
        self.light_style = 'theme' if style == 'theme' else 'pure'
        self._styled = {}
        self.wp_auto = bool(auto_flags().get('wallpaper'))
        self._look_guard = False
        if cur and cur.get('id') == 'custom' and 'custom' not in st:
            d = cur['dark']
            self.custom.update(bg=d['window'], fg=d['fg'], ac=d['ac'], name=cur.get('name', self.custom['name']))
        self.pairs = {t['id']: (t, E.derive_full(t)) for t in E.THEMES}  # list rows: dark colors, eye comfort
        self.wp = {'path': '', 'palette': None, 'error': None, 'stamp': ''}
        self.wall = {}          # the desktop picture: textures for dark and light style, placement, plain color
        self._monitors = []
        self._reload_id = 0
        self.wp_idx = 0
        self.mode = 'dark'
        self.busy = False
        self._queued = None     # a tool run asked for while another runs: started right after it
        self.comparing = False
        self.cmp_canvases = []
        self.look_thumbs = []
        self.cur_t = self.cur_p = None
        self.desktop_rtl = i18n.system_lang() == 'ar'

        self.toasts = Adw.ToastOverlay()
        self.split = Adw.NavigationSplitView(min_sidebar_width=340, max_sidebar_width=430, sidebar_width_fraction=0.33)
        self.split.set_sidebar(self._build_sidebar())
        self.split.set_content(self._build_content())
        self.toasts.set_child(self.split)
        self.set_content(self.toasts)
        bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse('max-width: 760sp'))
        bp.add_setter(self.split, 'collapsed', True)
        self.add_breakpoint(bp)

        self._initial = True
        self._select_initial()
        self._initial = False
        self._load_wallpaper()
        self._watch_wallpaper()
        self._watch_applied()

    # ----- sidebar -----
    def _build_sidebar(self):
        tv = Adw.ToolbarView()
        hb = Adw.HeaderBar()
        menu = Gio.Menu()
        menu.append(_('menu_prefs'), 'app.preferences')
        menu.append(_('menu_about'), 'app.about')
        hb.pack_end(Gtk.MenuButton(icon_name='open-menu-symbolic', menu_model=menu, primary=True, tooltip_text=_('menu_prefs')))
        tv.add_top_bar(hb)

        bar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_start=12, margin_end=12, margin_bottom=8)
        self.search = Gtk.SearchEntry(placeholder_text=_('search'))
        self.search.connect('search-changed', lambda *_a: self._refilter())
        self.search.set_key_capture_widget(self)
        self.filter = Gtk.DropDown.new_from_strings([_('f_all'), _('f_fav'), _('f_eye'), _('f_warm'), _('f_cool'), _('f_neutral')])
        self.filter.set_tooltip_text(_('filter_tip'))
        self.filter.connect('notify::selected', lambda *_a: self._refilter())
        self.sort = Gtk.DropDown.new_from_strings([_('s_family'), _('s_dark'), _('s_calm'), _('s_name')])
        self.sort.set_tooltip_text(_('sort_tip'))
        self.sort.connect('notify::selected', lambda *_a: self.list.invalidate_sort())
        tools = Gtk.Box(spacing=6, homogeneous=True)  # filter and sort side by side
        tools.append(self.filter)
        tools.append(self.sort)
        bar.append(self.search)
        bar.append(tools)
        tv.add_top_bar(bar)

        self.special = Gtk.ListBox(css_classes=['navigation-sidebar'])
        self.row_wp = ThemeRow(self, 'wallpaper')
        self.row_custom = ThemeRow(self, 'custom')
        self.special.append(self.row_wp)
        self.special.append(self.row_custom)
        self.list = Gtk.ListBox(css_classes=['navigation-sidebar'])
        self.rows = {}
        for i, t in enumerate(E.THEMES):
            row = ThemeRow(self, 'theme', *self.pairs[t['id']])
            row.order = i
            self.rows[t['id']] = row
            self.list.append(row)
        self.list.set_filter_func(self._filter_row)
        self.list.set_sort_func(self._sort_rows)
        self.list.set_placeholder(Gtk.Label(label=_('empty'), css_classes=['dim-label'], margin_top=24, margin_bottom=24))
        for lb in (self.special, self.list):
            lb.connect('row-selected', self._on_row_selected)
            lb.connect('row-activated', lambda *_a: self._leave_compare())  # a click on the chosen row ends the comparison

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(self.special)
        self.count_lbl = Gtk.Label(label=i18n.themes_count(len(E.THEMES)), xalign=0, css_classes=['dim-label', 'caption-heading'],
                                   margin_start=18, margin_end=18, margin_top=10, margin_bottom=2)
        box.append(self.count_lbl)
        box.append(self.list)
        self.side_box = box
        self.side_scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True, child=box)
        tv.set_content(self.side_scroll)

        self.compare_btn = Gtk.Button(css_classes=['flat'], margin_start=12, margin_end=12, margin_top=6, margin_bottom=8)
        self.compare_btn.connect('clicked', self._enter_compare)
        tv.add_bottom_bar(self.compare_btn)
        self._update_compare_btn()
        return Adw.NavigationPage(title=_('app_name'), child=tv)

    def _refilter(self):
        self.list.invalidate_filter()
        self.count_lbl.set_label(i18n.themes_count(sum(1 for r in self.rows.values() if self._filter_row(r))))

    def _sort_rows(self, a, b):
        s = self.sort.get_selected()
        if s == 1:      # darkest first
            ka, kb = E.lab(a.t['bg'])[0], E.lab(b.t['bg'])[0]
        elif s == 2:    # calmest first: the gentlest text contrast
            ka, kb = a.p['checks']['text'], b.p['checks']['text']
        elif s == 3:    # name
            ka, kb = a.t['n'].casefold(), b.t['n'].casefold()
        else:           # families: the list's own order, where each family sits together
            ka = kb = 0
        if ka != kb:
            return -1 if ka < kb else 1
        return a.order - b.order

    def _filter_row(self, row):
        t, p = row.t, row.p
        q = self.search.get_text().strip().lower()
        if q and q not in t['n'].lower() and q not in i18n.desc(t).lower():
            return False
        f = self.filter.get_selected()
        if f == 1:
            return t['id'] in self.favorites
        if f == 2:
            return p['eye']
        if f == 3:
            return t['temp'] == 'warm'
        if f == 4:
            return t['temp'] == 'cool'
        if f == 5:
            return t['temp'] == 'neutral'
        return True

    def set_favorite(self, tid, on):
        if tid in self.favorites:
            self.favorites.remove(tid)
        if on:
            self.favorites.append(tid)
        update_settings(favorites=self.favorites)
        if self.filter.get_selected() == 1:
            self._refilter()
        self._update_compare_btn()
        if self.comparing:
            if len(self._compare_ids()) < 2:
                self._leave_compare()
            else:
                self._fill_compare()

    # ----- compare favorites (shown where the preview is) -----
    def _compare_ids(self):
        return [f for f in self.favorites if f in self.pairs][-COMPARE_MAX:]

    def _update_compare_btn(self):
        n = len([f for f in self.favorites if f in self.pairs])
        self.compare_btn.set_child(Adw.ButtonContent(icon_name='view-grid-symbolic', label=_('compare_btn') % n))
        self.compare_btn.set_sensitive(n >= 2)
        self.compare_btn.set_tooltip_text(None if n >= 2 else _('compare_need'))

    def _enter_compare(self, *_a):
        if len(self._compare_ids()) < 2:
            return
        self.comparing = True
        self._fill_compare()
        self.view_stack.set_visible_child_name('compare')
        self.back_btn.set_visible(True)
        self.apply_btn.set_visible(False)
        self.split.set_show_content(True)

    def _leave_compare(self):
        if not self.comparing:
            return
        self.comparing = False
        self._clear_compare()
        self.back_btn.set_visible(False)
        self.apply_btn.set_visible(True)
        self.show_selected()

    def _clear_compare(self):
        while (c := self.cmp_grid.get_first_child()) is not None:
            self.cmp_grid.remove(c)
        self.cmp_canvases = []

    def _fill_compare(self):
        self._clear_compare()
        ids = self._compare_ids()
        cols = 2 if len(ids) > 1 else 1
        for k, tid in enumerate(ids):
            t = self.pairs[tid][0]
            p = self.styled(t)
            canvas = Canvas(lambda pt, w, h, t=t, p=p: self._draw_scene(pt, w, h, t, p, 10), 160, 100, hexpand=True, vexpand=True)
            frame = Gtk.AspectFrame(ratio=P.UW / P.UH, obey_child=False, hexpand=True, vexpand=True, child=canvas)
            line = Gtk.Box(spacing=8)
            line.append(Gtk.Image(icon_name='starred-symbolic', css_classes=['gold']))
            line.append(Gtk.Label(label=t['n'], xalign=0, ellipsize=Pango.EllipsizeMode.END, css_classes=['heading']))
            line.append(Gtk.Label(label=self._subtitle(t, p), xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.END,
                                  css_classes=['dim-label', 'caption']))
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            card.append(frame)
            card.append(line)
            btn = Gtk.Button(child=card, css_classes=['flat', 'compare-card'], tooltip_text=_('compare_pick'), hexpand=True, vexpand=True)
            btn.connect('clicked', self._on_compare_pick, tid)
            self.cmp_grid.attach(btn, k % cols, k // cols, 1, 1)
            self.cmp_canvases.append(canvas)
        many = len([f for f in self.favorites if f in self.pairs]) > COMPARE_MAX
        self.cmp_hint.set_label(_('compare_hint') + ('  ' + _('compare_latest') if many else ''))
        self.wtitle.set_title(_('compare_title'))
        self.wtitle.set_subtitle(i18n.themes_count(len(ids)))

    def _on_compare_pick(self, _btn, tid):
        row = self.rows[tid]
        if not self._filter_row(row):  # make sure the chosen theme is visible in the list
            self.search.set_text('')
            self.filter.set_selected(0)
        self.list.select_row(row)
        self._leave_compare()

    # ----- content -----
    def _build_content(self):
        tv = Adw.ToolbarView()
        hb = Adw.HeaderBar()
        self.wtitle = Adw.WindowTitle()
        hb.set_title_widget(self.wtitle)
        self.back_btn = Gtk.Button(label=_('compare_back'), visible=False)
        self.back_btn.connect('clicked', lambda *_a: self._leave_compare())
        hb.pack_start(self.back_btn)
        # dark / light changes the preview only; the arrow beside "light" picks how light style looks
        seg = Gtk.Box(css_classes=['linked'])
        self.b_dark = Gtk.ToggleButton(label=_('preview_dark'), active=True, tooltip_text=_('preview_tip'))
        self.b_light = Gtk.ToggleButton(label=_('preview_light'), group=self.b_dark, tooltip_text=_('preview_tip'))
        self.b_dark.connect('toggled', self._on_mode)
        self.look_btn = Gtk.MenuButton(icon_name='pan-down-symbolic', tooltip_text=_('light_look'), popover=self._build_look_popover())
        seg.append(self.b_dark)
        seg.append(self.b_light)
        seg.append(self.look_btn)
        hb.pack_start(seg)
        self.apply_btn = Gtk.Button(label=_('apply'), css_classes=['suggested-action'])
        self.apply_btn.connect('clicked', self._on_apply)
        hb.pack_end(self.apply_btn)
        tv.add_top_bar(hb)
        # GTK 4 apps read their colors once, when they start: name the open ones that still show the old theme
        self.banner = Adw.Banner(button_label=_('ok'), revealed=False)
        self.banner.connect('button-clicked', self._on_banner)
        self._stale, self._stale_timer = [], 0
        tv.add_top_bar(self.banner)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin_top=12, margin_bottom=12, margin_start=18, margin_end=18)
        self.preview = Canvas(self._draw_preview, 160, 100)
        # one card under the preview for each page, only as tall as its rows
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.NONE, vhomogeneous=False, hhomogeneous=False)
        self.stack.add_named(self._build_theme_card(), 'theme')
        self.stack.add_named(self._build_wallpaper_card(), 'wallpaper')
        self.stack.add_named(self._build_custom_card(), 'custom')
        self.column = PreviewColumn(self.preview, self.stack)
        self.view_stack = Gtk.Stack(vexpand=True, hexpand=True)
        self.view_stack.add_named(self.column, 'preview')
        self.wp_status = Adw.StatusPage(icon_name='image-missing-symbolic', title=_('wp_none'), description=_('wp_none_sub'))
        self.view_stack.add_named(self.wp_status, 'nowallpaper')
        cmp = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.cmp_grid = Gtk.Grid(column_spacing=14, row_spacing=10, column_homogeneous=True, row_homogeneous=True, vexpand=True)
        cmp.append(self.cmp_grid)
        self.cmp_hint = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER, css_classes=['dim-label', 'caption'])
        cmp.append(self.cmp_hint)
        self.view_stack.add_named(cmp, 'compare')
        body.append(self.view_stack)
        tv.set_content(body)
        return Adw.NavigationPage(title=_('app_name'), child=tv)

    def _build_look_popover(self):
        pop = Gtk.Popover()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin_top=14, margin_bottom=14, margin_start=14, margin_end=14)
        box.append(Gtk.Label(label=_('light_look'), xalign=0, css_classes=['heading']))
        row = Gtk.Box(spacing=12, homogeneous=True)
        self.look_btns, self.look_thumbs, first = {}, [], None
        for style, title, sub in (('pure', 'l_pure', 'look_pure_sub'), ('theme', 'l_theme', 'look_theme_sub')):
            # each choice shows the selected theme on your real wallpaper, drawn live like the big preview
            thumb = Canvas(lambda pt, w, h, s=style: self._draw_look(pt, w, h, s), 176, 110)
            mark = Gtk.Image(icon_name='object-select-symbolic', visible=False)
            head = Gtk.Box(spacing=6)
            head.append(mark)
            head.append(Gtk.Label(label=_(title), xalign=0, css_classes=['heading']))
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            inner.append(thumb)
            inner.append(head)
            inner.append(Gtk.Label(label=_(sub), xalign=0, wrap=True, max_width_chars=22, css_classes=['dim-label', 'caption']))
            btn = Gtk.ToggleButton(child=inner, css_classes=['flat', 'look-option'])
            if first is None:
                first = btn
            else:
                btn.set_group(first)
            btn.connect('toggled', self._on_look, style)
            self.look_btns[style] = (btn, mark)
            self.look_thumbs.append(thumb)
            row.append(btn)
        box.append(row)
        box.append(Gtk.Label(label=_('preview_only'), xalign=0, wrap=True, max_width_chars=44, css_classes=['dim-label', 'caption']))
        pop.set_child(box)
        pop.connect('show', lambda *_a: self._redraw())
        self._sync_look()
        return pop

    def _sync_look(self):
        self._look_guard = True
        for style, (btn, mark) in self.look_btns.items():
            btn.set_active(style == self.light_style)
            mark.set_visible(style == self.light_style)
        self._look_guard = False

    def _on_look(self, btn, style):
        if self._look_guard or not btn.get_active():
            return
        self.set_light_style(style)
        if self.mode == 'dark':
            self.b_light.set_active(True)  # show what the choice looks like

    def _build_theme_card(self):
        lb = Gtk.ListBox(css_classes=['boxed-list'], selection_mode=Gtk.SelectionMode.NONE, valign=Gtk.Align.START)
        self.desc_row = Adw.ActionRow(use_markup=False, title_lines=2)
        self.vs_name = Gtk.Label(css_classes=['heading'], ellipsize=Pango.EllipsizeMode.END)
        vs = Gtk.Box(spacing=6)
        vs.append(Gtk.Label(label='VS Code', css_classes=['dim-label', 'caption']))
        vs.append(self.vs_name)
        vs.append(Gtk.Image(icon_name='edit-copy-symbolic'))
        self.vs_btn = Gtk.Button(child=vs, css_classes=['flat'], valign=Gtk.Align.CENTER, tooltip_text=_('copy_vscode'))
        self.vs_btn.connect('clicked', self._on_copy_vscode)
        self.desc_row.add_suffix(self.vs_btn)
        lb.append(self.desc_row)
        lb.append(self._chips_row('theme'))
        return lb

    def _chips_row(self, kind):
        row = Adw.ActionRow(title=_('preview_colors'), subtitle=_('chips_sub'))
        box = Gtk.Box(spacing=6, valign=Gtk.Align.CENTER)
        row.add_suffix(box)
        self.chip_boxes[kind] = box
        return row

    def _build_wallpaper_card(self):
        lb = Gtk.ListBox(css_classes=['boxed-list'], selection_mode=Gtk.SelectionMode.NONE, valign=Gtk.Align.START)
        self.acc_row = Adw.ActionRow(title=_('wp_accents'))
        self.acc_box = Gtk.Box(spacing=4, valign=Gtk.Align.CENTER)
        self.acc_row.add_suffix(self.acc_box)
        lb.append(self.acc_row)
        self.wp_switch = Adw.SwitchRow(title=_('wp_auto_short'))
        self._wp_guard = True
        self.wp_switch.set_active(self.wp_auto)
        self._wp_guard = False
        self.wp_switch.connect('notify::active', self._on_wp_switch)
        lb.append(self.wp_switch)
        self._update_wp_sub()
        lb.append(self._chips_row('wallpaper'))
        return lb

    def _build_custom_card(self):
        lb = Gtk.ListBox(css_classes=['boxed-list'], selection_mode=Gtk.SelectionMode.NONE, valign=Gtk.Align.START)
        row = Adw.ActionRow(title=_('name'))
        self.name_entry = Gtk.Entry(text=self.custom.get('name', ''), placeholder_text=_('custom_default_name'),
                                    width_chars=12, valign=Gtk.Align.CENTER)
        self.name_entry.connect('changed', self._on_custom_changed)
        row.add_suffix(self.name_entry)
        lb.append(row)
        row = Adw.ActionRow(title=_('colors'), subtitle=_('colors_sub'))
        self.color_btns = {}
        for key, label in (('bg', 'c_bg'), ('fg', 'c_fg'), ('ac', 'c_ac')):
            btn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False), valign=Gtk.Align.CENTER, tooltip_text=_(label))
            btn.set_rgba(rgba_of(self.custom[key]))
            btn.connect('notify::rgba', self._on_custom_changed)
            pair = Gtk.Box(spacing=4, valign=Gtk.Align.CENTER)
            pair.append(Gtk.Label(label=_(label), ellipsize=Pango.EllipsizeMode.END, mnemonic_widget=btn))
            pair.append(btn)
            row.add_suffix(pair)
            self.color_btns[key] = btn
        lb.append(row)
        lb.append(self._chips_row('custom'))
        return lb

    # ----- what is shown -----
    def styled(self, t, style=None):
        """engine.derive_full for a theme in a light style (the one being previewed by default), remembered."""
        style = style or self.light_style
        key = (t['id'], t['bg'], t['fg'], t['ac'], style)
        p = self._styled.get(key)
        if p is None:
            if len(self._styled) > 200:
                self._styled.clear()
            p = self._styled[key] = E.derive_full(t, style)
        return p

    def custom_theme(self):
        return E.custom_theme(self.custom.get('name') or _('custom_default_name'), self.custom['bg'], self.custom['fg'], self.custom['ac'])

    def wallpaper_theme(self):
        pal = self.wp['palette']
        if not pal:
            return None
        return E.wallpaper_theme(self.wp['path'], self.wp_idx, pal, _('from_wallpaper'))

    def theme_for_row(self, row):
        if row.kind == 'theme':
            return row.t, self.styled(row.t)
        t = self.wallpaper_theme() if row.kind == 'wallpaper' else self.custom_theme()
        return (t, self.styled(t)) if t else (None, None)

    def selected_row(self):
        return self.special.get_selected_row() or self.list.get_selected_row()

    def _select_initial(self):
        if self.current_id == 'wallpaper':
            row, lb = self.row_wp, self.special
        elif self.current_id == 'custom':
            row, lb = self.row_custom, self.special
        else:
            row, lb = self.rows.get(self.current_id) or self.rows[E.THEMES[0]['id']], self.list
        lb.select_row(row)
        self._mark_applied()
        # GTK gives a new window's keyboard focus to its first list row and a focused row gets selected,
        # which showed «From your wallpaper» instead of the applied theme. Focus the applied row first,
        # and check once more when the window appears.
        self._initial_row = row
        row.grab_focus()
        self._map_id = self.connect('map', self._on_first_map)

    def _on_first_map(self, *_a):
        self.disconnect(self._map_id)
        GLib.idle_add(self._settle_initial, priority=GLib.PRIORITY_LOW)  # after the first layout

    def _settle_initial(self):
        row, self._initial_row = self._initial_row, None
        if row is None:
            return False
        if self.selected_row() is not row:
            self._initial = True  # as at the start: on a narrow window the list stays in front
            (self.special if row.kind != 'theme' else self.list).select_row(row)
            self._initial = False
        row.grab_focus()
        try:  # bring the applied theme into view when it is far down the list
            ok, pt = row.compute_point(self.side_box, Graphene.Point().init(0, 0))
            adj = self.side_scroll.get_vadjustment()
            if ok and not (adj.get_value() <= pt.y and pt.y + row.get_height() <= adj.get_value() + adj.get_page_size()):
                adj.set_value(max(0, pt.y - adj.get_page_size() / 3))
        except (AttributeError, TypeError):
            pass
        return False

    def _on_row_selected(self, lb, row):
        if row is None:
            return
        other = self.list if lb is self.special else self.special
        if other.get_selected_row() is not None:
            other.unselect_all()
        if not self._initial:
            self.split.set_show_content(True)
        if self.comparing:
            self._leave_compare()
        self.show_selected()

    def _look_text(self, p):
        lt = p['light']
        if lt.get('style') != 'theme':
            return _('l_pure')
        src = str(lt.get('source', ''))
        return _('look_official') % src.split(':', 1)[1] if src.startswith('official:') else _('look_made')

    def _subtitle(self, t, p):
        bits = [_(t['temp'])] + ([_('eye')] if p['eye'] else [])
        if self.mode == 'light':  # what light style shows for this theme
            bits.append(self._look_text(p))
        return ' · '.join(bits)

    def show_selected(self):
        row = self.selected_row()
        if row is None or self.comparing:
            return
        t, p = self.theme_for_row(row)
        self.stack.set_visible_child_name(row.kind)
        missing = row.kind == 'wallpaper' and t is None
        self.view_stack.set_visible_child_name('nowallpaper' if missing else 'preview')
        if missing:
            self.cur_t = self.cur_p = None
            self.wtitle.set_title(_('from_wallpaper'))
            self.wtitle.set_subtitle('')
            self.wp_status.set_title(_('wp_bad') if self.wp['error'] else _('wp_none'))
            self._update_apply()
            return
        self.cur_t, self.cur_p = t, p
        self.wtitle.set_title(t['n'])
        if row.kind == 'wallpaper':
            sub = _('wp_file') % os.path.basename(self.wp['path'])
            self.wtitle.set_subtitle(sub + (' · ' + self._look_text(p) if self.mode == 'light' else ''))
            self._fill_accents()
            self._update_wp_sub()
        else:
            self.wtitle.set_subtitle(self._subtitle(t, p))
        if row.kind == 'theme':
            self.desc_row.set_title(i18n.desc(t))
            self.vs_name.set_label(t['vscode'])
        self._set_chips(row.kind)
        self._update_apply()
        self._redraw()

    def _set_chips(self, kind):
        box = self.chip_boxes.get(kind)
        if box is None:
            return
        while (c := box.get_first_child()) is not None:
            box.remove(c)
        if not self.cur_p:
            return
        s = P.scene(self.cur_p, self.cur_t, self.mode)  # the colors the preview shows right now
        for key, color in (('c_bg', s['window']), ('c_fg', s['fg']), ('c_ac', s['ac']), ('c_red', s['red'])):
            inner = Gtk.Box(spacing=6)
            inner.append(dot(color, 14))
            inner.append(Gtk.Label(label=_(key), css_classes=['caption'], ellipsize=Pango.EllipsizeMode.END))
            chip = Gtk.Button(child=inner, css_classes=['flat', 'color-chip'], valign=Gtk.Align.CENTER,
                              tooltip_text=_('chip_tip') % (_(key), color))
            chip.connect('clicked', lambda _b, c=color: self.copy_text(c))
            box.append(chip)

    def copy_text(self, text):
        """Put text on the clipboard. GTK 4 has no set_text for Python (it is C-only), so the text goes in as a value."""
        value = GObject.Value(GObject.TYPE_STRING, text)
        clip = self.get_clipboard()
        try:
            clip.set(value)
        except (AttributeError, TypeError):
            clip.set_content(Gdk.ContentProvider.new_for_value(value))
        self.toast(_('copied') % text)

    def _on_copy_vscode(self, *_a):
        if self.cur_t and self.cur_t.get('vscode'):
            self.copy_text(self.cur_t['vscode'])

    def _fill_accents(self):
        while (c := self.acc_box.get_first_child()) is not None:
            self.acc_box.remove(c)
        first = None
        for i, color in enumerate(self.wp['palette']['accents']):
            b = Gtk.ToggleButton(css_classes=['flat', 'circular'], tooltip_text=color, child=dot(color, 22))
            if first is None:
                first = b
            else:
                b.set_group(first)
            b.set_active(i == self.wp_idx)
            b.connect('toggled', self._on_accent, i)
            self.acc_box.append(b)

    def _on_accent(self, btn, i):
        if btn.get_active() and i != self.wp_idx:
            self.wp_idx = i
            self.row_wp.refresh()
            self.show_selected()

    def _on_mode(self, btn):
        self.mode = 'dark' if self.b_dark.get_active() else 'light'
        if self.comparing:
            self._fill_compare()
        else:
            self.show_selected()

    def _redraw(self):
        self.preview.queue_draw()
        for c in self.cmp_canvases + self.look_thumbs:
            c.queue_draw()

    def _draw_preview(self, pt, w, h):
        if not self.cur_p:
            return
        self._draw_scene(pt, w, h, self.cur_t, self.cur_p, 14)

    def _draw_look(self, pt, w, h, style):
        # the popover's two choices: the selected theme in light style, on the light wallpaper, as it is now
        if not self.cur_t:
            return
        self._draw_scene(pt, w, h, self.cur_t, self.styled(self.cur_t, style), 8, 'light')

    def _draw_scene(self, pt, w, h, t, p, radius, mode=None):
        mode = mode or self.mode
        k = w / P.UW

        def content(wall, desk):
            sp = SnapPainter(pt.snap, k)
            P.draw(P.Mirror(sp) if self.desktop_rtl else sp, P.scene(p, t, mode, self.desktop_rtl, wall, desk))
        self.paint_desktop(pt.snap, w, h, radius, mode, content)

    def paint_desktop(self, snap, w, h, radius, mode, content):
        """Your real wallpaper, cover-fitted like GNOME's "zoom", with rounded corners; then content(wall, desk)."""
        rr = Gsk.RoundedRect()
        rr.init_from_rect(Graphene.Rect().init(0, 0, w, h), radius)
        snap.push_rounded_clip(rr)
        try:
            tex = self.wall.get(mode) or self.wall.get('dark')
            plain = self.wall.get('options') == 'none' or tex is None
            if not plain:
                tw, th = tex.get_width(), tex.get_height()
                sc = max(w / tw, h / th)
                box = Graphene.Rect().init((w - tw * sc) / 2, (h - th * sc) / 2, tw * sc, th * sc)
                if hasattr(snap, 'append_scaled_texture'):  # smooth downscaling (GTK 4.10+)
                    snap.append_scaled_texture(tex, Gsk.ScalingFilter.TRILINEAR, box)
                else:
                    snap.append_texture(tex, box)
            desk = self.wall.get('color') if self.wall.get('options') == 'none' else None
            content(not plain, desk if desk and desk.startswith('#') and len(desk) == 7 else None)
        finally:
            snap.pop()

    def _on_custom_changed(self, *_a):
        for key, btn in self.color_btns.items():
            self.custom[key] = hex_of(btn.get_rgba())
        self.custom['name'] = self.name_entry.get_text().strip()
        update_settings(custom=self.custom)
        self.row_custom.refresh()
        if self.selected_row() is self.row_custom:
            self.show_selected()

    def _mark_applied(self):
        for row in list(self.rows.values()) + [self.row_wp, self.row_custom]:
            rid = row.t['id'] if row.kind == 'theme' else row.kind
            row.check.set_visible(rid == self.current_id)

    # ----- wallpaper -----
    def _load_wallpaper(self):
        """Read the desktop picture(s) in the background; the window stays responsive."""
        def work():
            info = E.wallpaper_info()
            pixbufs, pal, err = {}, None, None
            for path in {info['dark'], info['light']} - {''}:
                try:
                    pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 1920, 1920, True)
                    pixbufs[path] = pb.apply_embedded_orientation() or pb
                except Exception as e:  # unreadable picture
                    err = str(e)
            if info['dark'] in pixbufs:
                try:
                    pal = E.wallpaper_palette(E.load_pixels(info['dark']))
                except Exception as e:
                    err = str(e)
            GLib.idle_add(self._wallpaper_ready, info, pixbufs, pal, err)
        threading.Thread(target=work, daemon=True).start()

    def _wallpaper_ready(self, info, pixbufs, pal, err):
        textures = {}
        for path, pb in pixbufs.items():
            fmt = Gdk.MemoryFormat.R8G8B8A8 if pb.get_has_alpha() else Gdk.MemoryFormat.R8G8B8
            textures[path] = Gdk.MemoryTexture.new(pb.get_width(), pb.get_height(), fmt, pb.read_pixel_bytes(), pb.get_rowstride())
        self.wall = {'dark': textures.get(info['dark']), 'light': textures.get(info['light']),
                     'options': info['options'], 'color': info['color']}
        path = info['dark']
        stamp = E.wallpaper_stamp(path) if path else ''
        st = E.load_settings()
        self.wp = {'path': path, 'palette': pal, 'error': err, 'stamp': stamp}
        self.wp_idx = st.get('wallpaper_accent', 0) if st.get('wallpaper_accent_for') == stamp else 0
        if pal:
            self.wp_idx = min(self.wp_idx, len(pal['accents']) - 1)
        self._watch_files({info['dark'], info['light']} - {''})
        for row in list(self.rows.values()) + [self.row_custom, self.row_wp]:
            row.refresh()
        if self.selected_row() is self.row_wp:
            self.show_selected()
        self._redraw()
        return False

    def _watch_wallpaper(self):
        # a new wallpaper chosen in Settings (or anywhere) shows here at once
        src = Gio.SettingsSchemaSource.get_default()
        if src and src.lookup('org.gnome.desktop.background', True):
            self._bg_settings = Gio.Settings.new('org.gnome.desktop.background')
            self._bg_settings.connect('changed', self._on_bg_changed)

    def _watch_files(self, paths):
        # the same file replaced by a new picture also shows at once
        for m in self._monitors:
            m.cancel()
        self._monitors = []
        for path in paths:
            try:
                m = Gio.File.new_for_path(path).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
            except GLib.Error:
                continue
            m.connect('changed', self._on_file_changed)
            self._monitors.append(m)

    def _on_file_changed(self, _m, _f, _o, event):
        if event in (Gio.FileMonitorEvent.CHANGES_DONE_HINT, Gio.FileMonitorEvent.CREATED,
                     Gio.FileMonitorEvent.DELETED, Gio.FileMonitorEvent.RENAMED):
            self._schedule_reload()

    def _on_bg_changed(self, settings, key):
        if key in ('picture-uri', 'picture-uri-dark', 'picture-options', 'primary-color'):
            self._schedule_reload()

    def _schedule_reload(self):
        # several changes arrive together (both picture keys, file events): read once, shortly after the last
        if self._reload_id:
            GLib.source_remove(self._reload_id)
        self._reload_id = GLib.timeout_add(400, self._reload_wallpaper)

    def _watch_applied(self):
        # the automatic wallpaper theme changes the applied theme without this window: follow it
        self._applied_id = 0
        try:
            self._cur_monitor = Gio.File.new_for_path(E.CURRENT).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
            self._cur_monitor.connect('changed', self._on_applied_changed)
        except GLib.Error:
            self._cur_monitor = None

    def _on_applied_changed(self, *_a):
        if self._applied_id:
            GLib.source_remove(self._applied_id)
        self._applied_id = GLib.timeout_add(400, self._reload_applied)

    def _reload_applied(self):
        self._applied_id = 0
        if self.busy:
            return False
        cur = E.current_theme() or None
        if cur != self.applied:
            self.applied = cur
            self.current_id = cur.get('id') if cur else None
            self._mark_applied()
            self._update_wp_sub()
            self.row_wp.refresh()
            self.show_selected()
            self._check_stale()
        return False

    def _check_stale(self):
        """Ask the tool which open apps still show the previous colors (without waiting for it)."""
        if not os.path.exists(TOOL):
            return
        try:
            proc = Gio.Subprocess.new([TOOL, 'stale'], Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
        except GLib.Error:
            return

        def done(pr, res):
            try:
                _ok, out, _err = pr.communicate_utf8_finish(res)
                self._show_stale(json.loads(out or '[]'))
            except (GLib.Error, ValueError):
                pass
        proc.communicate_utf8_async(None, None, done)

    def _show_stale(self, apps):
        apps = [a for a in apps if isinstance(a, list) and len(a) >= 2]
        self._stale = apps
        if not apps:
            self.banner.set_revealed(False)
            return
        names = [a[1] if i18n.rtl() else a[0] for a in apps]
        files = any(a[2:3] == ['nautilus'] for a in apps)
        title = _('reopen') % (_('list_sep').join(names[:4]))
        if files:  # Files lives on in the background, so closing its window is not enough
            title += ' ' + _('files_auto')
        self.banner.set_title(title)
        self.banner.set_button_label(_('files_now') if files else _('ok'))
        self.banner.set_revealed(True)
        if not self._stale_timer:  # the list shrinks as you reopen apps (and as Files restarts by itself)
            self._stale_timer = GLib.timeout_add_seconds(10, self._recheck_stale)

    def _recheck_stale(self):
        if not self.banner.get_revealed():
            self._stale_timer = 0
            return False
        self._check_stale()
        return True

    def _on_banner(self, banner):
        if not any(a[2:3] == ['nautilus'] for a in self._stale):
            banner.set_revealed(False)
            return

        def done(ok, out):
            res = (out or '').strip().splitlines()[-1:] or ['']
            if res[0] == 'busy':
                self.toast(_('files_busy'))
            self._check_stale()
        # closes the Files windows (you asked) and starts it fresh, unless it is copying or moving files
        self.run_tool([[TOOL, 'restart-files', '--force']], done)

    def _reload_wallpaper(self):
        self._reload_id = 0
        self._load_wallpaper()
        return False


    def _on_wp_switch(self, row, _p):
        """A saved setting of «From your wallpaper»: turning it on or off applies nothing by itself."""
        if self._wp_guard:
            return
        on = row.get_active()

        def done(ok, out):
            if not ok:
                self._set_wp_switch(not on)
                self.error(out)
                return
            self.wp_auto = on
            self._update_wp_sub()
            self.row_wp.refresh()
            self.toast(_('wp_on') if on else _('wp_off'))
        self.run_tool([[TOOL, 'wallpaper-service', 'on' if on else 'off']], done)

    def _set_wp_switch(self, on):
        self._wp_guard = True
        self.wp_switch.set_active(on)
        self._wp_guard = False

    def _update_wp_sub(self):
        if not self.wp_auto:
            sub = _('wp_auto_sub_off')
        elif self.current_id == 'wallpaper':
            sub = _('wp_auto_sub_on')
        else:
            sub = _('wp_auto_sub_saved')
        self.wp_switch.set_subtitle(sub)

    # ----- applying -----
    def _is_applied(self, p):
        """True when the preview shows exactly what the system has now (colors and light style)."""
        cur, j = self.applied, p and p['json']
        if not cur or not j:
            return False
        return all(cur.get(k) == j.get(k) for k in ('id', 'name', 'dark', 'light'))

    def _update_apply(self):
        if self.busy:
            return
        if self.cur_p is not None and self._is_applied(self.cur_p):
            self.apply_btn.set_child(Adw.ButtonContent(icon_name='object-select-symbolic', label=_('applied_btn')))
            self.apply_btn.remove_css_class('suggested-action')
            self.apply_btn.set_sensitive(False)
            self.apply_btn.set_tooltip_text(_('applied_tip'))
        else:
            self.apply_btn.set_label(_('apply'))
            self.apply_btn.add_css_class('suggested-action')
            self.apply_btn.set_sensitive(self.cur_p is not None)
            self.apply_btn.set_tooltip_text(_('apply_tip'))

    def _on_apply(self, *_a):
        row = self.selected_row()
        if row is None or self.busy:
            return
        t, p = self.theme_for_row(row)
        if t is None:
            return
        prev = self.applied
        if row.kind == 'wallpaper':
            update_settings(wallpaper_last=self.wp['stamp'], wallpaper_accent=self.wp_idx, wallpaper_accent_for=self.wp['stamp'])
        j = p['json']
        self.run_tool([[TOOL, 'apply', json.dumps(j, ensure_ascii=False)]], lambda ok, out: self._after_apply(ok, out, prev, j))

    def _now_applied(self, j):
        self.applied = j
        self.current_id = j.get('id') if j else None
        # the light style you applied is also the one an automatic wallpaper theme uses
        update_settings(light_style=(j or {}).get('light', {}).get('style', 'pure'))
        self._mark_applied()
        self._update_wp_sub()
        self.row_wp.refresh()

    def _stale_from(self, out):
        for line in (out or '').splitlines():
            if line.startswith('reopen: '):
                try:
                    return json.loads(line[8:])
                except ValueError:
                    return []
        return []

    def _after_apply(self, ok, out, prev, j):
        if not ok:
            self.error(out)
            return
        self._now_applied(j)
        self._show_stale(self._stale_from(out))
        for line in (out or '').splitlines():
            if line.startswith('notice: '):
                self._notice(line[8:].split())
        toast = Adw.Toast(title=_('toast_applied') % j.get('name', ''), timeout=6)
        if prev:
            toast.set_button_label(_('undo'))
            toast.connect('button-clicked', lambda *_a: self._restore(prev))
        self.toasts.add_toast(toast)

    def _notice(self, parts):
        """The system menus need one more step (the User Themes extension)."""
        if parts[:1] == ['relogin']:
            body = _('notice_relogin')
        elif parts[:1] == ['no-user-theme']:
            body = _('notice_no_ut') % (parts[1] if len(parts) > 1 else 'gnome-shell-extension-user-theme')
        else:
            return
        dlg = Adw.AlertDialog(heading=_('notice_title'), body=body)
        dlg.add_response('ok', _('ok'))
        dlg.present(self)

    def _restore(self, prev):
        def done(ok, out):
            if not ok:
                self.error(out)
                return
            self._now_applied(prev)
            self._show_stale(self._stale_from(out))
            self.toast(_('toast_restored') % prev.get('name', ''))
        self.run_tool([[TOOL, 'apply', json.dumps(prev, ensure_ascii=False)]], done)

    def set_light_style(self, style):
        """Pure white or theme colors in the preview. Nothing changes on the system until Apply."""
        if style not in ('pure', 'theme') or style == self.light_style:
            return
        self.light_style = style
        self._sync_look()
        if self.comparing:
            self._fill_compare()
        else:
            self.show_selected()

    def run_tool(self, cmds, done):
        """Run tool commands one after another without blocking the window; done(ok, output)."""
        if not os.path.exists(TOOL):
            self.error(_('no_tool'))
            return
        if self.busy:  # one run at a time; the latest request waits for the current one
            self._queued = (cmds, done)
            return
        self.busy = True
        self.apply_btn.set_sensitive(False)
        self.apply_btn.set_label(_('applying'))
        output = []

        def finish(ok):
            self.busy = False
            done(ok, '\n'.join(output).strip())
            self.show_selected()  # the Apply button shows the new state
            if self._queued and not self.busy:
                nxt, self._queued = self._queued, None
                self.run_tool(*nxt)

        def step(i):
            if i == len(cmds):
                finish(True)
                return
            try:
                launcher = Gio.SubprocessLauncher.new(Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)
                launcher.setenv('REPAINT_LANG', i18n.lang(), True)  # messages in the app's language
                proc = launcher.spawnv(cmds[i])
            except GLib.Error as e:
                output.append(e.message)
                finish(False)
                return

            def communicated(pr, res):
                try:
                    _ok, out, _err = pr.communicate_utf8_finish(res)
                except GLib.Error as e:
                    out = e.message
                output.append(out or '')
                if pr.get_successful():
                    step(i + 1)
                else:
                    finish(False)
            proc.communicate_utf8_async(None, None, communicated)
        step(0)

    def toast(self, text):
        self.toasts.add_toast(Adw.Toast(title=text, timeout=5))

    def error(self, text):
        dlg = Adw.AlertDialog(heading=_('error_title'), body='%s\n\n%s' % (_('error_body'), text[-1200:]))
        dlg.add_response('close', _('close'))
        dlg.present(self)




# ---------- preferences ----------
class Preferences(Adw.PreferencesDialog):
    def __init__(self, win):
        super().__init__(title=_('menu_prefs'))
        self.win = win
        page = Adw.PreferencesPage()
        auto = Adw.PreferencesGroup(title=_('p_auto'))
        self.sync = Adw.SwitchRow(title=_('p_sync'), subtitle=_('p_sync_sub'), active=bool(auto_flags().get('sync')))
        self.sync.connect('notify::active', self._on_sync)
        auto.add(self.sync)
        page.add(auto)

        light = Adw.PreferencesGroup(title=_('p_light'), description=_('p_light_desc'))
        first = None
        self.light_btns = {}
        for key, title, sub in (('pure', 'l_pure', 'l_pure_sub'), ('theme', 'l_theme', 'l_theme_sub')):
            chk = Gtk.CheckButton(valign=Gtk.Align.CENTER)
            if first is None:
                first = chk
            else:
                chk.set_group(first)
            row = Adw.ActionRow(title=_(title), subtitle=_(sub), activatable_widget=chk)
            row.add_prefix(chk)
            light.add(row)
            self.light_btns[key] = chk
        self.light_btns[win.light_style].set_active(True)
        for key, chk in self.light_btns.items():
            chk.connect('toggled', self._on_light, key)
        page.add(light)

        lang = Adw.PreferencesGroup(title=_('p_app'))
        self.look = Adw.ComboRow(title=_('p_look'), subtitle=_('p_look_sub'),
                                 model=Gtk.StringList.new([_('p_look_system'), _('p_look_light'), _('p_look_dark')]))
        self.look.set_selected(APP_STYLES.index(app_style()))
        self.look.connect('notify::selected', self._on_look)
        lang.add(self.look)
        self.lang = Adw.ComboRow(title=_('p_lang'), model=Gtk.StringList.new([_('p_lang_auto'), 'العربية', 'English']))
        self.lang.set_selected({'auto': 0, 'ar': 1, 'en': 2}.get(E.load_settings().get('language', 'auto'), 0))
        self.lang.connect('notify::selected', self._on_lang)
        lang.add(self.lang)
        page.add(lang)

        reset = Adw.PreferencesGroup(title=_('p_reset_group'))
        row = Adw.ActionRow(title=_('p_reset'), subtitle=_('p_reset_sub'))
        btn = Gtk.Button(label=_('p_reset_btn'), valign=Gtk.Align.CENTER, css_classes=['destructive-action'])
        btn.connect('clicked', self._on_reset)
        row.add_suffix(btn)
        reset.add(row)
        page.add(reset)
        self.add(page)

    def _on_sync(self, row, _p):
        self.win.run_tool([[TOOL, 'service', 'on' if row.get_active() else 'off']], lambda ok, out: ok or self.win.error(out))

    def _on_light(self, chk, key):
        if chk.get_active():
            self.win.set_light_style(key)  # the preview follows; applied only with Apply

    def _on_look(self, row, _p):
        style = APP_STYLES[row.get_selected()]
        update_settings(app_style=style)
        apply_app_style(style)  # at once, for this app only; the system and the preview are not touched

    def _on_lang(self, row, _p):
        choice = ('auto', 'ar', 'en')[row.get_selected()]
        update_settings(language=choice)
        self.close()
        GLib.idle_add(self.win.app.rebuild)

    def _on_reset(self, *_a):
        dlg = Adw.AlertDialog(heading=_('reset_q'), body=_('reset_body'))
        dlg.add_response('cancel', _('cancel'))
        dlg.add_response('reset', _('p_reset_btn'))
        dlg.set_response_appearance('reset', Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response('cancel')
        dlg.set_close_response('cancel')
        dlg.connect('response', self._on_reset_answer)
        dlg.present(self)

    def _on_reset_answer(self, dlg, response):
        if response != 'reset':
            return
        win = self.win

        def done(ok, out):
            if not ok:
                win.error(out)
                return
            win._now_applied(None)
            win.wp_auto = False
            win._set_wp_switch(False)
            win._update_wp_sub()
            win.row_wp.refresh()
            self.sync.set_active(False)
            msg = Adw.AlertDialog(heading=_('done'), body=_('reset_done'))
            msg.add_response('close', _('close'))
            msg.present(win)
        win.run_tool([[TOOL, 'undo']], done)


# ---------- application ----------
APP_STYLES = ('system', 'light', 'dark')

def app_style():
    style = E.load_settings().get('app_style', 'system')
    return style if style in APP_STYLES else 'system'

def apply_app_style(style):
    """This window light, dark or following the system. libadwaita also tells GTK, so the theme's own
    light and dark colors (in ~/.config/gtk-4.0/gtk.css) follow the choice."""
    scheme = {'light': Adw.ColorScheme.FORCE_LIGHT, 'dark': Adw.ColorScheme.FORCE_DARK}.get(style, Adw.ColorScheme.DEFAULT)
    Adw.StyleManager.get_default().set_color_scheme(scheme)


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.win = None

    def do_startup(self):
        Adw.Application.do_startup(self)
        css = Gtk.CssProvider()
        if hasattr(css, 'load_from_string'):
            css.load_from_string(CSS)
        else:
            css.load_from_data(CSS, -1)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        for name, cb in (('preferences', self._prefs), ('about', self._about), ('quit', lambda *_a: self.quit())):
            act = Gio.SimpleAction.new(name, None)
            act.connect('activate', cb)
            self.add_action(act)
        self.set_accels_for_action('app.quit', ['<Control>q'])
        self.set_accels_for_action('app.preferences', ['<Control>comma'])

    def _apply_language(self):
        i18n.set_lang(E.load_settings().get('language', 'auto'))
        Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL if i18n.rtl() else Gtk.TextDirection.LTR)

    def do_activate(self):
        if self.win is None:
            apply_app_style(app_style())
            self._apply_language()
            self.win = Window(self)
        self.win.present()

    def rebuild(self):
        old = self.win
        self._apply_language()
        self.win = Window(self)
        self.win.present()
        if old is not None:
            old.destroy()
        return False

    def _prefs(self, *_a):
        Preferences(self.win).present(self.win)

    def _about(self, *_a):
        about = Adw.AboutDialog(application_name=_('app_name'), application_icon=APP_ID, version=VERSION,
                                developer_name='Mohammed Mohsen', comments=_('about_comment'),
                                website=REPO, issue_url=REPO + '/issues', license_type=Gtk.License.GPL_3_0,
                                copyright='© 2026 Mohammed Mohsen', developers=['Mohammed Mohsen'])
        about.add_link(_('about_star'), REPO)
        about.add_acknowledgement_section(_('about_built_on'), ['Yaru https://github.com/ubuntu/yaru'])
        about.add_legal_section(_('about_terms'), None, Gtk.License.CUSTOM, _('about_terms_text'))
        about.add_legal_section('Yaru', None, Gtk.License.CUSTOM, _('about_yaru_text'))
        about.present(self.win)


if __name__ == '__main__':
    sys.exit(App().run(sys.argv))
