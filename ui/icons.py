from kivy.metrics import dp
from kivy.graphics import Color, Line, Rectangle, Ellipse, Triangle
from kivy.uix.button import Button


class VectorIconButton(Button):
    """Small button with icons drawn from vector primitives, never emoji glyphs."""
    def __init__(self, icon, callback=None, tint=(1, 1, 1, 1), **kwargs):
        super().__init__(text="", **kwargs)
        self.icon_name = icon
        self.tint = tint
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.bind(pos=self._draw, size=self._draw)
        if callback:
            self.bind(on_release=lambda *_: callback())
        self._draw()

    def _draw(self, *_):
        self.canvas.after.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        cx, cy = x + w / 2, y + h / 2
        s = min(w, h) * .28
        c = self.tint
        with self.canvas.after:
            Color(*c)
            if self.icon_name == "menu":
                for offset in (-.55, 0, .55):
                    Line(points=[cx-s, cy+offset*s, cx+s, cy+offset*s], width=1.45, cap="round")
            elif self.icon_name == "save":
                Line(rectangle=(cx-s, cy-s, 2*s, 2*s), width=1.35)
                Line(points=[cx-s*.55, cy+s*.85, cx-s*.55, cy+s*.1, cx+s*.55, cy+s*.1, cx+s*.55, cy+s*.85], width=1.2)
                Line(points=[cx-s*.4, cy-s*.35, cx+s*.4, cy-s*.35], width=1.1)
            elif self.icon_name == "terminal":
                Line(points=[cx-s*.85, cy+s*.45, cx-s*.2, cy, cx-s*.85, cy-s*.45], width=1.5)
                Line(points=[cx, cy-s*.5, cx+s*.8, cy-s*.5], width=1.5)
            elif self.icon_name == "play":
                Triangle(points=[cx-s*.7, cy-s, cx-s*.7, cy+s, cx+s, cy])
            elif self.icon_name == "stop":
                Rectangle(pos=(cx-s*.65, cy-s*.65), size=(1.3*s, 1.3*s))
            elif self.icon_name == "back":
                Line(points=[cx+s*.65, cy+s*.75, cx-s*.35, cy, cx+s*.65, cy-s*.75], width=1.6)
            elif self.icon_name == "clear":
                Line(points=[cx-s, cy+s, cx+s, cy-s], width=1.6)
                Line(points=[cx-s, cy-s, cx+s, cy+s], width=1.6)
            elif self.icon_name == "folder":
                Line(points=[cx-s, cy-s*.65, cx-s, cy+s*.55, cx+s, cy+s*.55, cx+s, cy-s*.65, cx-s*.15, cy-s*.65, cx-s*.4, cy-s*.3, cx-s, cy-s*.3], width=1.3)
            elif self.icon_name == "settings":
                Ellipse(pos=(cx-s*.7, cy-s*.7), size=(1.4*s, 1.4*s), angle_start=0, angle_end=360, segments=32)
                Ellipse(pos=(cx-s*.22, cy-s*.22), size=(.44*s, .44*s), angle_start=0, angle_end=360, segments=24)
