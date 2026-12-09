import os, sys, threading, traceback, queue
from contextlib import redirect_stdout, redirect_stderr
from . import tkinter_adapter

class QueueWriter:
    def __init__(self, output, stream):
        self.output, self.stream = output, stream
    def write(self, value):
        if value: self.output.put((self.stream, value))
        return len(value)
    def flush(self): return None
    def isatty(self): return False

class ScriptRunner:
    def __init__(self, project_dir, libs_dir):
        self.project_dir = os.path.abspath(project_dir)
        self.libs_dir = os.path.abspath(libs_dir)
        self.output = queue.Queue()
        self.stop_event = threading.Event()
        self.thread = None
        self.lock = threading.Lock()
        self.running = False

    def _install_tkinter_adapter(self):
        tk = tkinter_adapter.make_module()
        sys.modules["tkinter"] = tk
        sys.modules["tkinter.ttk"] = tk.ttk
        sys.modules["tkinter.messagebox"] = tk.messagebox
        sys.modules["tkinter.filedialog"] = tk.filedialog

    def run(self, filename, source):
        with self.lock:
            if self.running: raise RuntimeError("A script is already running")
            self.stop_event.clear()
            self.running = True
        path = os.path.abspath(os.path.join(self.project_dir, filename))
        if os.path.commonpath([self.project_dir, path]) != self.project_dir:
            self.running = False
            raise ValueError("Script path must stay inside the project directory")
        self.thread = threading.Thread(target=self._execute, args=(path, source), daemon=True)
        self.thread.start()

    def _execute(self, path, source):
        old_path = list(sys.path)
        old_cwd = os.getcwd()
        namespace = {"__name__": "__main__", "__file__": path}
        sys.path.insert(0, self.project_dir)
        sys.path.insert(0, self.libs_dir)
        self._install_tkinter_adapter()
        stdout, stderr = QueueWriter(self.output, "stdout"), QueueWriter(self.output, "stderr")
        def stop_trace(frame, event, arg):
            if self.stop_event.is_set(): raise SystemExit("Execution stopped by user")
            return stop_trace
        try:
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
            with self.lock: self.running = False
            self.output.put(("status", "Finished"))

    def stop(self):
        if self.running: self.stop_event.set()

    def drain(self, limit=250):
        items = []
        for _ in range(limit):
            try: items.append(self.output.get_nowait())
            except queue.Empty: break
        return items
