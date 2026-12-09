# PyNeon IDE

Kivy Android Python editor and runner with PyPI discovery, a Tkinter compatibility adapter and an OpenAI-compatible assistant.

## Included
- Edit and save Python and text project files in app-private storage.
- Run scripts on a worker thread; stream stdout/stderr; request cooperative stop.
- Search PyPI and unpack pure-Python wheels or Python source archives into local libs.
- Basic Tkinter bridge for Tk, Frame, Label, Button, Entry, Text, StringVar, ttk, messagebox and filedialog. This is not a full desktop Tk implementation.
- Configure Base URL, API Key and Model for an OpenAI-compatible /chat/completions endpoint.
- Extract fenced Python code and apply it to the editor or save generated.py.

## Build
Push to main or use Actions → Build PyNeon APK → Run workflow. Download the PyNeon-IDE-debug artifact ZIP and extract the APK.

Toolchain: Ubuntu 22.04, Python 3.11, Buildozer 1.5.0, Cython 0.29.36, Java 17, python-for-android v2024.01.21, arm64-v8a.

## AI setup
Open SETTINGS and enter Base URL (for example https://openrouter.ai/api/v1), your provider API Key and a supported Model ID. Save, then open AI. The key is stored in app-private local settings and is not committed to GitHub.

## Limitations
- Scripts execute with the app interpreter and permissions; run only trusted code.
- Android has no desktop Tk windows. The adapter maps common widgets to Kivy controls; advanced Tk behavior is not supported.
- Compiled native extensions cannot be installed by the on-device installer; they require a python-for-android recipe.
- Stop is cooperative at Python line boundaries; code blocked in native calls may not stop immediately.
- Files are stored in the app-private directory; no broad storage permissions are requested.
