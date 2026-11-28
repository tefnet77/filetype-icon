"""La lista de iconos instalados se filtra por la selección del menú contextual.

Uso: python3 tests/test_ui_installed.py files   (lanza con un .obj)
     python3 tests/test_ui_installed.py all     (lanza sin ficheros)
Espera 1 fila (.obj) o 2 (.obj y .stl) respectivamente.
"""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="fti-ui-inst-")
os.environ["XDG_DATA_HOME"] = os.path.join(TMP, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(TMP, "config")
os.environ["XDG_CACHE_HOME"] = os.path.join(TMP, "cache")

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import GLib  # noqa: E402

from filetypeicon import core, ui  # noqa: E402

MODE = (sys.argv[1] if len(sys.argv) > 1 else "files").strip()

SVG = os.path.join(TMP, "icono.svg")
with open(SVG, "w", encoding="utf-8") as fh:
    fh.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
             '<rect x="2" y="2" width="20" height="20" rx="5" fill="#2e86de"/></svg>')

# Dos tipos con icono aplicado, como el caso real (.stl y .obj).
core.apply_to_ext("stl", SVG, generate_pngs=False)
core.apply_to_ext("obj", SVG, generate_pngs=False)

obj_file = os.path.join(TMP, "pieza.obj")
open(obj_file, "w").close()
files = [obj_file] if MODE == "files" else []

app = ui.App(files=files)
state = {}


def check():
    window = app.get_active_window()
    if window is None:
        app.quit()
        return False
    state["rows"] = [r.get_title() for r in window.installed_rows]
    app.quit()
    return False


GLib.timeout_add(1200, check)
app.run([sys.argv[0]])

expected = [".obj"] if MODE == "files" else [".obj", ".stl"]
print("modo:", MODE)
print("filas:", state.get("rows"))
print("esperado:", expected)
ok = state.get("rows") == expected
core.restore_ext("stl")
core.restore_ext("obj")
print("RESULTADO:", "OK" if ok else "FALLO")
sys.exit(0 if ok else 1)
