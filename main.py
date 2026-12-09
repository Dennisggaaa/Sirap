from kivy.config import Config
Config.set("graphics", "width", "420")
Config.set("graphics", "height", "860")
import os
import traceback
from kivy.app import App
from kivy.logger import Logger
from ui.screens import IDERoot

class PyNeonApp(App):
    title = "PyNeon IDE"
    def build(self):
        os.makedirs(self.user_data_dir, exist_ok=True)
        try:
            return IDERoot(self)
        except Exception:
            Logger.error("PyNeon: " + traceback.format_exc())
            raise
    def on_start(self):
        self.root.notify("Welcome to PyNeon IDE")

if __name__ == "__main__":
    PyNeonApp().run()
