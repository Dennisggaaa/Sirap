import types
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button as KivyButton
from kivy.uix.label import Label as KivyLabel
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup

class Variable:
    def __init__(self, value=""): self.value = value
    def get(self): return self.value
    def set(self, value): self.value = value

class Widget:
    def __init__(self, master=None, **kwargs):
        self.master, self.widget, self.kwargs = master, None, kwargs
    def pack(self, **kwargs):
        if self.master and hasattr(self.master, "add"): self.master.add(self)
        return self
    grid = pack
    place = pack
    def config(self, **kwargs):
        self.kwargs.update(kwargs)
        if self.widget and "text" in kwargs: self.widget.text = str(kwargs["text"])
    configure = config
    def destroy(self):
        if self.master and self.widget:
            try: self.master.widget.remove_widget(self.widget)
            except Exception: pass

class Tk:
    def __init__(self, **kwargs):
        self.layout = BoxLayout(orientation="vertical", padding=12, spacing=8)
        self.popup = Popup(title=kwargs.get("title", "Python window"), content=self.layout, size_hint=(.92,.8))
    def title(self, value): self.popup.title = str(value)
    def geometry(self, value): return None
    def add(self, child):
        if child.widget: self.layout.add_widget(child.widget)
    def mainloop(self):
        if not self.popup.parent: self.popup.open()
    def withdraw(self): self.popup.dismiss()
    def destroy(self): self.popup.dismiss()

class Frame(Widget):
    def __init__(self, master=None, **kwargs):
        super().__init__(master, **kwargs)
        self.widget = BoxLayout(orientation="vertical", spacing=6, padding=6)
    def add(self, child):
        if child.widget: self.widget.add_widget(child.widget)

class Label(Widget):
    def __init__(self, master=None, text="", **kwargs):
        super().__init__(master, **kwargs)
        self.widget = KivyLabel(text=str(text), size_hint_y=None, height=38)

class Button(Widget):
    def __init__(self, master=None, text="", command=None, **kwargs):
        super().__init__(master, **kwargs)
        self.widget = KivyButton(text=str(text), size_hint_y=None, height=46)
        if command: self.widget.bind(on_release=lambda *_: command())

class Entry(Widget):
    def __init__(self, master=None, textvariable=None, **kwargs):
        super().__init__(master, **kwargs)
        self.variable = textvariable
        self.widget = TextInput(text=textvariable.get() if textvariable else "", multiline=False, size_hint_y=None, height=44)
        if textvariable: self.widget.bind(text=lambda _, value: textvariable.set(value))

class Text(Widget):
    def __init__(self, master=None, **kwargs):
        super().__init__(master, **kwargs)
        self.widget = TextInput(size_hint_y=1)
    def insert(self, index, value): self.widget.text += str(value)
    def get(self, start="1.0", end="end"): return self.widget.text
    def delete(self, start="1.0", end="end"): self.widget.text = ""

def _message(title, message):
    def show(_dt):
        Popup(title=str(title), content=KivyLabel(text=str(message)), size_hint=(.88,.42)).open()
    Clock.schedule_once(show, 0)

def make_module():
    module = types.ModuleType("tkinter")
    module.Tk, module.Frame, module.Label = Tk, Frame, Label
    module.Button, module.Entry, module.Text = Button, Entry, Text
    module.StringVar, module.END = Variable, "end"
    module.ttk = types.SimpleNamespace(Button=Button, Label=Label, Entry=Entry, Frame=Frame)
    module.messagebox = types.SimpleNamespace(showinfo=lambda t,m:_message(t,m),
        showwarning=lambda t,m:_message(t,m), showerror=lambda t,m:_message(t,m), askyesno=lambda t,m:False)
    module.filedialog = types.SimpleNamespace(askopenfilename=lambda **k:"", asksaveasfilename=lambda **k:"", askdirectory=lambda **k:"")
    return module
