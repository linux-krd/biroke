#!/usr/bin/env python3
"""bîroke: sticky notes for the Ubuntu desktop."""
import json, os, re, uuid
os.environ.setdefault("GDK_BACKEND", "x11")  # so note positions can be restored on Wayland
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Gio, Pango

HERE = os.path.dirname(os.path.realpath(__file__))
ICONS = os.path.join(HERE, "icons")
DATA = os.path.join(GLib.get_user_data_dir(), "biroke", "notes.json")
COLORS = ["#ffffff", "#fff3a8", "#ffd6e0", "#d4f0c8", "#cfe8fb", "#e6dcfa", "#ffdfc2"]
CONFIG = os.path.join(GLib.get_user_data_dir(), "biroke", "settings.json")
FONTS = ["Vazirmatn", "IBM Plex Sans Arabic"]
LANGS = {"ckb": "کوردی", "fa": "فارسی", "ar": "العربية", "en": "English"}
KEYS = ("add", "erase", "settings", "rtl", "ltr", "task", "font", "lang", "ask", "no", "yes", "lock", "unlock")
T = {k: dict(zip(KEYS, v)) for k, v in {
    "ckb": ("تێبینیی نوێ", "سڕینەوەی تێبینی", "ڕێکخستن", "ڕاست بۆ چەپ", "چەپ بۆ ڕاست", "ئەرک",
            "فۆنت", "زمان", "ئەم تێبینییە بسڕدرێتەوە؟", "نەخێر", "سڕینەوە", "قفڵکردنی شوێن", "کردنەوەی قفڵ"),
    "fa": ("یادداشت تازه", "حذف یادداشت", "تنظیمات", "راست به چپ", "چپ به راست", "تسک",
           "فونت", "زبان", "این یادداشت حذف شود؟", "نه", "حذف", "قفل کردن جای پنجره", "باز کردن قفل"),
    "ar": ("ملاحظة جديدة", "حذف الملاحظة", "الإعدادات", "من اليمين إلى اليسار",
           "من اليسار إلى اليمين", "مهمة", "الخط", "اللغة", "هل تريد حذف هذه الملاحظة؟", "لا", "حذف", "قفل موضع النافذة", "فتح القفل"),
    "en": ("New note", "Delete note", "Settings", "Right to left", "Left to right", "Task",
           "Font", "Language", "Delete this note?", "No", "Delete", "Lock position", "Unlock"),
}.items()}
MARK = re.compile(r"^[\u200e\u200f]?\[( |X)\] ?")
TYPED = re.compile(r"^[\u200e\u200f]?\[([ xX]?)\] ?")

def icon(name, size):
    return GdkPixbuf.Pixbuf.new_from_file_at_size(os.path.join(ICONS, name), size, size)

