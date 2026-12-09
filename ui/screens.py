import json, os, threading
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import Color, RoundedRectangle
from ui.theme import GlassBottomNavBar, GlassSurface, glass_button, BG, INK, MUTED, BLUE
from ui.icons import VectorIconButton
from runner import ScriptRunner
from packages import PackageManager
from ai_assistant import AssistantClient

PANEL=(.075,.12,.20,1)
ACCENT=BLUE
TEXT=INK
MUTED=(.56,.69,.83,1)

class Card(BoxLayout):
    def __init__(self,**kwargs):
        super().__init__(padding=dp(12),spacing=dp(8),**kwargs)
        with self.canvas.before:
            Color(.10,.18,.30,.96)
            self.rect=RoundedRectangle(radius=[dp(16)])
        self.bind(pos=self._sync,size=self._sync)
    def _sync(self,*_): self.rect.pos,self.rect.size=self.pos,self.size

def make_button(text,callback,color=ACCENT):
    button=glass_button(text, callback, color=color, size_hint_y=None, height=dp(44))
    def pressed(*_):
        Animation(opacity=.68,duration=.06).start(button)
        Clock.schedule_once(lambda dt:Animation(opacity=1,duration=.16).start(button),.07)
        callback()
    button.bind(on_release=pressed)
    return button

class FloatEditorArea(FloatLayout):
    def __init__(self,editor,on_run,**kwargs):
        super().__init__(**kwargs)
        self.add_widget(editor)
        run=VectorIconButton("play",on_run,tint=(.08,.15,.23,1),size_hint=(None,None),
                             size=(dp(54),dp(54)),pos_hint={"right":.96,"y":.035})
        with run.canvas.before:
            Color(1,.72,.18,1)
            run.bg=RoundedRectangle(pos=run.pos,size=run.size,radius=[dp(28)])
        run.bind(pos=lambda w,v:setattr(w.bg,"pos",v),size=lambda w,v:setattr(w.bg,"size",v))
        self.add_widget(run)


