import types
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button as KivyButton
from kivy.uix.label import Label as KivyLabel
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup

INK = (0.91, 0.96, 1, 1)
BLUE = (0.12, 0.58, 0.96, 1)


class Variable:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class Widget:
    def __init__(self, master=None, **kwargs):
        self.master, self.widget, self.kwargs = master, None, kwargs

    def pack(self, **kwargs):
        if self.master and hasattr(self.master, "add"):
            self.master.add(self)
        return self

    grid = pack
    place = pack

    def config(self, **kwargs):
        self.kwargs.update(kwargs)
        if self.widget:
            if "text" in kwargs and hasattr(self.widget, "text"):
                self.widget.text = str(kwargs["text"])
            if "state" in kwargs and hasattr(self.widget, "disabled"):
                self.widget.disabled = kwargs["state"] == "disabled"

    configure = config

    def destroy(self):
        if self.master and self.widget:
            try:
                self.master.widget.remove_widget(self.widget)
            except Exception:
                pass


class Tk:
    def __init__(self, **kwargs):
        self.layout = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(9))
        with self.layout.canvas.before:
            Color(.055, .09, .16, 1)
            self.background = RoundedRectangle(pos=self.layout.pos, size=self.layout.size, radius=[dp(18)])
        self.layout.bind(pos=self._sync, size=self._sync)
        self.popup = Popup(title=kwargs.get("title", "Python window"), content=self.layout,
                           size_hint=(.94, .78), auto_dismiss=True, separator_color=BLUE,
                           title_color=INK, background_color=(.06, .10, .18, 1))
        self.children = []

    def _sync(self, *_):
        self.background.pos, self.background.size = self.layout.pos, self.layout.size

    def title(self, value):
        self.popup.title = str(value)

    def geometry(self, value):
        return None

    def add(self, child):
        if child.widget:
            self.children.append(child)
            self.layout.add_widget(child.widget)

    def mainloop(self):
        def open_window(_dt):
            if not self.popup.parent:
                self.popup.open()
        Clock.schedule_once(open_window, 0)

    def withdraw(self):
        Clock.schedule_once(lambda _dt: self.popup.dismiss(), 0)

    def destroy(self):
        self.withdraw()


class Frame(Widget):
    def __init__(self, master=None, **kwargs):
        super().__init__(master, **kwargs)
        self.widget = BoxLayout(orientation="vertical", spacing=dp(7), padding=dp(6))

    def add(self, child):
        if child.widget:
            self.widget.add_widget(child.widget)


class Label(Widget):
    def __init__(self, master=None, text="", **kwargs):
        super().__init__(master, **kwargs)
        self.widget = KivyLabel(text=str(text), color=INK, size_hint_y=None,
                                height=dp(38), halign="left", valign="middle")
        self.widget.bind(size=lambda w, s: setattr(w, "text_size", s))


class Button(Widget):
    def __init__(self, master=None, text="", command=None, **kwargs):
        super().__init__(master, **kwargs)
        self.widget = KivyButton(text=str(text), size_hint_y=None, height=dp(46),
                                 background_normal="", background_down="",
                                 background_color=(.10, .42, .75, 1), color=(1, 1, 1, 1))
        if command:
            self.widget.bind(on_release=lambda *_: command())


class Entry(Widget):
    def __init__(self, master=None, textvariable=None, **kwargs):
        super().__init__(master, **kwargs)
        self.variable = textvariable
        self.widget = TextInput(text=textvariable.get() if textvariable else "",
                                multiline=False, size_hint_y=None, height=dp(46),
                                foreground_color=INK, background_color=(.12, .17, .25, 1),
                                cursor_color=BLUE)
        if textvariable:
            self.widget.bind(text=lambda _, value: textvariable.set(value))

    def get(self):
        return self.widget.text

    def insert(self, index, value):
        self.widget.text += str(value)

    def delete(self, start=0, end=None):
        self.widget.text = ""


class Text(Widget):
    def __init__(self, master=None, **kwargs):
        super().__init__(master, **kwargs)
        self.widget = TextInput(size_hint_y=1, foreground_color=INK,
                                background_color=(.08, .12, .20, 1))
    def insert(self, index, value):
        self.widget.text += str(value)
    def get(self, start="1.0", end="end"):
        return self.widget.text
    def delete(self, start="1.0", end="end"):
        self.widget.text = ""


def _message(title, message):
    def show(_dt):
        Popup(title=str(title), content=KivyLabel(text=str(message), color=INK),
              size_hint=(.88, .42)).open()
    Clock.schedule_once(show, 0)


def make_module():
    module = types.ModuleType("tkinter")
    module.Tk, module.Frame, module.Label = Tk, Frame, Label
    module.Button, module.Entry, module.Text = Button, Entry, Text
    module.StringVar, module.END = Variable, "end"
    module.ttk = types.SimpleNamespace(Button=Button, Label=Label, Entry=Entry, Frame=Frame)
    module.messagebox = types.SimpleNamespace(
        showinfo=lambda t, m: _message(t, m),
        showwarning=lambda t, m: _message(t, m),
        showerror=lambda t, m: _message(t, m),
        askyesno=lambda t, m: False,
    )
    module.filedialog = types.SimpleNamespace(
        askopenfilename=lambda **k: "",
        asksaveasfilename=lambda **k: "",
        askdirectory=lambda **k: "",
    )
    return module
