"""Regresión: la selección del menú contextual no debe quedarse pegada.

Escenario real: la app está abierta con un fichero (llegó del menú contextual)
y el usuario vuelve a abrirla desde el menú de aplicaciones. Al no venir
ficheros, la ventana debe dejar de considerarse «lanzada con selección» y, por
tanto, no cerrarse al restaurar.

Necesita servidor gráfico. Usa XDG_* temporales.
Ejecutar:  python3 tests/test_ui_reactivate.py
"""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="fti-ui-react-")
os.environ["XDG_DATA_HOME"] = os.path.join(TMP, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(TMP, "config")
os.environ["XDG_CACHE_HOME"] = os.path.join(TMP, "cache")

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import GLib  # noqa: E402

from filetypeicon import core, ui  # noqa: E402

SVG = os.path.join(TMP, "icono.svg")
with open(SVG, "w", encoding="utf-8") as fh:
    fh.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
             '<rect x="2" y="2" width="20" height="20" rx="5" fill="#2e86de"/></svg>')

FILE = os.path.join(TMP, "pieza.stl")
open(FILE, "w").close()

core.apply_to_ext("stl", SVG, generate_pngs=False)

app = ui.App(files=[FILE])
state = {}


def check():
    window = app.get_active_window()
    if window is None:
        app.quit()
        return False
    state["locked_primera"] = window.selection_locked

    # Equivale a una segunda apertura desde el menú de aplicaciones:
    # mismo cuerpo que App.do_activate, sin ficheros nuevos.
    files, app.initial_files = app.initial_files, []
    app._present(files)

    window = app.get_active_window()
    state["locked_segunda"] = window.selection_locked
    state["files_segunda"] = list(window.files)
    state["icono_instalado"] = os.path.exists(
        os.path.join(os.environ["XDG_DATA_HOME"], "icons", "hicolor",
                     "scalable", "mimetypes", "model-stl.svg"))

    window.connect("close-request",
                   lambda *_: state.update(closed=True) or False)
    window.confirm_restore("stl")
    dialog = window.restore_dialog
    if dialog is None:
        state["error"] = "sin diálogo"
        app.quit()
        return False
    dialog.emit("response", "restore")
    GLib.timeout_add(1500, lambda: app.quit() or False)
    return False


GLib.timeout_add(1200, check)
app.run([sys.argv[0]])

print("locked tras 1.a apertura (contexto):", state.get("locked_primera"))
print("locked tras 2.a apertura (menú):    ", state.get("locked_segunda"))
print("ficheros tras 2.a apertura:         ", state.get("files_segunda"))
print("ventana cerrada al restaurar:       ", state.get("closed"))

ok = all([state.get("locked_primera") is True,
          state.get("locked_segunda") is False,
          state.get("files_segunda") == [],
          state.get("closed") is not True])
print("RESULTADO:", "OK" if ok else "FALLO")
sys.exit(0 if ok else 1)