class IDERoot(BoxLayout):
    def __init__(self,app,**kwargs):
        super().__init__(orientation="vertical",spacing=0,padding=0,**kwargs)
        with self.canvas.before:
            Color(*BG)
            self._page_bg=RoundedRectangle(pos=self.pos,size=self.size)
        self.bind(pos=self._sync_page_bg,size=self._sync_page_bg)
        self.app=app
        self.project_dir=os.path.join(app.user_data_dir,"projects")
        self.libs_dir=os.path.join(app.user_data_dir,"libs")
        os.makedirs(self.project_dir,exist_ok=True)
        os.makedirs(self.libs_dir,exist_ok=True)
        self.config_path=os.path.join(app.user_data_dir,"settings.json")
        self.settings=self._load_settings()
        self.runner=ScriptRunner(self.project_dir,self.libs_dir)
        self.packages=PackageManager(self.libs_dir)
        self.current_file="main.py"
        self._build_header()
        self.body=BoxLayout(orientation="vertical",spacing=0,padding=0)
        self.add_widget(self.body)
        self._build_quickbar()
        self.show_editor()
        Clock.schedule_interval(self._poll_runner,.12)

    def _sync_page_bg(self,*_):
        self._page_bg.pos,self._page_bg.size=self.pos,self.size

    def _load_settings(self):
        try:
            with open(self.config_path, "r", encoding="utf-8") as settings_file:
                data = json.load(settings_file)
                if isinstance(data, dict):
                    return data
        except (OSError, ValueError):
            pass
        return {"base_url": "https://openrouter.ai/api/v1", "api_key": "", "model": "qwen/qwen3.5-flash"}

    def _save_settings(self):
        temporary_path = self.config_path + ".tmp"
        with open(temporary_path, "w", encoding="utf-8") as settings_file:
            json.dump(self.settings, settings_file, indent=2)
        os.chmod(temporary_path, 0o600)
        os.replace(temporary_path, self.config_path)

    def _build_header(self):
        header=BoxLayout(orientation="horizontal",size_hint_y=None,height=dp(44),
                         spacing=dp(4),padding=(dp(5),dp(3)))
        with header.canvas.before:
            Color(.055,.16,.29,1)
            header.bg=RoundedRectangle(pos=header.pos,size=header.size,radius=[0])
        header.bind(pos=lambda w,v:setattr(w.bg,"pos",v),
                    size=lambda w,v:setattr(w.bg,"size",v))
        self.menu_button=VectorIconButton("menu",lambda:self.open_drawer(),size_hint_x=None,width=dp(42))
        header.add_widget(self.menu_button)
        header.add_widget(Label(text="[b]PyNeon[/b]",markup=True,color=(1,1,1,1),
                                font_size="16sp",size_hint_x=None,width=dp(76)))
        self.file_label=Label(text=self.current_file,color=(1,1,1,.92),font_size="13sp",
                              halign="left",valign="middle",shorten=True,shorten_from="right")
        header.add_widget(self.file_label)
        self.status=Label(text="READY",color=(.84,.94,1,1),font_size="10sp",
                          size_hint_x=None,width=dp(54))
        header.add_widget(self.status)
        save=VectorIconButton("save",lambda:self.save_file(),size_hint_x=None,width=dp(38))
        header.add_widget(save)
        terminal=VectorIconButton("terminal",lambda:self.show_console_screen(),size_hint_x=None,width=dp(38))
        header.add_widget(terminal)
        self.add_widget(header)

    def _build_quickbar(self):
        scroller=ScrollView(size_hint_y=None,height=dp(38),do_scroll_x=True,do_scroll_y=False,
                            bar_width=0,scroll_type=["bars","content"])
        bar=BoxLayout(orientation="horizontal",size_hint=(None,1),width=dp(12*46),
                      spacing=dp(2),padding=(dp(3),dp(2)))
        keys=[("Tab","    "),("↹","    "),(":",":"),("()","()"),("[]","[]"),
              ("{}","{}"),("#","#"),("=","="),("'", "'"),('"','"'),(",",","),(".",".")]
        for title,value in keys:
            key=Button(text=title,size_hint_x=None,width=dp(43),font_size="13sp",
                       background_normal="",background_color=(.10,.29,.48,1),
                       color=(1,1,1,1))
            key.bind(on_release=lambda _btn,v=value:self.insert_quick_key(v))
            bar.add_widget(key)
        scroller.add_widget(bar)
        self.quickbar=scroller
        self.add_widget(scroller)

    def insert_quick_key(self,value):
        editor=getattr(self,"editor",None)
        if editor:
            editor.insert_text(value)
            editor.focus=True

    def open_drawer(self):
        content=BoxLayout(orientation="vertical",spacing=dp(5),padding=dp(10))
        content.add_widget(Label(text="[b]PyNeon IDE[/b]",markup=True,color=TEXT,
                                 size_hint_y=None,height=dp(42),font_size="18sp"))
        entries=[("Editor",self.show_editor),("AI Studio",self.show_ai),
                 ("Project files",self.show_files),("Packages / PyPI",self.show_packages),
                 ("Settings",self.show_settings)]
        popup=Popup(title="Menu",content=content,size_hint=(.82,.72),
                    separator_color=ACCENT)
        for label,action in entries:
            item=make_button(label,lambda fn=action:(popup.dismiss(),fn()))
            item.height=dp(46)
            content.add_widget(item)
        popup.open()

    def notify(self,message):
        self.status.text=str(message)[:9].upper()
        self.status.color=(.92,.96,1,1)
        Animation(opacity=1,duration=.18).start(self.status)

    def _clear_body(self): self.body.clear_widgets()

    def _heading(self,title,subtitle=""):
        card=Card(orientation="vertical",size_hint_y=None,height=dp(52),opacity=0,padding=dp(7),spacing=dp(2))
        card.add_widget(Label(text="[b]"+title+"[/b]",markup=True,color=TEXT,halign="left"))
        if subtitle: card.add_widget(Label(text=subtitle,color=MUTED,halign="left",font_size="12sp"))
        self.body.add_widget(card)
        Animation(opacity=1,duration=.22).start(card)

    def show_editor(self):
        self._clear_body()
        self.file_label.text=self.current_file
        path=os.path.abspath(os.path.join(self.project_dir,self.current_file))
        if os.path.commonpath([self.project_dir,path])!=self.project_dir:
            self.current_file="main.py"
            self.file_label.text=self.current_file
            path=os.path.join(self.project_dir,self.current_file)
        try:
            with open(path,"r",encoding="utf-8") as f: content=f.read()
        except OSError: content='print("Hello from PyNeon IDE!")\n'
        self.editor=TextInput(text=content,multiline=True,font_size="14sp",
            foreground_color=(.88,.94,1,1),cursor_color=(.35,.78,1,1),
            background_color=(.055,.085,.14,1),padding=(dp(9),dp(8)),
            selection_color=(.16,.48,.78,.48),write_tab=False)
        editor_area=FloatEditorArea(self.editor,self.run_code)
        self.body.add_widget(editor_area)
        editor_area.opacity=0
        Animation(opacity=1,duration=.24,t="out_quad").start(editor_area)
        self.console=None

    def save_file(self):
        if not hasattr(self,"editor"): return
        path=os.path.abspath(os.path.join(self.project_dir,self.current_file))
        if os.path.commonpath([self.project_dir,path])!=self.project_dir:
            self.notify("INVALID PATH")
            return
        os.makedirs(os.path.dirname(path),exist_ok=True)
        with open(path,"w",encoding="utf-8") as f: f.write(self.editor.text)
        self.notify("SAVED")

    def toggle_console(self):
        self.show_console_screen()

    def show_console_screen(self):
        self.body.clear_widgets()
        panel=BoxLayout(orientation="vertical",spacing=dp(8),padding=(dp(10),dp(8)))
        top=BoxLayout(orientation="horizontal",size_hint_y=None,height=dp(46),spacing=dp(7))
        top.add_widget(VectorIconButton("back",lambda:self.show_editor(),size_hint_x=None,width=dp(42),tint=(.83,.91,1,1)))
        top.add_widget(Label(text="[b]RUN CONSOLE[/b]",markup=True,color=(.9,.96,1,1),font_size="14sp"))
        top.add_widget(VectorIconButton("stop",lambda:self.stop_code(),size_hint_x=None,width=dp(42),tint=(1,.48,.48,1)))
        top.add_widget(VectorIconButton("clear",lambda:self.clear_console(),size_hint_x=None,width=dp(42),tint=(.83,.91,1,1)))
        panel.add_widget(top)
        self.console=TextInput(text="PyNeon runtime • ready\\n",readonly=True,multiline=True,font_size="12sp",
            foreground_color=(.68,.91,.83,1),background_color=(.025,.045,.075,1),padding=dp(10),size_hint_y=1)
        panel.add_widget(self.console)
        row=BoxLayout(orientation="horizontal",size_hint_y=None,height=dp(48),spacing=dp(6))
        self.input_prompt=Label(text="INPUT",color=(.45,.75,1,1),size_hint_x=None,width=dp(58),font_size="10sp")
        row.add_widget(self.input_prompt)
        self.console_input=TextInput(hint_text="Type input() value…",multiline=False,font_size="13sp",
            foreground_color=(.92,.96,1,1),background_color=(.09,.14,.22,1),cursor_color=(.35,.78,1,1))
        self.console_input.bind(on_text_validate=self._submit_console_input)
        row.add_widget(self.console_input)
        send=make_button("SEND",self._submit_console_input)
        send.size_hint_x=None
        send.width=dp(66)
        row.add_widget(send)
        panel.add_widget(row)
        self.body.add_widget(panel)
        panel.opacity=0
        Animation(opacity=1,duration=.2,t="out_quad").start(panel)

    def _submit_console_input(self,*_):
        value=self.console_input.text
        self.console_input.text=""
        self.runner.provide_input(value)
        self.console_input.focus=True

    def run_code(self):
        self.save_file()
        self.show_console_screen()
        try:
            self.runner.run(self.current_file,self.editor.text)
            self.notify("RUNNING")
            self.console.text+="\\n> "+self.current_file+"\\n"
        except Exception as exc:
            self.console.text+="\\n"+str(exc)+"\\n"

    def stop_code(self):
        self.runner.stop()
        self.notify("STOP REQUESTED")

    def clear_console(self):
        if self.console is not None: self.console.text=""

    def _poll_runner(self,_dt):
        for stream,value in self.runner.drain():
            if stream=="status":
                self.notify(value or "FINISHED")
                if self.console is not None: self.console.text+="\\n[ "+str(value or "FINISHED").upper()+" ]\\n"
            elif stream=="input":
                if self.console is not None:
                    self.input_prompt.text=(value or "INPUT")[:22]
                    self.console_input.focus=True
                    self.console.text+="\\n"+(value or "")
            elif self.console is not None: self.console.text+=value

    def new_file(self):
        content=BoxLayout(orientation="vertical",spacing=dp(8),padding=dp(12))
        name=TextInput(hint_text="filename.py",multiline=False,size_hint_y=None,height=dp(44))
        content.add_widget(name)
        popup=Popup(title="Create project file",content=content,size_hint=(.88,.3))
        def create(*_):
            value=name.text.strip()
            if not value or "/" in value or value.startswith("."):
                self.notify("INVALID NAME")
                return
            self.current_file=value
            popup.dismiss()
            self.show_editor()
            self.save_file()
        content.add_widget(make_button("CREATE",create))
        popup.open()

    def show_packages(self):
        self._clear_body()
        self._heading("Package explorer","Search PyPI • pure-Python packages")
        search=TextInput(hint_text="Package name, e.g. requests",multiline=False,
                         size_hint_y=None,height=dp(46))
        self.body.add_widget(search)
        result=Label(text="Installed libraries:\n"+", ".join(self.packages.installed()),
                     color=TEXT,halign="left",valign="top",size_hint_y=None)
        result.bind(width=lambda w,v:setattr(w,"text_size",(v,None)))
        self.body.add_widget(result)
        def lookup(*_):
            def worker():
                try:
                    data=self.packages.search(search.text)
                    message=data["name"]+"  "+data["version"]+"\n"+data["summary"]
                except Exception as exc: message="Search error: "+str(exc)
                Clock.schedule_once(lambda dt:setattr(result,"text",message),0)
            threading.Thread(target=worker,daemon=True).start()
        def install(*_):
            package=search.text.strip()
            result.text="Installing "+package+"…"
            def worker():
                try: message=self.packages.install(package)
                except Exception as exc: message="Install error: "+str(exc)
                Clock.schedule_once(lambda dt:setattr(result,"text",message+"\n\n"+", ".join(self.packages.installed())),0)
            threading.Thread(target=worker,daemon=True).start()
        self.body.add_widget(make_button("SEARCH PYPI",lookup))
        self.body.add_widget(make_button("INSTALL PURE PYTHON PACKAGE",install))
        self.body.add_widget(make_button("REMOVE PACKAGE",lambda:self._remove_package(search.text,result)))

    def _remove_package(self,name,label):
        try:
            removed=self.packages.remove(name.strip())
            label.text="Removed: "+", ".join(removed) if removed else "Package not found"
        except Exception as exc: label.text=str(exc)

    def show_ai(self):
        self._clear_body()
        self._heading("AI Studio","Generate code • edit files • explain errors")
        self.ai_chat=TextInput(text="Assistant ready.\n",readonly=True,multiline=True,
            foreground_color=(.92,.95,.99,1),background_color=(.045,.055,.085,1))
        self.body.add_widget(self.ai_chat)
        prompt=TextInput(hint_text="Describe the Python program or change…",multiline=True,
            size_hint_y=.28,foreground_color=TEXT,background_color=PANEL,cursor_color=(.35,.78,1,1))
        self.body.add_widget(prompt)
        def send(*_):
            question=prompt.text.strip()
            if not question: return
            prompt.text=""
            self.ai_chat.text+="\nYOU: "+question+"\nAI: thinking…\n"
            cfg=self.settings.copy()
            source=self.editor.text if hasattr(self,"editor") else ""
            current=self.current_file
            def worker():
                try:
                    client=AssistantClient(cfg.get("base_url",""),cfg.get("api_key",""),cfg.get("model",""))
                    messages=[{"role":"system","content":"You are a Python coding assistant. Provide concise explanations and complete runnable Python code in fenced blocks. State target filenames clearly."},
                        {"role":"user","content":question+"\nCurrent file: "+current+"\nCurrent source:\n"+source}]
                    answer=client.ask(messages)
                    Clock.schedule_once(lambda dt:self._show_ai_answer(answer),0)
                except Exception as exc:
                    error_message = str(exc)
                    Clock.schedule_once(
                        lambda dt, message=error_message: setattr(
                            self.ai_chat, "text", self.ai_chat.text + "\nERROR: " + message
                        ), 0
                    )
            threading.Thread(target=worker,daemon=True).start()
        self.body.add_widget(make_button("SEND TO AI",send))
        self.body.add_widget(make_button("APPLY CODE TO EDITOR",self.apply_ai_code))
        self.body.add_widget(make_button("CREATE FILE FROM AI CODE",self.create_ai_file))

    def _show_ai_answer(self,answer):
        self.last_ai_answer=answer
        self.ai_chat.text+=answer+"\n"
        Animation(opacity=1,duration=.2).start(self.ai_chat)

    def apply_ai_code(self):
        code=AssistantClient.extract_code(getattr(self,"last_ai_answer",""))
        if not code:
            self.notify("NO CODE BLOCK")
            return
        self.show_editor()
        self.editor.text=code
        self.notify("CODE APPLIED")

    def create_ai_file(self):
        code=AssistantClient.extract_code(getattr(self,"last_ai_answer",""))
        if not code:
            self.notify("NO CODE BLOCK")
            return
        self.current_file="generated.py"
        self.show_editor()
        self.editor.text=code
        self.save_file()
        self.notify("FILE CREATED")

    def show_files(self):
        self._clear_body()
        self._heading("Project files",self.project_dir)
        scroll=ScrollView()
        listing=BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(6))
        listing.bind(minimum_height=listing.setter("height"))
        for root,dirs,files in os.walk(self.project_dir):
            for name in sorted(dirs+files):
                full=os.path.join(root,name)
                relative=os.path.relpath(full,self.project_dir)
                listing.add_widget(make_button(("DIR  " if os.path.isdir(full) else "FILE  ")+relative,
                    lambda p=relative:self._open_project_item(p),(.12,.19,.25,1)))
        scroll.add_widget(listing)
        self.body.add_widget(scroll)
        self.body.add_widget(make_button("NEW FILE",self.new_file))

    def _open_project_item(self,relative):
        path=os.path.join(self.project_dir,relative)
        self.current_file=os.path.join(relative,"main.py") if os.path.isdir(path) else relative
        self.show_editor()

    def show_settings(self):
        self._clear_body()
        self._heading("AI connection","OpenAI-compatible chat completions API")
        fields={}
        for key,label,secret in [("base_url","Base URL",False),("api_key","API Key",True),("model","Model",False)]:
            self.body.add_widget(Label(text=label,color=MUTED,size_hint_y=None,height=dp(24)))
            field=TextInput(text=self.settings.get(key,""),hint_text=label,password=secret,
                multiline=False,size_hint_y=None,height=dp(46),foreground_color=TEXT,background_color=PANEL)
            fields[key]=field
            self.body.add_widget(field)
        def save(*_):
            self.settings.update({key:field.text.strip() for key,field in fields.items()})
            try:
                self._save_settings()
                self.notify("SETTINGS SAVED")
            except OSError as exc: self.notify(str(exc))
        self.body.add_widget(make_button("SAVE AI SETTINGS",save))
        self.body.add_widget(Label(text="API Key is stored in app-private storage on this device.\n"
            "Packages with compiled native extensions need an Android build recipe.",
            color=MUTED,halign="left"))