def style(widget, css):
    p = Gtk.CssProvider()
    p.load_from_data(css.encode())
    widget.get_style_context().add_provider(p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
    return p

class Note(Gtk.ApplicationWindow):
    def __init__(self, app, data):
        super().__init__(application=app, title="bîroke")
        self.app, self.data, self.busy = app, data, False
        self.set_decorated(False)
        self.set_default_size(data.get("w", 360), data.get("h", 380))
        if "x" in data:
            self.move(data["x"], data["y"])
        visual = self.get_screen().get_rgba_visual()
        if visual:
            self.set_visual(visual)
        self.set_app_paintable(True)
        style(self, "window { background: transparent; }")

        overlay = Gtk.Overlay()
        self.add(overlay)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, margin=18)
        self.css = style(card, "")
        overlay.add(card)

        # toolbar; dragging its empty area moves the note
        bar = Gtk.EventBox(visible_window=False)
        bar.connect("button-press-event", self.drag)
        strip = Gtk.Box(margin_top=6, margin_bottom=4)
        bar.add(strip)
        row = Gtk.Box(spacing=8)
        strip.set_center_widget(row)
        self.lock = self.button("lock-keyhole-minimalistic-unlocked-svgrepo-com.png", "",
                                self.toggle_lock)
        add = self.button("add-svgrepo-com.svg", "", lambda b: app.new_note(self))
        erase = self.button("eraser-svgrepo-com.svg", "", self.delete)
        brush = self.button("paint-brush-art-and-design-svgrepo-com.svg", "", None, Gtk.MenuButton)
        self.tools = (add, erase, brush)
        brush.connect("toggled", self.make_room)
        for b in (add, erase, self.lock, brush):
            row.pack_start(b, False, False, 0)
        card.pack_start(bar, False, False, 0)
        line = Gtk.Box(halign=Gtk.Align.CENTER)
        line.set_size_request(220, 1)
        style(line, "box { border-top: 1px dashed #bbb; }")
        card.pack_start(line, False, False, 0)

        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.view = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=18,
                                 right_margin=18, top_margin=12, bottom_margin=12,
                                 pixels_below_lines=4)
        style(self.view, "textview, textview text { background: transparent; color: #2f2f2f;"
                         " caret-color: #2f2f2f; font-size: 12pt; }")
        scroll.add(self.view)
        card.pack_start(scroll, True, True, 0)

        grip = Gtk.EventBox(halign=Gtk.Align.END, valign=Gtk.Align.END, margin=20)
        grip.set_visible_window(False)
        grip.add(Gtk.Image.new_from_pixbuf(icon("drag-handle-corner-svgrepo-com.png", 20)))
        grip.connect("button-press-event", self.resize_drag)
        overlay.add_overlay(grip)
        self.grip = grip

        pin = Gtk.Image.new_from_pixbuf(icon("safe-pin-svgrepo-com.png", 56))
        pin.set_halign(Gtk.Align.START)
        pin.set_valign(Gtk.Align.START)
        overlay.add_overlay(pin)
        overlay.set_overlay_pass_through(pin, True)

        self.buf = self.view.get_buffer()
        self.done = self.buf.create_tag("done", strikethrough=True, foreground="#8a8a8a")
        self.buf.set_text(data.get("text", ""))
        self.apply_color(data.get("color", COLORS[0]))
        self.apply_dir(data.get("dir", "rtl"))
        self.font_css = style(self.view, "")
        self.apply_font(data.get("font", FONTS[0]))
        self.translate()
        self.restyle()
        self.buf.connect("changed", self.changed)
        self.view.connect("key-press-event", self.key)
        self.view.connect("button-press-event", self.click)
        self.connect("configure-event", self.moved)
        self.connect("delete-event", lambda *a: (app.quit_all(), True)[1])
        self.show_all()
        self.show_lock()
        self.view.grab_focus()

    def button(self, name, tip, action, kind=Gtk.Button):
        b = kind(relief=Gtk.ReliefStyle.NONE, tooltip_text=tip)
        b.add(Gtk.Image.new_from_pixbuf(icon(name, 28)))
        if action:
            b.connect("clicked", action)
        return b

    def toggle_lock(self, _):
        self.data["x"], self.data["y"] = self.get_position()
        self.data["locked"] = not self.data.get("locked", False)
        self.show_lock()
        self.app.save()

    def show_lock(self):
        locked = self.data.get("locked", False)
        name = "lock-keyhole-minimalistic%s-svgrepo-com.png" % ("" if locked else "-unlocked")
        self.lock.get_child().set_from_pixbuf(icon(name, 26))
        self.lock.set_tooltip_text(self.tr("unlock" if locked else "lock"))
        self.grip.set_visible(not locked)

    def make_room(self, brush):
        # GTK moves a popover to the side when the window is too short for it
        if brush.get_active():
            w, h = self.get_size()
            if w < 360 or h < 460:
                self.resize(max(w, 360), max(h, 460))

    def tr(self, key):
        return T[self.app.lang][key]

    def translate(self):
        for button, key in zip(self.tools, ("add", "erase", "settings")):
            button.set_tooltip_text(self.tr(key))
        self.tools[2].set_popover(self.settings())
        if hasattr(self, "grip"):
            self.show_lock()

    def settings(self):
        pop = Gtk.Popover(position=Gtk.PositionType.BOTTOM)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin=12)
        colors = Gtk.Box(spacing=4)
        for c in COLORS:
            b = Gtk.Button()
            b.set_size_request(28, 28)
            style(b, "button { background: %s; border-radius: 14px; border: 1px solid #999;"
                     " min-width: 0; padding: 0; }" % c)
            b.connect("clicked", lambda _, c=c: (self.apply_color(c), self.app.save()))
            colors.pack_start(b, False, False, 0)
        box.add(colors)

        row = Gtk.Box(spacing=6, homogeneous=True)
        for name, key, action in (
                ("text-direction-rtl", "rtl", lambda: self.apply_dir("rtl")),
                ("text-direction-ltr", "ltr", lambda: self.apply_dir("ltr")),
                ("detailed-list", "task", self.toggle_task_line)):
            b = self.button(name + "-svgrepo-com.png", self.tr(key),
                            lambda _, f=action: (f(), self.app.save()))
            row.add(b)
        box.add(row)

        def choices(title, items, current, choose):
            box.add(Gtk.Separator())
            box.add(Gtk.Label(label=self.tr(title), xalign=0.5))
            grid = Gtk.Grid(column_homogeneous=True, column_spacing=12,
                            row_spacing=6, halign=Gtk.Align.CENTER)
            box.add(grid)
            checks = {}
            def toggled(check, value):
                if check.get_active():
                    for other, c in checks.items():
                        if other != value:
                            c.set_active(False)
                    choose(value)
                elif not any(c.get_active() for c in checks.values()):
                    check.set_active(True)  # one choice always stays checked
            for i, (value, label) in enumerate(items):
                c = Gtk.CheckButton(label=label, active=value == current)
                checks[value] = c
                grid.attach(c, i % 2, i // 2, 1, 1)
            for value, c in checks.items():
                c.connect("toggled", toggled, value)

        choices("font", [("Vazirmatn", "Vazir"), ("IBM Plex Sans Arabic", "IBM Plex")], self.data["font"],
                lambda f: (self.apply_font(f), self.app.save()))
        # rebuild after the click has finished, because it replaces this popover
        choices("lang", LANGS.items(), self.app.lang,
                lambda l: GLib.idle_add(self.app.set_lang, l))

        direction = Gtk.TextDirection.LTR if self.app.lang == "en" else Gtk.TextDirection.RTL
        def orient(w):
            w.set_direction(direction)
            if isinstance(w, Gtk.Container):
                w.foreach(orient)
        orient(box)
        box.show_all()
        pop.add(box)
        return pop

    def apply_font(self, font):
        self.data["font"] = font if font in FONTS else FONTS[0]
        self.font_css.load_from_data(
            ('textview { font-family: "%s"; }' % self.data["font"]).encode())

    def apply_color(self, color):
        self.data["color"] = color
        self.css.load_from_data(
            ("box { background-color: %s; box-shadow: 0 2px 10px rgba(0,0,0,.22); }"
             % color).encode())

    def mark(self, done=False):
        return ("\u200f" if self.data["dir"] == "rtl" else "\u200e") + ("[X] " if done else "[ ] ")

    def apply_dir(self, d):
        self.data["dir"] = d
        self.view.set_direction(Gtk.TextDirection.RTL if d == "rtl" else Gtk.TextDirection.LTR)
        for n in range(self.buf.get_line_count()):
            m = MARK.match(self.line(n))
            if m:
                self.replace(n, m.end(), self.mark(m[1] == "X"))

    def line(self, n):
        start = self.buf.get_iter_at_line(n)
        end = start.copy()
        if not end.ends_line():
            end.forward_to_line_end()
        return self.buf.get_text(start, end, True)

    def replace(self, n, length, text):
        a = self.buf.get_iter_at_line(n)
        b = self.buf.get_iter_at_line_offset(n, length)
        self.buf.delete(a, b)
        self.buf.insert(self.buf.get_iter_at_line(n), text)

    def cursor_line(self):
        return self.buf.get_iter_at_mark(self.buf.get_insert()).get_line()

    def toggle_task_line(self):
        n = self.cursor_line()
        m = MARK.match(self.line(n))
        self.replace(n, m.end() if m else 0, "" if m else self.mark())
        self.view.grab_focus()

    def restyle(self):
        self.buf.remove_tag(self.done, *self.buf.get_bounds())
        for n in range(self.buf.get_line_count()):
            m = MARK.match(self.line(n))
            if m and m[1] == "X":
                a = self.buf.get_iter_at_line_offset(n, m.end())
                b = a.copy()
                if not b.ends_line():
                    b.forward_to_line_end()
                self.buf.apply_tag(self.done, a, b)

    def changed(self, _):
        if not self.busy:
            self.busy = True
            GLib.idle_add(self.after_change)

    def after_change(self):
        # turn a typed "[]" or "[x]" at the start of a line into a task
        n = self.cursor_line()
        text = self.line(n)
        m = TYPED.match(text)
        if m and not MARK.match(text) or m and m[1] == "x":
            self.replace(n, m.end(), self.mark(m[1].lower() == "x"))
        self.restyle()
        self.app.save_later()
        self.busy = False
        return False

    def key(self, _, e):
        if e.state & Gdk.ModifierType.CONTROL_MASK:
            if e.keyval in (Gdk.KEY_t, Gdk.KEY_T):
                self.toggle_task_line()
                return True
            if e.keyval in (Gdk.KEY_n, Gdk.KEY_N):
                self.app.new_note(self)
                return True
        if e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not self.buf.get_has_selection():
            n = self.cursor_line()
            text = self.line(n)
            m = MARK.match(text)
            at = self.buf.get_iter_at_mark(self.buf.get_insert()).get_line_offset()
            if m and at >= m.end():
                if len(text) == m.end():
                    self.replace(n, m.end(), "")  # Enter on an empty task ends the list
                else:
                    self.buf.insert_at_cursor("\n" + self.mark())
                return True
        return False

    def click(self, view, e):
        if e.button != 1 or e.type != Gdk.EventType.BUTTON_PRESS:
            return False
        x, y = view.window_to_buffer_coords(Gtk.TextWindowType.TEXT, int(e.x), int(e.y))
        ok, it = view.get_iter_at_location(x, y)
        if not ok:
            return False
        n = it.get_line()
        m = MARK.match(self.line(n))
        if m and it.get_line_offset() < m.end() - 1:
            self.replace(n, m.end(), self.mark(m[1] != "X"))
            return True
        return False

    def drag(self, _, e):
        if e.button == 1 and not self.data.get("locked"):
            self.begin_move_drag(e.button, int(e.x_root), int(e.y_root), e.time)

    def resize_drag(self, _, e):
        self.begin_resize_drag(Gdk.WindowEdge.SOUTH_EAST, e.button,
                               int(e.x_root), int(e.y_root), e.time)

    def moved(self, *_):
        if self.data.get("locked"):
            # the window manager can still move it (Super + drag), so put it back
            if self.get_position() != (self.data["x"], self.data["y"]):
                self.move(self.data["x"], self.data["y"])
        else:
            self.data["x"], self.data["y"] = self.get_position()
        self.data["w"], self.data["h"] = self.get_size()
        self.app.save_later()
        return False

    def text(self):
        return self.buf.get_text(*self.buf.get_bounds(), True)

    def delete(self, _):
        if self.text().strip():
            d = Gtk.MessageDialog(transient_for=self, modal=True,
                                  message_type=Gtk.MessageType.QUESTION,
                                  text=self.tr("ask"))
            d.add_buttons(self.tr("no"), Gtk.ResponseType.NO, self.tr("yes"), Gtk.ResponseType.YES)
            answer = d.run()
            d.destroy()
            if answer != Gtk.ResponseType.YES:
                return
        self.app.notes.remove(self)
        self.destroy()
        self.app.save()

class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="krd.biroke.app", flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.notes, self.timer = [], 0

    def do_activate(self):
        if self.notes:
            for n in self.notes:
                n.present()
            return
        Gtk.Widget.set_default_direction(Gtk.TextDirection.LTR)
        Gtk.Window.set_default_icon(icon("safe-pin-svgrepo-com.png", 128))
        try:
            with open(DATA, encoding="utf-8") as f:
                saved = json.load(f)
        except FileNotFoundError:
            saved = []
        except (OSError, ValueError):
            os.replace(DATA, DATA + ".broken")  # keep the damaged file
            saved = []
        try:
            with open(CONFIG, encoding="utf-8") as f:
                self.lang = json.load(f)["lang"]
        except (OSError, ValueError, KeyError):
            self.lang = "ckb"
        if self.lang not in LANGS:
            self.lang = "ckb"
        for d in saved or [{}]:
            self.notes.append(Note(self, d))

    def set_lang(self, lang):
        self.lang = lang
        os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump({"lang": lang}, f)
        for note in self.notes:
            note.translate()
        return False

    def new_note(self, parent):
        d = {"id": uuid.uuid4().hex, "color": parent.data["color"], "dir": parent.data["dir"],
             "font": parent.data["font"]}
        x, y = parent.get_position()
        d["x"], d["y"] = x + 30, y + 30
        self.notes.append(Note(self, d))
        self.save()

    def save_later(self):
        if self.timer:
            GLib.source_remove(self.timer)
        self.timer = GLib.timeout_add(500, self.save)

    def save(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        os.makedirs(os.path.dirname(DATA), exist_ok=True)
        with open(DATA + ".tmp", "w", encoding="utf-8") as f:
            json.dump([dict(n.data, text=n.text()) for n in self.notes], f, ensure_ascii=False)
        os.replace(DATA + ".tmp", DATA)
        return False

    def quit_all(self):
        self.save()
        self.quit()

if __name__ == "__main__":
    App().run()
