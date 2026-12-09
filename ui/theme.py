"""Liquid-glass UI primitives for PyNeon IDE (Kivy 2.3+)."""
from kivy.animation import Animation
from kivy.metrics import dp
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.utils import get_color_from_hex

BG = get_color_from_hex("#EAF1F8")
INK = get_color_from_hex("#172536")
MUTED = get_color_from_hex("#718096")
BLUE = get_color_from_hex("#248FE0")
GLASS = (1.0, 1.0, 1.0, 0.72)

class GlassSurface(BoxLayout):
    """Rounded translucent surface with a soft shadow and top reflection."""
    def __init__(self, **kwargs):
        radius = kwargs.pop("glass_radius", 25)
        super().__init__(**kwargs)
        self._radius = dp(radius)
        with self.canvas.before:
            self._shadow_colors = []
            for alpha, offset in ((.035, -dp(2)), (.025, -dp(4))):
                Color(.12, .22, .34, alpha)
                rect = RoundedRectangle(pos=(self.x, self.y + offset), size=self.size,
                                        radius=[self._radius])
                self._shadow_colors.append((rect, offset))
            Color(1, 1, 1, .78)
            self._surface = RoundedRectangle(pos=self.pos, size=self.size,
                                             radius=[self._radius])
            Color(1, 1, 1, .82)
            self._edge = Line(rounded_rectangle=(self.x, self.y, self.width,
                                                  self.height, self._radius), width=1)
            Color(1, 1, 1, .34)
            self._shine = RoundedRectangle(pos=self.pos, size=(self.width, dp(12)),
                                           radius=[self._radius])
        self.bind(pos=self._sync_glass, size=self._sync_glass)

    def _sync_glass(self, *_):
        self._surface.pos, self._surface.size = self.pos, self.size
        self._edge.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)
        self._shine.pos = (self.x, self.top - dp(12))
        self._shine.size = (self.width, dp(12))
        for rect, offset in self._shadow_colors:
            rect.pos = (self.x, self.y + offset)
            rect.size = self.size

class GlassButton(Button):
    def __init__(self, **kwargs):
        self.tint = kwargs.pop("tint", BLUE)
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs.setdefault("background_color", (0, 0, 0, 0))
        kwargs.setdefault("color", INK)
        kwargs.setdefault("font_size", "14sp")
        kwargs.setdefault("bold", True)
        super().__init__(**kwargs)
        self._radius = dp(15)
        with self.canvas.before:
            Color(.20, .55, .83, .12)
            self._fill = RoundedRectangle(pos=self.pos, size=self.size,
                                          radius=[self._radius])
            Color(1, 1, 1, .82)
            self._border = Line(rounded_rectangle=(self.x, self.y, self.width,
                                                    self.height, self._radius), width=1)
        self.bind(pos=self._sync, size=self._sync, state=self._state)
    def _sync(self, *_):
        self._fill.pos, self._fill.size = self.pos, self.size
        self._border.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)
    def _state(self, *_):
        Animation(opacity=.72 if self.state == "down" else 1, duration=.09).start(self)

def glass_button(text, callback, color=None, **kwargs):
    return GlassButton(text=text, on_release=lambda *_: callback(),
                       tint=color or BLUE, **kwargs)

class GlassNavItem(Button):
    def __init__(self, title, glyph, selected=False, **kwargs):
        super().__init__(**kwargs)
        self.title = title
        self.glyph = glyph
        self.selected = selected
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.markup = True
        self.halign = "center"
        self.valign = "middle"
        self._radius = dp(24)
        with self.canvas.before:
            Color(.18, .59, .91, .20 if selected else 0)
            self._active = RoundedRectangle(pos=self.pos, size=self.size,
                                             radius=[self._radius])
            Color(1, 1, 1, .0)
            self._stroke = Line(rounded_rectangle=(self.x, self.y, self.width,
                                                    self.height, self._radius), width=1)
        self.bind(pos=self._sync, size=self._sync)
        self.refresh()
    def _sync(self, *_):
        self._active.pos, self._active.size = self.pos, self.size
        self._stroke.rounded_rectangle = (self.x, self.y, self.width, self.height, self._radius)
    def refresh(self):
        self.color = BLUE if self.selected else get_color_from_hex("#596A7D")
        self.text = (f"[size=23sp]{self.glyph}[/size]\n"
                     f"[size=11sp][b]{self.title}[/b][/size]")
        self._active_color = .23 if self.selected else 0
        self.canvas.before.clear()
        with self.canvas.before:
            Color(.16, .57, .91, self._active_color)
            self._active = RoundedRectangle(pos=self.pos, size=self.size,
                                             radius=[self._radius])
            Color(1, 1, 1, .32 if self.selected else 0)
            self._stroke = Line(rounded_rectangle=(self.x, self.y, self.width,
                                                    self.height, self._radius), width=1)
        self._sync()

class GlassBottomNavBar(GlassSurface):
    """Telegram-proportioned floating glass capsule with exactly three tabs."""
    def __init__(self, on_select, **kwargs):
        super().__init__(orientation="horizontal", padding=(dp(8), dp(7)),
                         spacing=dp(5), size_hint_y=None, height=dp(78),
                         glass_radius=40, **kwargs)
        self.on_select = on_select
        self.selected = "Code"
        self.items = {}
        for title, glyph in (("Code", "</>"), ("AI", "✦"), ("Settings", "⚙")):
            item = GlassNavItem(title, glyph, selected=(title == self.selected))
            item.bind(on_release=lambda _btn, tab=title: self.select(tab))
            self.items[title] = item
            self.add_widget(item)
    def select(self, title):
        if title not in self.items:
            return
        self.selected = title
        for name, item in self.items.items():
            item.selected = name == title
            item.refresh()
        self.on_select(title)
