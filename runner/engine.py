import builtins
import os
import queue
import sys
import threading
import traceback
from contextlib import redirect_stdout, redirect_stderr

from . import tkinter_adapter


class QueueWriter:
    def __init__(self, output, stream):
        self.output, self.stream = output, stream

    def write(self, value):
        if value:
            self.output.put((self.stream, value))
        return len(value)

    def flush(self):
        return None

    def isatty(self):
        return False


class ScriptRunner:
    TK_MODULES = ("tkinter", "tkinter.ttk", "tkinter.messagebox", "tkinter.filedialog")

    def __init__(self, project_dir, libs_dir):
        self.project_dir = os.path.abspath(project_dir)
        self.libs_dir = os.path.abspath(libs_dir)
        self.output = queue.Queue()
        self.input_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.thread = None
        self.lock = threading.Lock()
        self.running = False

    def _install_tkinter_adapter(self):
        previous = {name: sys.modules.get(name) for name in self.TK_MODULES}
        existed = {name: name in sys.modules for name in self.TK_MODULES}
        tk = tkinter_adapter.make_module()
        sys.modules["tkinter"] = tk
        sys.modules["tkinter.ttk"] = tk.ttk
        sys.modules["tkinter.messagebox"] = tk.messagebox
        sys.modules["tkinter.filedialog"] = tk.filedialog
        return previous, existed

    @staticmethod
    def _restore_tkinter_adapter(state):
        if state is None:
            return
        previous, existed = state
        for name in ScriptRunner.TK_MODULES:
            if existed[name]:
                sys.modules[name] = previous[name]
            else:
                sys.modules.pop(name, None)

    def run(self, filename, source):
        path = os.path.abspath(os.path.join(self.project_dir, filename))
        if os.path.commonpath([self.project_dir, path]) != self.project_dir:
            raise ValueError("Script path must stay inside the project directory")
        with self.lock:
            if self.running:
                raise RuntimeError("A script is already running")
            self.stop_event.clear()
            while not self.input_queue.empty():
                try:
                    self.input_queue.get_nowait()
                except queue.Empty:
                    break
            self.running = True
        self.thread = threading.Thread(target=self._execute, args=(path, source), daemon=True)
        try:
            self.thread.start()
        except Exception:
            with self.lock:
                self.running = False
            raise

    def provide_input(self, value):
        self.input_queue.put(str(value))

    def _execute(self, path, source):
        old_path = list(sys.path)
        old_cwd = os.getcwd()
        namespace = {"__name__": "__main__", "__file__": path}
        stdout = QueueWriter(self.output, "stdout")
        stderr = QueueWriter(self.output, "stderr")
        adapter_state = None

        def script_input(prompt=""):
            self.output.put(("input", str(prompt)))
            while not self.stop_event.is_set():
                try:
                    value = self.input_queue.get(timeout=.2)
                    self.output.put(("stdout", value + "\n"))
                    return value
                except queue.Empty:
                    continue
            raise KeyboardInterrupt("Execution stopped")

        script_builtins = dict(vars(builtins))
        script_builtins["input"] = script_input
        namespace["__builtins__"] = script_builtins

        def stop_trace(frame, event, arg):
            if self.stop_event.is_set():
                raise SystemExit("Execution stopped by user")
            return stop_trace

        try:
            adapter_state = self._install_tkinter_adapter()
            sys.path.insert(0, self.project_dir)
            sys.path.insert(0, self.libs_dir)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            os.chdir(self.project_dir)
            sys.settrace(stop_trace)
            with redirect_stdout(stdout), redirect_stderr(stderr):
                exec(compile(source, path, "exec"), namespace, namespace)
        except SystemExit as exc:
            self.output.put(("status", str(exc) or "Stopped"))
        except BaseException:
            self.output.put(("stderr", traceback.format_exc()))
        finally:
            sys.settrace(None)
            os.chdir(old_cwd)
            sys.path[:] = old_path
            self._restore_tkinter_adapter(adapter_state)
            with self.lock:
                self.running = False
            self.output.put(("status", "Finished"))

    def stop(self):
        if self.running:
            self.stop_event.set()
            self.input_queue.put("")
            
    def drain(self, limit=250):
        items = []
        for _ in range(limit):
            try:
                items.append(self.output.get_nowait())
            except queue.Empty:
                break
        return items
